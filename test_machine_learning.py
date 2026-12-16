"""Phase 10 scientific, temporal-leakage, and artifact checks.

Run machine_learning.py first, then python -m pytest test_machine_learning.py -q.
All perturbations use in-memory copies; existing datasets/outputs are read-only.
"""

import hashlib
import json
from unittest.mock import patch

import numpy as np
import pandas as pd
from PIL import Image
import pytest
from sklearn.base import clone
from sklearn.model_selection import ParameterGrid

import machine_learning as ml


@pytest.fixture(scope="module")
def experiment():
    before = ml.protected_hashes()
    data = ml.read_data()
    original = data.copy(deep=True)
    train, test = ml.split_chronologically(data)
    scaler_fits = []
    original_fit = ml.StandardScaler.fit

    def record_fit(scaler, x, y=None, **kwargs):
        scaler_fits.append(tuple(x.index))
        return original_fit(scaler, x, y, **kwargs)

    with patch.object(ml.StandardScaler, "fit", record_fit):
        training = ml.fit_models(train)
    predictions, metrics = ml.evaluate_holdout(training, test)
    yield data, train, test, training, predictions, metrics, scaler_fits
    pd.testing.assert_frame_equal(data, original)
    assert ml.protected_hashes() == before


def test_complete_validated_data(experiment):
    data, train, test, *_ = experiment
    assert data.year.tolist() == list(range(1991, 2025))
    assert len(data) == 34
    assert train.year.tolist() == list(range(1991, 2018))
    assert test.year.tolist() == list(range(2018, 2025))
    assert test.yield_flag.tolist() == ["A"] * 6 + ["X"]
    assert set(train.year).isdisjoint(test.year)


@pytest.mark.parametrize("problem", ["unsorted", "duplicate", "gap", "fractional_year",
                                     "nan", "infinity", "sentinel", "negative_precip",
                                     "negative_yield", "missing_target", "too_short"])
def test_reject_invalid_working_copies(experiment, problem):
    copy = experiment[0].copy()
    if problem == "unsorted":
        copy = copy.iloc[::-1]
    elif problem == "duplicate":
        copy.loc[0, "year"] = 1992
    elif problem == "gap":
        copy = copy.drop(index=2)
    elif problem == "fractional_year":
        copy["year"] = copy.year.astype(float)
        copy.loc[0, "year"] = 1991.5
    elif problem == "nan":
        copy.loc[0, "winter_temp_c"] = np.nan
    elif problem == "infinity":
        copy.loc[0, ml.TARGET] = np.inf
    elif problem == "sentinel":
        copy.loc[0, "winter_temp_c"] = -999
    elif problem == "negative_precip":
        copy.loc[0, "winter_precip_mm"] = -1
    elif problem == "negative_yield":
        copy.loc[0, ml.TARGET] = -1
    elif problem == "missing_target":
        copy = copy.drop(columns=ml.TARGET)
    else:
        copy = copy.iloc[:20]
    with pytest.raises(ValueError):
        ml.split_chronologically(copy)


@pytest.mark.parametrize("size", [0, 1, 34, -1, 7.5])
def test_reject_invalid_holdout_size(experiment, size):
    with pytest.raises(ValueError):
        ml.split_chronologically(experiment[0], size)


def test_exact_expanding_windows(experiment):
    _, train, test, training, *_ = experiment
    assert training.folds.train_end.tolist() == [2005, 2008, 2011, 2014]
    assert training.folds.validation_start.tolist() == [2006, 2009, 2012, 2015]
    assert training.folds.validation_end.tolist() == [2008, 2011, 2014, 2017]
    previous = set()
    for a, b in ml.make_cv(train).split(train):
        assert set(a).issuperset(previous)
        assert train.iloc[a].year.max() < train.iloc[b].year.min() < test.year.min()
        assert set(a).isdisjoint(b)
        assert len(b) == 3
        previous = set(a)


