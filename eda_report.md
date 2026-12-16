# Afghanistan Wheat Yield Analysis: Exploratory Data Analysis

## 1. Scope and execution

Input: `data/processed/final_dataset.csv`, containing 34 harvest years (1991-2024) and 25 columns. This phase describes the data one variable at a time. It does not calculate correlations, fit regression or trend models, train machine learning, or develop an application.

Run with the existing virtual environment:

```powershell
.\venv\Scripts\python.exe .\exploratory_analysis.py
```

Only this report and eleven PNG charts in `outputs/figures/eda/` are written. The input is checked for complete unique years, required columns, units, finite numbers, missing-value codes, and non-negative yield/precipitation. All checks passed. No observations were removed, imputed, capped, transformed, or reweighted. In-memory type conversion and year sorting do not rewrite the input.

Environment: pandas 3.1.2; NumPy 2.4.6; Matplotlib 3.11.2. Matplotlib's Agg backend saves figures without a GUI. Its font cache uses a temporary directory, not a dataset directory.

## 2. Variables, windows, and units

Wheat yield is measured in kg/ha. All precipitation features are totals in mm over their named windows, not mm/day rates. Temperature features are day-weighted means in degrees Celsius (labelled degC in tables and °C in figures).

| Feature group | Role | Window for harvest year Y |
| --- | --- | --- |
| winter | Primary | October Y-1 through June Y (9 months) |
| calendar | Annual baseline | January-December Y (12 months) |
| spring | Secondary | March-September Y (7 months) |
| extended_winter | Sensitivity | September Y-1 through July Y (11 months) |

The requested annual rainfall and temperature charts use `calendar_precip_mm` and `calendar_temp_c`. Charts use the source-consistent term **precipitation**, rather than claiming that all atmospheric water input is liquid rainfall. Winter here means the October-June window, not just December-February. No seasonal aggregation, geographical weighting, or precipitation conversion was repeated.

## 3. Descriptive statistics: yield and all eight climate variables

Each row uses all 34 observations. SD is sample standard deviation (denominator n-1). Q1, median, and Q3 are the 25th, 50th, and 75th percentiles; pandas uses linear interpolation. Values are displayed to three decimals for readability, not as a claim of measurement accuracy.

| Variable | Unit | n | Mean | Sample SD | Minimum | Q1 | Median | Q3 | Maximum |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| yield_kg_ha | kg/ha | 34 | 1606.909 | 463.325 | 724.000 | 1227.950 | 1680.100 | 2020.375 | 2260.900 |
| winter_precip_mm | mm | 34 | 195.332 | 83.802 | 64.960 | 144.645 | 181.973 | 245.988 | 467.161 |
| winter_temp_c | degC | 34 | 9.969 | 0.746 | 8.467 | 9.390 | 9.912 | 10.596 | 11.300 |
| calendar_precip_mm | mm | 34 | 226.688 | 97.152 | 76.282 | 171.786 | 204.682 | 277.080 | 572.728 |
| calendar_temp_c | degC | 34 | 13.176 | 0.613 | 11.765 | 12.795 | 13.239 | 13.642 | 14.180 |
| spring_precip_mm | mm | 34 | 123.681 | 62.893 | 35.787 | 87.637 | 111.307 | 152.989 | 330.154 |
| spring_temp_c | degC | 34 | 18.795 | 0.668 | 16.895 | 18.385 | 18.757 | 19.268 | 19.879 |
| extended_winter_precip_mm | mm | 34 | 214.826 | 90.919 | 72.653 | 156.641 | 193.127 | 273.567 | 472.631 |
| extended_winter_temp_c | degC | 34 | 12.211 | 0.621 | 10.946 | 11.760 | 12.176 | 12.777 | 13.426 |

### Observed minima, maxima, and endpoints

These are descriptive observations, not trend estimates or significance tests. A first-versus-last difference does not establish a monotonic or statistically significant trend.

| Time-series variable | First value (1991) | Last value (2024) | Minimum: value (year) | Maximum: value (year) |
| --- | --- | --- | --- | --- |
| yield_kg_ha | 1021.300 | 2260.900 | 724.000 (2000) | 2260.900 (2024) |
| calendar_precip_mm | 171.216 | 317.144 | 76.282 (2001) | 572.728 (2020) |
| calendar_temp_c | 12.787 | 13.647 | 11.765 (2020) | 14.180 (2001) |
| winter_precip_mm | 148.555 | 278.530 | 64.960 (2000) | 467.161 (2020) |
| winter_temp_c | 9.534 | 10.696 | 8.467 (2012) | 11.300 (2018) |

