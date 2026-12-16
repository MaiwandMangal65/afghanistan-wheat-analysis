r"""Phase 10: small, reproducible climate/yield prediction experiments.

Run: .\venv\Scripts\python.exe .\machine_learning.py
Only Phase 10 outputs and machine_learning_report.md are replaced on reruns.
"""

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import platform
import tempfile

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "wheat_ml_matplotlib"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
import sklearn
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from exploratory_analysis import read_data

ROOT = Path(__file__).resolve().parent
TABLES = ROOT / "outputs/tables/machine_learning"
FIGURES = ROOT / "outputs/figures/machine_learning"
REPORT = ROOT / "machine_learning_report.md"
TARGET = "yield_kg_ha"
# Fixed by growing_season_report.md before Phase 9; no correlation screening.
CLIMATE_FEATURES = ("winter_precip_mm", "winter_temp_c")
INPUT_FEATURES = ("year", *CLIMATE_FEATURES)
HOLDOUT_SIZE = 7
N_SPLITS = 4
CV_TEST_SIZE = 3
SEED = 20261202
RIDGE_ALPHAS = [0.1, 1.0, 10.0, 100.0, 1000.0]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def protected_hashes():
    """Include all datasets and earlier scripts, reports, tables, and figures."""
    paths = list((ROOT / "data").rglob("*"))
    paths += list((ROOT / "outputs").rglob("*"))
    paths += list(ROOT.glob("*.py")) + list(ROOT.glob("*.md"))
    excluded = {"machine_learning.py", "test_machine_learning.py", REPORT.name}
    return {
        p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(set(paths)) if p.is_file()
        and p.name not in excluded and "machine_learning" not in p.parts
    }


def validate_model_data(data):
    """Structural checks only: no fitted thresholds, screening, or transforms."""
    required = [*INPUT_FEATURES, TARGET]
    require(set(required).issubset(data.columns), "Missing model input columns.")
    values = data[required].to_numpy(dtype=float)
    require(np.isfinite(values).all(), "Non-finite model input.")
    require(not (values == -999).any(), "Missing-data sentinel in model input.")
    years = data.year.to_numpy(dtype=float)
    require(np.equal(years, np.floor(years)).all(), "Years must be integers.")
    require(len(years) > 0 and (np.diff(years) == 1).all(),
            "Model data must have unique, consecutive, increasing annual years.")
    require(data[TARGET].ge(0).all() and data.winter_precip_mm.ge(0).all(),
            "Yield and precipitation must be non-negative.")


def split_chronologically(data, holdout_size=HOLDOUT_SIZE):
    """Use the last seven years once; never shuffle or update from holdout yield."""
    validate_model_data(data)
    require(isinstance(holdout_size, int) and 2 <= holdout_size < len(data),
            "Holdout size must leave training data and at least two test years.")
    train = data.iloc[:-holdout_size].copy().reset_index(drop=True)
    test = data.iloc[-holdout_size:].copy().reset_index(drop=True)
    make_cv(train)  # Reject a training history too small for this experiment.
    return train, test


def make_cv(train):
    """Four expanding windows, with 3-year validation blocks and no shuffling."""
    validate_model_data(train)
    require(len(train) - N_SPLITS * CV_TEST_SIZE >= 12,
            "Need at least 12 years in the first cross-validation training window.")
    return TimeSeriesSplit(n_splits=N_SPLITS, test_size=CV_TEST_SIZE, gap=0)


def make_pipeline(features, estimator, scale=False):
    """Allow-list columns and fit scaling inside each CV training fold."""
    columns = ColumnTransformer(
        [("selected", StandardScaler() if scale else "passthrough", list(features))],
        remainder="drop",
    )
    return Pipeline([("features", columns), ("model", estimator)])


