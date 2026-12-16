# Research Summary

**Climate Variability and Wheat Yield in Afghanistan (1991–2024): A Statistical and Machine Learning Analysis**

*Master’s portfolio summary — Data Science for Life Sciences*

**Research purpose.** This study asks whether national precipitation and temperature
summaries help explain historical wheat-yield variation in Afghanistan and predict
later annual yields beyond simple historical baselines. It combines agricultural
context with data engineering, statistical analysis, and transparent model evaluation.

**Data and design.** The analytical dataset contains 34 harvest years, 1991–2024.
FAOSTAT wheat statistics are linked to NASA POWER climate data using an archived
geoBoundaries national polygon. Physical border-cell overlap areas define weights
for 253 climate cells, including 55 with centres outside the country. These are
national land-area weights, not wheat-area weights. The main climate indicators
are precipitation total and day-weighted mean temperature from October of the
previous year through June of the harvest year. All yield values and provenance
flags are retained.

**Methods.** Descriptive summaries, Pearson/Spearman correlations, year adjustment,
and dependence-sensitive uncertainty checks distinguish raw association from
historical change. Predictive analysis compares eight configurations: a training
mean, a historical linear trend, and Linear Regression, Ridge Regression, and
Random Forest with climate-only or climate-plus-year inputs. Training uses
1991–2017; expanding-window cross-validation chooses settings before frozen-model
evaluation on 2018–2024. Scaling is learned within training folds, and holdout
results do not retune or replace the original selection.

**Verified findings.** Winter precipitation has raw Pearson r=0.598, falling to
0.246 after linear year adjustment; the adjusted precipitation coefficient
has HAC p=0.431. The selected Ridge model with climate and year has CV RMSE
213.58 kg/ha, but holdout RMSE 531.56 kg/ha and R²=-21.817. The historical
trend baseline has holdout RMSE 222.86 kg/ha. Forest plus year has the lowest
observed holdout RMSE, 198.91 kg/ha, without replacing Ridge as the original
CV-selected model. Every holdout R² is negative.

The unusual 2020 precipitation value lies beyond the training range and coincides
with 50.59% of selected Ridge’s holdout squared error. Numerical decomposition
shows how the fitted year and precipitation terms amplify its prediction;
this does not establish a causal effect on the crop. A descriptive sensitivity
without the external-source 2024 yield increases Ridge RMSE to 565.40 kg/ha,
so that observation does not explain the overall failure.

**Scientific judgement and portfolio relevance.** The work demonstrates documented
unit conversion, crop-year alignment, geographical weighting, reproducible coding,
chronological validation, and honest reporting of unsuccessful results. The holdout
was already exposed during earlier exploratory/statistical analysis; it is not a
pristine prospective test. The short national record, coarse climate aggregation,
unmeasured management influences, and observed-weather inputs prevent causal
claims and reliable operational forecasts. Future research needs representative
regional data and genuinely unseen evaluation, rather than further tuning on
these seven years.

**Evidence:** [Full research report](research_report.md) ·
[Numerical and reference validation](research_report_validation.md).