Wheat yield has a mean of 1606.91 kg/ha, median 1680.10 kg/ha, and sample SD 463.33 kg/ha. Winter-window precipitation has mean 195.33 mm and SD 83.80 mm; its upper tail includes the observation identified below. Winter-window mean temperature has mean 9.969 degC and SD 0.746 degC. These summaries describe variation within each series; they do not establish associations between climate and yield.

## 4. Potential outliers: the IQR rule

For each of the nine variables independently:

```text
IQR = Q3 - Q1
lower fence = Q1 - 1.5 * IQR
upper fence = Q3 + 1.5 * IQR
flag if value < lower fence or value > upper fence
```

Values exactly on a fence are not flagged. Quartiles use linear interpolation. Negative lower precipitation fences can result mathematically; they do not make negative precipitation physically valid. This rule identifies candidates for review, not proven errors. No flagged point is removed or altered, and every chart retains all 34 values.

| Variable | Unit | Q1 | Q3 | IQR | Lower fence | Upper fence | Flagged count |
| --- | --- | --- | --- | --- | --- | --- | --- |
| yield_kg_ha | kg/ha | 1227.950 | 2020.375 | 792.425 | 39.313 | 3209.012 | 0 |
| winter_precip_mm | mm | 144.645 | 245.988 | 101.343 | -7.369 | 398.002 | 1 |
| winter_temp_c | degC | 9.390 | 10.596 | 1.206 | 7.580 | 12.406 | 0 |
| calendar_precip_mm | mm | 171.786 | 277.080 | 105.293 | 13.846 | 435.019 | 1 |
| calendar_temp_c | degC | 12.795 | 13.642 | 0.847 | 11.525 | 14.912 | 0 |
| spring_precip_mm | mm | 87.637 | 152.989 | 65.351 | -10.390 | 251.016 | 1 |
| spring_temp_c | degC | 18.385 | 19.268 | 0.883 | 17.060 | 20.593 | 1 |
| extended_winter_precip_mm | mm | 156.641 | 273.567 | 116.926 | -18.748 | 448.956 | 1 |
| extended_winter_temp_c | degC | 11.760 | 12.777 | 1.017 | 10.234 | 14.302 | 0 |

Flagged observations:

| Variable | Harvest year | Value | Unit | Reason |
| --- | --- | --- | --- | --- |
| winter_precip_mm | 2020 | 467.160934 | mm | above upper fence |
| calendar_precip_mm | 2020 | 572.728193 | mm | above upper fence |
| spring_precip_mm | 2020 | 330.153847 | mm | above upper fence |
| spring_temp_c | 1992 | 16.894771 | degC | below lower fence |
| extended_winter_precip_mm | 2020 | 472.631401 | mm | above upper fence |

There are 5 variable/year flags across 2 distinct harvest years. Counts across overlapping climate windows are not independent events.

- Harvest year 2020: precipitation is flagged in 4 of the four windows.
- `yield_kg_ha`: 0 potential outliers; years [].
- `winter_temp_c`: 0 potential outliers; years [].
- `spring_temp_c`: 1 potential outliers; years [1992].

This does not prove flagged values wrong or unflagged observations error-free.

Possible follow-up would inspect original monthly/grid values and independent meteorological evidence before interpreting an unusual climate year. No such external validation, attribution to a weather event, or relationship with yield is claimed in this phase.

## 5. FAOSTAT source quality flags

A means official value, E estimated value, and X value from an external organization. I, also present for harvested area, means a value imputed by a receiving agency. The source descriptions below are retained from the dataset. Percentages have a denominator of 34 for each measurement, not 102 independent harvest years.

| Wheat measurement | Flag | Original description | Records | Percent |
| --- | --- | --- | --- | --- |
| yield | A | Official value | 28 | 82.35% |
| yield | E | Estimated value | 5 | 14.71% |
| yield | X | Value from external organization | 1 | 2.94% |
| production | A | Official value | 31 | 91.18% |
| production | E | Estimated value | 1 | 2.94% |
| production | X | Value from external organization | 2 | 5.88% |
| harvested_area | A | Official value | 28 | 82.35% |
| harvested_area | E | Estimated value | 4 | 11.76% |
| harvested_area | I | Value imputed by a receiving agency | 1 | 2.94% |
| harvested_area | X | Value from external organization | 1 | 2.94% |

Yield provenance by harvest year:

| Yield flag | Years |
| --- | --- |
| A | 1991, 1997, 1998, 1999, 2000, 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023 |
| E | 1992, 1993, 1994, 1995, 1996 |
| X | 2024 |

The 2024 yield observation (2260.9 kg/ha) carries flag X (Value from external organization). All A/E/X yield values are included in every descriptive calculation and yield plot. Source flags describe provenance, not guaranteed uncertainty bounds or permission to discard a record. FAOSTAT flags belong to wheat measurements; they are not climate quality flags. No quality flag was changed or inferred for climate data.