def test_every_scaler_fit_uses_only_a_cv_training_prefix(experiment):
    scaler_fits = experiment[-1]
    allowed = {tuple(range(n)) for n in [15, 18, 21, 24, 27]}
    assert scaler_fits
    assert set(scaler_fits) == allowed
    assert all(max(indices) <= 26 for indices in scaler_fits)


def test_scaling_statistics_equal_training_only(experiment):
    _, train, _, training, *_ = experiment
    for name, model in training.models.items():
        if name.startswith(("linear", "ridge")) or name == "trend_baseline":
            selector = model.named_steps["features"]
            scaler = selector.named_transformers_["selected"]
            columns = selector.transformers_[0][2]
            np.testing.assert_allclose(scaler.mean_, train[columns].mean())
            np.testing.assert_allclose(scaler.var_, train[columns].var(ddof=0))
            assert scaler.n_samples_seen_ == 27


def test_allow_list_excludes_target_and_target_proxies(experiment):
    _, train, test, training, *_ = experiment
    assert ml.CLIMATE_FEATURES == ("winter_precip_mm", "winter_temp_c")
    disallowed = {ml.TARGET, "production_t", "harvested_area_ha", "yield_flag",
                  "calendar_precip_mm", "spring_temp_c", "extended_winter_precip_mm"}
    poisoned = test.copy()
    for column in disallowed:
        poisoned[column] = "must never enter a model"
    for name, model in training.models.items():
        columns = model.named_steps["features"].transformers_[0][2]
        assert not set(columns) & disallowed
        assert len(columns) <= 3
        # Even extra target/proxy columns cannot affect prediction.
        np.testing.assert_allclose(model.predict(test), model.predict(poisoned))
        assert len(train) == 27


def test_mean_and_trend_against_independent_formulas(experiment):
    _, train, test, training, *_ = experiment
    np.testing.assert_allclose(training.models["mean_baseline"].predict(test), train[ml.TARGET].mean())
    t = train.year.to_numpy(dtype=float)
    y = train[ml.TARGET].to_numpy()
    slope = np.dot(t - t.mean(), y - y.mean()) / np.dot(t - t.mean(), t - t.mean())
    expected = y.mean() + slope * (test.year.to_numpy() - t.mean())
    np.testing.assert_allclose(training.models["trend_baseline"].predict(test), expected, atol=1e-9)


def test_linear_solution_against_numpy_lstsq(experiment):
    _, train, test, training, *_ = experiment
    for name in ["linear_climate", "linear_climate_year"]:
        features = ml.model_specs()[name][0]
        design = np.column_stack([np.ones(len(train)), train[list(features)]])
        beta = np.linalg.lstsq(design, train[ml.TARGET], rcond=None)[0]
        expected = np.column_stack([np.ones(len(test)), test[list(features)]]) @ beta
        np.testing.assert_allclose(training.models[name].predict(test), expected, atol=1e-7)


def test_restrained_forest_and_ridge_search(experiment):
    training = experiment[3]
    assert len(training.models) == 8
    assert len(training.tuning) == 22
    assert sum(len(ParameterGrid(spec[2])) for spec in ml.model_specs().values()) == 22
    for name, model in training.models.items():
        estimator = model.named_steps["model"]
        if name.startswith("forest"):
            assert estimator.random_state == ml.SEED
            assert estimator.n_estimators == 200
            assert estimator.max_depth in [2, 3]
            assert estimator.min_samples_leaf in [3, 5]
            assert all(tree.get_depth() <= 3 for tree in estimator.estimators_)
            assert not estimator.oob_score
        if name.startswith("ridge"):
            assert estimator.alpha in ml.RIDGE_ALPHAS


