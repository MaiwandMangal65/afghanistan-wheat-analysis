# Climate Variability and Wheat Yield in Afghanistan (1991–2024): A Statistical and Machine Learning Analysis

## 1. Title

**Climate Variability and Wheat Yield in Afghanistan (1991–2024): A Statistical and Machine Learning Analysis**

Final scientific synthesis of the completed project through Phase 11. Prepared
2 December 2026 (Asia/Kabul). This is an observational, retrospective portfolio
study; it is not presented as a peer-reviewed publication or a deployed forecast.
The companion [research summary](research_summary.md) offers a short admissions
overview, and the [validation record](research_report_validation.md) documents
the checks behind this report.

## 2. Abstract

This study examines how national precipitation and temperature summaries relate
to wheat yield in Afghanistan and whether small statistical and machine learning
models generalize to later years. The analytical dataset contains 34 annual
observations for 1991–2024, combining FAOSTAT wheat statistics with NASA POWER
climate data. A fixed geoBoundaries national polygon and native-cell overlap
areas support land-area-weighted climate aggregation. The primary climate window
is October of the previous year through June of the harvest year. Pearson and
Spearman correlations, year adjustment, HAC uncertainty estimates, and descriptive
sensitivity analyses are followed by chronological evaluation of eight model
configurations. Training uses 1991–2017 and expanding-window cross-validation;
2018–2024 is retained as the computational holdout. Winter precipitation has raw
Pearson r=0.598, falling to 0.246 after linear year adjustment; the
year-adjusted precipitation coefficient has HAC p=0.431. Yield increases by
41.372 kg/ha/year in a descriptive full-period linear fit.
The training-CV-selected Ridge model with climate and year has CV RMSE
213.58 kg/ha but holdout RMSE 531.56 kg/ha (R²=-21.817). The historical
trend baseline has holdout RMSE 222.86 kg/ha. Forest with climate and year
has the lowest observed holdout RMSE, 198.91 kg/ha, without replacing the
original selection. All holdout R² scores are negative. The unusual 2020
precipitation input coincides with 50.59% of selected Ridge's squared error.
Previously exposed holdout observations, national aggregation, limited sample
size, and unobserved historical influences constrain inference. These results
demonstrate the importance of trend baselines and transparent evaluation; they
do not establish causal climate effects or reliable operational forecasts.

## 3. Keywords

Afghanistan; wheat yield; climate variability; precipitation; temperature;
national aggregation; time-series cross-validation; Ridge Regression; Random
Forest; reproducible environmental data science.

## 4. Introduction

