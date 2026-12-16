# Phase 10: Machine Learning Models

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

| fold | train_start | train_end | validation_start | validation_end | n_train | n_validation |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 1991 | 2005 | 2006 | 2008 | 15 | 3 |
| 2 | 1991 | 2008 | 2009 | 2011 | 18 | 3 |
| 3 | 1991 | 2011 | 2012 | 2014 | 21 | 3 |
| 4 | 1991 | 2014 | 2015 | 2017 | 24 | 3 |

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

Ridge alpha candidates are [0.1, 1.0, 10.0, 100.0, 1000.0]; the intercept is unpenalized and year
is penalized along with climate in the climate-plus-year variant. Ridge uses the
deterministic SVD solver. See the
[Ridge definition](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html).
Forest candidates are depth 2 or 3 crossed with minimum leaf size 3 or 5 (four
combinations), with all predictors eligible at each split and bootstrap enabled.
Its seed is 20261202; estimator and search jobs are both 1. These constraints keep
trees shallow for very small training samples; 200 trees stabilize averaging but
do not create additional annual observations. Trees predict averages of training
outcomes and cannot extrapolate a rising yield trend as a linear model can.
No out-of-bag or shuffled validation is used. See the
[RandomForestRegressor documentation](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html).
No polynomial expansion, monthly-feature search, deep learning, or large tuning
grid is introduced. Linear models have at most three slopes plus an intercept.

## Training-only selection results

| model | features | best_parameters | cv_mean_rmse_kg_ha | cv_sd_rmse_kg_ha | selected_by_cv |
| --- | --- | --- | --- | --- | --- |
| mean_baseline | year | {} | 587.235 | 126.145 | False |
| trend_baseline | year | {} | 230.230 | 67.614 | False |
| linear_climate | winter_precip_mm, winter_temp_c | {} | 333.457 | 171.996 | False |
| ridge_climate | winter_precip_mm, winter_temp_c | {"model__alpha": 1.0} | 316.162 | 190.617 | False |
| forest_climate | winter_precip_mm, winter_temp_c | {"model__max_depth": 2, "model__min_samples_leaf": 3} | 435.451 | 92.295 | False |
| linear_climate_year | year, winter_precip_mm, winter_temp_c | {} | 231.630 | 87.892 | False |
| ridge_climate_year | year, winter_precip_mm, winter_temp_c | {"model__alpha": 1.0} | 213.584 | 64.593 | True |
| forest_climate_year | year, winter_precip_mm, winter_temp_c | {"model__max_depth": 3, "model__min_samples_leaf": 3} | 279.023 | 62.115 | False |

The training-CV-selected model is **ridge_climate_year**. RMSE values are
kg/ha. Complete candidate and per-fold scores are saved, including unsuccessful
settings; the chosen hyperparameter CV predictions are labelled tuning diagnostics.

## Preliminary holdout performance

| model | mae_kg_ha | rmse_kg_ha | r2 | rmse_skill_vs_trend_baseline |
| --- | --- | --- | --- | --- |
| mean_baseline | 615.245 | 625.228 | -30.566 | -1.805 |
| trend_baseline | 203.439 | 222.861 | -3.011 | 0.000 |
| linear_climate | 461.930 | 677.416 | -36.055 | -2.040 |
| ridge_climate | 437.025 | 648.870 | -32.998 | -1.912 |
| forest_climate | 335.188 | 454.157 | -15.655 | -1.038 |
| linear_climate_year | 488.926 | 547.959 | -23.246 | -1.459 |
| ridge_climate_year | 469.722 | 531.563 | -21.817 | -1.385 |
| forest_climate_year | 152.696 | 198.909 | -2.195 | 0.107 |

For the model selected before holdout evaluation, MAE is
**469.72 kg/ha**, RMSE is **531.56 kg/ha**,
and R-squared is **-21.817**. Its RMSE skill relative to the trend
baseline is **-1.385**.
The table permits direct comparisons of each climate-plus-year model with the
year-only trend; any improvement is predictive evidence for this particular
evaluation period, not identification of a climate contribution.

The trend baseline's holdout RMSE is **222.86 kg/ha**, compared
with **531.56 kg/ha** for the CV-selected model. The lowest
observed holdout RMSE among the eight fixed comparisons is
**forest_climate_year: 198.91 kg/ha**; its RMSE reduction
relative to the trend baseline is **10.75%**.
This descriptive holdout comparison does not replace the training-CV-selected
pipeline or trigger another search. **8 of eight holdout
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
.\venv\Scripts\python.exe .\machine_learning.py
.\venv\Scripts\python.exe -m pytest test_machine_learning.py test_statistical_analysis.py -q
```

The environment already contained scikit-learn; requirements now also records
pytest. Versions: Python 3.11.1, scikit-learn
1.9.1, NumPy 2.4.6, pandas 3.1.2, Matplotlib
3.11.2. Fixed seeds and serial fitting reproduce the run in the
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
All 55 protected files (all 12 data files and
earlier scripts, reports, tables, and figures) are SHA-256 checked before and after
execution, including on failure. Earlier phases are preserved. Only the new
Phase 10 artifacts and the dependency list are changed. Phase 10 stops here for
review; Phase 11 requires the user's approval.