def test_selection_uses_training_cv_minimum(experiment):
    training = experiment[3]
    assert training.summary.selected_by_cv.sum() == 1
    expected = training.summary.loc[training.summary.cv_mean_rmse_kg_ha.idxmin(), "model"]
    assert training.selected_model == expected
    for row in training.summary.itertuples():
        candidates = training.tuning.loc[training.tuning.model.eq(row.model)]
        assert candidates.chosen_within_model.sum() == 1
        assert row.cv_mean_rmse_kg_ha == pytest.approx(candidates.mean_rmse_kg_ha.min())


def test_cv_scores_match_exported_fold_predictions(experiment):
    training = experiment[3]
    assert len(training.cv_predictions) == 96
    assert training.cv_predictions.year.min() == 2006
    assert training.cv_predictions.year.max() == 2017
    for name, group in training.cv_predictions.groupby("model"):
        rmses = []
        for _, fold in group.groupby("fold"):
            error = fold.actual_kg_ha.to_numpy() - fold.predicted_kg_ha.to_numpy()
            rmses.append(np.sqrt(np.mean(error ** 2)))
        row = training.summary.loc[training.summary.model.eq(name)].iloc[0]
        assert row.cv_mean_rmse_kg_ha == pytest.approx(np.mean(rmses))
        assert row.cv_sd_rmse_kg_ha == pytest.approx(np.std(rmses))


def test_metrics_known_numbers_and_constant_outcome():
    result = ml.regression_metrics([1, 2, 3], [2, 2, 2])
    assert result["mae_kg_ha"] == pytest.approx(2 / 3)
    assert result["rmse_kg_ha"] == pytest.approx(np.sqrt(2 / 3))
    assert result["r2"] == 0
    assert np.isnan(ml.regression_metrics([2, 2], [2, 3])["r2"])
    assert ml.regression_metrics([1, 2], [20, 30])["r2"] < 0


@pytest.mark.parametrize("actual,predicted", [([1], [1]), ([1, 2], [1]),
                                                 ([1, np.nan], [1, 2]),
                                                 ([1, 2], [np.inf, 2])])
def test_metrics_reject_invalid_values(actual, predicted):
    with pytest.raises(ValueError):
        ml.regression_metrics(actual, predicted)


def test_holdout_evaluation_never_fits_or_updates(experiment):
    _, _, test, training, predictions, metrics, _ = experiment
    changed = test.copy()
    changed[ml.TARGET] += 100000
    with patch.object(ml.Pipeline, "fit", side_effect=AssertionError("Holdout must never fit")):
        altered_predictions, altered_metrics = ml.evaluate_holdout(training, changed)
    np.testing.assert_array_equal(predictions.predicted_kg_ha, altered_predictions.predicted_kg_ha)
    assert not np.allclose(metrics.rmse_kg_ha, altered_metrics.rmse_kg_ha)
    assert training.selected_model == metrics.loc[metrics.selected_by_cv, "model"].iloc[0]


def test_holdout_perturbation_cannot_change_tuning_and_repeatability(experiment):
    data, train, test, training, predictions, *_ = experiment
    changed = data.copy()
    mask = changed.year >= 2018
    changed.loc[mask, ml.TARGET] += 100000
    changed.loc[mask, "winter_precip_mm"] *= 100
    changed.loc[mask, "winter_temp_c"] += 100
    alternate_train, _ = ml.split_chronologically(changed)
    pd.testing.assert_frame_equal(train, alternate_train)
    repeated = ml.fit_models(alternate_train)
    pd.testing.assert_frame_equal(training.summary, repeated.summary)
    pd.testing.assert_frame_equal(training.tuning, repeated.tuning)
    repeated_predictions, _ = ml.evaluate_holdout(repeated, test)
    pd.testing.assert_frame_equal(predictions, repeated_predictions)


def test_fold_fit_cannot_observe_later_training_outcomes(experiment):
    _, train, _, training, *_ = experiment
    a, b = next(ml.make_cv(train).split(train))
    changed = train.copy()
    changed.loc[b[0]:, ml.TARGET] += 10000
    for name, model in training.models.items():
        first = clone(model).fit(train.iloc[a][list(ml.INPUT_FEATURES)], train.iloc[a][ml.TARGET])
        second = clone(model).fit(changed.iloc[a][list(ml.INPUT_FEATURES)], changed.iloc[a][ml.TARGET])
        np.testing.assert_array_equal(first.predict(train.iloc[b]), second.predict(train.iloc[b]))