def model_specs():
    """At most three predictors; forest depth/leaf constraints limit flexibility."""
    specs = {
        "mean_baseline": (("year",), make_pipeline(("year",), DummyRegressor(strategy="mean")), {}),
        "trend_baseline": (("year",), make_pipeline(("year",), LinearRegression(), True), {}),
    }
    for suffix, features in [("climate", CLIMATE_FEATURES),
                             ("climate_year", INPUT_FEATURES)]:
        specs[f"linear_{suffix}"] = (features, make_pipeline(features, LinearRegression(), True), {})
        specs[f"ridge_{suffix}"] = (
            features, make_pipeline(features, Ridge(solver="svd"), True),
            {"model__alpha": RIDGE_ALPHAS},
        )
        specs[f"forest_{suffix}"] = (
            features, make_pipeline(features, RandomForestRegressor(
                n_estimators=200, max_features=1.0, bootstrap=True,
                random_state=SEED, n_jobs=1,
            )), {"model__max_depth": [2, 3], "model__min_samples_leaf": [3, 5]},
        )
    return specs


def regression_metrics(actual, predicted):
    actual, predicted = np.asarray(actual, dtype=float), np.asarray(predicted, dtype=float)
    require(actual.ndim == predicted.ndim == 1 and actual.shape == predicted.shape
            and len(actual) >= 2, "Expected matching vectors with at least two observations.")
    require(np.isfinite(actual).all() and np.isfinite(predicted).all(), "Non-finite evaluation value.")
    return {
        "mae_kg_ha": float(mean_absolute_error(actual, predicted)),
        "rmse_kg_ha": float(np.sqrt(mean_squared_error(actual, predicted))),
        # Undefined for a constant outcome, rather than silently replacing it by 0/1.
        "r2": float(r2_score(actual, predicted)) if np.ptp(actual) > 0 else np.nan,
    }


def prediction_rows(data, predicted, model, **extra):
    table = data[["year", "yield_flag", TARGET]].copy()
    table = table.rename(columns={TARGET: "actual_kg_ha"})
    table["predicted_kg_ha"] = predicted
    table["residual_kg_ha"] = table.actual_kg_ha - table.predicted_kg_ha
    table["model"] = model
    for key, value in extra.items():
        table[key] = value
    return table


@dataclass
class TrainingResults:
    models: dict
    summary: pd.DataFrame
    tuning: pd.DataFrame
    folds: pd.DataFrame
    cv_predictions: pd.DataFrame
    cv_metrics: pd.DataFrame
    selected_model: str
    train_end_year: int


def fit_models(train):
    """All selection is confined to train; this API accepts no holdout argument.

    CV scores for chosen settings are tuning diagnostics, not nested-CV estimates.
    Final fitted pipelines are refitted on the complete training period only.
    """
    cv = make_cv(train)
    splits = list(cv.split(train))
    folds = pd.DataFrame([
        dict(fold=i, train_start=int(train.iloc[a[0]].year), train_end=int(train.iloc[a[-1]].year),
             validation_start=int(train.iloc[b[0]].year), validation_end=int(train.iloc[b[-1]].year),
             n_train=len(a), n_validation=len(b))
        for i, (a, b) in enumerate(splits, 1)
    ])
    x, y = train[list(INPUT_FEATURES)], train[TARGET]
    fitted, summaries, tuning, cv_predictions, cv_metrics = {}, [], [], [], []
    for name, (features, pipeline, grid) in model_specs().items():
        search = GridSearchCV(pipeline, grid, cv=cv, scoring="neg_root_mean_squared_error",
                              refit=True, n_jobs=1, error_score="raise", return_train_score=False)
        search.fit(x, y)
        fitted[name] = search.best_estimator_
        results = search.cv_results_
        summaries.append(dict(
            model=name, features=", ".join(features),
            best_parameters=json.dumps(search.best_params_, sort_keys=True),
            cv_mean_rmse_kg_ha=float(-search.best_score_),
            cv_sd_rmse_kg_ha=float(results["std_test_score"][search.best_index_]),
        ))
        for candidate, params in enumerate(results["params"]):
            row = dict(model=name, parameters=json.dumps(params, sort_keys=True),
                       chosen_within_model=candidate == search.best_index_,
                       mean_rmse_kg_ha=float(-results["mean_test_score"][candidate]),
                       sd_rmse_kg_ha=float(results["std_test_score"][candidate]))
            for i in range(N_SPLITS):
                row[f"fold_{i+1}_rmse_kg_ha"] = float(-results[f"split{i}_test_score"][candidate])
            tuning.append(row)
        for i, (a, b) in enumerate(splits, 1):
            fold_model = clone(search.best_estimator_).fit(x.iloc[a], y.iloc[a])
            pred = fold_model.predict(x.iloc[b])
            cv_predictions.append(prediction_rows(
                train.iloc[b], pred, name, fold=i, evaluation="tuning_diagnostic"))
            cv_metrics.append(dict(model=name, fold=i, **regression_metrics(y.iloc[b], pred)))
    summary = pd.DataFrame(summaries)
    # Stable tie rule: the first registered model wins an exact RMSE tie.
    selected = str(summary.loc[summary.cv_mean_rmse_kg_ha.idxmin(), "model"])
    summary["selected_by_cv"] = summary.model.eq(selected)
    return TrainingResults(fitted, summary, pd.DataFrame(tuning), folds,
                           pd.concat(cv_predictions, ignore_index=True),
                           pd.DataFrame(cv_metrics), selected, int(train.year.iloc[-1]))