## 6. Figures, interpretation, and output checks

Five time-series charts connect observed annual values with points and lines; they contain no smoothing, fitted trend, or forecast. Each of the three requested distributions has both a histogram and a horizontal boxplot. Histograms use eight equal-width bins and counts (not estimated probability densities); each was checked to include all 34 years. With this small sample, changing bin boundaries can change the apparent shape. No normality conclusion is made.

Boxplots show Q1-Q3, the median, whiskers ending at the most extreme observed values within 1.5 IQR, and separate markers for more extreme observations. The whiskers are not confidence intervals and do not necessarily end exactly on the calculated fences. Potential outlier years are annotated when present; all remain in the plotted data.

Every chart has a title, period description, axis labels, and physical units on its measurement axis. Counts and harvest years are labelled on the other axes as appropriate. Each image is 9 x 5.2 inches, exported at **300 DPI**, producing **2700 x 1560 pixels**. Pillow decoded and verified all eleven PNGs, checked pixel dimensions, checked DPI metadata within 0.1 DPI, and confirmed non-uniform image content. PNG stores pixels-per-metre, so its recovered DPI can be approximately 299.9994 rather than exactly 300.

| Generated PNG | What it shows | Verified pixels | DPI |
| --- | --- | --- | --- |
| [time_series_wheat_yield.png](outputs/figures/eda/time_series_wheat_yield.png) | Observed wheat yield by year; endpoints and extremes appear in Section 3. | 2700 x 1560 | 299.9994 |
| [time_series_calendar_precipitation.png](outputs/figures/eda/time_series_calendar_precipitation.png) | Observed calendar-year precipitation by year; endpoints and extremes appear in Section 3. | 2700 x 1560 | 299.9994 |
| [time_series_calendar_temperature.png](outputs/figures/eda/time_series_calendar_temperature.png) | Observed calendar-year mean temperature by year; endpoints and extremes appear in Section 3. | 2700 x 1560 | 299.9994 |
| [time_series_winter_precipitation.png](outputs/figures/eda/time_series_winter_precipitation.png) | Observed winter-window precipitation by year; endpoints and extremes appear in Section 3. | 2700 x 1560 | 299.9994 |
| [time_series_winter_temperature.png](outputs/figures/eda/time_series_winter_temperature.png) | Observed winter-window mean temperature by year; endpoints and extremes appear in Section 3. | 2700 x 1560 | 299.9994 |
| [histogram_wheat_yield.png](outputs/figures/eda/histogram_wheat_yield.png) | Eight-bin distribution of wheat yield, retaining every year. | 2700 x 1560 | 299.9994 |
| [boxplot_wheat_yield.png](outputs/figures/eda/boxplot_wheat_yield.png) | Median, middle 50%, whiskers, and potential IQR outliers for wheat yield. | 2700 x 1560 | 299.9994 |
| [histogram_winter_precipitation.png](outputs/figures/eda/histogram_winter_precipitation.png) | Eight-bin distribution of winter-window precipitation, retaining every year. | 2700 x 1560 | 299.9994 |
| [boxplot_winter_precipitation.png](outputs/figures/eda/boxplot_winter_precipitation.png) | Median, middle 50%, whiskers, and potential IQR outliers for winter-window precipitation. | 2700 x 1560 | 299.9994 |
| [histogram_winter_temperature.png](outputs/figures/eda/histogram_winter_temperature.png) | Eight-bin distribution of winter-window mean temperature, retaining every year. | 2700 x 1560 | 299.9994 |
| [boxplot_winter_temperature.png](outputs/figures/eda/boxplot_winter_temperature.png) | Median, middle 50%, whiskers, and potential IQR outliers for winter-window mean temperature. | 2700 x 1560 | 299.9994 |

## 7. Important functions in simple English

| Function | Purpose |
| --- | --- |
| dataset_hashes / verify_datasets | Prove that every file in data stays unchanged, including the file list. |
| read_data | Check the final table and read numbers and text identifiers correctly. |
| descriptive_statistics | Summarize yield and all eight climate variables without pairing or correlating them. |
| iqr_outliers | Calculate quartiles and review fences, then list unusual values without deleting them. |
| quality_flags | Count FAOSTAT provenance labels separately for each wheat measurement. |
| verify_statistics | Independently check all nine variables using standard-library means, sample SDs, inclusive quartiles, and IQR flags. |
| time_series / histogram / boxplot | Plot observed time patterns and distributions with labels and units. |
| save_figure / verify_figures | Save 300-DPI PNGs and inspect the actual saved files. |
| make_report / markdown_table | Write computed findings, chart links, methods, and limitations. |
| require / main | Stop on failed checks and run the steps in order with final input-integrity checks. |