def test_reject_overlapping_evaluation_years(experiment):
    _, train, _, training, *_ = experiment
    with pytest.raises(ValueError, match="Holdout must begin"):
        ml.evaluate_holdout(training, train.iloc[-7:])


def test_holdout_predictions_metrics_and_skills(experiment):
    _, _, _, _, predictions, metrics, _ = experiment
    assert len(predictions) == 56
    assert not predictions.duplicated(["model", "year"]).any()
    np.testing.assert_allclose(predictions.residual_kg_ha,
                               predictions.actual_kg_ha - predictions.predicted_kg_ha)
    for row in metrics.itertuples():
        group = predictions.loc[predictions.model.eq(row.model)]
        errors = group.residual_kg_ha.to_numpy()
        assert row.mae_kg_ha == pytest.approx(np.mean(abs(errors)))
        assert row.rmse_kg_ha == pytest.approx(np.sqrt(np.mean(errors ** 2)))
        for reference in ["mean_baseline", "trend_baseline"]:
            baseline = metrics.loc[metrics.model.eq(reference), "rmse_kg_ha"].iloc[0]
            assert getattr(row, f"rmse_skill_vs_{reference}") == pytest.approx(1 - row.rmse_kg_ha / baseline)


def test_saved_artifacts_match_computed_results(experiment):
    _, _, _, training, predictions, metrics, _ = experiment
    for name, expected in [("predictions", predictions), ("performance_metrics", metrics),
                           ("model_selection", training.summary), ("tuning_results", training.tuning),
                           ("cv_folds", training.folds), ("cv_predictions", training.cv_predictions),
                           ("cv_fold_metrics", training.cv_metrics)]:
        actual = pd.read_csv(ml.TABLES / f"{name}.csv")
        pd.testing.assert_frame_equal(actual, expected.reset_index(drop=True), check_dtype=False,
                                      rtol=1e-12, atol=1e-9)


def test_metadata_hashes_settings_and_report(experiment):
    metadata = json.loads((ml.TABLES / "run_metadata.json").read_text(encoding="utf-8"))
    assert metadata["protected_hashes"] == ml.protected_hashes()
    assert metadata["climate_features"] == list(ml.CLIMATE_FEATURES)
    assert metadata["selected_model"] == experiment[3].selected_model
    assert metadata["train_years"] == list(range(1991, 2018))
    assert metadata["holdout_years"] == list(range(2018, 2025))
    assert metadata["cv"] == dict(n_splits=4, test_size=3, gap=0)
    assert not metadata["holdout_updates"]
    for name, digest in metadata["code_hashes"].items():
        assert hashlib.sha256((ml.ROOT / name).read_bytes()).hexdigest() == digest
    report = ml.REPORT.read_text(encoding="utf-8")
    assert "not a pristine prospective test" in report
    assert "causal" in report and "Phase 11 requires" in report


def test_figures_are_readable_nonempty_300dpi():
    paths = list(ml.FIGURES.glob("*.png"))
    assert len(paths) == 2
    for path in paths:
        with Image.open(path) as image:
            image.load()
            assert image.format == "PNG"
            assert min(image.size) >= 1800
            assert all(abs(dpi - 300) < 0.1 for dpi in image.info["dpi"])
            assert any(high > low for low, high in image.convert("RGB").getextrema())


def test_main_integrity_check_runs_even_after_failure():
    with patch.object(ml, "read_data", side_effect=RuntimeError("simulated input failure")), \
            patch.object(ml, "protected_hashes", side_effect=[{"data": "old"}, {"data": "changed"}]):
        with pytest.raises(ValueError, match="earlier phase artifact changed"):
            ml.main()