def evaluate_holdout(training, test):
    """Predict with frozen models; no fitting, model selection, or test-time updates."""
    validate_model_data(test)
    require(int(test.year.iloc[0]) == training.train_end_year + 1,
            "Holdout must begin immediately after the fitted training period.")
    predictions, metrics = [], []
    for name, model in training.models.items():
        pred = model.predict(test[list(INPUT_FEATURES)])
        predictions.append(prediction_rows(test, pred, name, evaluation="holdout"))
        metrics.append(dict(model=name, n_test=len(test),
                            selected_by_cv=name == training.selected_model,
                            **regression_metrics(test[TARGET], pred)))
    table = pd.DataFrame(metrics)
    for reference in ["mean_baseline", "trend_baseline"]:
        reference_rmse = float(table.loc[table.model.eq(reference), "rmse_kg_ha"].iloc[0])
        table[f"rmse_skill_vs_{reference}"] = (
            1 - table.rmse_kg_ha / reference_rmse if reference_rmse > 0 else np.nan)
    return pd.concat(predictions, ignore_index=True), table


def make_figures(predictions, selected_model, directory=FIGURES):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    names = list(predictions.model.unique())
    fig, axes = plt.subplots(2, 4, figsize=(16, 8), constrained_layout=True)
    low = min(predictions.actual_kg_ha.min(), predictions.predicted_kg_ha.min()) - 50
    high = max(predictions.actual_kg_ha.max(), predictions.predicted_kg_ha.max()) + 50
    for ax, name in zip(axes.flat, names):
        rows = predictions.loc[predictions.model.eq(name)]
        ax.plot([low, high], [low, high], "--", color="gray", linewidth=1)
        points = ax.scatter(rows.actual_kg_ha, rows.predicted_kg_ha,
                            c=rows.year, cmap=plt.get_cmap("viridis", HOLDOUT_SIZE),
                            vmin=2017.5, vmax=2024.5, edgecolors="black", linewidths=0.4)
        ax.set(xlim=(low, high), ylim=(low, high), xlabel="Actual yield (kg/ha)",
               ylabel="Predicted yield (kg/ha)", title=name.replace("_", " "))
        ax.set_aspect("equal", adjustable="box")
    fig.suptitle("2018-2024 holdout: actual versus predicted national wheat yield\n"
                 "Dashed line: perfect agreement; colors: harvest year")
    fig.colorbar(points, ax=axes, label="Harvest year", ticks=range(2018, 2025), shrink=0.8)
    scatter = directory / "actual_vs_predicted.png"
    fig.savefig(scatter, dpi=300)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(11, 6), constrained_layout=True)
    actual = predictions.loc[predictions.model.eq(names[0])]
    ax.plot(actual.year, actual.actual_kg_ha, "o-", color="black", label="Actual")
    for name in dict.fromkeys(["mean_baseline", "trend_baseline", selected_model]):
        rows = predictions.loc[predictions.model.eq(name)]
        ax.plot(rows.year, rows.predicted_kg_ha, "o--", label=name.replace("_", " "))
    ax.set(title=f"Frozen 1991-2017 models evaluated on 2018-2024\nCV selection: {selected_model}",
           xlabel="Harvest year", ylabel="Wheat yield (kg/ha)", xticks=actual.year)
    ax.legend()
    series = directory / "holdout_predictions.png"
    fig.savefig(series, dpi=300)
    plt.close(fig)
    for path in [scatter, series]:
        with Image.open(path) as img:
            img.load()
            require(img.format == "PNG" and min(img.size) >= 1800, "Invalid figure dimensions.")
            require(all(abs(d - 300) < 0.1 for d in img.info["dpi"]), "Invalid figure DPI.")
    return [scatter, series]