## 8. Limitations and boundaries of this phase

- There are only 34 annual observations. Histograms, boxplots, and IQR fences are sensitive to sample size, binning, and quartile definitions. The records are ordered in time; this is not an assumption of independent, identically distributed samples.
- National **land-area-weighted** climate does not represent wheat-field-specific exposure. Mountains, deserts, and non-wheat land affect it; local weather, crop distribution, irrigation, and regional calendars are not resolved by these national figures.
- The climate windows overlap. Four precipitation flags in the same year do not demonstrate four separate weather events, and the feature columns do not increase the number of independent annual wheat observations.
- Calendar-year variables include post-harvest weather and are suitable for retrospective comparison, **not pre-harvest forecasting**. Other common windows can also include post-harvest months for early fields.
- Winter and spring windows are national calendar approximations; the yield outcome combines multiple sowing seasons, elevations, and management systems.
- Monthly and seasonal means cannot reveal daily heatwaves, frost, precipitation timing, or dry spells. IQR flags do not by themselves establish a drought, flood, climate anomaly relative to a separate reference climatology, or a source error.
- Measurement rounding, reanalysis error, and FAOSTAT provenance remain relevant. An official label does not guarantee that every value is correct, and an estimated/external label does not establish that a value should be removed.
- Endpoint differences and visible fluctuations are descriptive only. No slope, significance test, correlation, regression, causal relationship, or predictive performance was calculated.

## 9. Dataset integrity and phase result

Independent numerical verification passed for all nine variables: Python's `statistics` module reproduced count, mean, sample SD, minimum, quartiles/median, and maximum, allowing absolute floating-point differences up to 1e-9 in each variable's units. Its inclusive-quartile IQR calculation reproduced every flagged harvest year. All eleven image files also passed decoding, dimensions, DPI, and non-blank-content checks.

All 12 pre-existing data files, including the final and seasonal datasets, original CSVs, geographical weights, boundary, and source metadata, have unchanged SHA-256 fingerprints. The file list under `data` also remains unchanged. Fingerprints were checked before/after the work and in a `finally` block.

| Existing file | SHA-256 before and after | Result |
| --- | --- | --- |
| data/boundaries/afghanistan.geojson | `46f8465da74ecf9da8c1421f699259c48dea9ebf0ff23ef53c4a1c3e63f4a4fb` | Unchanged |
| data/boundaries/afghanistan_source_metadata.json | `0300c6522e55f55a50375894a3c9ad14a5be64bab23c94a8ba9c068a2adfe745` | Unchanged |
| data/eastern_rainfall.csv | `5e19fcd8e4863b18899614a3cd736b0914f8de3fea701f44f0b1fbc9a9bc7bee` | Unchanged |
| data/eastern_temperature.csv | `ab6ec6c939da9935888633b47c3fac88c4a145921314393d5aba77dc5f78f1e4` | Unchanged |
| data/processed/climate_monthly.csv | `34fe26e696b1eeedfc40749bfec99d6dc866fdc8aa95af33fa5f480ae2d7bfe8` | Unchanged |
| data/processed/climate_seasonal.csv | `d9178ae28b9315c978efca7745d9a83ce13f37f9cb4a09d0b761133ad8d13556` | Unchanged |
| data/processed/final_dataset.csv | `433fe6e4faf2efca5bbd28b2bc7145b569dc1b5a379b59ef4ce4dc7d9617a968` | Unchanged |
| data/processed/geographical_weights.csv | `78a7210018d88d4231d14d50d7c3ad4c080c408fe1045611194afff8e896b819` | Unchanged |
| data/processed/wheat_annual.csv | `8777e2c9f3773e6bd2bd955169e47b4fb345e41234039f0cf7a3cd2ba1e339d2` | Unchanged |
| data/western_rainfall.csv | `2f155f0096572c0cd352d4954385ca8213563768b4ec2cf7e2bb4b16dc90ed61` | Unchanged |
| data/western_temperature.csv | `34fa8b83ad54ec5c0bd265014119c4e4453b07e7db3de7638533ad078eddfa2a` | Unchanged |
| data/wheat_yield.csv | `75e746af0950176bba4d82eae2558b104ff12f13e2c2ac3a8e7ed7da6459d044` | Unchanged |

The successful run found no missing observations, duplicate records, infinite analysis values, or negative yield/precipitation amounts. All 34 rows were retained. Potential outliers were flagged only; none was removed. Eleven high-resolution charts and this report were created. This phase stops before correlation analysis, regression, machine learning, or application development.
