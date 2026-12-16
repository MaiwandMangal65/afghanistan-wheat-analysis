r"""Phase 11: evaluate the frozen Phase 10 experiment, without model selection.

Run: .\venv\Scripts\python.exe .\model_evaluation.py
Metrics use saved predictions. Exact training-only reconstructions are used solely
for diagnostic training errors, Ridge coefficients, and arithmetic decomposition.
"""

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import platform

# Phase 10 configures a writable Matplotlib cache and a noninteractive backend.
import machine_learning as ml
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
import numpy as np
import pandas as pd
from PIL import Image
import sklearn

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "outputs/tables/machine_learning"
TABLES = ROOT / "outputs/tables/model_evaluation"
FIGURES = ROOT / "outputs/figures/model_evaluation"
REPORT = ROOT / "model_evaluation_report.md"
SELECTED = "ridge_climate_year"
TRAIN_YEARS = list(range(1991, 2018))
TEST_YEARS = list(range(2018, 2025))
MODELS = ("mean_baseline", "trend_baseline", "linear_climate", "ridge_climate",
          "forest_climate", "linear_climate_year", SELECTED, "forest_climate_year")
LABELS = dict(zip(MODELS, ["Mean baseline", "Historical trend", "Linear: climate",
    "Ridge: climate", "Forest: climate", "Linear: climate + year",
    "Ridge: climate + year [CV selected]", "Forest: climate + year"]))
UNITS = {"year": "year", "winter_precip_mm": "mm", "winter_temp_c": "degC",
         ml.TARGET: "kg/ha"}
FEATURE_LABELS = {"year": "Year", "winter_precip_mm": "Precipitation", "winter_temp_c": "Temperature"}
require = ml.require


def protected_hashes():
    """Preserve all data, all previous outputs, and previous source/report files."""
    paths = list((ROOT / "data").rglob("*")) + list((ROOT / "outputs").rglob("*"))
    paths += list(ROOT.glob("*.py")) + list(ROOT.glob("*.md")) + [ROOT / "requirements.txt"]
    own = {"model_evaluation.py", "test_model_evaluation.py", REPORT.name}
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(set(paths)) if p.is_file() and p.name not in own
            and "model_evaluation" not in p.relative_to(ROOT).parts}


def verify_hashes(expected, root=ROOT):
    for name, digest in expected.items():
        path = root / name
        require(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest,
                f"Protected source does not match its recorded hash: {name}")


@dataclass
class Inputs:
    data: pd.DataFrame
    predictions: pd.DataFrame
    performance: pd.DataFrame
    selection: pd.DataFrame
    cv_predictions: pd.DataFrame
    cv_metrics: pd.DataFrame
    folds: pd.DataFrame
    tuning: pd.DataFrame
    metadata: dict

    @property
    def train(self):
        return self.data.loc[self.data.year.isin(TRAIN_YEARS)].copy().reset_index(drop=True)

    @property
    def test(self):
        return self.data.loc[self.data.year.isin(TEST_YEARS)].copy().reset_index(drop=True)


def load_inputs():
    """Reject altered artifacts instead of silently evaluating a different run."""
    metadata = json.loads((SOURCE / "run_metadata.json").read_text(encoding="utf-8"))
    verification = json.loads((SOURCE / "verification.json").read_text(encoding="utf-8"))
    for key in ["source_hashes", "output_hashes"]:
        verify_hashes(verification[key])
    verify_hashes(metadata["protected_hashes"])
    verify_hashes(metadata["code_hashes"])
    require(metadata["train_years"] == TRAIN_YEARS and metadata["holdout_years"] == TEST_YEARS,
            "The Phase 10 chronological split changed.")
    require(metadata["selected_model"] == SELECTED and not metadata["holdout_updates"],
            "The Phase 10 selection or frozen evaluation changed.")
    names = ["predictions", "performance_metrics", "model_selection", "cv_predictions",
             "cv_fold_metrics", "cv_folds", "tuning_results"]
    tables = [pd.read_csv(SOURCE / f"{name}.csv") for name in names]
    inputs = Inputs(ml.read_data(), *tables, metadata)
    validate_inputs(inputs)
    return inputs


def validate_prediction_table(table, data, years, evaluation):
    required = {"model", "year", "actual_kg_ha", "predicted_kg_ha", "residual_kg_ha",
                "yield_flag", "evaluation"}
    require(required.issubset(table.columns), "Prediction columns are missing.")
    require(set(table.model) == set(MODELS) and len(table) == len(MODELS) * len(years),
            "Unexpected prediction model coverage or row count.")
    require(not table.duplicated(["model", "year"]).any(), "Duplicate model/year prediction.")
    require(table.evaluation.eq(evaluation).all(), "Wrong prediction evaluation label.")
    numeric = table[["year", "actual_kg_ha", "predicted_kg_ha", "residual_kg_ha"]].to_numpy(float)
    require(np.isfinite(numeric).all(), "Non-finite prediction value.")
    reference = data.set_index("year")
    for name, group in table.groupby("model", sort=False):
        require(sorted(group.year.tolist()) == years, f"Wrong prediction years for {name}.")
        require(group.yield_flag.tolist() == reference.loc[group.year, "yield_flag"].tolist(),
                "Prediction flags do not match the dataset.")
        np.testing.assert_allclose(group.actual_kg_ha, reference.loc[group.year, ml.TARGET], atol=1e-9, rtol=0)
    np.testing.assert_allclose(table.residual_kg_ha,
                               table.actual_kg_ha - table.predicted_kg_ha, atol=1e-9, rtol=0)


def group_name(name):
    if name.endswith("baseline"):
        return "historical baseline"
    return "climate plus year" if name.endswith("_year") else "climate only"


def error_metrics(table):
    """MAE/RMSE in kg/ha; residual is actual minus predicted throughout."""
    errors = table.actual_kg_ha.to_numpy(float) - table.predicted_kg_ha.to_numpy(float)
    actual = table.actual_kg_ha.to_numpy(float)
    require(len(errors) >= 2 and np.isfinite(errors).all() and np.isfinite(actual).all(),
            "Invalid error metric input.")
    sse = float(np.dot(errors, errors))
    sst = float(np.sum((actual - actual.mean()) ** 2))
    return dict(n=len(errors), mae_kg_ha=float(np.mean(abs(errors))),
                rmse_kg_ha=float(np.sqrt(sse / len(errors))),
                r2=1 - sse / sst if sst > 0 else np.nan,
                mean_residual_kg_ha=float(errors.mean()), sse=sse, sst=sst)


