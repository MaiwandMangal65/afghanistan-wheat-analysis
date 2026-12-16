# Phase 9: Statistical analysis

## Scope and input validation

This phase reads the reviewed scripts and six earlier phase reports, including the growing-season and preprocessing reports. It uses `data/processed/final_dataset.csv` without editing it. There are exactly **34 observations**, with each harvest year from **1991 through 2024** present once. Years are sorted before time-series calculations. All nine analysed numerical variables are finite, nonconstant, and free of missing values and the -999 sentinel. No observations are permanently removed. Yield and precipitation are non-negative. Country, crop, and wheat measurement units are checked by the existing EDA reader. All wheat values, units, flags, and other columns remain unchanged.

The outcome is wheat yield in **kg/ha**. The eight climate variables use seasonal precipitation totals in **mm** and day-weighted seasonal mean temperature in **degrees Celsius**. Previously calculated geographical weights, monthly precipitation conversion, and day weighting are not repeated.

| Role | Window attached to harvest year Y | Variables |
|---|---|---|
| Primary winter hypotheses | October Y-1 through June Y, 9 months | winter_precip_mm; winter_temp_c |
| Retrospective baseline | January through December Y, 12 months | calendar_precip_mm; calendar_temp_c |
| Secondary spring comparison | March through September Y, 7 months | spring_precip_mm; spring_temp_c |
| Broader winter sensitivity | September Y-1 through July Y, 11 months | extended_winter_precip_mm; extended_winter_temp_c |

The October-June choice is retained from the growing-season methodology. No season is selected from its correlation or p-value. Calendar-year variables include post-harvest weather and are suitable for retrospective comparison, **not pre-harvest forecasting**. National land-area-weighted climate does **not** measure wheat-field-specific climate exposure.

## Methods in simple English

`raw_correlations` compares yield with each climate variable separately. Pearson r measures a linear association: it divides the sum of paired deviations by the product of their lengths. Its conventional two-sided p-value assumes independent pairs and a normal, uncorrelated null population. Its approximate 95% interval is `tanh(atanh(r) +/- 1.96/sqrt(n-3))`. Outliers, non-normal distributions, and time dependence can affect this inference. See [SciPy Pearson documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.pearsonr.html).

Spearman rho first replaces observations by their ranks, averaging tied ranks, then calculates Pearson correlation of those ranks. It describes a monotonic association and is less dependent on original measurement scales, but it does not solve time dependence. For n=34, the main Spearman p-value uses 19,999 random permutations of the yield ranks, counting absolute correlations at least as large as observed, with `(count+1)/20000`. This requires exchangeability and is **not a serial-dependence correction**. The resolution is 0.00005; Monte Carlo error remains. The usual asymptotic Spearman p-value is also saved as `p_asymptotic`, but is not used in its Holm correction. See [SciPy Spearman documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html).

Spearman 95% intervals use 9,999 paired bias-corrected and accelerated (BCa) bootstrap resamples, with jackknife acceleration. Each resample keeps yield and climate paired, but treats different years as independent. These are **IID reference intervals**, not intervals guaranteed valid for dependent years. Fixed seed 20261201 and label-specific random streams make the results repeatable. See [SciPy bootstrap documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html).

`residual_axis` subtracts a fitted intercept and linear year component. Partial Pearson correlation is the correlation between the resulting yield and climate residuals. It controls only a **linear** calendar-year component, not all historical changes. Its conventional p-value uses t with n-3 degrees of freedom, and its Fisher interval uses `sqrt(n-4)` in the denominator. Partial Spearman instead ranks yield, climate, and year first and then removes the rank-year component. Its t(n-3) p-value is an **approximation**, and its BCa interval resamples paired (climate, yield, year) triplets. Neither method's conventional inference accounts for serial dependence.

`detrended_rank_stat` removes a linear year component from original values and then ranks the residuals. This is different from partial Spearman, which ranks first. Detrended Pearson is exactly the partial Pearson coefficient and is not counted again as a new hypothesis. The detrended Spearman p-value uses an exploratory t(n-3) approximation after fitting nuisance trends; it is not an exact residual permutation test.

