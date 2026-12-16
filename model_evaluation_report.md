# Phase 11: Comprehensive Model Evaluation

## Scope and preserved experiment

This phase reviews and reuses `machine_learning.py`, `machine_learning_report.md`,
all seven Phase 10 CSV result tables, run metadata, verification hashes, and the
Phase 9 statistical report/results. No model search, new feature selection, or
holdout-driven tuning is performed. The original eight configurations, training
years **1991-2017**, testing years **2018-2024**, and selected model
**ridge_climate_year** are preserved. The climate features remain October Y-1 through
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

| model | group | mae_kg_ha | rmse_kg_ha | r2 | rmse_skill_vs_trend_baseline |
| --- | --- | --- | --- | --- | --- |
| mean_baseline | historical baseline | 615.245 | 625.228 | -30.566 | -1.805 |
| trend_baseline | historical baseline | 203.439 | 222.861 | -3.011 | 0.000 |
| linear_climate | climate only | 461.930 | 677.416 | -36.055 | -2.040 |
| ridge_climate | climate only | 437.025 | 648.870 | -32.998 | -1.912 |
| forest_climate | climate only | 335.188 | 454.157 | -15.655 | -1.038 |
| linear_climate_year | climate plus year | 488.926 | 547.959 | -23.246 | -1.459 |
| ridge_climate_year | climate plus year | 469.722 | 531.563 | -21.817 | -1.385 |
| forest_climate_year | climate plus year | 152.696 | 198.909 | -2.195 | 0.107 |

All eight holdout R-squared values are negative. Holdout yield population SD is
only **111.28 kg/ha**, so relatively modest absolute errors can produce
strongly negative R-squared. The CV-selected Ridge has RMSE **531.56**,
versus **222.86 kg/ha** for the historical trend. Forest plus year has
the lowest observed holdout RMSE (**198.91 kg/ha**, a descriptive
**10.75%** reduction relative to the trend).
This observed ranking does **not** replace the original selected model.

## Climate-only, climate-plus-year, and historical models

| algorithm | climate_rmse_kg_ha | climate_year_rmse_kg_ha | rmse_change_adding_year_kg_ha | climate_year_skill_vs_trend |
| --- | --- | --- | --- | --- |
| linear | 677.416 | 547.959 | -129.458 | -1.459 |
| ridge | 648.870 | 531.563 | -117.308 | -1.385 |
| forest | 454.157 | 198.909 | -255.247 | 0.107 |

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

| model | cv_mean_rmse_kg_ha | cv_sd_rmse_kg_ha | holdout_rmse_kg_ha | rmse_gap_kg_ha | cv_rank_descriptive | holdout_rank_descriptive |
| --- | --- | --- | --- | --- | --- | --- |
| mean_baseline | 587.235 | 126.145 | 625.228 | 37.993 | 8 | 6 |
| trend_baseline | 230.230 | 67.614 | 222.861 | -7.369 | 2 | 2 |
| linear_climate | 333.457 | 171.996 | 677.416 | 343.960 | 6 | 8 |
| ridge_climate | 316.162 | 190.617 | 648.870 | 332.709 | 5 | 7 |
| forest_climate | 435.451 | 92.295 | 454.157 | 18.706 | 7 | 3 |
| linear_climate_year | 231.630 | 87.892 | 547.959 | 316.328 | 3 | 5 |
| ridge_climate_year | 213.584 | 64.593 | 531.563 | 317.979 | 1 | 4 |
| forest_climate_year | 279.023 | 62.115 | 198.909 | -80.114 | 4 | 1 |

Ridge plus year was selected at training-CV RMSE **213.58 kg/ha**;
holdout RMSE is **2.49 times** that value.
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

| year | actual_kg_ha | predicted_kg_ha | residual_kg_ha | sse_share |
| --- | --- | --- | --- | --- |
| 2018 | 2210.000 | 1667.801 | 542.199 | 0.149 |
| 2019 | 2095.100 | 2418.515 | -323.415 | 0.053 |
| 2020 | 1943.400 | 2943.738 | -1000.338 | 0.506 |
| 2021 | 1963.100 | 2385.866 | -422.766 | 0.090 |
| 2022 | 2045.300 | 2256.344 | -211.044 | 0.023 |
| 2023 | 2150.600 | 2694.228 | -543.628 | 0.149 |
| 2024 | 2260.900 | 2505.563 | -244.663 | 0.030 |

Ridge overpredicts six of seven years and underpredicts 2018. Its mean residual is
**-314.81 kg/ha**. In 2020 it predicts
**2943.74 kg/ha** against actual
**1943.40**, an overprediction of
**1000.34 kg/ha**. That year contributes
**50.59%** of its total holdout squared error.
This concentration is reported with all seven years retained, not by deleting 2020.

The training precipitation maximum is **286.86 mm**; 2020 has
**467.16 mm**, or **5.32 training SDs above
the training mean**. Precipitation is outside the training range in 2019, 2020,
and 2023. The 2018 temperature exceeds the training maximum; all holdout years
exceed the training time range by design. These range comparisons are descriptive
extrapolation screens, not probabilistic anomaly tests or evidence of data error.