def performance_table(predictions):
    rows = [dict(model=name, group=group_name(name), selected_by_cv=name == SELECTED,
                 **error_metrics(predictions.loc[predictions.model.eq(name)])) for name in MODELS]
    result = pd.DataFrame(rows)
    for baseline in ["mean_baseline", "trend_baseline"]:
        reference = result.loc[result.model.eq(baseline)].iloc[0]
        for metric in ["mae", "rmse"]:
            column = f"{metric}_kg_ha"
            result[f"{metric}_skill_vs_{baseline}"] = (
                1 - result[column] / reference[column] if reference[column] > 0 else np.nan)
    return result


def validate_inputs(inputs):
    require(inputs.data.year.tolist() == TRAIN_YEARS + TEST_YEARS, "Unexpected validated annual dataset.")
    validate_prediction_table(inputs.predictions, inputs.data, TEST_YEARS, "holdout")
    validate_prediction_table(inputs.cv_predictions, inputs.data, list(range(2006, 2018)), "tuning_diagnostic")
    require(len(inputs.selection) == 8 and set(inputs.selection.model) == set(MODELS)
            and inputs.selection.model.is_unique, "Invalid model-selection table.")
    require(inputs.selection.selected_by_cv.dtype == bool and inputs.selection.selected_by_cv.sum() == 1
            and inputs.selection.loc[inputs.selection.selected_by_cv, "model"].iloc[0] == SELECTED,
            "Original training-CV selection changed.")
    require(inputs.selection.loc[inputs.selection.cv_mean_rmse_kg_ha.idxmin(), "model"] == SELECTED,
            "Selection is inconsistent with the saved CV scores.")
    expected_folds = [(1, 1991, 2005, 2006, 2008, 15, 3), (2, 1991, 2008, 2009, 2011, 18, 3),
                      (3, 1991, 2011, 2012, 2014, 21, 3), (4, 1991, 2014, 2015, 2017, 24, 3)]
    require(list(inputs.folds.itertuples(index=False, name=None)) == expected_folds,
            "Original expanding CV windows changed.")
    require(len(inputs.cv_metrics) == 32 and not inputs.cv_metrics.duplicated(["model", "fold"]).any(),
            "Invalid saved fold metrics.")
    for fold in inputs.folds.itertuples():
        group = inputs.cv_predictions.loc[inputs.cv_predictions.fold.eq(fold.fold)]
        require(len(group) == 24 and set(group.year) == set(range(fold.validation_start, fold.validation_end + 1)),
                "CV prediction fold labels do not match saved windows.")
    require(len(inputs.tuning) == 22, "The original tuning configurations changed.")
    computed = performance_table(inputs.predictions).set_index("model")
    original = inputs.performance.set_index("model")
    require(len(original) == 8 and original.index.is_unique and set(original.index) == set(MODELS),
            "Invalid saved performance model coverage.")
    for column in ["mae_kg_ha", "rmse_kg_ha", "r2", "rmse_skill_vs_mean_baseline", "rmse_skill_vs_trend_baseline"]:
        np.testing.assert_allclose(computed.loc[list(MODELS), column], original.loc[list(MODELS), column],
                                   rtol=1e-11, atol=1e-9)
    for row in inputs.selection.itertuples():
        fold_rmse = []
        for fold, group in inputs.cv_predictions.loc[inputs.cv_predictions.model.eq(row.model)].groupby("fold"):
            metrics = error_metrics(group)
            saved = inputs.cv_metrics.loc[inputs.cv_metrics.model.eq(row.model) & inputs.cv_metrics.fold.eq(fold)]
            for column in ["mae_kg_ha", "rmse_kg_ha", "r2"]:
                np.testing.assert_allclose(metrics[column], saved.iloc[0][column], atol=1e-8, rtol=1e-11)
            fold_rmse.append(metrics["rmse_kg_ha"])
        np.testing.assert_allclose([np.mean(fold_rmse), np.std(fold_rmse)],
                                   [row.cv_mean_rmse_kg_ha, row.cv_sd_rmse_kg_ha], atol=1e-8)
        candidates = inputs.tuning.loc[inputs.tuning.model.eq(row.model)]
        chosen = candidates.loc[candidates.chosen_within_model]
        require(len(chosen) == 1 and json.loads(chosen.iloc[0].parameters) == json.loads(row.best_parameters),
                "Saved chosen hyperparameters are inconsistent.")


