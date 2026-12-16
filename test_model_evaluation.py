"""Validate Phase 11 without changing previous phases or fitting to holdout data.

Run model_evaluation.py first, then python -m pytest test_model_evaluation.py -q.
Previous suites run unmodified in an isolated copy, preserving their file scope.
"""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch

import numpy as np
import pandas as pd
from PIL import Image
import pytest

import model_evaluation as evaluation
import machine_learning as ml


@pytest.fixture(scope="module")
def experiment():
    before = evaluation.protected_hashes()
    inputs = evaluation.load_inputs()
    original_predictions = inputs.predictions.copy(deep=True)
    fit_years = []
    original_fit = ml.Pipeline.fit

    def record_fit(pipeline, x, y=None, **kwargs):
        fit_years.append(tuple(x.year.tolist()))
        assert x.year.min() == 1991 and x.year.max() <= 2017
        return original_fit(pipeline, x, y, **kwargs)

    with patch.object(ml.Pipeline, "fit", record_fit), \
            patch.object(ml.GridSearchCV, "fit", side_effect=AssertionError("Phase 11 must never tune")):
        tables = evaluation.build_evaluation(inputs)
    yield inputs, tables, fit_years
    pd.testing.assert_frame_equal(inputs.predictions, original_predictions)
    assert evaluation.protected_hashes() == before


def test_original_experiment_preserved(experiment):
    inputs, tables, fits = experiment
    assert inputs.metadata["selected_model"] == evaluation.SELECTED
    assert inputs.train.year.tolist() == evaluation.TRAIN_YEARS
    assert inputs.test.year.tolist() == evaluation.TEST_YEARS
    assert len(inputs.predictions) == 56
    assert len(inputs.cv_predictions) == 96
    assert tables["performance_comparison"].selected_by_cv.sum() == 1
    # Eight exact final reconstructions plus four fixed-alpha Ridge prefix fits.
    assert len(fits) == 12
    assert set(fits) == {tuple(range(1991, end + 1)) for end in [2005, 2008, 2011, 2014, 2017]}


@pytest.mark.parametrize("problem", ["duplicate", "missing", "wrong_model", "nonfinite",
                                     "wrong_year", "wrong_actual", "wrong_flag", "wrong_residual", "wrong_label"])
def test_prediction_validation_rejects_corrupted_copies(experiment, problem):
    inputs = experiment[0]
    table = inputs.predictions.copy()
    if problem == "duplicate":
        table = pd.concat([table, table.iloc[:1]], ignore_index=True)
    elif problem == "missing":
        table = table.iloc[1:]
    elif problem == "wrong_model":
        table.loc[0, "model"] = "replacement_model"
    elif problem == "nonfinite":
        table.loc[0, "predicted_kg_ha"] = np.inf
    elif problem == "wrong_year":
        table.loc[0, "year"] = 2017
    elif problem == "wrong_actual":
        table.loc[0, "actual_kg_ha"] += 1
    elif problem == "wrong_flag":
        table.loc[0, "yield_flag"] = "E"
    elif problem == "wrong_residual":
        table.loc[0, "residual_kg_ha"] += 1
    else:
        table.loc[0, "evaluation"] = "training"
    with pytest.raises((ValueError, AssertionError)):
        evaluation.validate_prediction_table(table, inputs.data, evaluation.TEST_YEARS, "holdout")


@pytest.mark.parametrize("problem", ["selection", "fold", "metric", "cv_score", "parameter"])
def test_cross_artifact_validation_rejects_inconsistency(experiment, problem):
    inputs = deepcopy(experiment[0])
    if problem == "selection":
        inputs.selection["selected_by_cv"] = inputs.selection.model.eq("forest_climate_year")
    elif problem == "fold":
        inputs.folds.loc[0, "train_end"] = 2006
    elif problem == "metric":
        inputs.performance.loc[0, "rmse_kg_ha"] += 1
    elif problem == "cv_score":
        inputs.selection.loc[0, "cv_mean_rmse_kg_ha"] += 1
    else:
        mask = inputs.tuning.model.eq(evaluation.SELECTED) & inputs.tuning.chosen_within_model
        inputs.tuning.loc[mask, "parameters"] = '{"model__alpha": 1000}'
    with pytest.raises((ValueError, AssertionError)):
        evaluation.validate_inputs(inputs)


def test_hash_validation_rejects_modified_source(tmp_path):
    path = tmp_path / "source.csv"
    path.write_bytes(b"original")
    expected = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()}
    evaluation.verify_hashes(expected, tmp_path)
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="recorded hash"):
        evaluation.verify_hashes(expected, tmp_path)