def markdown_table(table):
    """Small Markdown renderer without adding a tabulate dependency."""
    def cell(value):
        return f"{value:.3f}" if isinstance(value, (float, np.floating)) else str(value)
    return "\n".join([
        "| " + " | ".join(table.columns) + " |",
        "| " + " | ".join(["---"] * len(table.columns)) + " |",
        *["| " + " | ".join(cell(v) for v in row) + " |"
          for row in table.itertuples(index=False, name=None)],
    ])


def make_report(training, metrics, metadata):
    selected = metrics.loc[metrics.model.eq(training.selected_model)].iloc[0]
    trend = metrics.loc[metrics.model.eq("trend_baseline")].iloc[0]
    best_holdout = metrics.loc[metrics.rmse_kg_ha.idxmin()]
    negative_r2_count = int(metrics.r2.lt(0).sum())
    comparisons = metrics[["model", "mae_kg_ha", "rmse_kg_ha", "r2",
                           "rmse_skill_vs_trend_baseline"]]
    return f"""# Phase 10: Machine Learning Models

## Scope and review

Phase 10 uses the validated `data/processed/final_dataset.csv`: 34 national annual
wheat observations, 1991-2024, with wheat yield (`yield_kg_ha`, kg/ha) as the target.
Before implementation, the inspection, geographical, preprocessing, growing-season,
merging, EDA, and statistical reports were reviewed together with the existing
scripts, prepared tables, and Phase 9 result CSVs. The project uses standalone
Python scripts, `data/processed/` for prepared inputs, and separate output folders
for each phase. This phase reuses the validated EDA reader and writes no datasets.

Phase 9 reported a descriptive full-period yield slope of about 41.372 kg/ha/year.
Winter precipitation had raw Pearson r=0.598 and year-adjusted r=0.246; its
year-adjusted HAC p-value was 0.431. Those are prior descriptive findings, not
training estimates or thresholds for model selection. They caution against
attributing a successful prediction to climate rather than historical change.
No Phase 9 coefficients or full-period detrended values enter model fitting.

## Scientific feature choices

The fixed climate feature pair follows the pre-statistical plan in
[growing_season_report.md](growing_season_report.md), not a ranking of p-values,
correlations, feature importances, or holdout performance:

- `winter_precip_mm`: total precipitation, October Y-1 through June Y, in mm.
  This spans autumn establishment, winter water inputs, and spring development.
  Water inputs are relevant to rainfed growth and potentially irrigation supply,
  but this variable does not directly measure available crop water or snowmelt.
- `winter_temp_c`: day-weighted mean temperature over the same window, in degrees
  Celsius. Broad thermal conditions relate to crop development and winter growth;
  this average does not measure daily heat, frost, or flowering-stage stress.
  It remains included despite weak raw association because its rationale preceded
  statistical inspection. No outcome-based feature screening is performed.

The original precipitation field includes precipitation rather than verified
liquid rainfall alone. Existing monthly conversion, seasonal aggregation, and
national land-area weights are reused. Alternative calendar, spring, and extended
windows are excluded from this small experiment: they overlap and would increase
feature-search flexibility. Calendar-year data also include later weather.
Production and harvested area are excluded because they are algebraically related
to yield and unavailable as independent climate predictors. Source flags remain
in prediction exports for provenance, not as features.

Three algorithms are each evaluated with the climate pair alone and with the
climate pair plus `year`. The latter comparison asks whether these predictors
improve on a year-only trend. It does not isolate a causal climate effect. Year is
a known time index and an imperfect proxy for unmeasured historical changes.

## Temporal design and leakage controls

The chronological split was fixed before Phase 10 fitting: 27 training years
(1991-2017) and seven holdout years (2018-2024). The holdout is about 21% of the
record. All eight final models remain frozen at the end of 2017; later holdout
yields never update predictions. These are conditional retrospective estimates
using each year's observed seasonal weather, not seven-year-ahead weather forecasts.

Training uses `TimeSeriesSplit(n_splits=4, test_size=3, gap=0)`:

{markdown_table(training.folds)}

Each fold trains strictly before its validation years. The first training set has
15 observations. No annual observations are shuffled. Forest bootstrap sampling
occurs only inside an allowed training fold; it never mixes chronological sets.
The annual target and October-June windows do not overlap across adjacent harvest
years; gap=0 is used. This does not assert independent years. Publication delays
and historical data vintages are unavailable, so this is not an operational
real-time backtest. Expanding windows preserve the time ordering described in the
[scikit-learn TimeSeriesSplit documentation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html).

An explicit column allow-list drops every unused field. StandardScaler learns
means and population standard deviations inside each linear/Ridge training fold;
validation and holdout only use transform. The unpenalized trend is likewise
estimated afresh in each training fold. No full-record normalization, imputation,
detrending, outlier filtering, or target transformation occurs. All observations,
including unusual 2020 rainfall and the external-source 2024 yield, are retained.
Structural checks for schema, years, units, finite values, and physical sign do
not estimate any feature-selection or preprocessing parameter. Using pipelines
inside the search follows the
[scikit-learn leakage guidance](https://scikit-learn.org/stable/common_pitfalls.html).

GridSearchCV minimizes the **mean of four validation RMSEs**, refits each chosen
pipeline on 1991-2017, and selects the model family by the same training-CV score,
including both baselines. Exact ties follow model registration order. This choice
is recorded before holdout evaluation. All eight prespecified comparisons are
reported; holdout scores do not select or retune any model. CV diagnostics reuse
the folds used for tuning: they are not unbiased nested-CV performance estimates.
Fold SD is descriptive spread (ddof=0), not a confidence interval. The independent
temporal holdout is the primary preliminary evaluation, with the historical-exposure
limitation below.

## Algorithms and restrained complexity

| Model | Method and assumptions |
| --- | --- |
| Mean baseline | Predict the training-only mean yield for every future year; ignores climate and trend. |
| Trend baseline | Least-squares intercept plus year; extrapolates a linear historical trend, with no climate. |
| Linear Regression | Least squares with two climate predictors, or three including year; assumes an additive linear conditional mean. |
| Ridge Regression | Least-squares loss plus alpha times the sum of squared coefficients after scaling; reduces coefficient variability by shrinkage. |
| Random Forest Regression | Average 200 bootstrapped regression trees; allows limited nonlinearities and interactions. |

Ridge alpha candidates are {RIDGE_ALPHAS}; the intercept is unpenalized and year
is penalized along with climate in the climate-plus-year variant. Ridge uses the
deterministic SVD solver. See the
[Ridge definition](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html).
Forest candidates are depth 2 or 3 crossed with minimum leaf size 3 or 5 (four
combinations), with all predictors eligible at each split and bootstrap enabled.
Its seed is {SEED}; estimator and search jobs are both 1. These constraints keep
trees shallow for very small training samples; 200 trees stabilize averaging but
do not create additional annual observations. Trees predict averages of training
outcomes and cannot extrapolate a rising yield trend as a linear model can.
No out-of-bag or shuffled validation is used. See the
[RandomForestRegressor documentation](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html).
No polynomial expansion, monthly-feature search, deep learning, or large tuning
grid is introduced. Linear models have at most three slopes plus an intercept.

## Training-only selection results

{markdown_table(training.summary)}

The training-CV-selected model is **{training.selected_model}**. RMSE values are
kg/ha. Complete candidate and per-fold scores are saved, including unsuccessful
settings; the chosen hyperparameter CV predictions are labelled tuning diagnostics.

## Preliminary holdout performance

{markdown_table(comparisons)}

For the model selected before holdout evaluation, MAE is
**{selected.mae_kg_ha:.2f} kg/ha**, RMSE is **{selected.rmse_kg_ha:.2f} kg/ha**,
and R-squared is **{selected.r2:.3f}**. Its RMSE skill relative to the trend
baseline is **{selected.rmse_skill_vs_trend_baseline:.3f}**.
The table permits direct comparisons of each climate-plus-year model with the
year-only trend; any improvement is predictive evidence for this particular
evaluation period, not identification of a climate contribution.

The trend baseline's holdout RMSE is **{trend.rmse_kg_ha:.2f} kg/ha**, compared
with **{selected.rmse_kg_ha:.2f} kg/ha** for the CV-selected model. The lowest
observed holdout RMSE among the eight fixed comparisons is
**{best_holdout.model}: {best_holdout.rmse_kg_ha:.2f} kg/ha**; its RMSE reduction
relative to the trend baseline is **{100 * best_holdout.rmse_skill_vs_trend_baseline:.2f}%**.
This descriptive holdout comparison does not replace the training-CV-selected
pipeline or trigger another search. **{negative_r2_count} of eight holdout
R-squared values are negative.** In this run, the model selected by CV fails to
improve on the historical trend baseline. The disagreement between CV selection
and holdout ranking cautions against a claim of stable added climate predictive
value from this short record. Poor generalization is a substantive preliminary
result, not a reason to retune against the inspected holdout.

MAE = mean absolute error; RMSE = square root of mean squared error, giving more
weight to large misses. Both use yield units, kg/ha; smaller is better.
R-squared = 1 - sum(error squared)/sum((actual - holdout mean) squared).
It can be negative and is unstable with just seven values and little yield
variation. Its reference mean uses the holdout outcomes only to define the
evaluation statistic, never for fitting. It differs from the fitted training-mean
baseline. RMSE skill = 1 - model RMSE / baseline RMSE; positive means lower error,
zero equality, negative worse. This is an RMSE ratio, not an MSE skill score.
The full metrics CSV also includes skill against the training-mean baseline.
No significance or prediction-interval claim is made from these few errors.

## Visualizations

![Actual versus predicted yield](outputs/figures/machine_learning/actual_vs_predicted.png)

The eight panels share identical limits; colors show harvest years and the dashed
line shows perfect agreement. These contain holdout predictions only.

![Holdout sequence](outputs/figures/machine_learning/holdout_predictions.png)

The sequence compares observations with both baselines and the CV-selected model.
Each PNG is saved at 300 DPI and reopened to validate its format and dimensions.

## Assumptions and limitations

- Only 34 national years exist, with 27 for model development and seven for
  evaluation. The four CV blocks cover three years each, while the holdout spans
  seven; performance can depend on this horizon and the particular split.
  Small score differences and selected hyperparameters may be unstable.
- **The holdout years were already visible in earlier EDA and Phase 9.** This
  retrospectively designated holdout is computationally excluded from fitting
  and selection, but it is not a pristine prospective test of the research
  process. Features retain the earlier agronomic plan to limit analyst selection.
  Confirmation needs genuinely unseen future observations or independent data.
- Long-term changes may reflect irrigation, varieties, inputs, conflict,
  management, reporting, and other unobserved factors. Year is not a measurement
  of these causes. A climate-only score may partly reflect common trends.
  A linear trend may itself fail after structural change. Good predictive
  performance and fitted coefficients do not establish causal relationships.
- National land-area-weighted weather includes mountains, deserts, and non-wheat
  land, blends regions and irrigation systems, and hides short extremes.
  Monthly seasonal means/totals cannot establish frost, heatwaves, soil moisture,
  effective water availability, or field-specific weather responses.
- The October-June window covers weather after some early harvests and misses
  later spring crops. It is not a universal national crop calendar or a guaranteed
  pre-harvest forecasting window. Observed weather may not be known when an
  actual forecast is needed; weather forecasts and release lags were not modeled.
- FAOSTAT source flags A/E/X are retained (28/5/1 across the full record); the
  holdout includes X in 2024. Flags do not provide measurement-error distributions.
  Climate source uncertainty, revised historical values, serial dependence, and
  nonstationary climate-yield relationships remain unmodeled.
- No uncertainty intervals, causal interpretation, operational deployment, or
  claim of general superiority is justified by this preliminary experiment.
  Future evaluation must keep this now-inspected holdout out of repeated tuning.

## Reproduction, outputs, and preservation

```powershell
.\\venv\\Scripts\\python.exe .\\machine_learning.py
.\\venv\\Scripts\\python.exe -m pytest test_machine_learning.py test_statistical_analysis.py -q
```

The environment already contained scikit-learn; requirements now also records
pytest. Versions: Python {metadata['versions']['python']}, scikit-learn
{sklearn.__version__}, NumPy {np.__version__}, pandas {pd.__version__}, Matplotlib
{matplotlib.__version__}. Fixed seeds and serial fitting reproduce the run in the
recorded environment; other library/platform versions can change floating-point
results. Tests cover chronology, target exclusion, numerical baselines, pipeline
scaling, tuning boundaries, holdout perturbation, reproducibility, metrics, and
saved artifacts. The executed pytest record is saved separately as
`outputs/tables/machine_learning/pytest_results.xml`.

| Artifact under outputs/tables/machine_learning/ | Contents |
| --- | --- |
| predictions.csv | 56 held-out predictions (8 models x 7 years), flags, actuals, and signed residuals (actual minus predicted). |
| performance_metrics.csv | Held-out MAE, RMSE, R-squared, baseline skill, and the training-CV selection indicator. |
| model_selection.csv | Chosen parameters and CV mean/SD for each prespecified model. |
| tuning_results.csv | All 22 candidates, their four RMSE scores, and selected settings. |
| cv_folds.csv | Explicit training and validation year boundaries. |
| cv_predictions.csv | 96 validation predictions for chosen settings; tuning diagnostics. |
| cv_fold_metrics.csv | MAE, RMSE, and R-squared for each chosen setting and fold. |
| run_metadata.json | Settings, feature definitions, versions, selected model, and source hashes. |

`fit_models` accepts training data only. `evaluate_holdout` only predicts and
scores frozen pipelines. `make_pipeline` enforces allowed columns and fold-local
scaling. No serialized model or Phase 11 application is produced.
All {len(metadata['protected_hashes'])} protected files (all 12 data files and
earlier scripts, reports, tables, and figures) are SHA-256 checked before and after
execution, including on failure. Earlier phases are preserved. Only the new
Phase 10 artifacts and the dependency list are changed. Phase 10 stops here for
review; Phase 11 requires the user's approval.
"""