def saved_prediction_diagnostics(inputs):
    annual = inputs.predictions.copy()
    annual["absolute_error_kg_ha"] = annual.residual_kg_ha.abs()
    annual["squared_error"] = annual.residual_kg_ha ** 2
    annual["sse_share"] = annual.squared_error / annual.groupby("model").squared_error.transform("sum")
    residuals, comparison = [], []
    performance = performance_table(annual)
    for name in MODELS:
        group = annual.loc[annual.model.eq(name)].sort_values("year")
        errors = group.residual_kg_ha.to_numpy()
        lag1 = (float(np.corrcoef(errors[:-1], errors[1:])[0, 1])
                if np.ptp(errors[:-1]) > 0 and np.ptp(errors[1:]) > 0 else np.nan)
        worst = group.loc[group.absolute_error_kg_ha.idxmax()]
        residuals.append(dict(model=name, mean_residual_kg_ha=float(errors.mean()),
            median_residual_kg_ha=float(np.median(errors)), residual_sd_kg_ha=float(errors.std(ddof=1)),
            residual_variance_population=float(errors.var()),
            n_overpredicted=int((errors < 0).sum()), n_underpredicted=int((errors > 0).sum()),
            largest_error_year=int(worst.year), max_absolute_error_kg_ha=float(worst.absolute_error_kg_ha),
            lag1_residual_correlation=lag1))
        cv = inputs.cv_predictions.loc[inputs.cv_predictions.model.eq(name)]
        pooled = error_metrics(cv)
        selection = inputs.selection.loc[inputs.selection.model.eq(name)].iloc[0]
        holdout = performance.loc[performance.model.eq(name)].iloc[0]
        comparison.append(dict(model=name, selected_by_cv=name == SELECTED,
            cv_mean_rmse_kg_ha=selection.cv_mean_rmse_kg_ha,
            cv_sd_rmse_kg_ha=selection.cv_sd_rmse_kg_ha,
            cv_pooled_mae_kg_ha=pooled["mae_kg_ha"], cv_pooled_rmse_kg_ha=pooled["rmse_kg_ha"],
            cv_pooled_r2=pooled["r2"], holdout_mae_kg_ha=holdout.mae_kg_ha,
            holdout_rmse_kg_ha=holdout.rmse_kg_ha, holdout_r2=holdout.r2,
            rmse_gap_kg_ha=holdout.rmse_kg_ha - selection.cv_mean_rmse_kg_ha,
            holdout_to_cv_rmse_ratio=holdout.rmse_kg_ha / selection.cv_mean_rmse_kg_ha))
    comparison = pd.DataFrame(comparison)
    comparison["cv_rank_descriptive"] = comparison.cv_mean_rmse_kg_ha.rank(method="min").astype(int)
    comparison["holdout_rank_descriptive"] = comparison.holdout_rmse_kg_ha.rank(method="min").astype(int)
    paired = []
    for algorithm in ["linear", "ridge", "forest"]:
        a, b = [performance.loc[performance.model.eq(f"{algorithm}_{suffix}")].iloc[0]
                for suffix in ["climate", "climate_year"]]
        paired.append(dict(algorithm=algorithm, climate_rmse_kg_ha=a.rmse_kg_ha,
            climate_year_rmse_kg_ha=b.rmse_kg_ha, rmse_change_adding_year_kg_ha=b.rmse_kg_ha - a.rmse_kg_ha,
            climate_year_skill_vs_trend=b.rmse_skill_vs_trend_baseline))
    sensitivity = []
    for label, subset in [("all_2018_2024", annual),
                          ("descriptive_without_2024", annual.loc[annual.year.ne(2024)])]:
        table = performance_table(subset)
        table.insert(0, "scenario", label)
        sensitivity.append(table)
    return dict(performance_comparison=performance, annual_errors=annual,
                residual_summary=pd.DataFrame(residuals), cv_vs_holdout=comparison,
                adding_year_comparison=pd.DataFrame(paired), sensitivity_2024=pd.concat(sensitivity, ignore_index=True))


def distribution_diagnostics(inputs):
    train = inputs.train
    segments = {"training_1991_2017": train, "recent_training_2011_2017": train.tail(7),
                "cv_validation_2006_2017": train.loc[train.year.ge(2006)], "holdout_2018_2024": inputs.test}
    rows, exposure = [], []
    for feature in [*ml.INPUT_FEATURES, ml.TARGET]:
        reference = train[feature].to_numpy(float)
        sd = reference.std(ddof=0)
        require(sd > 0, f"Zero training variance for diagnostic variable: {feature}")
        for label, segment in segments.items():
            values, t = segment[feature].to_numpy(float), segment.year.to_numpy(float)
            slope = float(np.dot(t - t.mean(), values - values.mean()) / np.dot(t - t.mean(), t - t.mean()))
            rows.append(dict(segment=label, variable=feature, unit=UNITS[feature], n=len(segment),
                mean=float(values.mean()), sd_population=float(values.std()), minimum=float(values.min()),
                maximum=float(values.max()), slope_per_year=slope,
                mean_shift_in_training_sd=float((values.mean() - reference.mean()) / sd),
                n_outside_training_range=int(((values < reference.min()) | (values > reference.max())).sum())))
        if feature != ml.TARGET:
            for row in inputs.test.itertuples():
                value = float(getattr(row, feature))
                exposure.append(dict(year=row.year, feature=feature, value=value, unit=UNITS[feature],
                    training_min=float(reference.min()), training_max=float(reference.max()),
                    z_training=float((value - reference.mean()) / sd),
                    outside_training_range=bool(value < reference.min() or value > reference.max())))
    return pd.DataFrame(rows), pd.DataFrame(exposure)


def reconstruct_diagnostics(inputs):
    """No search or retuning: reconstruct saved parameters using only 1991-2017.

    These are audit fits, not new candidate models. Mismatch with saved predictions
    aborts evaluation; diagnostic refits never replace the saved evaluation values.
    """
    train, test = inputs.train, inputs.test
    train_metrics, coefficients, decompositions = [], [], []
    for name in MODELS:
        config = inputs.selection.loc[inputs.selection.model.eq(name)].iloc[0]
        features, pipeline, _unused_grid = ml.model_specs()[name]
        require(config.features == ", ".join(features), "The original feature allow-list changed.")
        pipeline.set_params(**json.loads(config.best_parameters))
        pipeline.fit(train[list(ml.INPUT_FEATURES)], train[ml.TARGET])
        saved = inputs.predictions.loc[inputs.predictions.model.eq(name)].sort_values("year")
        check = pipeline.predict(test[list(ml.INPUT_FEATURES)])
        mismatch = float(np.max(abs(check - saved.predicted_kg_ha.to_numpy())))
        require(mismatch < 1e-7, f"Fixed diagnostic reconstruction does not reproduce Phase 10: {name}")
        rows = pd.DataFrame({"actual_kg_ha": train[ml.TARGET],
                             "predicted_kg_ha": pipeline.predict(train[list(ml.INPUT_FEATURES)])})
        train_metrics.append(dict(model=name, **error_metrics(rows), max_reconstruction_error_kg_ha=mismatch))
        if name == SELECTED:
            final_ridge = pipeline
    ridge_params = json.loads(inputs.selection.set_index("model").loc[SELECTED, "best_parameters"])
    for end in [2005, 2008, 2011, 2014, 2017]:
        subset = train.loc[train.year.le(end)]
        pipeline = (final_ridge if end == 2017 else
                    ml.model_specs()[SELECTED][1].set_params(**ridge_params).fit(
                        subset[list(ml.INPUT_FEATURES)], subset[ml.TARGET]))
        scaler = pipeline.named_steps["features"].named_transformers_["selected"]
        estimator = pipeline.named_steps["model"]
        raw = estimator.coef_ / scaler.scale_
        intercept_raw = float(estimator.intercept_ - np.dot(raw, scaler.mean_))
        for i, feature in enumerate(ml.INPUT_FEATURES):
            coefficients.append(dict(train_start=1991, train_end=end, n_train=len(subset),
                feature=feature, alpha=float(estimator.alpha), training_mean=float(scaler.mean_[i]),
                training_sd_population=float(scaler.scale_[i]), coefficient_per_sd=float(estimator.coef_[i]),
                coefficient_per_original_unit=float(raw[i]), intercept_original_units=intercept_raw,
                intercept_centered_kg_ha=float(estimator.intercept_)))
        if end != 2017:
            saved = inputs.cv_predictions.loc[inputs.cv_predictions.model.eq(SELECTED)
                                               & inputs.cv_predictions.fold.eq([2005, 2008, 2011, 2014].index(end) + 1)]
            validation = inputs.data.loc[inputs.data.year.isin(saved.year)].sort_values("year")
            np.testing.assert_allclose(pipeline.predict(validation[list(ml.INPUT_FEATURES)]),
                                       saved.sort_values("year").predicted_kg_ha, rtol=0, atol=1e-7)
        else:
            components = scaler.transform(test[list(ml.INPUT_FEATURES)]) * estimator.coef_
            for i, row in enumerate(test.itertuples()):
                contributions = {f"{feature}_contribution_kg_ha": float(components[i, j])
                                 for j, feature in enumerate(ml.INPUT_FEATURES)}
                predicted = float(estimator.intercept_ + components[i].sum())
                decompositions.append(dict(year=row.year, yield_flag=row.yield_flag,
                    actual_kg_ha=getattr(row, ml.TARGET), predicted_kg_ha=predicted,
                    intercept_centered_kg_ha=float(estimator.intercept_), **contributions,
                    residual_kg_ha=float(getattr(row, ml.TARGET) - predicted)))
    return pd.DataFrame(train_metrics), pd.DataFrame(coefficients), pd.DataFrame(decompositions)