def test_metrics_against_independent_known_example():
    table = pd.DataFrame({"actual_kg_ha": [1., 2., 3.], "predicted_kg_ha": [2., 2., 2.]})
    result = evaluation.error_metrics(table)
    assert result["sse"] == 2 and result["sst"] == 2
    assert result["mae_kg_ha"] == pytest.approx(2 / 3)
    assert result["rmse_kg_ha"] == pytest.approx(np.sqrt(2 / 3))
    assert result["r2"] == 0
    table["actual_kg_ha"] = 2
    assert np.isnan(evaluation.error_metrics(table)["r2"])
    table["predicted_kg_ha"] = np.inf
    with pytest.raises(ValueError):
        evaluation.error_metrics(table)


def test_saved_phase10_metric_reconciliation(experiment):
    inputs, tables, _ = experiment
    old = inputs.performance.set_index("model").loc[list(evaluation.MODELS)]
    new = tables["performance_comparison"].set_index("model").loc[list(evaluation.MODELS)]
    for column in ["mae_kg_ha", "rmse_kg_ha", "r2", "rmse_skill_vs_mean_baseline", "rmse_skill_vs_trend_baseline"]:
        np.testing.assert_allclose(new[column], old[column], atol=1e-9)
    assert new.r2.lt(0).all()
    assert new.loc[evaluation.SELECTED].selected_by_cv


def test_baseline_skills_use_identical_year_subsets(experiment):
    sensitivity = experiment[1]["sensitivity_2024"]
    for _, table in sensitivity.groupby("scenario"):
        for baseline in ["mean_baseline", "trend_baseline"]:
            reference = table.loc[table.model.eq(baseline)].iloc[0]
            for metric in ["mae", "rmse"]:
                np.testing.assert_allclose(table[f"{metric}_skill_vs_{baseline}"],
                                           1 - table[f"{metric}_kg_ha"] / reference[f"{metric}_kg_ha"])


def test_annual_error_accounting_and_bias_variance_identity(experiment):
    tables = experiment[1]
    annual = tables["annual_errors"]
    assert len(annual) == 56 and not annual.duplicated(["model", "year"]).any()
    for name, group in annual.groupby("model"):
        assert group.year.tolist() == evaluation.TEST_YEARS
        assert group.sse_share.sum() == pytest.approx(1)
        perf = tables["performance_comparison"].set_index("model").loc[name]
        residual = tables["residual_summary"].set_index("model").loc[name]
        assert perf.rmse_kg_ha ** 2 == pytest.approx(residual.mean_residual_kg_ha ** 2 + residual.residual_variance_population)
        assert perf.sse == pytest.approx(group.squared_error.sum())
        assert residual.n_overpredicted + residual.n_underpredicted == 7
        assert residual.largest_error_year == group.loc[group.absolute_error_kg_ha.idxmax(), "year"]


def test_cv_mean_versus_pooled_rmse_and_original_selection(experiment):
    inputs, tables, _ = experiment
    comparison = tables["cv_vs_holdout"].set_index("model")
    for name in evaluation.MODELS:
        group = inputs.cv_predictions.loc[inputs.cv_predictions.model.eq(name)]
        folds = [np.sqrt(np.mean(frame.residual_kg_ha.to_numpy() ** 2)) for _, frame in group.groupby("fold")]
        row = comparison.loc[name]
        assert row.cv_mean_rmse_kg_ha == pytest.approx(np.mean(folds))
        assert row.cv_sd_rmse_kg_ha == pytest.approx(np.std(folds))
        assert row.cv_pooled_rmse_kg_ha == pytest.approx(np.sqrt(np.mean(group.residual_kg_ha.to_numpy() ** 2)))
    assert comparison.loc[evaluation.SELECTED, "cv_rank_descriptive"] == 1
    assert comparison.loc["forest_climate_year", "holdout_rank_descriptive"] == 1
    assert comparison.loc[evaluation.SELECTED, "selected_by_cv"]


def test_range_screens_use_training_statistics(experiment):
    inputs, tables, _ = experiment
    exposure = tables["holdout_feature_exposure"]
    assert len(exposure) == 21
    for feature, group in exposure.groupby("feature"):
        training = inputs.train[feature].to_numpy()
        np.testing.assert_allclose(group.z_training,
                                   (group.value - training.mean()) / training.std(ddof=0))
        assert group.training_max.eq(training.max()).all()
        assert group.training_min.eq(training.min()).all()
    outside_rain = exposure.loc[exposure.feature.eq("winter_precip_mm") & exposure.outside_training_range]
    assert outside_rain.year.tolist() == [2019, 2020, 2023]
    assert exposure.loc[exposure.feature.eq("year"), "outside_training_range"].all()