def main():
    before = protected_hashes()
    try:
        train, test = split_chronologically(read_data())
        training = fit_models(train)
        # Selection is completed before holdout outcomes reach the evaluator.
        print(f"Training-CV selection: {training.selected_model}")
        predictions, metrics = evaluate_holdout(training, test)
        TABLES.mkdir(parents=True, exist_ok=True)
        tables = {
            "predictions": predictions, "performance_metrics": metrics,
            "model_selection": training.summary, "tuning_results": training.tuning,
            "cv_folds": training.folds, "cv_predictions": training.cv_predictions,
            "cv_fold_metrics": training.cv_metrics,
        }
        for name, table in tables.items():
            path = TABLES / f"{name}.csv"
            table.to_csv(path, index=False, float_format="%.17g")
            reloaded = pd.read_csv(path)
            pd.testing.assert_frame_equal(table.reset_index(drop=True), reloaded,
                                          check_dtype=False, rtol=1e-12, atol=1e-10)
        make_figures(predictions, training.selected_model)
        metadata = dict(
            seed=SEED, target=TARGET, climate_features=list(CLIMATE_FEATURES),
            climate_window="October Y-1 through June Y", chronological_shuffle=False,
            train_years=train.year.tolist(), holdout_years=test.year.tolist(),
            cv=dict(n_splits=N_SPLITS, test_size=CV_TEST_SIZE, gap=0),
            selection_metric="mean validation RMSE", selected_model=training.selected_model,
            holdout_updates=False, cv_is_nested=False,
            ridge_alphas=RIDGE_ALPHAS,
            forest_grid=dict(n_estimators=200, max_depth=[2, 3], min_samples_leaf=[3, 5]),
            versions=dict(python=platform.python_version(), sklearn=sklearn.__version__,
                          numpy=np.__version__, pandas=pd.__version__, matplotlib=matplotlib.__version__),
            protected_hashes=before,
            code_hashes={name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                         for name in ["machine_learning.py", "test_machine_learning.py", "requirements.txt"]},
        )
        (TABLES / "run_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        REPORT.write_text(make_report(training, metrics, metadata), encoding="utf-8")
        print(metrics[["model", "mae_kg_ha", "rmse_kg_ha", "r2"]].to_string(index=False))
        print("Phase 10 outputs saved; Phase 11 has not started.")
    finally:
        require(protected_hashes() == before, "A dataset or earlier phase artifact changed during Phase 10.")


if __name__ == "__main__":
    main()