Final Ridge coefficients in original predictor units are:

| feature | coefficient_per_original_unit | training_mean | training_sd_population |
| --- | --- | --- | --- |
| year | 36.676 | 2004.000 | 7.789 |
| winter_precip_mm | 2.925 | 173.666 | 55.117 |
| winter_temp_c | -20.175 | 9.956 | 0.725 |

For each predictor, its centered contribution is
`coefficient_per_sd * (value - training_mean) / training_sd`.
Summing these terms and the centered intercept exactly reconstructs the model's
prediction. In 2020 the year term contributes **586.81**,
precipitation **858.48**, and
temperature **18.21 kg/ha**, on top
of the centered intercept **1480.24 kg/ha**.
The fitted linear rainfall response amplifies an unusually large input while the
year term continues its historical rise. This is an explanation of model
arithmetic, **not a causal attribution of real yield to weather**.

## Generalization, model complexity, and temporal change

Training errors below are in-sample diagnostics from the exact frozen settings:

| model | rmse_kg_ha | r2 |
| --- | --- | --- |
| mean_baseline | 425.714 | 0.000 |
| trend_baseline | 218.124 | 0.737 |
| linear_climate | 273.970 | 0.586 |
| ridge_climate | 274.466 | 0.584 |
| forest_climate | 270.434 | 0.596 |
| linear_climate_year | 154.118 | 0.869 |
| ridge_climate_year | 154.514 | 0.868 |
| forest_climate_year | 142.877 | 0.887 |

Ridge's training RMSE is
**154.51 kg/ha**,
against CV **213.58** and holdout
**531.56 kg/ha**. Its good training fit therefore does not carry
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

| segment | variable | mean | sd_population | minimum | maximum | slope_per_year |
| --- | --- | --- | --- | --- | --- | --- |
| training_1991_2017 | winter_precip_mm | 173.666 | 55.117 | 64.960 | 286.856 | 3.196 |
| holdout_2018_2024 | winter_precip_mm | 278.902 | 112.227 | 71.515 | 467.161 | 16.722 |
| training_1991_2017 | winter_temp_c | 9.956 | 0.725 | 8.467 | 11.170 | 0.022 |
| holdout_2018_2024 | winter_temp_c | 10.018 | 0.771 | 9.054 | 11.300 | 0.034 |
| training_1991_2017 | yield_kg_ha | 1480.241 | 425.714 | 724.000 | 2195.900 | 46.937 |
| holdout_2018_2024 | yield_kg_ha | 2095.486 | 111.283 | 1943.400 | 2260.900 | 13.057 |

The descriptive yield slope is **46.94 kg/ha/year**
in training, compared with **13.06 kg/ha/year** in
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
**-20.17 to 78.69 kg/ha per degree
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

| model | all_7_RMSE | without_2024_RMSE | without_2024_R2 |
| --- | --- | --- | --- |
| mean_baseline | 625.228 | 595.391 | -37.837 |
| trend_baseline | 222.861 | 231.905 | -4.892 |
| linear_climate | 677.416 | 731.550 | -57.632 |
| ridge_climate | 648.870 | 700.849 | -52.814 |
| forest_climate | 454.157 | 475.875 | -23.810 |
| linear_climate_year | 547.959 | 581.542 | -36.051 |
| ridge_climate_year | 531.563 | 565.399 | -34.023 |
| forest_climate_year | 198.909 | 187.523 | -2.853 |

Ridge RMSE without 2024 is **565.40 kg/ha**, compared
with **531.56** using all years. Its large errors persist; the
external observation does not explain the main failure. The 2024 share of Ridge
squared error is **3.03%**. Subset results remain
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
.\venv\Scripts\python.exe .\model_evaluation.py
.\venv\Scripts\python.exe -m pytest test_model_evaluation.py -q --junitxml=outputs/tables/model_evaluation/pytest_results.xml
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

| table | rows |
| --- | --- |
| performance_comparison.csv | 8 |
| annual_errors.csv | 56 |
| residual_summary.csv | 8 |
| cv_vs_holdout.csv | 8 |
| adding_year_comparison.csv | 3 |
| sensitivity_2024.csv | 16 |
| distribution_summary.csv | 16 |
| holdout_feature_exposure.csv | 21 |
| training_diagnostics.csv | 8 |
| ridge_coefficient_stability.csv | 15 |
| ridge_prediction_decomposition.csv | 7 |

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
reconstruction errors, and output hashes. Python 3.11.1,
NumPy 2.4.6, pandas 3.1.2, scikit-learn 1.9.1.
Existing dependencies suffice; `requirements.txt` is unchanged. All
**72 earlier files** (including all data and
Phase 10 predictions, reports, configurations, and verification records) are
SHA-256 checked before/after execution, including on failure. This phase writes
only its own report and output folders. Phase 11 stops for review; **Phase 12
has not started and requires the user's approval**.