def test_distribution_descriptions_match_direct_calculation(experiment):
    inputs, tables, _ = experiment
    table = tables["distribution_summary"]
    assert len(table) == 16
    for label, data in [("training_1991_2017", inputs.train), ("holdout_2018_2024", inputs.test)]:
        for feature in [*ml.INPUT_FEATURES, ml.TARGET]:
            row = table.loc[table.segment.eq(label) & table.variable.eq(feature)].iloc[0]
            assert row.n == len(data)
            assert row["mean"] == pytest.approx(data[feature].mean())
            assert row.sd_population == pytest.approx(data[feature].std(ddof=0))
            centered_time = data.year.to_numpy() - data.year.mean()
            expected_slope = np.dot(centered_time, data[feature] - data[feature].mean()) / np.dot(centered_time, centered_time)
            assert row.slope_per_year == pytest.approx(expected_slope)


def test_reconstruction_matches_saved_values_without_tuning(experiment):
    inputs, tables, _ = experiment
    diagnostic = tables["training_diagnostics"]
    assert len(diagnostic) == 8 and diagnostic.n.eq(27).all()
    assert diagnostic.max_reconstruction_error_kg_ha.max() < 1e-7
    coefficients = tables["ridge_coefficient_stability"]
    assert coefficients.alpha.eq(1).all()
    assert sorted(coefficients.train_end.unique()) == [2005, 2008, 2011, 2014, 2017]
    assert len(coefficients) == 15
    final = coefficients.loc[coefficients.train_end.eq(2017)].set_index("feature")
    # Independent closed-form standardized Ridge calculation, with unpenalized intercept.
    x = inputs.train[list(ml.INPUT_FEATURES)].to_numpy()
    z = (x - x.mean(axis=0)) / x.std(axis=0, ddof=0)
    y = inputs.train[ml.TARGET].to_numpy()
    expected = np.linalg.solve(z.T @ z + np.eye(3), z.T @ (y - y.mean()))
    np.testing.assert_allclose(final.loc[list(ml.INPUT_FEATURES)].coefficient_per_sd, expected, atol=1e-9)
    np.testing.assert_allclose(final.coefficient_per_original_unit,
                               final.coefficient_per_sd / final.training_sd_population)


def test_ridge_contributions_are_exact_model_arithmetic(experiment):
    inputs, tables, _ = experiment
    decomposition = tables["ridge_prediction_decomposition"]
    columns = [f"{feature}_contribution_kg_ha" for feature in ml.INPUT_FEATURES]
    np.testing.assert_allclose(decomposition.intercept_centered_kg_ha + decomposition[columns].sum(axis=1),
                               decomposition.predicted_kg_ha, atol=1e-9)
    saved = inputs.predictions.loc[inputs.predictions.model.eq(evaluation.SELECTED)].sort_values("year")
    np.testing.assert_allclose(decomposition.predicted_kg_ha, saved.predicted_kg_ha, atol=1e-7)
    assert decomposition.loc[decomposition.year.eq(2020), "winter_precip_mm_contribution_kg_ha"].iloc[0] > 850


def test_holdout_outcomes_cannot_change_diagnostic_fits(experiment):
    inputs, tables, _ = experiment
    altered = deepcopy(inputs)
    altered.data.loc[altered.data.year.ge(2018), ml.TARGET] += 10000
    # Only coefficients/training errors are compared: altered outcomes affect residuals, never training.
    train, coef, decomposition = evaluation.reconstruct_diagnostics(altered)
    pd.testing.assert_frame_equal(train, tables["training_diagnostics"])
    pd.testing.assert_frame_equal(coef, tables["ridge_coefficient_stability"])
    np.testing.assert_allclose(decomposition.predicted_kg_ha,
                               tables["ridge_prediction_decomposition"].predicted_kg_ha)