`hac_fit` fits a descriptive least-squares line against year for each series. A second use adds **one** climate predictor alongside year to assess a time-adjusted association. These are statistical descriptions, not predictive models; overlapping climate variables are never fitted together. Slopes are estimated by least squares. Their uncertainty uses a Bartlett/Newey-West heteroskedasticity and autocorrelation consistent (HAC) covariance. Residual-weighted design rows are multiplied at calendar lags 0 through 3, with lag weights `1-lag/4`. The covariance is `(X'X)^-1 * meat * (X'X)^-1 * n/(n-k)`. Intervals and p-values use t(n-k), with k=2 for a trend and k=3 for a year-adjusted association. This finite-sample reference is approximate; HAC is asymptotic and cannot guarantee accurate coverage with 34 years. The main lag 3 follows `floor(4*(34/100)^(2/9))`; lags 1, 2, and 4 are reported for trend sensitivity rather than selected for significance. Gaps in the official-only subset use actual calendar-year distances. See [HAC reference](https://www.statsmodels.org/stable/generated/statsmodels.stats.sandwich_covariance.cov_hac.html). The formula is implemented using NumPy and independently verified; statsmodels is not a runtime dependency.

`autocorrelation_table` reports lag-1 to lag-3 autocorrelations (ACF), calculated after centering with the full-series sum of squares as denominator. It checks raw and linearly detrended series. The lag-3 Ljung-Box statistic is `n*(n+2)*sum(ACF_lag^2/(n-lag))`, with an approximate chi-square(3) reference. These are **diagnostic screens**: fitting and removing trends affects their null calibration, and failure to reject is not evidence of independence. Durbin-Watson, `sum(diff(series)^2)/sum(centered_series^2)`, is descriptive here. See [Ljung-Box reference](https://www.statsmodels.org/stable/generated/statsmodels.stats.diagnostic.acorr_ljungbox.html).

`block_intervals` supplements conventional intervals by resampling paired, detrended yield and climate observations in circular blocks of 3 and 5 years. Within-block order and pairing are retained, and a linear trend is removed again in each resample on the fixed year grid. The 2.5th and 97.5th percentiles of 9,999 resampled correlations give approximate intervals. They assume the detrended residual process is sufficiently stationary and that these short blocks capture relevant dependence; wraparound joins and short records are limitations. They describe detrended Pearson and rank-after-detrending Spearman, **not partial Spearman**. No p-value is obtained from an uncentred bootstrap distribution. Block resampling is a sensitivity check, not proof that all dependence has been handled. See the authors' explanation of time-series block resampling in [Forecasting: Principles and Practice](https://otexts.com/fpp3/advanced.html).

### Multiple testing and interpretation of intervals

All tests are two-sided, with reference alpha 0.05. `holm` sorts p-values, multiplies each by the number of remaining tests, takes the cumulative maximum, caps at 1, and restores the original order. Holm controls family-wise error under arbitrary dependence **when the individual p-values are valid**; it cannot repair p-values invalidated by serial dependence. See [Holm correction documentation](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html).

The two primary winter hypotheses are precipitation-yield and temperature-yield association. Pearson and Spearman are two measurements of each, included conservatively as four primary tests. Secondary windows do not compete to replace the primary window. Separate questions have separate exploratory families:

| Question | Holm family |
|---|---|
| Raw correlations | 4 primary tests; 12 secondary/sensitivity tests; also all 16 together |
| Partial correlations | 4 primary and 12 secondary tests; also all 16 together |
| Rank correlations after numeric detrending | All 8; duplicated Pearson results are not recounted |
| Year-adjusted HAC climate coefficients | 2 primary and 6 secondary tests; also all 8 together |
| Main time trends | All 9 yield/climate trends together |
| Alternative trend lag checks | All 27 together |
| Autocorrelation screens | All 18 together |
| Temporary exclusion and official-only raw correlations | All 64 sensitivity tests together |
| Temporary exclusion and official-only HAC associations | All 32 sensitivity tests together |

`p_holm_family` uses the listed split where applicable; `p_holm_global` pools the full table. There is no claim of study-wide error control across all these different questions. Sensitivity analyses are exploratory, not extra confirmatory opportunities. All reported 95% confidence intervals are **pointwise**, not simultaneous Holm-adjusted intervals. Heatmap climate-climate cells are descriptive coefficients only; their p-values are not tested.

## Raw correlations: complete dataset

P-values below use Pearson's conventional test or Spearman's permutation test as appropriate. Both retain the independence limitations above. Each row has n=34. CI endpoints are dimensionless.
| feature | method | n | coefficient | ci_low | ci_high | p | p_holm_family | p_holm_global |
|---|---|---|---|---|---|---|---|---|
| winter_precip_mm | Pearson | 34 | 0.59786 | 0.3255 | 0.77861 | 0.00018854 | 0.00075418 | 0.0028282 |
| winter_precip_mm | Spearman | 34 | 0.59817 | 0.1582 | 0.80104 | 0.0004 | 0.0012 | 0.0048 |
| winter_temp_c | Pearson | 34 | 0.036146 | -0.30576 | 0.36979 | 0.83917 | 1 | 1 |
| winter_temp_c | Spearman | 34 | 0.07013 | -0.30499 | 0.42374 | 0.6935 | 1 | 1 |
| calendar_precip_mm | Pearson | 34 | 0.56205 | 0.27642 | 0.75644 | 0.00054167 | 0.004875 | 0.0059583 |
| calendar_precip_mm | Spearman | 34 | 0.59969 | 0.19639 | 0.80263 | 0.00035 | 0.0035 | 0.00455 |
| calendar_temp_c | Pearson | 34 | 0.11432 | -0.23285 | 0.43564 | 0.51974 | 1 | 1 |
| calendar_temp_c | Spearman | 34 | 0.21711 | -0.17689 | 0.53697 | 0.21845 | 1 | 1 |
| spring_precip_mm | Pearson | 34 | 0.54525 | 0.2539 | 0.74589 | 0.00085372 | 0.0068298 | 0.0085372 |
| spring_precip_mm | Spearman | 34 | 0.53308 | 0.11019 | 0.76329 | 0.0012 | 0.0084 | 0.0108 |
| spring_temp_c | Pearson | 34 | 0.14493 | -0.20319 | 0.46053 | 0.41347 | 1 | 1 |
| spring_temp_c | Spearman | 34 | 0.15294 | -0.247 | 0.50468 | 0.39125 | 1 | 1 |
| extended_winter_precip_mm | Pearson | 34 | 0.62559 | 0.36454 | 0.79547 | 7.6096e-05 | 0.00091315 | 0.0012175 |
| extended_winter_precip_mm | Spearman | 34 | 0.61008 | 0.16448 | 0.80978 | 0.0003 | 0.0033 | 0.0042 |
| extended_winter_temp_c | Pearson | 34 | 0.10837 | -0.23854 | 0.43075 | 0.54181 | 1 | 1 |
| extended_winter_temp_c | Spearman | 34 | 0.12024 | -0.29241 | 0.47343 | 0.4978 | 1 | 1 |

Across the four windows, raw precipitation Pearson coefficients range from 0.545 to 0.626. Winter temperature has raw Pearson r=0.036, with conventional p=0.839; this provides little evidence of a raw linear association in this sample. A small coefficient does not rule out nonlinear responses or effects at specific crop stages.

Winter precipitation has raw Pearson r=0.598 (95% IID CI 0.326 to 0.779). After removing the linear year component, its Pearson coefficient is 0.246. The time-adjusted climate coefficient has HAC p=0.4307, primary-family Holm p=0.4307. The raw association therefore needs a different interpretation from a relationship between year-to-year departures from trend. Statistical association alone does not establish a climate effect on yield.

## Long-term trends

Slopes describe change per harvest year, not a forecast. Precipitation slopes are mm of window-total change per year, temperature slopes are degrees Celsius per year, and yield slopes are kg/ha per year. Confidence intervals and `p` use HAC lag 3; `p_iid` is the conventional independent-error comparison.

| variable | unit | n | slope | ci_low | ci_high | p | p_holm_global | p_iid |
|---|---|---|---|---|---|---|---|---|
| yield_kg_ha | kg/ha/year | 34 | 41.372 | 34.429 | 48.314 | 1.6206e-13 | 1.4586e-12 | 2.1208e-12 |
| winter_precip_mm | mm/year | 34 | 4.7818 | 2.0994 | 7.4642 | 0.00097463 | 0.007797 | 0.00045535 |
| winter_temp_c | degC/year | 34 | 0.013155 | -0.016672 | 0.042982 | 0.37569 | 0.50319 | 0.32059 |
| calendar_precip_mm | mm/year | 34 | 6.0113 | 2.5764 | 9.4462 | 0.0011682 | 0.0081776 | 0.00010457 |
| calendar_temp_c | degC/year | 34 | 0.016648 | -0.0073757 | 0.040672 | 0.16773 | 0.50319 | 0.12201 |
| spring_precip_mm | mm/year | 34 | 3.6584 | 1.2125 | 6.1043 | 0.0046094 | 0.023047 | 0.00033121 |
| spring_temp_c | degC/year | 34 | 0.026751 | 0.0027171 | 0.050784 | 0.030269 | 0.12108 | 0.019452 |
| extended_winter_precip_mm | mm/year | 34 | 5.6874 | 2.4304 | 8.9445 | 0.0011937 | 0.0081776 | 8.3298e-05 |
| extended_winter_temp_c | degC/year | 34 | 0.015294 | -0.009053 | 0.039641 | 0.20991 | 0.50319 | 0.16178 |

Trends meeting the nine-test Holm threshold at the main HAC lag: `yield_kg_ha`, `winter_precip_mm`, `calendar_precip_mm`, `spring_precip_mm`, `extended_winter_precip_mm`. None of the four temperature trends meets that adjusted threshold. In particular, an unadjusted spring-temperature p-value below 0.05 should not be reported as a multiple-testing-adjusted warming finding. These are trends in the supplied national series over this interval, not evidence that all Afghan regions followed the same pattern.

The yield trend is 41.372 kg/ha/year (HAC 95% CI 34.429 to 48.314; Holm p=1.459e-12). This trend may reflect management, irrigation, varieties, reporting practices, policy, conflict, and other changes; it must not be attributed to climate from this analysis.

### Alternative HAC lags

The slope stays the same; only its estimated uncertainty changes. These checks are not used to choose the smallest p-value.

| variable | lag | slope | ci_low | ci_high | p | p_holm_global |
|---|---|---|---|---|---|---|
| yield_kg_ha | 1 | 41.372 | 34.966 | 47.778 | 1.8739e-14 | 5.0595e-13 |
| yield_kg_ha | 2 | 41.372 | 34.59 | 48.154 | 8.6949e-14 | 2.2607e-12 |
| yield_kg_ha | 4 | 41.372 | 34.392 | 48.351 | 1.8623e-13 | 4.6557e-12 |
| winter_precip_mm | 1 | 4.7818 | 1.7806 | 7.783 | 0.0027483 | 0.043973 |
| winter_precip_mm | 2 | 4.7818 | 2.0336 | 7.53 | 0.0012354 | 0.025943 |
| winter_precip_mm | 4 | 4.7818 | 1.9958 | 7.5678 | 0.0014075 | 0.025943 |
| winter_temp_c | 1 | 0.013155 | -0.014875 | 0.041185 | 0.34624 | 1 |
| winter_temp_c | 2 | 0.013155 | -0.016821 | 0.043131 | 0.37803 | 1 |
| winter_temp_c | 4 | 0.013155 | -0.016071 | 0.042381 | 0.36608 | 1 |
| calendar_precip_mm | 1 | 6.0113 | 2.5387 | 9.4839 | 0.0012977 | 0.025943 |
| calendar_precip_mm | 2 | 6.0113 | 2.5456 | 9.477 | 0.0012734 | 0.025943 |
| calendar_precip_mm | 4 | 6.0113 | 2.5864 | 9.4362 | 0.0011358 | 0.024987 |
| calendar_temp_c | 1 | 0.016648 | -0.0074574 | 0.040754 | 0.16913 | 1 |
| calendar_temp_c | 2 | 0.016648 | -0.0078523 | 0.041148 | 0.1759 | 1 |
| calendar_temp_c | 4 | 0.016648 | -0.0064592 | 0.039755 | 0.15199 | 1 |
| spring_precip_mm | 1 | 3.6584 | 1.1989 | 6.1179 | 0.0048126 | 0.067954 |
| spring_precip_mm | 2 | 3.6584 | 1.1501 | 6.1667 | 0.0055942 | 0.072725 |
| spring_precip_mm | 4 | 3.6584 | 1.2179 | 6.0989 | 0.0045303 | 0.067954 |
| spring_temp_c | 1 | 0.026751 | 0.0011504 | 0.052351 | 0.041095 | 0.41095 |
| spring_temp_c | 2 | 0.026751 | 0.0019999 | 0.051502 | 0.035027 | 0.39317 |
| spring_temp_c | 4 | 0.026751 | 0.0023346 | 0.051167 | 0.032764 | 0.39317 |
| extended_winter_precip_mm | 1 | 5.6874 | 2.5074 | 8.8674 | 0.00094348 | 0.022643 |
| extended_winter_precip_mm | 2 | 5.6874 | 2.5053 | 8.8695 | 0.00094971 | 0.022643 |
| extended_winter_precip_mm | 4 | 5.6874 | 2.3689 | 9.006 | 0.0014273 | 0.025943 |
| extended_winter_temp_c | 1 | 0.015294 | -0.0079584 | 0.038546 | 0.18976 | 1 |
| extended_winter_temp_c | 2 | 0.015294 | -0.0093055 | 0.039893 | 0.21451 | 1 |
| extended_winter_temp_c | 4 | 0.015294 | -0.0085935 | 0.039181 | 0.20149 | 1 |

## Temporal autocorrelation

Positive time dependence and shared trends can make conventional correlation p-values too optimistic and IID confidence intervals too narrow. Negative dependence can have other effects. The table screens both raw and detrended values. A small raw-series diagnostic p-value can partly reflect a trend. Even a large detrended diagnostic p-value cannot verify independence with only 34 observations. We do not silently replace n=34 by an estimated effective sample size.

| variable | form | n | acf1 | acf2 | acf3 | ljung_box_q3 | p | p_holm_global | durbin_watson |
|---|---|---|---|---|---|---|---|---|---|
| yield_kg_ha | raw | 34 | 0.73509 | 0.68696 | 0.64136 | 54.335 | 9.5195e-12 | 1.7135e-10 | 0.42103 |
| yield_kg_ha | detrended | 34 | 0.0063574 | 0.025363 | 0.043579 | 0.10109 | 0.99171 | 1 | 1.9804 |
| winter_precip_mm | raw | 34 | 0.40641 | 0.085625 | 0.34678 | 11.155 | 0.010916 | 0.15283 | 1.1479 |
| winter_precip_mm | detrended | 34 | 0.15059 | -0.28973 | 0.080441 | 4.3075 | 0.23012 | 1 | 1.6921 |
| winter_temp_c | raw | 34 | 0.27294 | 0.15063 | -0.090493 | 3.9543 | 0.26644 | 1 | 1.415 |
| winter_temp_c | detrended | 34 | 0.26203 | 0.15103 | -0.08912 | 3.7328 | 0.2918 | 1 | 1.4587 |
| calendar_precip_mm | raw | 34 | 0.5315 | 0.27004 | 0.29378 | 16.675 | 0.00082437 | 0.01319 | 0.90086 |
| calendar_precip_mm | detrended | 34 | 0.27021 | -0.15029 | -0.041592 | 3.6403 | 0.30302 | 1 | 1.4493 |
| calendar_temp_c | raw | 34 | 0.26421 | 0.045974 | -0.0037004 | 2.6706 | 0.44524 | 1 | 1.4415 |
| calendar_temp_c | detrended | 34 | 0.22102 | 0.023954 | -0.0045903 | 1.8347 | 0.6074 | 1 | 1.5535 |
| spring_precip_mm | raw | 34 | 0.57635 | 0.22743 | 0.17167 | 15.463 | 0.0014609 | 0.021914 | 0.80427 |
| spring_precip_mm | detrended | 34 | 0.38921 | -0.13541 | -0.18299 | 7.6421 | 0.054017 | 0.70223 | 1.2074 |
| spring_temp_c | raw | 34 | 0.25911 | 0.086644 | 0.057254 | 2.9068 | 0.40623 | 1 | 1.4694 |
| spring_temp_c | detrended | 34 | 0.11572 | -0.017731 | 0.0027239 | 0.50904 | 0.9169 | 1 | 1.7477 |
| extended_winter_precip_mm | raw | 34 | 0.50263 | 0.26584 | 0.38421 | 17.902 | 0.00046076 | 0.0078329 | 0.95472 |
| extended_winter_precip_mm | detrended | 34 | 0.21835 | -0.13493 | 0.12127 | 3.0454 | 0.38467 | 1 | 1.5566 |
| extended_winter_temp_c | raw | 34 | 0.30843 | 0.13513 | -0.073914 | 4.4427 | 0.21746 | 1 | 1.3421 |
| extended_winter_temp_c | detrended | 34 | 0.2791 | 0.11818 | -0.084225 | 3.7034 | 0.29532 | 1 | 1.4264 |

Yield lag-1 ACF decreases from 0.735 in the raw series to 0.006 after linear detrending. Raw calendar, spring, and extended-winter precipitation also pass the corrected Ljung-Box screen. No detrended series passes that screen after Holm correction; this short record still cannot establish independent residuals. Shared trends are a clear reason to avoid treating the raw yield-climate p-values as decisive.

## Partial correlations controlling for harvest year

These remove only the specified linear year or rank-year component. All CI and p-value limitations described above apply. The year-adjusted HAC coefficients that follow provide an additional dependence-aware check of the same zero partial-Pearson association question.

| feature | method | n | coefficient | ci_low | ci_high | p | p_holm_family | p_holm_global |
|---|---|---|---|---|---|---|---|---|
| winter_precip_mm | Pearson | 34 | 0.24593 | -0.10636 | 0.54336 | 0.16771 | 0.53603 | 1 |
| winter_precip_mm | Spearman | 34 | 0.22842 | -0.29861 | 0.6014 | 0.20106 | 0.53603 | 1 |
| winter_temp_c | Pearson | 34 | -0.26638 | -0.55861 | 0.084668 | 0.13401 | 0.53603 | 1 |
| winter_temp_c | Spearman | 34 | -0.14578 | -0.58759 | 0.32494 | 0.41822 | 0.53603 | 1 |
| calendar_precip_mm | Pearson | 34 | 0.039266 | -0.3082 | 0.37749 | 0.82824 | 1 | 1 |
| calendar_precip_mm | Spearman | 34 | 0.077241 | -0.39638 | 0.54832 | 0.6692 | 1 | 1 |
| calendar_temp_c | Pearson | 34 | -0.28625 | -0.57322 | 0.063283 | 0.10632 | 1 | 1 |
| calendar_temp_c | Spearman | 34 | -0.17494 | -0.57727 | 0.27194 | 0.33019 | 1 | 1 |
| spring_precip_mm | Pearson | 34 | 0.080916 | -0.26989 | 0.41276 | 0.65441 | 1 | 1 |
| spring_precip_mm | Spearman | 34 | 0.12867 | -0.40377 | 0.5807 | 0.47544 | 1 | 1 |
| spring_temp_c | Pearson | 34 | -0.49995 | -0.71973 | -0.1891 | 0.0030504 | 0.036605 | 0.048806 |
| spring_temp_c | Spearman | 34 | -0.46688 | -0.77443 | 0.14002 | 0.0061609 | 0.06777 | 0.092414 |
| extended_winter_precip_mm | Pearson | 34 | 0.20025 | -0.15362 | 0.50859 | 0.26384 | 1 | 1 |
| extended_winter_precip_mm | Spearman | 34 | 0.16626 | -0.35804 | 0.58758 | 0.3551 | 1 | 1 |
| extended_winter_temp_c | Pearson | 34 | -0.24773 | -0.54472 | 0.10446 | 0.16452 | 1 | 1 |
| extended_winter_temp_c | Spearman | 34 | -0.10635 | -0.58416 | 0.34795 | 0.55583 | 1 | 1 |

### Correlations between detrended series

Pearson here equals partial Pearson. Spearman here ranks numeric residuals, which is a different calculation from partial Spearman. Its p-value is exploratory and approximate.

| feature | n | pearson | spearman | spearman_ci_low | spearman_ci_high | p | p_holm_global |
|---|---|---|---|---|---|---|---|
| winter_precip_mm | 34 | 0.24593 | 0.30237 | -0.068123 | 0.64636 | 0.087212 | 0.54743 |
| winter_temp_c | 34 | -0.26638 | -0.19328 | -0.52197 | 0.21958 | 0.28117 | 1 |
| calendar_precip_mm | 34 | 0.039266 | 0.040183 | -0.34294 | 0.43816 | 0.82429 | 1 |
| calendar_temp_c | 34 | -0.28625 | -0.31092 | -0.63786 | 0.04724 | 0.078204 | 0.54743 |
| spring_precip_mm | 34 | 0.080916 | 0.048128 | -0.40803 | 0.40906 | 0.79026 | 1 |
| spring_temp_c | 34 | -0.49995 | -0.40932 | -0.68794 | 0.017884 | 0.018011 | 0.14409 |
| extended_winter_precip_mm | 34 | 0.20025 | 0.20244 | -0.21883 | 0.56062 | 0.25853 | 1 |
| extended_winter_temp_c | 34 | -0.24773 | -0.16394 | -0.49382 | 0.26808 | 0.36195 | 1 |

### Paired residual block-bootstrap sensitivity intervals

All rows have n=34. Pointwise 95% percentile intervals below allow short-range dependence through paired circular blocks. If an interval includes zero, it remains compatible with no residual association under that bootstrap's assumptions.

| feature | n | block_length | pearson_ci_low | pearson_ci_high | spearman_ci_low | spearman_ci_high |
|---|---|---|---|---|---|---|
| winter_precip_mm | 34 | 3 | -0.20385 | 0.69147 | -0.13766 | 0.66602 |
| winter_temp_c | 34 | 3 | -0.57699 | 0.16914 | -0.55632 | 0.21502 |
| calendar_precip_mm | 34 | 3 | -0.36188 | 0.47816 | -0.31184 | 0.42767 |
| calendar_temp_c | 34 | 3 | -0.58904 | 0.10509 | -0.60214 | 0.070191 |
| spring_precip_mm | 34 | 3 | -0.35569 | 0.55214 | -0.37662 | 0.50926 |
| spring_temp_c | 34 | 3 | -0.77305 | -0.088305 | -0.74118 | -0.04628 |
| extended_winter_precip_mm | 34 | 3 | -0.25732 | 0.65046 | -0.22874 | 0.61406 |
| extended_winter_temp_c | 34 | 3 | -0.56476 | 0.20363 | -0.54813 | 0.24859 |
| winter_precip_mm | 34 | 5 | -0.25346 | 0.75186 | -0.15725 | 0.72468 |
| winter_temp_c | 34 | 5 | -0.5604 | 0.18727 | -0.52607 | 0.21253 |
| calendar_precip_mm | 34 | 5 | -0.37638 | 0.53209 | -0.28772 | 0.46646 |
| calendar_temp_c | 34 | 5 | -0.58179 | 0.12239 | -0.59299 | 0.072895 |
| spring_precip_mm | 34 | 5 | -0.41632 | 0.63587 | -0.40659 | 0.59574 |
| spring_temp_c | 34 | 5 | -0.79725 | -0.066629 | -0.76992 | -0.052406 |
| extended_winter_precip_mm | 34 | 5 | -0.31787 | 0.72118 | -0.26356 | 0.67792 |
| extended_winter_temp_c | 34 | 5 | -0.55125 | 0.22272 | -0.52332 | 0.24923 |

### One climate variable plus year: HAC inference

`beta` is kg/ha per additional mm of window precipitation or per degree Celsius, conditional on a linear year term. It is an association coefficient, not a causal effect. The `partial_pearson` column remains a dimensionless correlation. CI endpoints concern **beta**, not the correlation coefficient.

| feature | n | partial_pearson | beta | ci_low | ci_high | p | p_holm_family | p_holm_global |
|---|---|---|---|---|---|---|---|---|
| winter_precip_mm | 34 | 0.24593 | 0.756 | -1.1752 | 2.6872 | 0.43071 | 0.43071 | 1 |
| winter_temp_c | 34 | -0.26638 | -76.876 | -199.93 | 46.182 | 0.21209 | 0.42419 | 1 |
| calendar_precip_mm | 34 | 0.039266 | 0.10878 | -1.2183 | 1.4359 | 0.86832 | 1 | 1 |
| calendar_temp_c | 34 | -0.28625 | -102.78 | -265.58 | 60.023 | 0.20743 | 1 | 1 |
| spring_precip_mm | 34 | 0.080916 | 0.33457 | -1.8813 | 2.5504 | 0.76019 | 1 | 1 |
| spring_temp_c | 34 | -0.49995 | -173.05 | -343.67 | -2.4216 | 0.047025 | 0.28215 | 0.3762 |
| extended_winter_precip_mm | 34 | 0.20025 | 0.59683 | -1.2043 | 2.398 | 0.50417 | 1 | 1 |
| extended_winter_temp_c | 34 | -0.24773 | -87.299 | -245.39 | 70.794 | 0.26872 | 1 | 1 |

Neither primary association meets its primary-family HAC Holm threshold, and none of the eight year-adjusted HAC climate tests meets the global threshold. A secondary signal deserves careful distinction: spring temperature has partial Pearson r=-0.500, with conventional global Holm p=0.04881. Its dependence-aware coefficient test gives HAC p=0.04703, global Holm p=0.3762. The pointwise paired-block intervals for detrended spring temperature exclude zero at both block lengths, while its partial-Spearman IID BCa interval includes zero. Different uncertainty assumptions and estimands produce different results. This is exploratory, method-sensitive evidence, not a reason to switch the primary season or make a causal claim.

## Observation and source-flag sensitivity

Three exclusions are performed separately in memory: without 2020, without 1992, and without 2024, each n=33. They are not combined and are not data cleaning. The 2020 rainfall and 1992 spring temperature were highlighted during EDA; the 2024 yield source is flagged X. An unusual observation is not automatically an error.

The official-yield-only subset has n=28: 1991 and 1997-2023. It filters **yield_flag == A**, not the flags for production or area. The complete sample contains A (official)=28, E (estimated)=5 (1992-1996), and X (external organization)=1 (2024). The A-only comparison changes both source mix and historical coverage. A flag does not guarantee absence of measurement error, and an E or X flag does not establish invalidity. Gaps are retained as calendar gaps for HAC. No rows are deleted from any file.

### without_2020: raw correlations

Holm p-values below adjust across all 64 sensitivity correlation tests, including the other scenarios. Confidence intervals are IID reference intervals.

| feature | method | n | coefficient | ci_low | ci_high | p | p_holm_family | p_holm_global |
|---|---|---|---|---|---|---|---|---|
| winter_precip_mm | Pearson | 33 | 0.64516 | 0.38773 | 0.80924 | 5.0449e-05 | 0.0031278 | 0.0031278 |
| winter_precip_mm | Spearman | 33 | 0.60394 | 0.17353 | 0.81696 | 0.00035 | 0.0189 | 0.0189 |
| winter_temp_c | Pearson | 33 | 0.066061 | -0.28368 | 0.40029 | 0.71492 | 1 | 1 |
| winter_temp_c | Spearman | 33 | 0.093583 | -0.29629 | 0.44502 | 0.60235 | 1 | 1 |
| calendar_precip_mm | Pearson | 33 | 0.62449 | 0.35791 | 0.79694 | 0.00010264 | 0.0061 | 0.0061 |
| calendar_precip_mm | Spearman | 33 | 0.60695 | 0.17886 | 0.81998 | 0.00045 | 0.02205 | 0.02205 |
| calendar_temp_c | Pearson | 33 | 0.18376 | -0.17029 | 0.49579 | 0.30599 | 1 | 1 |
| calendar_temp_c | Spearman | 33 | 0.249 | -0.16583 | 0.57417 | 0.163 | 1 | 1 |
| spring_precip_mm | Pearson | 33 | 0.58282 | 0.29942 | 0.77172 | 0.00037214 | 0.019346 | 0.019346 |
| spring_precip_mm | Spearman | 33 | 0.53676 | 0.12415 | 0.77214 | 0.0018 | 0.0684 | 0.0684 |
| spring_temp_c | Pearson | 33 | 0.18791 | -0.16611 | 0.49903 | 0.295 | 1 | 1 |
| spring_temp_c | Spearman | 33 | 0.17346 | -0.24933 | 0.52776 | 0.3308 | 1 | 1 |
| extended_winter_precip_mm | Pearson | 33 | 0.65398 | 0.40061 | 0.81443 | 3.667e-05 | 0.0023469 | 0.0023469 |
| extended_winter_precip_mm | Spearman | 33 | 0.61664 | 0.17852 | 0.82411 | 0.00035 | 0.0189 | 0.0189 |
| extended_winter_temp_c | Pearson | 33 | 0.13637 | -0.2171 | 0.45823 | 0.4492 | 1 | 1 |
| extended_winter_temp_c | Spearman | 33 | 0.14138 | -0.26369 | 0.50612 | 0.42605 | 1 | 1 |

### without_1992: raw correlations

Holm p-values below adjust across all 64 sensitivity correlation tests, including the other scenarios. Confidence intervals are IID reference intervals.

| feature | method | n | coefficient | ci_low | ci_high | p | p_holm_family | p_holm_global |
|---|---|---|---|---|---|---|---|---|
| winter_precip_mm | Pearson | 33 | 0.6236 | 0.35664 | 0.79641 | 0.0001057 | 0.0061306 | 0.0061306 |
| winter_precip_mm | Spearman | 33 | 0.63369 | 0.17876 | 0.82215 | 0.0001 | 0.0061 | 0.0061 |
| winter_temp_c | Pearson | 33 | -0.034628 | -0.3735 | 0.3124 | 0.84829 | 1 | 1 |
| winter_temp_c | Spearman | 33 | 0.021056 | -0.34889 | 0.37838 | 0.9113 | 1 | 1 |
| calendar_precip_mm | Pearson | 33 | 0.58283 | 0.29943 | 0.77172 | 0.00037203 | 0.019346 | 0.019346 |
| calendar_precip_mm | Spearman | 33 | 0.62333 | 0.18913 | 0.82289 | 0.0002 | 0.0112 | 0.0112 |
| calendar_temp_c | Pearson | 33 | 0.048529 | -0.29977 | 0.38542 | 0.78856 | 1 | 1 |
| calendar_temp_c | Spearman | 33 | 0.18182 | -0.21427 | 0.51433 | 0.3112 | 1 | 1 |
| spring_precip_mm | Pearson | 33 | 0.56548 | 0.2757 | 0.76105 | 0.00060511 | 0.0276 | 0.0276 |
| spring_precip_mm | Spearman | 33 | 0.55882 | 0.13915 | 0.78489 | 0.00055 | 0.02585 | 0.02585 |
| spring_temp_c | Pearson | 33 | 0.040986 | -0.30664 | 0.37896 | 0.82084 | 1 | 1 |
| spring_temp_c | Spearman | 33 | 0.10094 | -0.31225 | 0.44706 | 0.57605 | 1 | 1 |
| extended_winter_precip_mm | Pearson | 33 | 0.64864 | 0.3928 | 0.81129 | 4.4546e-05 | 0.0028064 | 0.0028064 |
| extended_winter_precip_mm | Spearman | 33 | 0.63737 | 0.18177 | 0.82838 | 0.0001 | 0.0061 | 0.0061 |
| extended_winter_temp_c | Pearson | 33 | 0.038229 | -0.30914 | 0.3766 | 0.83272 | 1 | 1 |
| extended_winter_temp_c | Spearman | 33 | 0.076537 | -0.31077 | 0.44808 | 0.6682 | 1 | 1 |

### without_2024: raw correlations

Holm p-values below adjust across all 64 sensitivity correlation tests, including the other scenarios. Confidence intervals are IID reference intervals.

| feature | method | n | coefficient | ci_low | ci_high | p | p_holm_family | p_holm_global |
|---|---|---|---|---|---|---|---|---|
| winter_precip_mm | Pearson | 33 | 0.5812 | 0.29719 | 0.77073 | 0.00038984 | 0.019492 | 0.019492 |
| winter_precip_mm | Spearman | 33 | 0.57052 | 0.12019 | 0.79032 | 0.0011 | 0.0429 | 0.0429 |
| winter_temp_c | Pearson | 33 | -0.0071132 | -0.34957 | 0.33702 | 0.96866 | 1 | 1 |
| winter_temp_c | Spearman | 33 | 0.029746 | -0.33723 | 0.3799 | 0.87105 | 1 | 1 |
| calendar_precip_mm | Pearson | 33 | 0.54545 | 0.24872 | 0.74858 | 0.0010276 | 0.041103 | 0.041103 |
| calendar_precip_mm | Spearman | 33 | 0.57052 | 0.13795 | 0.79527 | 0.0007 | 0.0308 | 0.0308 |
| calendar_temp_c | Pearson | 33 | 0.083832 | -0.26717 | 0.41519 | 0.64277 | 1 | 1 |
| calendar_temp_c | Spearman | 33 | 0.17881 | -0.22417 | 0.52042 | 0.32225 | 1 | 1 |
| spring_precip_mm | Pearson | 33 | 0.52257 | 0.21845 | 0.73417 | 0.0018097 | 0.0684 | 0.0684 |
| spring_precip_mm | Spearman | 33 | 0.50267 | 0.06969 | 0.75117 | 0.00345 | 0.1173 | 0.1173 |
| spring_temp_c | Pearson | 33 | 0.15416 | -0.19972 | 0.47246 | 0.39168 | 1 | 1 |
| spring_temp_c | Spearman | 33 | 0.16243 | -0.25142 | 0.52334 | 0.3659 | 1 | 1 |
| extended_winter_precip_mm | Pearson | 33 | 0.61208 | 0.34027 | 0.78949 | 0.00015351 | 0.0087502 | 0.0087502 |
| extended_winter_precip_mm | Spearman | 33 | 0.58523 | 0.12746 | 0.79932 | 0.00075 | 0.0315 | 0.0315 |
| extended_winter_temp_c | Pearson | 33 | 0.06319 | -0.28633 | 0.39787 | 0.72683 | 1 | 1 |
| extended_winter_temp_c | Spearman | 33 | 0.065508 | -0.32811 | 0.43062 | 0.7169 | 1 | 1 |

### official_yield_only: raw correlations

Holm p-values below adjust across all 64 sensitivity correlation tests, including the other scenarios. Confidence intervals are IID reference intervals.

| feature | method | n | coefficient | ci_low | ci_high | p | p_holm_family | p_holm_global |
|---|---|---|---|---|---|---|---|---|
| winter_precip_mm | Pearson | 28 | 0.61743 | 0.31748 | 0.80506 | 0.00046477 | 0.022309 | 0.022309 |
| winter_precip_mm | Spearman | 28 | 0.61303 | 0.067191 | 0.84386 | 0.0007 | 0.0308 | 0.0308 |
| winter_temp_c | Pearson | 28 | -0.23662 | -0.56024 | 0.14967 | 0.2254 | 1 | 1 |
| winter_temp_c | Spearman | 28 | -0.16749 | -0.53194 | 0.26384 | 0.3929 | 1 | 1 |
| calendar_precip_mm | Pearson | 28 | 0.55676 | 0.23184 | 0.76991 | 0.0020898 | 0.075234 | 0.075234 |
| calendar_precip_mm | Spearman | 28 | 0.58621 | 0.07589 | 0.82268 | 0.0009 | 0.0369 | 0.0369 |
| calendar_temp_c | Pearson | 28 | -0.17481 | -0.51435 | 0.2121 | 0.37361 | 1 | 1 |
| calendar_temp_c | Spearman | 28 | -0.016968 | -0.40128 | 0.388 | 0.932 | 1 | 1 |
| spring_precip_mm | Pearson | 28 | 0.54999 | 0.22258 | 0.76591 | 0.0024293 | 0.085027 | 0.085027 |
| spring_precip_mm | Spearman | 28 | 0.52928 | 0.030996 | 0.80377 | 0.00405 | 0.13365 | 0.13365 |
| spring_temp_c | Pearson | 28 | -0.18344 | -0.52087 | 0.20357 | 0.35012 | 1 | 1 |
| spring_temp_c | Spearman | 28 | -0.09907 | -0.49313 | 0.33814 | 0.61635 | 1 | 1 |
| extended_winter_precip_mm | Pearson | 28 | 0.64315 | 0.35534 | 0.81958 | 0.00022294 | 0.012262 | 0.012262 |
| extended_winter_precip_mm | Spearman | 28 | 0.61959 | 0.052898 | 0.84161 | 0.0006 | 0.0276 | 0.0276 |
| extended_winter_temp_c | Pearson | 28 | -0.20389 | -0.53618 | 0.18312 | 0.29802 | 1 | 1 |
| extended_winter_temp_c | Spearman | 28 | -0.16147 | -0.5271 | 0.28987 | 0.41485 | 1 | 1 |

### Sensitivity: time-adjusted HAC associations

Main lag 3 is retained. Holm adjusts all 32 sensitivity associations together; it is not restarted for each exclusion. Units and CI interpretation match the complete-sample HAC table.

| scenario | feature | n | partial_pearson | beta | ci_low | ci_high | p | p_holm_family | p_holm_global |
|---|---|---|---|---|---|---|---|---|---|
| without_2020 | winter_precip_mm | 33 | 0.40468 | 1.4802 | -0.60939 | 3.5697 | 0.15836 | 1 | 1 |
| without_2020 | winter_temp_c | 33 | -0.32291 | -95.522 | -206 | 14.953 | 0.087598 | 1 | 1 |
| without_2020 | calendar_precip_mm | 33 | 0.18254 | 0.6513 | -1.1104 | 2.413 | 0.45612 | 1 | 1 |
| without_2020 | calendar_temp_c | 33 | -0.4234 | -173.09 | -297.86 | -48.317 | 0.0081624 | 0.25304 | 0.25304 |
| without_2020 | spring_precip_mm | 33 | 0.20744 | 1.0298 | -1.6497 | 3.7094 | 0.43867 | 1 | 1 |
| without_2020 | spring_temp_c | 33 | -0.62035 | -231.47 | -375.19 | -87.741 | 0.0025718 | 0.082297 | 0.082297 |
| without_2020 | extended_winter_precip_mm | 33 | 0.31496 | 1.0544 | -0.88165 | 2.9904 | 0.27487 | 1 | 1 |
| without_2020 | extended_winter_temp_c | 33 | -0.30146 | -108.66 | -253.63 | 36.308 | 0.1363 | 1 | 1 |
| without_1992 | winter_precip_mm | 33 | 0.23972 | 0.76076 | -1.2715 | 2.793 | 0.45054 | 1 | 1 |
| without_1992 | winter_temp_c | 33 | -0.26126 | -78.351 | -207.55 | 50.844 | 0.22512 | 1 | 1 |
| without_1992 | calendar_precip_mm | 33 | 0.025283 | 0.072455 | -1.2651 | 1.41 | 0.91265 | 1 | 1 |
| without_1992 | calendar_temp_c | 33 | -0.28159 | -104.57 | -275.36 | 66.215 | 0.22079 | 1 | 1 |
| without_1992 | spring_precip_mm | 33 | 0.069416 | 0.29514 | -1.9634 | 2.5537 | 0.79139 | 1 | 1 |
| without_1992 | spring_temp_c | 33 | -0.53105 | -205.01 | -405.3 | -4.721 | 0.045156 | 1 | 1 |
| without_1992 | extended_winter_precip_mm | 33 | 0.19232 | 0.59429 | -1.3048 | 2.4934 | 0.52761 | 1 | 1 |
| without_1992 | extended_winter_temp_c | 33 | -0.24193 | -88.808 | -255.76 | 78.14 | 0.28596 | 1 | 1 |
| without_2024 | winter_precip_mm | 33 | 0.24631 | 0.75698 | -1.1855 | 2.6995 | 0.43237 | 1 | 1 |
| without_2024 | winter_temp_c | 33 | -0.26546 | -77.222 | -200.8 | 46.356 | 0.21168 | 1 | 1 |
| without_2024 | calendar_precip_mm | 33 | 0.03876 | 0.10737 | -1.2247 | 1.4394 | 0.87036 | 1 | 1 |
| without_2024 | calendar_temp_c | 33 | -0.28534 | -102.61 | -265.33 | 60.108 | 0.20764 | 1 | 1 |
| without_2024 | spring_precip_mm | 33 | 0.081865 | 0.3386 | -1.9027 | 2.5799 | 0.75981 | 1 | 1 |
| without_2024 | spring_temp_c | 33 | -0.50994 | -178.55 | -358.62 | 1.5169 | 0.051839 | 1 | 1 |
| without_2024 | extended_winter_precip_mm | 33 | 0.19975 | 0.59535 | -1.2101 | 2.4008 | 0.50583 | 1 | 1 |
| without_2024 | extended_winter_temp_c | 33 | -0.24667 | -87.659 | -246.91 | 71.596 | 0.26987 | 1 | 1 |
| official_yield_only | winter_precip_mm | 28 | 0.24526 | 0.80705 | -1.368 | 2.9821 | 0.4519 | 1 | 1 |
| official_yield_only | winter_temp_c | 28 | -0.27246 | -86.758 | -223.36 | 49.847 | 0.20277 | 1 | 1 |
| official_yield_only | calendar_precip_mm | 28 | 0.023344 | 0.069202 | -1.2564 | 1.3948 | 0.91524 | 1 | 1 |
| official_yield_only | calendar_temp_c | 28 | -0.29572 | -117.39 | -305.01 | 70.229 | 0.20933 | 1 | 1 |
| official_yield_only | spring_precip_mm | 28 | 0.071049 | 0.31389 | -2.0333 | 2.6611 | 0.78526 | 1 | 1 |
| official_yield_only | spring_temp_c | 28 | -0.57364 | -238.74 | -476.59 | -0.88553 | 0.049216 | 1 | 1 |
| official_yield_only | extended_winter_precip_mm | 28 | 0.19659 | 0.6368 | -1.4048 | 2.6784 | 0.52648 | 1 | 1 |
| official_yield_only | extended_winter_temp_c | 28 | -0.2556 | -101.96 | -286.95 | 83.02 | 0.26705 | 1 | 1 |

### What the sensitivity checks show

The following compact comparison highlights the primary window after controlling for year. Detailed raw coefficients, confidence intervals, and all other variables are in the preceding tables.

| scenario | feature | n | partial_pearson | p | p_holm_global |
|---|---|---|---|---|---|
| without_2020 | winter_precip_mm | 33 | 0.40468 | 0.15836 | 1 |
| without_2020 | winter_temp_c | 33 | -0.32291 | 0.087598 | 1 |
| without_1992 | winter_precip_mm | 33 | 0.23972 | 0.45054 | 1 |
| without_1992 | winter_temp_c | 33 | -0.26126 | 0.22512 | 1 |
| without_2024 | winter_precip_mm | 33 | 0.24631 | 0.43237 | 1 |
| without_2024 | winter_temp_c | 33 | -0.26546 | 0.21168 | 1 |
| official_yield_only | winter_precip_mm | 28 | 0.24526 | 0.4519 | 1 |
| official_yield_only | winter_temp_c | 28 | -0.27246 | 0.20277 | 1 |

Removing 2020 increases the winter-precipitation partial coefficient from about 0.246 to 0.405, but its HAC interval still includes zero. Removing 1992 or 2024 changes the primary partial coefficients only slightly. The official-only winter-precipitation partial coefficient is about 0.245, close to the complete-sample result. None of the 32 sensitivity HAC tests meets its Holm threshold. These results do not establish equivalence between subsets, and the official-only comparison is not an independent replication. All 34 observations remain the main analysis.

## Comparing the prespecified windows

The table places the same precipitation and temperature questions side by side. Longer or overlapping windows share observations and are not independent replications. Different accumulated rainfall amounts are expected because window lengths differ.

| feature | n | raw_pearson | partial_pearson | p_holm_global |
|---|---|---|---|---|
| winter_precip_mm | 34 | 0.59786 | 0.24593 | 1 |
| winter_temp_c | 34 | 0.036146 | -0.26638 | 1 |
| calendar_precip_mm | 34 | 0.56205 | 0.039266 | 1 |
| calendar_temp_c | 34 | 0.11432 | -0.28625 | 1 |
| spring_precip_mm | 34 | 0.54525 | 0.080916 | 1 |
| spring_temp_c | 34 | 0.14493 | -0.49995 | 0.3762 |
| extended_winter_precip_mm | 34 | 0.62559 | 0.20025 | 1 |
| extended_winter_temp_c | 34 | 0.10837 | -0.24773 | 1 |

The last column is the globally corrected time-adjusted HAC p-value, not the raw-correlation p-value. A stronger extended-window or calendar-year coefficient does not justify changing the primary season. Regional winter/spring planting differences, elevation, irrigation, snow storage, and crop-stage timing are averaged away in national seasonal values. The spring window is a comparison window, not a claim that all Afghan spring wheat follows the same dates. No new crop calendar is inferred here.

## Limitations and decisions

- This is an observational national series with only 34 years. Statistical association is **not causation**. Irrigation, harvested area composition, agricultural inputs, varieties, conflict, economic conditions, reporting changes, pests, and other influences are not controlled. Linear year adjustment does not identify them individually.
- National land-area-weighted climate includes non-cropped mountains and deserts; it does not measure weather over wheat fields or separate irrigated and rainfed wheat. National aggregation can hide regional effects or reverse apparent relationships.
- Seasonal means/totals do not describe heat extremes, frost, drought timing, snowmelt, or soil moisture. Yield flags and climate uncertainty are preserved but not converted to measurement-error models.
- Trend removal assumes a linear historical component. Structural changes, nonlinear trends, long-memory dependence, and changing variance may remain. HAC and block-bootstrap approximations can be unstable in a short series. Neither a p-value above 0.05 nor an interval containing zero proves no relationship.
- Raw permutation tests and IID intervals are conventional references; time-adjusted HAC and paired-block results are additional checks, not universal corrections. Partial-rank p-values are approximate. Tests for raw and detrended series answer different questions.
- Holm correction and sensitivity checks are reported explicitly. No window, exclusion, lag, or flag subset is selected as a preferred result because it is significant. Confidence intervals are pointwise and multiple exploratory families do not imply overall study-wide error control.
- No forecasting evaluation, predictive model training, machine learning, or application development is performed. No data files are created or replaced under data/. Statistical output tables are kept under outputs/tables/statistical/. No external dependency is installed.

## Generated figures and tables

All six PNGs were reopened and verified as PNG images with 300 DPI metadata (within 0.1 DPI rounding) and at least 1,800 pixels on each dimension. Scatterplot colors identify harvest year and marker shapes identify source flags; selected years are labels, not excluded points. Scatterplots have no fitted predictive line. Heatmaps show dimensionless coefficients, not causation or significance.

- [pearson_correlation_heatmap.png](outputs/figures/statistical/pearson_correlation_heatmap.png): 3000 x 2400 pixels, 300 DPI.
- [spearman_correlation_heatmap.png](outputs/figures/statistical/spearman_correlation_heatmap.png): 3000 x 2400 pixels, 300 DPI.
- [scatter_winter_precip_mm.png](outputs/figures/statistical/scatter_winter_precip_mm.png): 2700 x 1800 pixels, 300 DPI.
- [scatter_winter_temp_c.png](outputs/figures/statistical/scatter_winter_temp_c.png): 2700 x 1800 pixels, 300 DPI.
- [time_trends.png](outputs/figures/statistical/time_trends.png): 3900 x 3000 pixels, 300 DPI.
- [lag1_autocorrelation.png](outputs/figures/statistical/lag1_autocorrelation.png): 2100 x 2100 pixels, 300 DPI.

The ten CSV tables retain full numerical precision; report tables round to five significant figures. `p_holm_global` refers to that table's entire test family.

- [raw_correlations.csv](outputs/tables/statistical/raw_correlations.csv): 16 result rows.
- [partial_correlations.csv](outputs/tables/statistical/partial_correlations.csv): 16 result rows.
- [detrended_correlations.csv](outputs/tables/statistical/detrended_correlations.csv): 8 result rows.
- [trends.csv](outputs/tables/statistical/trends.csv): 9 result rows.
- [trend_lag_sensitivity.csv](outputs/tables/statistical/trend_lag_sensitivity.csv): 27 result rows.
- [autocorrelation.csv](outputs/tables/statistical/autocorrelation.csv): 18 result rows.
- [detrended_block_intervals.csv](outputs/tables/statistical/detrended_block_intervals.csv): 16 result rows.
- [year_adjusted_hac.csv](outputs/tables/statistical/year_adjusted_hac.csv): 8 result rows.
- [sensitivity_correlations.csv](outputs/tables/statistical/sensitivity_correlations.csv): 64 result rows.
- [sensitivity_year_adjusted_hac.csv](outputs/tables/statistical/sensitivity_year_adjusted_hac.csv): 32 result rows.

## Independent verification and targeted tests

Scalar sum-of-products calculations independently check 16 raw coefficients. Inverse 3-by-3 correlation matrices independently check 16 partial coefficients. Eight Pearson Fisher intervals are checked against SciPy's built-in interval. Nine time slopes and scalar Bartlett/HAC trend standard errors are independently checked. Checks use 1e-12 coefficient and 1e-9 trend tolerances. Maximum errors:

```json
{
  "correlation_max_error": 1.1102230246251565e-16,
  "partial_max_error": 1.1102230246251565e-15,
  "hac_se_max_error": 4.884981308350689e-15,
  "pearson_ci_checks": 8,
  "correlation_checks": 16,
  "partial_checks": 16,
  "trend_checks": 9
}
```

**26 targeted tests passed**, with zero failures/errors. The test record is tied to the SHA-256 hashes of the current analysis and test scripts. Tests exercise known correlations, ranks/ties, Holm families, residual orthogonality, independent covariance formulas, actual calendar gaps, invalid inputs, bootstrap repeatability, result dimensions, and file/figure integrity. See [test script](test_statistical_analysis.py) and [test record](outputs/tables/statistical/test_results.json).

The run metadata records random settings, library versions, independent-check errors, and input hashes: [run_metadata.json](outputs/tables/statistical/run_metadata.json). The analysis stops with an explicit error if an input is invalid, a numerical output is non-finite, an independent check fails, a figure is invalid, or any protected file changes.

### Dataset preservation

SHA-256 fingerprints were taken before calculations and checked after writing outputs, including a final check even if a calculation raises an error. Both file membership and contents are compared. **All 12 existing files under data/ are unchanged**, including the original five CSVs, boundary and metadata, and five processed CSVs. These are the verified hashes:

| file | sha256 |
|---|---|
| data/boundaries/afghanistan.geojson | 46f8465da74ecf9da8c1421f699259c48dea9ebf0ff23ef53c4a1c3e63f4a4fb |
| data/boundaries/afghanistan_source_metadata.json | 0300c6522e55f55a50375894a3c9ad14a5be64bab23c94a8ba9c068a2adfe745 |
| data/eastern_rainfall.csv | 5e19fcd8e4863b18899614a3cd736b0914f8de3fea701f44f0b1fbc9a9bc7bee |
| data/eastern_temperature.csv | ab6ec6c939da9935888633b47c3fac88c4a145921314393d5aba77dc5f78f1e4 |
| data/processed/climate_monthly.csv | 34fe26e696b1eeedfc40749bfec99d6dc866fdc8aa95af33fa5f480ae2d7bfe8 |
| data/processed/climate_seasonal.csv | d9178ae28b9315c978efca7745d9a83ce13f37f9cb4a09d0b761133ad8d13556 |
| data/processed/final_dataset.csv | 433fe6e4faf2efca5bbd28b2bc7145b569dc1b5a379b59ef4ce4dc7d9617a968 |
| data/processed/geographical_weights.csv | 78a7210018d88d4231d14d50d7c3ad4c080c408fe1045611194afff8e896b819 |
| data/processed/wheat_annual.csv | 8777e2c9f3773e6bd2bd955169e47b4fb345e41234039f0cf7a3cd2ba1e339d2 |
| data/western_rainfall.csv | 2f155f0096572c0cd352d4954385ca8213563768b4ec2cf7e2bb4b16dc90ed61 |
| data/western_temperature.csv | 34fa8b83ad54ec5c0bd265014119c4e4453b07e7db3de7638533ad078eddfa2a |
| data/wheat_yield.csv | 75e746af0950176bba4d82eae2558b104ff12f13e2c2ac3a8e7ed7da6459d044 |

## Running the code

```powershell
.\venv\Scripts\python.exe .\statistical_analysis.py
.\venv\Scripts\python.exe .\test_statistical_analysis.py
.\venv\Scripts\python.exe .\statistical_analysis.py
```

The first command calculates results and verifies figures and protected inputs using the existing environment. The second runs the independent targeted tests and saves their result. The last regenerates the report with the matching test record. Future runs with a matching record need only the first command; changes to either script require rerunning the tests. The analysis imports the reviewed EDA data reader and integrity helpers, so keep exploratory_analysis.py in the project root.

All scientific source links in the methods were opened and checked during this phase. Formula implementations use the installed SciPy and NumPy libraries rather than downloading packages. Earlier crop-calendar source links and assumptions remain documented in growing_season_report.md.