def build_evaluation(inputs):
    tables = saved_prediction_diagnostics(inputs)
    tables["distribution_summary"], tables["holdout_feature_exposure"] = distribution_diagnostics(inputs)
    train, coefficients, decomposition = reconstruct_diagnostics(inputs)
    tables["training_diagnostics"] = train
    tables["ridge_coefficient_stability"] = coefficients
    tables["ridge_prediction_decomposition"] = decomposition
    return tables


def save_figure(fig, name, directory):
    path = directory / f"{name}.png"
    fig.savefig(path, dpi=300, facecolor="white")
    plt.close(fig)
    with Image.open(path) as image:
        image.load()
        require(image.format == "PNG" and image.width >= 1800 and image.height >= 1200,
                "Invalid evaluation figure dimensions.")
        require(all(abs(dpi - 300) < 0.1 for dpi in image.info["dpi"]), "Invalid figure DPI.")
    return path


def make_figures(inputs, tables, directory=FIGURES):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    colors = ["#D87928" if name == SELECTED else
              {"historical baseline": "#77828B", "climate only": "#348471", "climate plus year": "#3874A3"}[group_name(name)]
              for name in MODELS]
    labels = [LABELS[n] for n in MODELS]
    perf = tables["performance_comparison"].set_index("model").loc[list(MODELS)]
    with plt.rc_context({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False}):
        fig, axes = plt.subplots(2, 2, figsize=(15, 10), constrained_layout=True)
        for ax, column, title in zip(axes.flat,
                ["mae_kg_ha", "rmse_kg_ha", "r2", "rmse_skill_vs_trend_baseline"],
                ["MAE (kg/ha): lower is better", "RMSE (kg/ha): lower is better",
                 "R-squared: higher is better", "RMSE skill vs historical trend: higher is better"]):
            bars = ax.barh(labels, perf[column], color=colors)
            ax.bar_label(bars, fmt="%.2f", padding=3, fontsize=8)
            ax.axvline(0, color="#555555", lw=0.8)
            ax.invert_yaxis()
            ax.set_title(title)
            ax.margins(x=0.18)
        fig.suptitle("Phase 11 | Frozen models: 2018-2024 holdout performance\nOrange identifies the original training-CV selection")
        paths.append(save_figure(fig, "performance_comparison", directory))

        for residual in [False, True]:
            fig, axes = plt.subplots(2, 4, figsize=(16, 9), constrained_layout=True)
            p = inputs.predictions
            low = min(p.actual_kg_ha.min(), p.predicted_kg_ha.min()) - 70
            high = max(p.actual_kg_ha.max(), p.predicted_kg_ha.max()) + 70
            bound = 1.1 * p.residual_kg_ha.abs().max()
            for ax, name in zip(axes.flat, MODELS):
                group = p.loc[p.model.eq(name)]
                x = group.predicted_kg_ha if residual else group.actual_kg_ha
                y = group.residual_kg_ha if residual else group.predicted_kg_ha
                points = ax.scatter(x, y, c=group.year, cmap=plt.get_cmap("viridis", 7),
                                    vmin=2017.5, vmax=2024.5, edgecolor="black", linewidth=0.4)
                ax.set_title(LABELS[name].replace(" [CV selected]", "\n[CV selected]"), fontsize=10)
                if residual:
                    ax.axhline(0, color="gray", ls="--")
                    ax.set(xlabel="Predicted yield (kg/ha)", ylabel="Residual (kg/ha)", ylim=(-bound, bound), xlim=(low, high))
                else:
                    ax.plot([low, high], [low, high], "--", color="gray")
                    ax.set(xlabel="Actual yield (kg/ha)", ylabel="Predicted yield (kg/ha)", xlim=(low, high), ylim=(low, high))
                    ax.set_aspect("equal", adjustable="box")
            fig.colorbar(points, ax=axes, ticks=TEST_YEARS, label="Harvest year", shrink=0.8)
            fig.suptitle("Holdout residuals | Positive = underprediction; negative = overprediction" if residual
                         else "Actual versus predicted national wheat yield | Dashed line = perfect agreement")
            paths.append(save_figure(fig, "residual_analysis" if residual else "actual_vs_predicted", directory))

        matrix = tables["annual_errors"].pivot(index="model", columns="year", values="residual_kg_ha").loc[list(MODELS), TEST_YEARS]
        fig, ax = plt.subplots(figsize=(13, 7), constrained_layout=True)
        bound = float(np.max(abs(matrix.to_numpy())))
        im = ax.imshow(matrix, cmap="RdBu", norm=TwoSlopeNorm(vmin=-bound, vcenter=0, vmax=bound), aspect="auto")
        ax.set(yticks=range(8), yticklabels=labels, xticks=range(7),
               xticklabels=[str(y) + (" (X)" if y == 2024 else "") for y in TEST_YEARS],
               xlabel="Harvest year; X = external-source yield", title="Annual prediction errors (actual minus predicted)\nNegative/red = overprediction; positive/blue = underprediction")
        for i in range(8):
            for j in range(7):
                value = matrix.iloc[i, j]
                ax.text(j, i, f"{value:+.0f}", ha="center", va="center", color="white" if abs(value) > 0.55 * bound else "black")
        fig.colorbar(im, ax=ax, label="Residual (kg/ha)")
        paths.append(save_figure(fig, "annual_prediction_errors", directory))

        comp = tables["cv_vs_holdout"].set_index("model").loc[list(MODELS)]
        fig, ax = plt.subplots(figsize=(13, 7), constrained_layout=True)
        for i, row in enumerate(comp.itertuples()):
            ax.plot([row.cv_mean_rmse_kg_ha, row.holdout_rmse_kg_ha], [i, i], color="#B6BCC3", lw=2)
        ax.errorbar(comp.cv_mean_rmse_kg_ha, range(8), xerr=comp.cv_sd_rmse_kg_ha,
                    fmt="o", color="#246A94", capsize=3, label="CV mean ± fold SD (descriptive)")
        ax.scatter(comp.holdout_rmse_kg_ha, range(8), color="#D87928", marker="s", label="Holdout RMSE (7 years)")
        ax.set(yticks=range(8), yticklabels=labels, xlabel="RMSE (kg/ha)",
               title="Training-CV versus holdout performance\nCV uses 3-year blocks; scores reuse the tuning folds")
        ax.invert_yaxis()
        ax.legend(loc="lower right")
        paths.append(save_figure(fig, "cv_vs_holdout", directory))

        dec = tables["ridge_prediction_decomposition"]
        fig, ax = plt.subplots(figsize=(12, 6), constrained_layout=True)
        positive, negative = np.zeros(7), np.zeros(7)
        for feature, color in zip(ml.INPUT_FEATURES, ["#3874A3", "#348471", "#D87928"]):
            values = dec[f"{feature}_contribution_kg_ha"].to_numpy()
            ax.bar(dec.year, values, bottom=np.where(values >= 0, positive, negative),
                   color=color, label=FEATURE_LABELS[feature])
            positive += np.maximum(values, 0)
            negative += np.minimum(values, 0)
        ax.scatter(dec.year, dec.predicted_kg_ha - dec.intercept_centered_kg_ha, marker="D", c="black", label="Prediction minus intercept")
        ax.scatter(dec.year, dec.actual_kg_ha - dec.intercept_centered_kg_ha, marker="x", c="#A52A2A", label="Actual minus intercept")
        ax.axhline(0, c="gray", lw=0.8)
        ax.set(xlabel="Harvest year", ylabel="Contribution relative to centered intercept (kg/ha)",
               xticks=TEST_YEARS, title=f"CV-selected Ridge: exact additive prediction terms\nCentered intercept = {dec.intercept_centered_kg_ha.iloc[0]:.2f} kg/ha; terms describe model arithmetic")
        ax.legend(ncol=2, fontsize=9)
        paths.append(save_figure(fig, "ridge_prediction_decomposition", directory))

        coefficients = tables["ridge_coefficient_stability"]
        fig, axes = plt.subplots(1, 3, figsize=(13, 5), constrained_layout=True)
        for ax, feature in zip(axes, ml.INPUT_FEATURES):
            rows = coefficients.loc[coefficients.feature.eq(feature)]
            ax.plot(rows.train_end, rows.coefficient_per_original_unit, "o-", color="#246A94")
            ax.axhline(0, color="gray", lw=0.8)
            ax.set(title=FEATURE_LABELS[feature], xlabel="Training end year",
                   ylabel=f"Coefficient (kg/ha per {UNITS[feature]})", xticks=rows.train_end)
            ax.tick_params(axis="x", rotation=45)
        fig.suptitle("Ridge coefficient stability | Fixed original alpha; expanding training prefixes\nThese are descriptive coefficient paths, not uncertainty intervals")
        paths.append(save_figure(fig, "ridge_coefficient_stability", directory))

        fig, axes = plt.subplots(1, 3, figsize=(14, 5), constrained_layout=True)
        for ax, feature, title in zip(axes, [ml.TARGET, *ml.CLIMATE_FEATURES], ["Wheat yield", "Winter precipitation", "Winter temperature"]):
            ax.plot(inputs.data.year, inputs.data[feature], "o-", ms=3, color="#246A94")
            ax.axvspan(2017.5, 2024.5, color="#E8B47D", alpha=0.3)
            ax.axvline(2017.5, color="gray", ls="--")
            ax.set(title=title, xlabel="Harvest year", ylabel=UNITS[feature], xlim=(1990.5, 2024.5))
        fig.suptitle("Observed temporal distributions | Shading marks the frozen 2018-2024 holdout")
        paths.append(save_figure(fig, "temporal_distributions", directory))
    return paths