def test_2024_sensitivity_uses_frozen_predictions_only(experiment):
    inputs, tables, _ = experiment
    sensitivity = tables["sensitivity_2024"]
    assert len(sensitivity) == 16
    assert inputs.test.loc[inputs.test.year.eq(2024), "yield_flag"].iloc[0] == "X"
    for name in evaluation.MODELS:
        subset = inputs.predictions.loc[inputs.predictions.model.eq(name) & inputs.predictions.year.ne(2024)]
        expected = np.sqrt(np.mean((subset.actual_kg_ha - subset.predicted_kg_ha) ** 2))
        row = sensitivity.loc[sensitivity.model.eq(name) & sensitivity.scenario.eq("descriptive_without_2024")].iloc[0]
        assert row.n == 6 and row.rmse_kg_ha == pytest.approx(expected)
    ridge = sensitivity.loc[sensitivity.model.eq(evaluation.SELECTED)].set_index("scenario")
    assert ridge.loc["descriptive_without_2024", "rmse_kg_ha"] > ridge.loc["all_2018_2024", "rmse_kg_ha"]
    assert tables["annual_errors"].year.eq(2024).sum() == 8


def test_climate_year_pair_bookkeeping(experiment):
    table = experiment[1]["adding_year_comparison"]
    assert table.algorithm.tolist() == ["linear", "ridge", "forest"]
    np.testing.assert_allclose(table.rmse_change_adding_year_kg_ha,
                               table.climate_year_rmse_kg_ha - table.climate_rmse_kg_ha)


def test_all_saved_tables_match_computation(experiment):
    for name, expected in experiment[1].items():
        actual = pd.read_csv(evaluation.TABLES / f"{name}.csv")
        pd.testing.assert_frame_equal(actual, expected.reset_index(drop=True),
                                      check_dtype=False, atol=1e-8, rtol=1e-11)


def test_metadata_and_report_match_current_sources(experiment):
    metadata = json.loads((evaluation.TABLES / "run_metadata.json").read_text(encoding="utf-8"))
    evaluation.verify_hashes(metadata["source_hashes"])
    evaluation.verify_hashes(metadata["output_hashes"])
    assert metadata["protected_hashes"] == evaluation.protected_hashes()
    assert metadata["original_selected_model"] == evaluation.SELECTED
    assert metadata["original_train_years"] == evaluation.TRAIN_YEARS
    assert metadata["original_holdout_years"] == evaluation.TEST_YEARS
    assert metadata["max_reconstruction_error_kg_ha"] < 1e-7
    report = evaluation.REPORT.read_text(encoding="utf-8")
    assert "not a causal attribution" in report
    assert "holdout-driven tuning" in report
    assert "external observation does not explain" in report
    assert "operational future forecasts" in report
    assert "Phase 12" in report


def test_eight_professional_pngs_decode_and_have_content():
    paths = list(evaluation.FIGURES.glob("*.png"))
    assert len(paths) == 8
    for path in paths:
        with Image.open(path) as image:
            image.load()
            assert image.format == "PNG"
            assert image.width >= 1800 and image.height >= 1200
            assert all(abs(dpi - 300) < 0.1 for dpi in image.info["dpi"])
            assert any(high > low for low, high in image.convert("RGB").getextrema())


def test_main_checks_integrity_on_failure():
    with patch.object(evaluation, "load_inputs", side_effect=RuntimeError("simulated input error")), \
            patch.object(evaluation, "protected_hashes", side_effect=[{"a": "old"}, {"a": "changed"}]):
        with pytest.raises(ValueError, match="previous phase artifact changed"):
            evaluation.main()


def test_previous_phases_in_unchanged_snapshot():
    """Run old tests exactly as written; keep their historical file scope intact."""
    expected = evaluation.protected_hashes()
    temp_root = Path(tempfile.gettempdir()).resolve()
    with tempfile.TemporaryDirectory(prefix="wheat_phase11_regression_") as folder:
        snapshot = Path(folder).resolve()
        assert snapshot.is_relative_to(temp_root) and snapshot != temp_root
        for name in expected:
            relative = Path(name)
            assert not relative.is_absolute() and ".." not in relative.parts
            destination = snapshot / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(evaluation.ROOT / relative, destination)
        evaluation.verify_hashes(expected, snapshot)
        result = subprocess.run([sys.executable, "-m", "pytest", "test_machine_learning.py",
                                 "test_statistical_analysis.py", "-q", "--junitxml",
                                 str(evaluation.TABLES / "previous_phases_pytest.xml")],
                                cwd=snapshot, capture_output=True, text=True, timeout=300)
        (evaluation.TABLES / "previous_phases_stdout.txt").write_text(result.stdout + result.stderr, encoding="utf-8")
        assert result.returncode == 0, result.stdout + result.stderr
    assert evaluation.protected_hashes() == expected