Wheat is important to Afghanistan's food system. A historical national policy
identifies it as a staple and describes both irrigated and rainfed production;
those statements provide agricultural context rather than current estimates of
national dependence. [MAIL, National Wheat Policy (2013)](https://faolex.fao.org/docs/pdf/afg189837.pdf)

Environmental data can help investigate agricultural variation, but combining
national crop records with gridded weather requires more than joining files by
year. The observations must refer to compatible places, units, and growing
periods. National yield also changes with influences that are absent from a
simple weather dataset. A climate model can appear informative because it
captures shared historical patterns without predicting later annual variation.

This project therefore separates three tasks: describing observed series,
assessing statistical associations while examining temporal structure, and
evaluating predictions on later years. The final synthesis gives unsuccessful
predictions the same visibility as stronger descriptive associations. Its
contribution is a documented workflow and a bounded empirical assessment of
these particular data, rather than a claim to have identified a universal
Afghanistan climate–yield response.

## 5. Research Problem

The research problem is whether a short national wheat-yield record and broad
climate summaries support a convincing statistical relationship and useful
prediction after historical yield change is considered. National aggregation
can obscure the relevant conditions over wheat fields, and unrestricted model
or seasonal-window search would be difficult to justify with such a short record.

Yield is the outcome; production and harvested area are preserved for provenance
but excluded from the climate prediction models. They are algebraically related
to yield and do not provide independent, timely climate information. The
analysis addresses historical national yield variation, not household food
security, district yields, or causal impacts on individual farms.

## 6. Research Questions

The following questions organize the completed analyses; they are not newly
invented, supposedly preregistered hypotheses:

1. How do wheat yield and the prepared seasonal climate variables vary across
   the study period?
2. How do raw precipitation–yield and temperature–yield associations compare
   with associations adjusted for a linear year component?
3. Do climate-only or climate-plus-year models predict later yields better than
   training-mean and historical linear-trend baselines?
4. How do validation-period differences, unusual climate inputs, and source
   provenance help interpret model errors and unstable performance?

The documented growing-season plan preceded the project's statistical
association calculations. That chronology supports retaining its primary
window, but it does not establish formal study preregistration or conceal the
later exposure of the holdout.

## 7. Research Objectives

The objectives were to construct a transparent national annual dataset; retain
source units, years, and flags; aggregate gridded climate using documented
spatial and temporal rules; distinguish raw from time-adjusted associations;
compare restrained models with chronological validation; and explain the scope
and limitations of their performance. A further objective of this final report
is to make numerical provenance and scientific interpretation inspectable by a
reader unfamiliar with the project.

## 8. Background and Agricultural Context

The country contains contrasting elevations, water supplies, and cultivation
systems. FEWS NET's national calendar describes autumn/winter and spring sowing
and harvest timing that varies with elevation. A dated USDA assessment further
illustrates earlier lowland development and later upland maturation.
[FEWS NET (2011)](https://fews.net/sites/default/files/AF_livelihoods%20descriptions_English.pdf); [USDA FAS (2010)](https://ipad.fas.usda.gov/highlights/2010/05/Afghanistan/)

Water supply is not equivalent to rainfall over a wheat field. Mountain snow
storage and later melt can support irrigation, whereas rainfed systems depend
more directly on rainfall timing. Station-based research documents regional
meteorological drought and water-supply differences in Afghanistan; its findings
provide context, not external validation of this project's national series.
[Chen et al. (2023)](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0280522)

Temperature can influence development and water demand, but a seasonal national
mean cannot identify heatwaves, frost, flowering stress, or the timing of snowmelt.
These are possible mechanisms motivating better future measurements, not
processes estimated in this study. Likewise, irrigation, inputs, varieties,
management, conflict, and reporting changes are possible omitted influences;
their contributions cannot be separated here.

## 9. Data Sources

**Table 1. Archived project inputs and analytical scope.**

| Source | Saved input | Coverage and role |
| --- | --- | --- |
| FAOSTAT QCL | `data/wheat_yield.csv` | 102 rows: yield, production and harvested area; 34 harvest years |
| NASA POWER | Four eastern/western temperature/precipitation CSVs | 7,980 rows per file; 1990–2024; native monthly grid values |
| geoBoundaries gbOpen | `afghanistan.geojson` and source metadata | One Afghanistan ADM0 polygon; represented year 2014; gb80 snapshot |
| Prepared analytical table | `data/processed/final_dataset.csv` | 34 rows × 25 columns; one record per harvest year, 1991–2024 |

### FAOSTAT

The crop file is a FAOSTAT *Crops and livestock products* (QCL) export for
Afghanistan and wheat. The project retains its yield unit, kg/ha; production
and harvested area use tonnes and hectares. FAO's methodology explains that
yield is related to production and area and assigns crop statistics to the
calendar year of the entire or bulk harvest. The project uses that harvest-year
interpretation without recalculating or shifting reported yield.
[FAOSTAT crop methodology](https://files-faostat.fao.org/production/QCL/QCL_methodology_e.pdf); [FAOSTAT data portal](https://www.fao.org/faostat/en/#data/QCL)

The saved yield provenance comprises **28 official (A), five estimated (E), and
one external-organization value (X)**. The external-source observation is 2024.
Flags are retained as provenance rather than converted into numerical certainty
or grounds for automatic exclusion. The file does not establish the underlying
organization responsible for that external value beyond its supplied description.

### NASA POWER

The four climate files contain monthly and annual native-grid values in eastern
and western download rectangles. Their headers identify MERRA-2 T2M temperature
at two metres (degrees Celsius) and PRECTOTCORR corrected precipitation (mm/day).
The header's rate unit is critical: monthly precipitation is not already an
accumulated mm total. POWER distributes meteorological data from reanalysis
products, so these are not measurements from a network of Afghan wheat fields.
[NASA POWER Monthly and Annual API](https://power.larc.nasa.gov/docs/services/api/temporal/monthly/);
[NASA POWER meteorological methodology](https://power.larc.nasa.gov/docs/methodology/data/sources_meteorology/)

### geoBoundaries and archival provenance

The saved national boundary is gbOpen AFG ADM0, numbered release gb80, boundary
identifier `AFG-ADM0-96229030`. Its metadata identifies a 2014-representative
boundary and ArcGIS Hub as the original source. This fixed polygon is used
throughout the climate record. geoBoundaries supplies standardized administrative
data and metadata for reproducible use. [Runfola et al. (2020)](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0231866);
[geoBoundaries API documentation](https://www.geoboundaries.org/api)

The original-source license field says Public Domain; the provider separately
describes collection-level CC BY 4.0/ODbL terms and attribution. This report
retains that distinction and attributes the map to geoBoundaries and its listed
source. [geoBoundaries license and attribution](https://www.geoboundaries.org/)

All numerical results refer to the **saved project files**, not newly downloaded
versions. Original FAOSTAT/POWER download timestamps, complete request histories,
and historical release vintages are not established by the available records.
Local file hashes establish identity, not independent observational truth. The
saved boundary and [source metadata](data/boundaries/afghanistan_source_metadata.json)
remain available even though their archived provider endpoint could not be
re-fetched through the browsing tool during this report's verification.

## 10. Geographical Coverage

The two climate download rectangles jointly contain **456 distinct native grid
centres**, on a **0.5° latitude × 0.625° longitude** lattice. Temperature and
precipitation share the same coordinates and annual coordinate keys. Centres
alone are an inadequate country mask: **253 cells** have positive-area national
overlap, including **55 whose centres lie outside** the polygon. Of the retained
cells, 198 have centres inside; 203 downloaded centres belong to cells with no
positive-area national overlap.

Native-cell footprints extend halfway to adjacent centres. Their intersections
with the national polygon are measured in the equal-area CRS **EPSG:6933**.
All required positively overlapping cells are available; coverage is complete
relative to this polygon and footprint interpretation. The saved weights partition
a polygon area of **641868.336 km²**;
this is a measurement of the supplied digital geometry, not a claim about an
official statistical national area.

**Table 2. Regional contributions to national land-area weights.**

| Download region | Retained cells | National land-area weight (%) |
| --- | --- | --- |
| Eastern | 85 | 28.817136 |
| Western | 168 | 71.182864 |

The download labels are not official administrative regions or agricultural
production shares. Neither rectangle alone covers the whole country, and a
half-and-half average would impose the wrong spatial weighting.

![Afghanistan climate grid coverage and national land-area weights](outputs/research_report/figures/geographical_coverage_and_weights.png)

**Figure 1.** Report-only illustration derived from the unchanged national
boundary and saved weights. Left: centres outside the country can still belong
to useful border cells. Right: clipped cell intersections colored by their stored
share of national area. Display coordinates are longitude/latitude; physical
areas were computed in EPSG:6933. This is not a map of wheat area, yield, or
regional climate effects. Boundary: geoBoundaries gbOpen AFG ADM0, gb80; original
source listed as ArcGIS Hub.

The provider metadata lists **24,152 vertices**, while the downloaded geometry
contains **24,099 coordinate positions**. This unresolved discrepancy was
documented earlier and is retained, without geometry repair or an invented
explanation. See [geographical_report.md](geographical_report.md).

## 11. Data Preprocessing Methodology

### Structural and provenance checks

The NASA reader detects the header boundary rather than assuming that metadata
are ordinary CSV rows. Identifier strings retain leading zeros. Checks cover
year ranges, unique keys, finite values, the declared `-999` sentinel, expected
parameters and units, matching coordinates, and non-negative yield/precipitation.
Negative temperatures are valid. The empty FAOSTAT `Note` fields are missing
documentation, not missing crop measurements. No crop measurements are imputed
or silently averaged across duplicate keys.

The wheat records are reshaped into a national annual table while preserving
original measurements, unit labels, flags, and descriptions. Climate processing
retains 1990 because the first harvest's winter window begins in that year's
autumn. The prepared monthly table has **420 calendar months**; these do not
constitute additional independent wheat-yield observations.

### Area weighting

For retained native cell i, let Aᵢ be the physical area of its intersection with
Afghanistan. The fixed normalized weight is:

```text
wᵢ = Aᵢ / Σ Aᵢ
national_climate(t) = Σ wᵢ × climateᵢ(t)
```

The same overlap weights are used for temperature and precipitation in each
month. Calculating areas in square degrees would be inappropriate. Border clipping
changes a cell's weight; it does not create a more detailed climate observation.
Complete represented weight is required before accepting a national mean, so
missing cells are not silently hidden through renormalization.

These are **land-area weights, not wheat-area weights**. Mountains, deserts, and
non-cropped land contribute. The absence of a spatial wheat-area dataset is a
substantive limitation, not a reason to invent crop weights from national totals.

### Temporal conversion and merge

```text
monthly precipitation (mm) = national mean precipitation rate (mm/day)
                             × actual calendar days in the month
seasonal precipitation (mm) = sum of monthly precipitation amounts
seasonal mean temperature (°C) = sum(monthly temperature × month days)
                                 / sum(month days)
```

Gregorian month lengths include leap-year February. The `ANN` field is not a
thirteenth month. Rates are not summed as totals, and an already converted
monthly amount is not multiplied by days again. Seasonal climate and wheat are
merged one-to-one on harvest year; duplicate or unmatched years stop the process.
The final validated dataset has no missing cells and contains all original annual
wheat fields plus eight seasonal climate features. Details remain in the
[preprocessing](preprocessing_report.md) and [merging](dataset_merging_report.md)
reports. Phase 12 independently checks those calculations without rewriting them.

## 12. Growing-Season Selection

The primary window follows the earlier documented agronomic plan, not the window
with the largest yield correlation. Autumn sowing and variable harvest dates
are supported by dated policy and monitoring sources. The May 2024 GIEWS brief,
for example, identifies previous-autumn planting and later spring-crop harvest.
[MAIL (2013)](https://faolex.fao.org/docs/pdf/afg189837.pdf); [FEWS NET (2011)](https://fews.net/sites/default/files/AF_livelihoods%20descriptions_English.pdf);
[FAO GIEWS, 28 May 2024](https://www.fao.org/giews/countrybrief/country/AFG/pdf_archive/AFG_Archive.pdf)

**Table 3. Fixed climate windows. All endpoints include the named month.**

| Window | Months attached to harvest year Y | Months | Analytical role |
| --- | --- | --- | --- |
| Winter-oriented | October–December Y−1; January–June Y | 9 | Primary statistical climate pair and all climate-based ML configurations |
| Calendar | January–December Y | 12 | Retrospective descriptive comparison; includes post-harvest weather |
| Spring-oriented | March–September Y | 7 | Secondary comparison; does not isolate spring-crop yield |
| Extended winter | September–December Y−1; January–July Y | 11 | Broader-window sensitivity, not a correlation-selected replacement |

For harvest 1991, the primary window is October 1990–June 1991; for harvest 2024,
it is October 2023–June 2024. Wheat years themselves are not shifted. Alternative
windows are stored for separate descriptive/sensitivity comparisons and are
not stacked together in the small prediction models.

These windows are national approximations, not field-observed crop stages.
June weather follows some early harvests, while the primary window misses later
spring crops. Calendar-year weather explicitly includes post-harvest months.
Neither the primary window nor the annual comparison therefore establishes a
universally valid pre-harvest information cutoff. The original
[growing-season report](growing_season_report.md) records these decisions and
the variation among the source calendars; no fixed seasonal production mixture
is imposed from a historical percentage.

## 13. Exploratory Data Analysis

EDA retains all observations and describes the national series before predictive
evaluation. The following summaries use the full annual record; sample SD uses
the n−1 denominator.

**Table 4. Primary variables, 1991–2024. Yield is kg/ha, precipitation mm over
October–June, and temperature °C. Source: `final_dataset.csv`.**

| Variable | Mean | Sample SD | Minimum | Maximum |
| --- | --- | --- | --- | --- |
| yield_kg_ha | 1606.909 | 463.325 | 724.000 | 2260.900 |
| winter_precip_mm | 195.332 | 83.802 | 64.960 | 467.161 |
| winter_temp_c | 9.969 | 0.746 | 8.467 | 11.300 |

Yield is **1021.3 kg/ha**
at the first endpoint and **2260.9 kg/ha**
at the last. Those endpoints do not imply monotonic change. The minimum is
**724.0 kg/ha in 2000**.
The final year's source flag remains X.

![Observed annual wheat yield](outputs/figures/eda/time_series_wheat_yield.png)

**Figure 2.** Existing EDA figure: observed national yield, with no forecasting
or causal interpretation. Year-to-year variability coexists with long-term change.

![Distribution of primary-window precipitation](outputs/figures/eda/boxplot_winter_precipitation.png)

**Figure 3.** Existing EDA figure: the high 2020 precipitation value is retained.
The IQR screen uses Q1−1.5×IQR and Q3+1.5×IQR. Its winter precipitation upper
fence is **398.00 mm**;
2020 is **467.16 mm**. Across all stored variables the EDA identifies five
variable/year flags in two distinct years, including a low spring-window
temperature in 1992. Overlapping rainfall-window flags are not separate independent
events. An IQR flag is neither proof of error nor permission to delete a year.

## 14. Statistical Analysis Methodology

### Association, time adjustment, and uncertainty

Pearson correlation measures linear association; Spearman correlation describes
association between ranks. Raw Pearson p-values use conventional independent-pair
inference and Fisher-transformed intervals. Raw Spearman p-values use
**19,999 permutations**;
paired BCa intervals use **9,999 resamples**.
These are conventional reference calculations: unrestricted permutations require
exchangeability, and paired IID resampling does not preserve temporal dependence.
[SciPy Pearson documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.pearsonr.html); [SciPy bootstrap documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html)

Year-adjusted Pearson correlation removes an intercept and a linear year component
from both climate and yield. Partial Spearman instead ranks climate, yield, and
year before adjustment. Ranking residuals after detrending original values is
a different operation, reported separately. These approaches control a limited
linear time component; they do not remove all management or social changes.

Descriptive regressions estimate either a trend against year or yield against
year plus **one climate variable at a time**. Reported HAC uncertainty uses
Bartlett/Newey–West lag **3**,
the project’s finite-sample covariance correction, and a t reference. Alternative
lags and paired circular blocks of **three and five years** are sensitivity checks.
The implementation refits trends within block resamples. Circular blocks assume
sufficiently stable detrended residual behavior, and wraparound joins can connect
distant endpoint years. HAC and short block resampling remain approximations in
a short series. The project calculates HAC
using NumPy; statsmodels documentation is a methodological reference rather than
a runtime dependency. [HAC covariance documentation](https://www.statsmodels.org/stable/generated/statsmodels.stats.sandwich_covariance.cov_hac.html)

### Multiplicity and diagnostics

The primary winter precipitation and temperature associations each have Pearson
and Spearman measurements, conservatively forming a four-test raw-correlation
family. The two primary time-adjusted HAC coefficients form a separate family.
Holm correction is also reported globally within each saved table. Primary,
secondary, trend, diagnostic, and sensitivity families answer different questions;
there is no claim of one study-wide error rate across all analyses. Holm cannot
repair invalid component p-values caused by dependence. All confidence intervals
are pointwise, not simultaneous Holm-adjusted intervals.
[Holm adjustment documentation](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html)

Autocorrelation screens consider raw and detrended series. Failure to reject a
diagnostic null does not establish independence. Previously saved temporary
exclusions and the official-yield-only subset are descriptive robustness checks;
they do not replace the complete sample or select a preferred significant result.
The [statistical report](statistical_analysis_report.md) specifies every family,
formula, seed, and approximation in greater detail.

## 15. Statistical Results

### Raw associations

**Table 5. Primary-window raw associations, n=34. The interval and p-value
methods retain the dependence limitations stated above.**

| Feature | Method | Coefficient | 95% CI lower | 95% CI upper | Raw p | Primary-family Holm p |
| --- | --- | --- | --- | --- | --- | --- |
| winter_precip_mm | Pearson | 0.5979 | 0.3255 | 0.7786 | 0.00018854 | 0.00075418 |
| winter_precip_mm | Spearman | 0.5982 | 0.1582 | 0.8010 | 0.0004 | 0.0012 |
| winter_temp_c | Pearson | 0.0361 | -0.3058 | 0.3698 | 0.83917 | 1 |
| winter_temp_c | Spearman | 0.0701 | -0.3050 | 0.4237 | 0.6935 | 1 |

Winter precipitation has a positive raw association, while winter mean temperature
has little raw linear association in this sample. This does not rule out nonlinear
or stage-specific temperature responses, which these measurements cannot resolve.
The two rank and linear measures are related evidence about the same variables,
not independent replications.

![Pearson correlation matrix](outputs/figures/statistical/pearson_correlation_heatmap.png)

**Figure 4.** Existing full-record descriptive heatmap. Shared months induce
strong relationships among alternative climate summaries; the matrix does not
justify treating all eight climate columns as independent model inputs.

### Time-adjusted associations and trends

**Table 6. Yield ~ year + one climate variable. Coefficients are kg/ha per mm
for precipitation and kg/ha per °C for temperature; intervals use HAC lag 3.**

| Climate feature | Partial Pearson r | Climate coefficient | HAC CI lower | HAC CI upper | HAC p | Primary-family Holm p |
| --- | --- | --- | --- | --- | --- | --- |
| winter_precip_mm | 0.246 | 0.756 | -1.175 | 2.687 | 0.4307 | 0.4307 |
| winter_temp_c | -0.266 | -76.876 | -199.935 | 46.182 | 0.2121 | 0.4242 |

Precipitation’s Pearson coefficient falls from 0.598 to 0.246 after year
adjustment. Its adjusted climate coefficient is not precisely distinguished
from zero under the reported HAC calculation (p=0.431). The broad interval
is compatible with multiple responses; it does not prove no climatic relationship.
The raw association should therefore not be presented as an independent climate
effect or as evidence of predictive reliability.

**Table 7. Descriptive full-period trends, with pointwise HAC intervals and
Holm adjustment across all nine saved trend tests.**

| Variable | Slope unit | Slope | HAC CI lower | HAC CI upper | Holm p (nine trends) |
| --- | --- | --- | --- | --- | --- |
| yield_kg_ha | kg/ha/year | 41.37178 | 34.42908 | 48.31448 | 1.4586e-12 |
| winter_precip_mm | mm/year | 4.78182 | 2.09944 | 7.46420 | 0.007797 |
| winter_temp_c | degC/year | 0.01316 | -0.01667 | 0.04298 | 0.50319 |

Yield and winter precipitation show positive historical trends in these national
series. None of the four stored temperature-window trends meets the nine-test
Holm-adjusted threshold of 0.05. In particular, an unadjusted spring-temperature
p-value is not evidence of a corrected warming finding. These regressions neither
attribute the yield increase to climate nor project it reliably beyond the record.

**Table 8. Detrended winter precipitation–yield Pearson intervals from the
saved circular-block sensitivity analysis.**

| Circular block length (years) | Detrended Pearson CI lower | Detrended Pearson CI upper |
| --- | --- | --- |
| 3 | -0.2038 | 0.6915 |
| 5 | -0.2535 | 0.7519 |

Both intervals include zero. Raw yield lag-1 autocorrelation is
**0.735**,
compared with **0.006**
after linear detrending. That contrast illustrates the importance of time
structure; a small residual autocorrelation estimate in this sample is not proof
that all dependence has been removed. Alternative windows, lag checks, and
temporary exclusions remain in the linked source tables. They are not used to
change the primary window or claim stronger evidence through selective reporting.

## 16. Machine Learning Methodology

### Predictors and model families

The target is reported wheat yield in kg/ha. The climate-only pair is primary-window
precipitation and temperature, retained for its documented agronomic rationale
instead of screened using whole-record correlations or p-values. Each fitted
algorithm is examined both with this pair alone and with year added. Two
historical baselines complete the eight configurations.

- **Training-mean baseline:** every later year receives the mean of the training
  yields. It measures performance against a simple constant historical reference.
- **Historical linear trend:** ordinary least squares uses year alone. It
  distinguishes gains over a changing historical yield level from gains over a
  constant baseline, while assuming a linear trend continues.
- **Linear Regression:** ordinary least squares estimates an intercept and an
  additive slope for each allowed predictor. It is interpretable but can
  extrapolate implausibly when the fitted relationship does not persist.
- **Ridge Regression:** standardized predictor slopes are penalized by an L2
  term, `sum((y−prediction)²) + alpha × sum(slopes²)`, with an unpenalized intercept.
  Shrinkage can reduce estimation sensitivity; it cannot guarantee future skill.
  [Hoerl and Kennard (1970)](https://www.stat.cmu.edu/technometrics/70-79/VOL-12-01/v1201055.pdf); [Ridge implementation documentation](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html)
- **Random Forest Regression:** an average of constrained bootstrap-sampled
  regression trees permits limited nonlinearities and interactions. The project
  considers all allowed predictors at each split; resampling supplies its tree
  randomness. Tree averages do not extrapolate a rising linear trend beyond
  training target values. [Breiman (2001)](https://www.stat.berkeley.edu/~breiman/randomforest2001.pdf);
  [RandomForestRegressor documentation](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html)

### Chronological development and restrained tuning

Training comprises **27 harvest years, 1991–2017**. The computational test period
comprises **seven years, 2018–2024**. There is no historical row shuffling and no
updating from test yields. TimeSeriesSplit provides expanding training histories
and later validation blocks, respecting annual ordering.
[TimeSeriesSplit documentation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html)

**Table 9. Original time-series cross-validation, confined to training.**

| Fold | Training from | Training to | Validation from | Validation to | Training n | Validation n |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 1991 | 2005 | 2006 | 2008 | 15 | 3 |
| 2 | 1991 | 2008 | 2009 | 2011 | 18 | 3 |
| 3 | 1991 | 2011 | 2012 | 2014 | 21 | 3 |
| 4 | 1991 | 2014 | 2015 | 2017 | 24 | 3 |

The gap is zero: these annual targets and October–June windows do not overlap
across adjacent harvest years. This choice does not assert independent years
or account for unavailable publication-delay information. Each final model stays
frozen after 2017; the test period is longer than a validation block, which is
one reason their errors are not directly interchangeable.

Ridge searches alpha **0.1, 1, 10, 100, and 1000**, using the deterministic SVD
solver. Forests use **200 trees**, depth **2 or 3**, and minimum leaf size **3 or
5**: four forest settings. With two feature variants plus the baselines and fixed
linear models, the original search evaluates **22 candidate configurations**.
The dataset does not justify deep networks, large feature searches, or unconstrained
trees. Bootstrap sampling is confined to allowed training data; it never changes
the chronological evaluation split.

The mean validation RMSE chooses settings and the model family, including
baselines. The selected model is **`ridge_climate_year`, alpha=1**. This choice
is preserved even though its holdout performance disappoints. CV scores reuse
the tuning folds and therefore have selection optimism; they are not unbiased
nested-CV estimates. Fold SD is descriptive spread, not a confidence interval.

### Leakage prevention and the exposed-holdout qualification

Explicit column allow-lists exclude production, harvested area, target values,
source flags, and alternative overlapping climate windows. StandardScaler is
inside each linear/Ridge training pipeline, so fold training alone determines
the means and scales. No whole-record detrending, imputation, or outlier filtering
enters the predictive workflow. The final training-only fit never uses test yields.
[scikit-learn leakage guidance](https://scikit-learn.org/stable/common_pitfalls.html)

**The test observations had already been exposed in earlier EDA and statistical
analysis.** Computational separation during fitting does not undo that exposure.
The held-out period is therefore a retrospectively designated test of a fixed
experiment, not a pristine prospective test of the entire research process.
Its results are preliminary and must not be repeatedly reused for tuning.

## 17. Model Performance Results

MAE is mean absolute residual; RMSE is the square root of mean squared residual.
Both use kg/ha and are lower-is-better. R² is `1 − SSE/SST`, where SST is the sum
of squared departures from the test observations' own mean. RMSE skill against
a baseline is `1 − model_RMSE/baseline_RMSE`; positive means lower error. It is
an RMSE ratio, not an MSE skill score. The train-mean baseline differs from the
test-mean reference in the R² denominator.
[R-squared documentation](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.r2_score.html)

**Table 10. Original saved model performance; CV-selected configuration is
explicitly labelled. Error metrics are kg/ha. The model order is not a reselection.**

| Configuration | Mean CV RMSE | Holdout MAE | Holdout RMSE | Holdout R² | RMSE skill vs trend |
| --- | --- | --- | --- | --- | --- |
| Training mean | 587.23 | 615.24 | 625.23 | -30.566 | -1.805 |
| Historical linear trend | 230.23 | 203.44 | 222.86 | -3.011 | 0.000 |
| Linear: climate | 333.46 | 461.93 | 677.42 | -36.055 | -2.040 |
| Ridge: climate | 316.16 | 437.03 | 648.87 | -32.998 | -1.912 |
| Forest: climate | 435.45 | 335.19 | 454.16 | -15.655 | -1.038 |
| Linear: climate + year | 231.63 | 488.93 | 547.96 | -23.246 | -1.459 |
| Ridge: climate + year (CV-selected) | 213.58 | 469.72 | 531.56 | -21.817 | -1.385 |
| Forest: climate + year | 279.02 | 152.70 | 198.91 | -2.195 | 0.107 |

Selected Ridge’s RMSE increases from 213.58 in CV to 531.56 kg/ha on the
holdout. The trend baseline has 222.86 kg/ha. Forest plus year has the
smallest observed holdout RMSE (198.91 kg/ha), a descriptive
**10.75%**
reduction relative to the trend. It is not promoted to the selected model.

All eight R² values are negative. This means their squared errors exceed those
of an oracle constant set to this test period's observed mean; it does not imply
negative yields or a literal negative percentage of explained variation. The
holdout yield population SD is only **111.28 kg/ha**, so moderate absolute
misses can produce large negative scores. This reference is a diagnostic measure,
not a usable mean known before outcomes occur.

![Model performance comparison](outputs/figures/model_evaluation/performance_comparison.png)

**Figure 5.** Existing comprehensive evaluation figure. Orange identifies the
training-CV selection. Small error differences among a handful of test years
should not be interpreted as a statistically established ordering of algorithms.

![Actual versus predicted national yields](outputs/figures/model_evaluation/actual_vs_predicted.png)

**Figure 6.** Existing holdout-only comparison, with common axis limits. Poor
agreement is visible rather than hidden by presenting only training fit.

## 18. Comprehensive Model Evaluation

### Annual errors and the unusual 2020 input

The residual convention throughout is **actual minus predicted**: positive values
indicate underprediction, and negative values overprediction. The full annual
error table contains all eight configurations for each test year. Selected Ridge
overpredicts six years and underpredicts 2018; its mean residual is
**-314.81 kg/ha**.

**Table 11. Selected Ridge errors. All seven observations remain in the primary
evaluation. Squared-error shares sum to one before display rounding.**

| Harvest year | Actual (kg/ha) | Ridge prediction (kg/ha) | Residual (kg/ha) | Share of Ridge SSE (%) |
| --- | --- | --- | --- | --- |
| 2018 | 2210.00 | 1667.80 | 542.20 | 14.86 |
| 2019 | 2095.10 | 2418.51 | -323.41 | 5.29 |
| 2020 | 1943.40 | 2943.74 | -1000.34 | 50.59 |
| 2021 | 1963.10 | 2385.87 | -422.77 | 9.04 |
| 2022 | 2045.30 | 2256.34 | -211.04 | 2.25 |
| 2023 | 2150.60 | 2694.23 | -543.63 | 14.94 |
| 2024 | 2260.90 | 2505.56 | -244.66 | 3.03 |

In 2020, winter-window precipitation is **467.16 mm**, compared with a training
maximum of **286.86 mm**. It is **5.32 training population SDs above
the training mean**. Precipitation also exceeds its training range in 2019 and
2023; 2018 temperature exceeds its training maximum. These are descriptive
range screens, not evidence of corrupt data or a probability-calibrated anomaly.

Selected Ridge predicts **2943.74 kg/ha** for actual
**1943.40 kg/ha**, overpredicting by
**1000.34 kg/ha**.
This one year contributes **50.59%** of its holdout squared error. It is
retained, and no climate value is repaired to improve model accuracy. No
independent meteorological investigation establishes the cause or validity of
the unusual precipitation value beyond the project's numerical consistency checks.

![Annual signed prediction errors](outputs/figures/model_evaluation/annual_prediction_errors.png)

**Figure 7.** Existing annual error heatmap: every test year and configuration
is visible. X marks the provenance of 2024, not a rejected observation.

### Why the fitted Ridge response fails here

Phase 11 reconstructed the exact original training-only pipelines because Phase
10 did not serialize estimators. The diagnostic predictions match the saved
holdout predictions; performance tables still use the original saved values.
No search, new feature selection, or holdout-driven fitting is part of that audit.

For Ridge, each term is `standardized_coefficient × (input−training_mean)/training_SD`.
In 2020, the centered intercept is **1480.24 kg/ha**,
the year term **586.81 kg/ha**, the precipitation
term **858.48 kg/ha**, and temperature
term **18.21 kg/ha**. Together they
reconstruct the excessive prediction. Components are verified at full precision;
adding individually rounded values can differ slightly from the rounded total.

![Exact Ridge prediction decomposition](outputs/figures/model_evaluation/ridge_prediction_decomposition.png)

**Figure 8.** Existing additive decomposition relative to the training-centered
intercept. It explains model arithmetic; it does not assign causal components
to observed wheat yield. The fitted positive rainfall response amplifies an input
beyond the training range while year continues its estimated historical increase.

### CV disagreement, model complexity, and temporal differences

![Cross-validation versus holdout errors](outputs/figures/model_evaluation/cv_vs_holdout.png)

**Figure 9.** Existing comparison. CV points show mean fold RMSE with descriptive
fold SD; the holdout contains different years and a longer frozen-model horizon.

**Table 12. Descriptive training/holdout differences. SD here uses the population
denominator, matching scaling/exposure diagnostics. Slopes are descriptions,
not estimated structural-break effects.**

| Variable | Training mean | Holdout mean | Training SD | Holdout SD | Training slope/year | Holdout slope/year |
| --- | --- | --- | --- | --- | --- | --- |
| yield_kg_ha | 1480.24 | 2095.49 | 425.71 | 111.28 | 46.94 | 13.06 |
| winter_precip_mm | 173.67 | 278.90 | 55.12 | 112.23 | 3.20 | 16.72 |
| winter_temp_c | 9.96 | 10.02 | 0.72 | 0.77 | 0.02 | 0.03 |

Low training error and larger validation error are compatible with overfitting,
but also with distribution changes, omitted variables, and sampling variation.
Selected Ridge’s training RMSE is
**154.51 kg/ha**;
its better in-sample fit is not carried over to the test period. Climate-only
models also lack an explicit time component and may underfit historical change.
A training-mean baseline cannot follow a long-term increase. Regularization and
shallow forests limit flexibility but cannot fix unavailable predictors or a
relationship that changes over time.

Ridge coefficient paths across the original nested training prefixes show
temperature changing from positive earlier estimates to a final
**-20.17 kg/ha per °C**.
These dependent paths show sample sensitivity, not a causal temperature response
changing sign or an uncertainty interval. Correlations among predictors can also
affect estimated slopes. Residual and coefficient plots remain available in the
[Phase 11 report](model_evaluation_report.md).

### External-source 2024: descriptive sensitivity only

**Table 13. Existing six-year sensitivity using the same frozen predictions.
No model is refitted; both baselines are scored on the identical subset.**

| Configuration | All seven years: RMSE | 2018–2023 only: RMSE | 2018–2023 only: R² |
| --- | --- | --- | --- |
| Training mean | 625.23 | 595.39 | -37.837 |
| Historical linear trend | 222.86 | 231.91 | -4.892 |
| Linear: climate | 677.42 | 731.55 | -57.632 |
| Ridge: climate | 648.87 | 700.85 | -52.814 |
| Forest: climate | 454.16 | 475.88 | -23.810 |
| Linear: climate + year | 547.96 | 581.54 | -36.051 |
| Ridge: climate + year (CV-selected) | 531.56 | 565.40 | -34.023 |
| Forest: climate + year | 198.91 | 187.52 | -2.853 |

Without 2024, selected Ridge RMSE is **565.40 kg/ha**, compared with
531.56 using all observations. Its large errors persist, so the external
observation does not account for the main failure. The 2024 observation contributes
**3.03%** of its full-sample squared error. Subset R² has a different observed
mean and denominator; comparing it alone can be misleading. All primary results
continue to include 2024, and no flag is changed.

## 19. Discussion

The clearest empirical contrast is between a positive raw rainfall association
and poor temporal predictive generalization. A long-term increase in both yield
and precipitation contributes to the raw relationship; adjustment for year
substantially weakens it. Year is an imperfect nuisance proxy, so this comparison
does not fully explain the remaining association or remove every confounder.

Adding year lowers holdout RMSE within each algorithm pair, but all climate-only
configurations remain worse than the historical linear trend. Adding climate
to the linear trend does not improve the linear/Ridge holdout results. Forest
plus year fares better in this particular period. However, comparison with a
linear trend changes functional form as well as inputs. Its benefit cannot be
assigned specifically to climate: a time-only forest ablation was not part of
the original experiment and is not introduced after inspecting the holdout.
Flatter tree predictions can happen to suit a period of slower yield change.
That is a plausible interpretation, not a demonstrated mechanism or new model
selection rule.

The 2020 error shows how a scientifically plausible predictor can become a
numerical source of extrapolation error when modeled through an unstable or
inappropriate linear response. It does not show that precipitation physically
reduced or increased the observed crop by the fitted contribution. Possible
regional differences, irrigation responses, extremes, changing management, and
measurement uncertainty were not resolved by the dataset.

Three concepts must remain separate:

| Concept | What this project can assess | What it cannot infer from that alone |
| --- | --- | --- |
| Correlation | How paired historical observations vary together, with explicit time-adjustment qualifications | A climate effect independent of omitted influences |
| Prediction | Errors of fixed models on later, previously exposed observations using observed weather | Reliable future performance or causal explanation |
| Causation | No causal identification design is implemented | The yield change that an intervention on climate, irrigation, or management would cause |

The practical research lesson is not that climate is irrelevant. It is that
these coarse summaries and this short record do not justify strong attribution
or operational predictive confidence. Reporting the poor selected-model result
is necessary to make that distinction credible.

## 20. Scientific Limitations

1. **Small annual sample.** The national record contains only 34 yield
   observations. Grid cells and months are preprocessing inputs, not extra
   independent national crop outcomes. The test period is especially sensitive
   to individual years; ranks and score differences are unstable.
2. **Previously exposed holdout.** EDA, full-record statistics, and model
   evaluation have inspected these observations. Pipelines prevent direct
   computational leakage, but cannot make the whole research process prospective.
3. **Spatial representativeness.** Land-area-weighted climate differs from
   wheat-field exposure. Regional averages can conceal local stress and changing
   crop geography. Complete spatial coverage does not establish ideal weights.
4. **Temporal and biological resolution.** Fixed seasons mix systems and
   harvest dates. Monthly means/totals cannot identify crop-stage extremes,
   soil moisture, irrigation delivery, snow-water storage, or individual plant
   responses. The reporting year is not a measurement of crop phenology.
5. **Unobserved influences and nonstationarity.** Inputs, varieties, irrigation,
   management, socioeconomic disruption, and reporting can vary. A linear year
   proxy does not identify or remove each influence. Short-period distribution
   changes do not establish a permanent regime shift.
6. **Data provenance and independent validation.** Official and non-official
   flags coexist. Source uncertainties, historical revisions, and observation
   errors are not modeled. Internal numerical agreement does not validate POWER
   against Afghan stations or establish the accuracy of each FAOSTAT observation.
7. **Inference approximations and multiple analyses.** Conventional intervals,
   permutation tests, partial-rank approximations, HAC, and short blocks have
   assumptions that are difficult to assess here. Multiplicity is handled in
   stated families, not across every decision or all analyses combined.
8. **Model search and extrapolation.** Even a restrained search can select an
   optimistic CV result. Linear models extrapolate; forests cannot continue a
   linear trend outside their training range. Neither behavior guarantees skill.
9. **Forecast information is unavailable.** Test predictions condition on
   realized weather, sometimes extending beyond local harvest. Weather forecasts,
   release delays, data vintages, and an operational forecast date are absent.
   These predictions cannot be presented as reliable operational forecasts.
10. **Fixed boundary provenance.** The geometry represents a fixed reference
    year and has the documented metadata coordinate-count discrepancy. Its use
    does not establish historical borders or crop distributions.

## 21. Practical Relevance for Afghanistan

The work provides a reproducible example of connecting agricultural statistics
with environmental data in a setting where temporal and spatial alignment matter.
Its strongest immediate value is methodological: checking units and provenance,
retaining border-cell contributions, respecting crop-year timing, and demanding
comparison with a historical trend rather than only a constant baseline.

The results can inform questions for local agronomists, meteorologists, and data
providers: which crop regions matter most; how irrigation changes water exposure;
whether station and reanalysis records agree; and which weather information is
available before a meaningful forecast date. They do not support farm-specific
recommendations, quantified irrigation benefits, planting-date changes, or
resource-allocation decisions based on the fitted national coefficients.

For a Data Science for Life Sciences portfolio, the study demonstrates the need
to connect statistical choices to the living system being measured. Water and
temperature summaries require biological and geographical justification; a
successful code run is not a substitute for representative measurements or
external validation.

## 22. Recommendations for Future Research

- Obtain documented regional or field-linked yield and wheat-area data, with
  changing crop geography and irrigated/rainfed distinctions where credible.
- Compare national land-area weighting with independently justified wheat-area
  weighting. Record uncertainty rather than treating a static crop map as exact.
- Validate unusual weather values against independent stations or suitable
  external products before diagnosing error or a physical event.
- Add appropriately measured soil moisture, irrigation, snow, crop-stage timing,
  and management indicators where available. Do not manufacture daily stress
  indices from monthly means.
- Define a forecast cutoff, real-time information set, release lags, and weather
  forecast inputs before claiming pre-harvest use. Archive historical vintages.
- Specify future models, baselines, hypotheses, and validation rules before
  seeing genuinely new outcomes. Use independent later observations or a
  separate dataset for confirmation; do not optimize on this exposed holdout.
- Consider simple trend alternatives and matched time-only nonlinear ablations
  in a prospectively specified design. Larger models require more independent
  observations and a scientific reason, not merely more available software.
- When sufficient data exist, assess calibrated predictive uncertainty, regional
  transferability, measurement error, and dependence. None is solved by adding
  confidence bands to the current small set of errors without justification.

These recommendations are future research directions, not tasks performed in
this phase or a claim that additional inputs would necessarily improve accuracy.

## 23. Conclusion

The completed study assembles a transparent national climate–yield dataset and
shows why descriptive association, prediction, and causal attribution require
different standards. Raw winter precipitation correlates positively with yield,
but the association weakens after linear year adjustment. The model selected
using training-only time-series CV performs poorly on the later observations,
and every holdout R² is negative. A simple historical trend is a demanding
comparison that the selected Ridge does not beat.

The unusual 2020 precipitation input dominates that model's squared error,
whereas the external-source 2024 observation does not explain its overall
failure. These are numerical findings about the fixed experiment, not causal
explanations of Afghan wheat production. The main contribution is a reproducible,
critically evaluated research workflow with unsuccessful results reported
openly. Operational forecasting and causal claims remain unsupported.

## 24. References

All linked sources below were checked on 2 December 2026 (Asia/Kabul). Undated
documentation is labelled as such; an access date is not a publication date.
Current documentation supports methods and source descriptions, while the
archived project files and recorded package versions establish the actual run.
The validation record distinguishes retrieved content from the FAOSTAT portal's
JavaScript shell and the unavailable archived boundary endpoint.

**R1.** FAO (undated). Agricultural production—Crops primary. FAOSTAT methodology. [Verified source](https://files-faostat.fao.org/production/QCL/QCL_methodology_e.pdf)

**R2.** FAO (undated). FAOSTAT: Crops and livestock products (QCL), data portal. [Verified source](https://www.fao.org/faostat/en/#data/QCL)

**R3.** NASA POWER (undated). Monthly and Annual API documentation. [Verified source](https://power.larc.nasa.gov/docs/services/api/temporal/monthly/)

**R4.** NASA POWER (undated). Methodology: Meteorological data sources. [Verified source](https://power.larc.nasa.gov/docs/methodology/data/sources_meteorology/)

**R5.** Runfola, D., et al. (2020). geoBoundaries: A global database of political administrative boundaries. PLOS ONE, 15(4), e0231866. DOI: 10.1371/journal.pone.0231866. [Verified source](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0231866)

**R6.** geoBoundaries (undated). API documentation. [Verified source](https://www.geoboundaries.org/api)

**R7.** geoBoundaries (undated). Administrative boundary data: license and attribution. [Verified source](https://www.geoboundaries.org/)

**R8.** Ministry of Agriculture, Irrigation and Livestock (2013). National Wheat Policy of Afghanistan. September 2013. FAOLEX-hosted policy document. [Verified source](https://faolex.fao.org/docs/pdf/afg189837.pdf)

**R9.** FEWS NET (2011). Livelihoods Zoning ‘Plus’ Activity in Afghanistan. February 2011. [Verified source](https://fews.net/sites/default/files/AF_livelihoods%20descriptions_English.pdf)

**R10.** USDA Foreign Agricultural Service (2010). Afghanistan: Above-Average Wheat Production Outlook in 2010/11. 11 May 2010. [Verified source](https://ipad.fas.usda.gov/highlights/2010/05/Afghanistan/)

**R11.** FAO GIEWS (2024). The Islamic Republic of Afghanistan: Country Brief, reference date 28 May 2024. Archived country briefs. [Verified source](https://www.fao.org/giews/countrybrief/country/AFG/pdf_archive/AFG_Archive.pdf)

**R12.** Chen, Y., Penton, D., Karim, F., Aryal, S., Wahid, S., Taylor, P., and Cuddy, S. M. (2023). Characterisation of meteorological drought at sub-catchment scale in Afghanistan using station-observed climate data. PLOS ONE, 18(2), e0280522. DOI: 10.1371/journal.pone.0280522. [Verified source](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0280522)

**R13.** Hoerl, A. E., and Kennard, R. W. (1970). Ridge Regression: Biased Estimation for Nonorthogonal Problems. Technometrics, 12(1), 55–67. DOI: 10.1080/00401706.1970.10488634. [Verified source](https://www.stat.cmu.edu/technometrics/70-79/VOL-12-01/v1201055.pdf)

**R14.** Breiman, L. (2001). Random Forests. Author’s manuscript, University of California, Berkeley, January 2001. [Verified source](https://www.stat.berkeley.edu/~breiman/randomforest2001.pdf)

**R15.** scikit-learn developers (undated). Ridge documentation. [Verified source](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html)

**R16.** scikit-learn developers (undated). RandomForestRegressor documentation. [Verified source](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html)

**R17.** scikit-learn developers (undated). TimeSeriesSplit documentation. [Verified source](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html)

**R18.** scikit-learn developers (undated). Common pitfalls and recommended practices. [Verified source](https://scikit-learn.org/stable/common_pitfalls.html)

**R19.** scikit-learn developers (undated). r2_score documentation. [Verified source](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.r2_score.html)

**R20.** SciPy developers (undated). scipy.stats.pearsonr documentation. [Verified source](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.pearsonr.html)

**R21.** SciPy developers (undated). scipy.stats.bootstrap documentation. [Verified source](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html)

**R22.** statsmodels developers (undated). cov_hac documentation. [Verified source](https://www.statsmodels.org/stable/generated/statsmodels.stats.sandwich_covariance.cov_hac.html)

**R23.** statsmodels developers (undated). multipletests documentation. [Verified source](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html)

## 25. Reproducibility and Technical Appendix

### Artifact trail and frozen settings

The evidence trail is [data inspection](data_inspection_report.md),
[geographical preparation](geographical_report.md),
[preprocessing](preprocessing_report.md), [growing-season planning](growing_season_report.md),
[merging](dataset_merging_report.md), [EDA](eda_report.md),
[statistical analysis](statistical_analysis_report.md),
[machine learning](machine_learning_report.md), and
[comprehensive evaluation](model_evaluation_report.md).

The primary numerical sources are
[final_dataset.csv](data/processed/final_dataset.csv),
[geographical_weights.csv](data/processed/geographical_weights.csv),
[raw correlations](outputs/tables/statistical/raw_correlations.csv),
[year-adjusted HAC results](outputs/tables/statistical/year_adjusted_hac.csv),
[trends](outputs/tables/statistical/trends.csv),
[block intervals](outputs/tables/statistical/detrended_block_intervals.csv),
[predictions](outputs/tables/machine_learning/predictions.csv),
[model selection](outputs/tables/machine_learning/model_selection.csv),
[performance metrics](outputs/tables/machine_learning/performance_metrics.csv),
[annual errors](outputs/tables/model_evaluation/annual_errors.csv), and
[2024 sensitivity](outputs/tables/model_evaluation/sensitivity_2024.csv).

**Appendix Table A1. Original configurations, unchanged after inspection of
holdout performance. Forest settings also retain 200 trees and the saved seed.**

| Saved model key | Predictors | Original chosen settings |
| --- | --- | --- |
| mean_baseline | year | No tuned hyperparameters |
| trend_baseline | year | No tuned hyperparameters |
| linear_climate | winter_precip_mm, winter_temp_c | No tuned hyperparameters |
| ridge_climate | winter_precip_mm, winter_temp_c | alpha=1.0 |
| forest_climate | winter_precip_mm, winter_temp_c | max_depth=2; min_samples_leaf=3 |
| linear_climate_year | year, winter_precip_mm, winter_temp_c | No tuned hyperparameters |
| ridge_climate_year | year, winter_precip_mm, winter_temp_c | alpha=1.0 |
| forest_climate_year | year, winter_precip_mm, winter_temp_c | max_depth=3; min_samples_leaf=3 |

Statistical resampling uses seed
**20261201**;
forest fitting uses **20261202**.
The saved analysis environment records Python 3.11.1,
NumPy 2.4.6, pandas 3.1.2,
scikit-learn 1.9.1, and Matplotlib
3.11.2; the dependency file pins SciPy 1.17.1.
See [requirements.txt](requirements.txt), which is unchanged. Version pins
describe the project environment, not a guarantee that current documentation
or future platforms have identical behavior.

### Code and reproduction boundaries

| Stage | Existing script | Main responsibility |
| --- | --- | --- |
| Source inspection | [inspect_data.py](inspect_data.py) | Detect NASA headers; inspect schema, units, flags and years |
| Spatial inspection | [inspect_geography.py](inspect_geography.py) | Check geometry, native grid and coverage |
| Preparation | [preprocess_data.py](preprocess_data.py) | Prepare wheat, overlap weights and monthly national climate |
| Feature engineering | [build_dataset.py](build_dataset.py) | Fixed seasonal summaries and validated harvest-year merge |
| Description | [exploratory_analysis.py](exploratory_analysis.py) | Summaries, IQR screens and observed-series figures |
| Statistics | [statistical_analysis.py](statistical_analysis.py) | Associations, trends, dependence diagnostics and sensitivity |
| Prediction | [machine_learning.py](machine_learning.py) | Chronological training, time-series CV and frozen holdout predictions |
| Evaluation | [model_evaluation.py](model_evaluation.py) | Saved-result checks, residuals and fixed-configuration diagnostics |

Earlier main scripts regenerate their own outputs and reports. To preserve the
approved archive, rerun those phases only in a separate project copy with the
documented environment and archived inputs. Phase 12 does not execute those main
pipelines, retrain models, retune settings, or update dependencies. No serialized
fitted-model files were produced in Phase 10; the scripts and frozen configurations
document the model definitions, and Phase 11 records its diagnostic reconstruction.

The report builder and audit can be rerun from the project root with:

```powershell
.\venv\Scripts\python.exe .\outputs\research_report\build_research_report.py
```

This command writes only the three Phase 12 Markdown documents and its new
`outputs/research_report/` support directory. It reads the archive, independently
rechecks reported arithmetic, generates the report-only map, inventories images,
and checks local links and preservation hashes. It makes no network requests;
the source-reference retrieval record documents the separate online review.

### Verification evidence and conventions

The existing Phase 11 verification records
**33 Phase 11 tests**,
and regression runs of **66 earlier tests plus
14 subtests**.
The Phase 11 suite includes a regression runner, so these nested records should
not be summed as independent scientific validations or confused with sample size.
They are prior executed software-test records, not newly rerun suites in Phase 12.

The Phase 12 [validation document](research_report_validation.md),
[numerical ledger](outputs/research_report/numerical_ledger.csv),
[audit checks](outputs/research_report/audit_checks.json), and
[preservation manifest](outputs/research_report/previous_file_hashes.json)
provide the new verification evidence. Displayed decimals reflect reporting
rounding, not measurement accuracy. CI means confidence interval; HAC means
heteroskedasticity/autocorrelation-consistent covariance; CV means cross-validation;
SSE means sum of squared residuals. Full-record descriptive SD uses n−1; scaling
and the Phase 11 distribution diagnostics use n. Different mean-CV and pooled-CV
RMSE definitions are not interchanged.

Only the Phase 12 report, concise summary, validation document, and their new
supporting artifacts are created. Earlier datasets, scripts, reports, and outputs
are preserved. No Phase 13 work or GitHub publication is performed; further work
awaits review and approval.