def make_report(inputs, tables, metadata):
    perf, cv = [tables[key].set_index("model") for key in ["performance_comparison", "cv_vs_holdout"]]
    ridge, trend, forest = [perf.loc[name] for name in [SELECTED, "trend_baseline", "forest_climate_year"]]
    errors = tables["annual_errors"].loc[lambda f: f.model.eq(SELECTED)].set_index("year")
    dec = tables["ridge_prediction_decomposition"].set_index("year")
    coefficients = tables["ridge_coefficient_stability"]
    final_coef = coefficients.loc[coefficients.train_end.eq(2017)].set_index("feature")
    distribution = tables["distribution_summary"]
    distribution_display = distribution.loc[
        distribution.segment.isin(["training_1991_2017", "holdout_2018_2024"])
        & distribution.variable.ne("year"),
        ["segment", "variable", "mean", "sd_population", "minimum", "maximum", "slope_per_year"],
    ]
    yield_slopes = distribution.loc[distribution.variable.eq(ml.TARGET)].set_index("segment").slope_per_year
    temperature_path = coefficients.loc[coefficients.feature.eq("winter_temp_c"), "coefficient_per_original_unit"]
    holdout_sd = distribution.loc[distribution.segment.eq("holdout_2018_2024") & distribution.variable.eq(ml.TARGET), "sd_population"].iloc[0]
    train_precip_max = inputs.train.winter_precip_mm.max()
    exposure = tables["holdout_feature_exposure"]
    rain_2020 = exposure.loc[exposure.year.eq(2020) & exposure.feature.eq("winter_precip_mm")].iloc[0]
    sens = tables["sensitivity_2024"].loc[lambda f: f.scenario.eq("descriptive_without_2024")].set_index("model")
    sensitivity_display = pd.DataFrame({"model": MODELS, "all_7_RMSE": perf.loc[list(MODELS)].rmse_kg_ha.to_numpy(),
        "without_2024_RMSE": sens.loc[list(MODELS)].rmse_kg_ha.to_numpy(),
        "without_2024_R2": sens.loc[list(MODELS)].r2.to_numpy()})
    training_display = tables["training_diagnostics"][["model", "rmse_kg_ha", "r2"]]
    display = lambda table: ml.markdown_table(table.reset_index())
    return f"""# Phase 11: Comprehensive Model Evaluation

## Scope and preserved experiment

This phase reviews and reuses `machine_learning.py`, `machine_learning_report.md`,
all seven Phase 10 CSV result tables, run metadata, verification hashes, and the
Phase 9 statistical report/results. No model search, new feature selection, or
holdout-driven tuning is performed. The original eight configurations, training
years **1991-2017**, testing years **2018-2024**, and selected model
**{SELECTED}** are preserved. The climate features remain October Y-1 through
June Y precipitation total (mm) and day-weighted temperature (degrees Celsius).

All holdout metrics and residual analyses use the **existing 56 Phase 10 saved
predictions**, checked against the annual dataset and original performance table.
The 96 saved CV predictions, four chronological folds, 22 tuning candidates, and
chosen parameters are cross-checked for consistency. Phase 10 did not serialize
fitted estimators. Exact original configurations are reconstructed on training
data only for in-sample error diagnostics and coefficient inspection; their
holdout predictions must reproduce the saved values within 1e-7 kg/ha, or the run
fails. Those diagnostic fits never replace the saved evaluation predictions.
Ridge's original alpha is held fixed across the original expanding training
prefixes; this is descriptive stability analysis, not a new selection procedure.

## Metrics and baseline comparisons

Residual = actual minus predicted: positive means underprediction; negative means
overprediction. MAE is mean absolute residual. RMSE is the square root of mean
squared residual; it weights large misses more strongly. Both are in kg/ha.
R-squared is `1 - SSE/SST`, where SST uses departures from the evaluation subset's
own observed mean. Negative R-squared means worse squared error than that subset's
constant mean, which is an evaluation reference unavailable in advance. It does
not imply negative yield or a negative percentage of explained variance.
Undefined R-squared for constant outcomes is reported as undefined, not replaced
by a convenient number. See the
[scikit-learn R-squared definition](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.r2_score.html).

For MAE and RMSE, skill = `1 - model_error / baseline_error`, using a baseline
evaluated on exactly the same years. Positive is improvement; negative is worse.
The historical mean baseline is the **1991-2017 training mean**, not the holdout
mean used in R-squared's denominator. The trend baseline is a training-only linear
regression against year. Skills are error ratios, not hypothesis tests.

{display(perf[["group", "mae_kg_ha", "rmse_kg_ha", "r2", "rmse_skill_vs_trend_baseline"]])}

All eight holdout R-squared values are negative. Holdout yield population SD is
only **{holdout_sd:.2f} kg/ha**, so relatively modest absolute errors can produce
strongly negative R-squared. The CV-selected Ridge has RMSE **{ridge.rmse_kg_ha:.2f}**,
versus **{trend.rmse_kg_ha:.2f} kg/ha** for the historical trend. Forest plus year has
the lowest observed holdout RMSE (**{forest.rmse_kg_ha:.2f} kg/ha**, a descriptive
**{100 * forest.rmse_skill_vs_trend_baseline:.2f}%** reduction relative to the trend).
This observed ranking does **not** replace the original selected model.

## Climate-only, climate-plus-year, and historical models

{ml.markdown_table(tables['adding_year_comparison'])}

Adding year reduces holdout RMSE within all three algorithm pairs in this run.
Every climate-only model is worse than the historical trend baseline. Adding
climate to the linear trend does not improve the linear or Ridge holdout results.
Forest plus year performs better here than either baseline, but comparison with a
linear year baseline changes functional form as well as predictors. Its advantage
cannot be assigned specifically to climate; a time-only forest ablation was not
part of Phase 10 and is not introduced after inspecting the holdout. Random
forests cannot extrapolate an increasing linear trend beyond training targets;
their near-flat predictions can happen to suit this holdout period.

## Cross-validation versus holdout

{display(cv[["cv_mean_rmse_kg_ha", "cv_sd_rmse_kg_ha", "holdout_rmse_kg_ha", "rmse_gap_kg_ha", "cv_rank_descriptive", "holdout_rank_descriptive"]])}

Ridge plus year was selected at training-CV RMSE **{cv.loc[SELECTED, 'cv_mean_rmse_kg_ha']:.2f} kg/ha**;
holdout RMSE is **{cv.loc[SELECTED, 'holdout_to_cv_rmse_ratio']:.2f} times** that value.
The four CV validation blocks are 2006-2008, 2009-2011, 2012-2014, and 2015-2017,
with training histories of 15, 18, 21, and 24 years. The frozen final model uses
27 years and is evaluated over seven later years. Periods, sample sizes, and
forecast horizons differ, so their errors need not agree even without overfitting.
The comparison CSV also reports pooled CV MAE/RMSE/R-squared. Mean fold RMSE
(the original selection statistic) differs from pooled RMSE; fold R-squared values
are not averaged because their denominators differ, and the nearly constant
2012-2014 yields make that fold's R-squared especially unstable.

CV scores reuse the folds used to choose hyperparameters and the model family;
they have selection optimism and are not nested-CV generalization estimates.
Fold SD describes spread across four blocks, not a standard error or confidence
interval. Rank changes are descriptive and do not trigger retuning.

## Annual errors and the Ridge failure

{display(errors[["actual_kg_ha", "predicted_kg_ha", "residual_kg_ha", "sse_share"]])}

Ridge overpredicts six of seven years and underpredicts 2018. Its mean residual is
**{ridge.mean_residual_kg_ha:.2f} kg/ha**. In 2020 it predicts
**{dec.loc[2020, 'predicted_kg_ha']:.2f} kg/ha** against actual
**{dec.loc[2020, 'actual_kg_ha']:.2f}**, an overprediction of
**{abs(dec.loc[2020, 'residual_kg_ha']):.2f} kg/ha**. That year contributes
**{100 * errors.loc[2020, 'sse_share']:.2f}%** of its total holdout squared error.
This concentration is reported with all seven years retained, not by deleting 2020.

The training precipitation maximum is **{train_precip_max:.2f} mm**; 2020 has
**{rain_2020.value:.2f} mm**, or **{rain_2020.z_training:.2f} training SDs above
the training mean**. Precipitation is outside the training range in 2019, 2020,
and 2023. The 2018 temperature exceeds the training maximum; all holdout years
exceed the training time range by design. These range comparisons are descriptive
extrapolation screens, not probabilistic anomaly tests or evidence of data error.

Final Ridge coefficients in original predictor units are:

{display(final_coef[["coefficient_per_original_unit", "training_mean", "training_sd_population"]])}

For each predictor, its centered contribution is
`coefficient_per_sd * (value - training_mean) / training_sd`.
Summing these terms and the centered intercept exactly reconstructs the model's
prediction. In 2020 the year term contributes **{dec.loc[2020, 'year_contribution_kg_ha']:.2f}**,
precipitation **{dec.loc[2020, 'winter_precip_mm_contribution_kg_ha']:.2f}**, and
temperature **{dec.loc[2020, 'winter_temp_c_contribution_kg_ha']:.2f} kg/ha**, on top
of the centered intercept **{dec.loc[2020, 'intercept_centered_kg_ha']:.2f} kg/ha**.
The fitted linear rainfall response amplifies an unusually large input while the
year term continues its historical rise. This is an explanation of model
arithmetic, **not a causal attribution of real yield to weather**.

## Generalization, model complexity, and temporal change

Training errors below are in-sample diagnostics from the exact frozen settings:

{ml.markdown_table(training_display)}

Ridge's training RMSE is
**{tables['training_diagnostics'].set_index('model').loc[SELECTED, 'rmse_kg_ha']:.2f} kg/ha**,
against CV **{cv.loc[SELECTED, 'cv_mean_rmse_kg_ha']:.2f}** and holdout
**{ridge.rmse_kg_ha:.2f} kg/ha**. Its good training fit therefore does not carry
over reliably to later years.

Low training error combined with larger CV/holdout error can be consistent with
overfitting, but cannot distinguish it from changing distributions or omitted
predictors. Climate-only models also miss a substantial historical yield increase;
their restrictive predictors and additive assumptions can underfit that change.
The mean baseline cannot represent growth. Regularization reduces coefficient
variability but cannot ensure generalization or fix an incorrect linear response.
The shallow forest's capacity is constrained; this does not guarantee freedom
from overfitting, and a flatter prediction is not evidence of superior future
forecasting. The interpretation of training versus validation errors follows
[scikit-learn's model-complexity guidance](https://scikit-learn.org/stable/modules/learning_curve.html).

`distribution_summary.csv` reports training, recent training (2011-2017), CV
validation (2006-2017), and holdout moments, ranges, and descriptive time slopes
for yield, precipitation, temperature, and year. `holdout_feature_exposure.csv`
compares each test input with training-only means, population SDs, and ranges.

{ml.markdown_table(distribution_display)}

The descriptive yield slope is **{yield_slopes['training_1991_2017']:.2f} kg/ha/year**
in training, compared with **{yield_slopes['holdout_2018_2024']:.2f} kg/ha/year** in
the holdout. Continued extrapolation of the earlier rise can overshoot later
observations. These short-period slopes are descriptions, not structural-change
tests or new fitted predictors.

Different yield levels/variances, later years, and wetter test inputs indicate
temporal distribution differences; seven years cannot establish a permanent
regime shift. Marginal summaries do not identify changes in the conditional
climate-yield relationship. Ridge's coefficient paths across five nested training
prefixes assess sensitivity to the historical sample. They are not independent
replicates, confidence intervals, or proof of a structural break. Their changing
estimates, CV score spread, and disagreement with holdout ranking indicate that
model choice is uncertain in this short record.
For example, the fixed-alpha temperature coefficient spans
**{temperature_path.min():.2f} to {temperature_path.max():.2f} kg/ha per degree
Celsius**, changing from positive in the earlier prefixes to negative in the
final fit. That sign change describes sensitivity to the training sample, not a
change in a causal temperature effect. Coefficient paths also reflect changing
correlations among predictors; regularization does not uniquely separate them.

Residual plots, counts of over/underprediction, worst-year errors, bias, and
descriptive lag-1 residual correlation are saved for all eight configurations.
Only seven residuals per model exist; no normality, independence, heteroskedasticity,
or autocorrelation significance test is claimed. Residual SD uses ddof=1;
population residual variance uses ddof=0, satisfying RMSE squared = mean residual
squared + population residual variance. The heatmap shows all 56 annual errors.

## Descriptive influence of the external-source 2024 observation

The primary evaluation keeps all seven years. A separately labelled sensitivity
only recomputes the same metrics on saved 2018-2023 predictions: no refitting,
new selection, source-flag relabelling, or claim that 2024 is erroneous. Both
baselines are rescored on the same six-year subset. Its R-squared denominator
also changes, so R-squared changes cannot be interpreted as accuracy improvements
without examining absolute error.

{ml.markdown_table(sensitivity_display)}

Ridge RMSE without 2024 is **{sens.loc[SELECTED, 'rmse_kg_ha']:.2f} kg/ha**, compared
with **{ridge.rmse_kg_ha:.2f}** using all years. Its large errors persist; the
external observation does not explain the main failure. The 2024 share of Ridge
squared error is **{100 * errors.loc[2024, 'sse_share']:.2f}%**. Subset results remain
descriptive; all primary conclusions and the selected model retain the full data.

## Statistical context, limitations, and conclusions

Phase 9 found raw winter precipitation/yield Pearson r about 0.598, but the
year-adjusted correlation was about 0.246 and the climate coefficient's HAC
p-value about 0.431. The descriptive full-record yield trend was about
41.372 kg/ha/year. These contextual results caution against interpreting shared
trends as climate effects; they are not used to retrain or reselect anything.

- There are only 34 annual observations, 27 for development and seven for
  testing. Errors and ranks depend strongly on particular years. No performance
  significance test, reliable uncertainty interval, or general superiority
  claim follows from these comparisons.
- Holdout observations were already examined in earlier EDA, statistics, and
  Phase 10. This is a retrospective evaluation of an exposed holdout, not an
  independent prospective confirmation. Further fitting to these errors would
  contaminate it. The original selection and all configurations remain fixed.
- National land-area-weighted climate includes non-wheat mountains and deserts,
  mixes regions, irrigated/rainfed systems, and sowing seasons, and hides local
  extremes. Seasonal means/totals do not measure crop-stage heat, soil moisture,
  irrigation, or daily stress. Unmeasured agricultural, social, reporting, and
  management changes can matter; year does not identify their individual effects.
- The October-June window includes post-harvest weather for some fields and
  misses later crops. These are **retrospective predictions conditional on
  observed weather**, not operational future forecasts. Weather forecasts,
  publication lags, historical vintages, and future structural changes are absent.
- A lower error for a climate-plus-year configuration is predictive association,
  not causation. No post-holdout search, repaired weather value, or artificial
  observation removal is justified by these diagnostics.

The selected Ridge generalizes poorly here. The evaluation provides concrete
numerical evidence of extrapolation, error concentration in 2020, historical
trend dependence, and temporal/selection instability. It cannot apportion those
sources as definitive causes. The trend baseline is essential; the forest's
favorable descriptive holdout comparison does not establish a replacement model.
Credible confirmation would require new, genuinely unseen observations and a
prospectively specified evaluation, not further optimization on these seven years.

## Artifacts, reproducibility, and checks

Run the evaluation and tests using the existing environment:

```powershell
.\\venv\\Scripts\\python.exe .\\model_evaluation.py
.\\venv\\Scripts\\python.exe -m pytest test_model_evaluation.py -q --junitxml=outputs/tables/model_evaluation/pytest_results.xml
```

The test suite also runs the unmodified Phase 9 and 10 tests in an isolated
temporary copy of their files. Phase 10's historical file-scope assertion assumes
no later-phase artifacts exist; the copy preserves that assumption without
altering old tests or source. The same interpreter is used and regression results
are saved as `previous_phases_pytest.xml`. No source datasets or previous artifacts
are changed. Tests cover independent metrics, annual error accounting, range
diagnostics, fixed settings, train-only reconstruction, coefficient identities,
2024 subset bookkeeping, source corruption, saved tables, and actual figure files.

Tables under `outputs/tables/model_evaluation/`:

{ml.markdown_table(pd.DataFrame([{'table': name + '.csv', 'rows': len(table)} for name, table in tables.items()]))}

Eight 300-DPI figures under `outputs/figures/model_evaluation/`:

- [Performance comparison](outputs/figures/model_evaluation/performance_comparison.png)
- [Actual versus predicted](outputs/figures/model_evaluation/actual_vs_predicted.png)
- [Residual analysis](outputs/figures/model_evaluation/residual_analysis.png)
- [Annual prediction errors](outputs/figures/model_evaluation/annual_prediction_errors.png)
- [CV versus holdout](outputs/figures/model_evaluation/cv_vs_holdout.png)
- [Ridge prediction terms](outputs/figures/model_evaluation/ridge_prediction_decomposition.png)
- [Ridge coefficient stability](outputs/figures/model_evaluation/ridge_coefficient_stability.png)
- [Temporal distributions](outputs/figures/model_evaluation/temporal_distributions.png)

`run_metadata.json` records versions, source hashes, frozen settings, diagnostic
reconstruction errors, and output hashes. Python {platform.python_version()},
NumPy {np.__version__}, pandas {pd.__version__}, scikit-learn {sklearn.__version__}.
Existing dependencies suffice; `requirements.txt` is unchanged. All
**{len(metadata['protected_hashes'])} earlier files** (including all data and
Phase 10 predictions, reports, configurations, and verification records) are
SHA-256 checked before/after execution, including on failure. This phase writes
only its own report and output folders. Phase 11 stops for review; **Phase 12
has not started and requires the user's approval**.
"""


def main():
    before = protected_hashes()
    try:
        inputs = load_inputs()
        tables = build_evaluation(inputs)
        TABLES.mkdir(parents=True, exist_ok=True)
        output_paths = []
        for name, table in tables.items():
            path = TABLES / f"{name}.csv"
            table.to_csv(path, index=False, float_format="%.17g")
            pd.testing.assert_frame_equal(table.reset_index(drop=True), pd.read_csv(path),
                                          check_dtype=False, rtol=1e-11, atol=1e-8)
            output_paths.append(path)
        output_paths.extend(make_figures(inputs, tables))
        metadata = dict(phase=11, protected_hashes=before,
            original_selected_model=inputs.metadata["selected_model"],
            original_train_years=TRAIN_YEARS, original_holdout_years=TEST_YEARS,
            fixed_configurations=inputs.selection[["model", "features", "best_parameters"]].to_dict(orient="records"),
            holdout_metrics_source="Phase 10 saved predictions.csv; no predictions replaced",
            diagnostic_refits="training-only, original fixed configurations; no tuning",
            versions=dict(python=platform.python_version(), numpy=np.__version__, pandas=pd.__version__, sklearn=sklearn.__version__),
            max_reconstruction_error_kg_ha=float(tables["training_diagnostics"].max_reconstruction_error_kg_ha.max()),
            source_hashes={name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                           for name in ["model_evaluation.py", "test_model_evaluation.py"]})
        REPORT.write_text(make_report(inputs, tables, metadata), encoding="utf-8")
        output_paths.append(REPORT)
        metadata["output_hashes"] = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in output_paths}
        (TABLES / "run_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        print(tables["performance_comparison"][["model", "mae_kg_ha", "rmse_kg_ha", "r2"]].to_string(index=False))
        print(f"Preserved {len(before)} earlier files. Selected model remains {SELECTED}. Phase 12 has not started.")
    finally:
        require(protected_hashes() == before, "A dataset or previous phase artifact changed during Phase 11.")


if __name__ == "__main__":
    main()
