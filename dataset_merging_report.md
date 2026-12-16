# Afghanistan Wheat Yield Analysis: Feature Engineering and Merging Report

## 1. Phase 7 outcome and execution

`growing_season_report.md` and `preprocessing_report.md` were read before implementation. This phase implements only the four requested windows and a validated harvest-year merge. No additional season was selected from yield correlations. No charts, correlations, statistical models, machine learning, or web application were created.

Run using the existing virtual environment:

```powershell
.\venv\Scripts\python.exe .\build_dataset.py
```

`build_dataset.py` reads the existing annual wheat and monthly climate tables. It does not rerun preprocessing, repeat geographical weighting, or reconvert precipitation units. All protected sources are read-only. Rerunning replaces only the two Phase 7 CSVs and this report.

Environment: pandas 3.1.2; NumPy 2.4.6.

| Output | Rows | Columns | Meaning |
| --- | --- | --- | --- |
| data/processed/climate_seasonal.csv | 34 | 9 | Harvest year plus eight climate features |
| data/processed/final_dataset.csv | 34 | 25 | All original wheat fields plus eight climate features |

## 2. Exact windows and year-matching logic

All endpoints include the whole month. `year` continues to mean wheat harvest year Y. Wheat years are not shifted. The winter windows select their previous-autumn months explicitly, using Y-1. Calendar and spring windows stay in Y.

| Prefix | Role | Months selected for harvest Y | Required months | Features and units |
| --- | --- | --- | --- | --- |
| winter | Primary | Oct-Dec Y-1 and Jan-Jun Y | 9 | winter_precip_mm (mm), winter_temp_c (degC) |
| calendar | Baseline | Jan-Dec Y | 12 | calendar_precip_mm (mm), calendar_temp_c (degC) |
| spring | Secondary comparison | Mar-Sep Y | 7 | spring_precip_mm (mm), spring_temp_c (degC) |
| extended_winter | Sensitivity comparison | Sep-Dec Y-1 and Jan-Jul Y | 11 | extended_winter_precip_mm (mm), extended_winter_temp_c (degC) |

For harvest 1991, winter uses October 1990-June 1991 and extended winter uses September 1990-July 1991. For harvest 2024, those windows use October 2023-June 2024 and September 2023-July 2024. Autumn 2024 is not used for the 2024 winter features; it belongs to a later harvest under this convention. It is included in the 2024 calendar baseline. Preserving 1990 climate therefore supports the first required harvest year without requiring a 1990 wheat observation.

## 3. Scientific calculations

For each year and window, the code first lists the exact required `(calendar year, month)` keys and checks that each is present once. It then calculates:

```text
seasonal_precip_mm = sum(existing monthly precipitation_mm)
seasonal_temp_c = sum(monthly temperature_c * days_in_month) / sum(days_in_month)
```

The precipitation column already contains monthly amounts in mm. The original mm/day rate is not summed or multiplied by days again. Temperature is averaged, not summed: longer months contribute more days than shorter months. The saved day counts are checked against Python's Gregorian `calendar.monthrange`, so February 2000 and February 2024 contribute 29 days. No geographical weights, crop-area weights, or new rainfall conversions are applied in this phase.

The totals describe national average precipitation depth over each time window, not a volume of water. The mean temperature retains degrees Celsius. Negative temperatures are valid; precipitation amounts and totals must be non-negative. No missing data are filled or silently skipped.

## 4. Dataset structure and preservation of wheat fields

`climate_seasonal.csv` has 34 rows and 9 columns: `year` followed by these features in role order:

- `winter_precip_mm`
- `winter_temp_c`
- `calendar_precip_mm`
- `calendar_temp_c`
- `spring_precip_mm`
- `spring_temp_c`
- `extended_winter_precip_mm`
- `extended_winter_temp_c`

`final_dataset.csv` has 34 rows and 25 columns. Its first 17 columns are the complete original wheat table, including yield, production, harvested area, all measurement units, all flag codes and descriptions, country/crop identifiers, and harvest year. The final eight columns are the climate features above. The primary, baseline, secondary, and sensitivity roles are identified by prefixes and the window table; they are not combined into a model.

All wheat fields are initially read as text so original number spellings and leading zeros (`004`, `0111`) remain unchanged in the exported CSV. Measurements are validated numerically using temporary Series; they are not recalculated or reformatted. Only the working year key is converted to integer for the merge. CSV files do not store Python dtypes: downstream readers can parse measurements as numbers and should retain the identifier-code columns as text. Exact comparisons of every saved wheat cell against the original CSV verify preservation, including unit labels and quality flags.

## 5. Strict one-to-one merging and validation

The script performs an outer merge on `year` with pandas `validate="one_to_one"`. This rejects duplicated keys. An indicator column exposes unmatched years on either side; every row must match both tables. The temporary indicator is then removed. A complete 1991-2024 year index is required before and after export. No row is silently dropped by an inner join, and no duplicate years are averaged or deduplicated.

| Validation | Actual result |
| --- | --- |
| Annual wheat input | 34 records; unique harvest years 1991-2024 |
| Monthly climate input | 420 unique, complete months, Jan 1990-Dec 2024 |
| Monthly units | degC for temperature, mm for amounts, mm/day for original rates |
| Monthly spatial coverage diagnostics | 100% represented weight and 253 valid cells for both variables in every month |
| Window checks | 136 of 136 year/window combinations passed; zero required months missing |
| Seasonal and merged rows | 34 and 34; each required year occurs once |
| Merge cardinality | Strict one-to-one; zero unmatched years |
| Missing/infinite feature values | 0 |
| Negative seasonal precipitation totals | 0 |
| Wheat measurements, units, and flags | All original cells preserved exactly in memory and saved CSV |
| Saved output checks | Both CSVs reloaded and validated against the in-memory results |

The actual month and day counts across all 34 harvest years were:

| Window | Observed months | Observed calendar-day totals | Complete harvest years |
| --- | --- | --- | --- |
| winter | 9 | 273, 274 | 34/34 |
| calendar | 12 | 365, 366 | 34/34 |
| spring | 7 | 214 | 34/34 |
| extended_winter | 11 | 334, 335 | 34/34 |

## 6. Independent calculation checks: 1991, 2000, and 2024

The reference calculation separately reads the original monthly CSV with Python's `csv.DictReader`. It uses explicit month lists rather than the main window-selection function, Decimal arithmetic with 40-digit precision rather than pandas summation, and day counts independently obtained from `calendar.monthrange`. This checks month selection and leap-year handling as well as arithmetic.

| Harvest year | Window | Months | Days | Calculated precipitation mm | Independent mm | Calculated temperature degC | Independent degC |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1991 | winter | 9 | 273 | 148.555222533 | 148.555222533 | 9.533838981 | 9.533838981 |
| 1991 | calendar | 12 | 365 | 171.216372661 | 171.216372661 | 12.787139145 | 12.787139145 |
| 1991 | spring | 7 | 214 | 97.087472193 | 97.087472193 | 18.372748002 | 18.372748002 |
| 1991 | extended_winter | 11 | 334 | 153.086398527 | 153.086398527 | 11.970368455 | 11.970368455 |
| 2000 | winter | 9 | 274 | 64.959913428 | 64.959913428 | 10.938330773 | 10.938330773 |
| 2000 | calendar | 12 | 366 | 103.352815237 | 103.352815237 | 13.624829757 | 13.624829757 |
| 2000 | spring | 7 | 214 | 45.487416908 | 45.487416908 | 19.505664640 | 19.505664640 |
| 2000 | extended_winter | 11 | 335 | 72.653329855 | 72.653329855 | 12.950369511 | 12.950369511 |
| 2024 | winter | 9 | 274 | 278.529771510 | 278.529771510 | 10.696063136 | 10.696063136 |
| 2024 | calendar | 12 | 366 | 317.143889863 | 317.143889863 | 13.647417501 | 13.647417501 |
| 2024 | spring | 7 | 214 | 193.753082705 | 193.753082705 | 18.729379202 | 18.729379202 |
| 2024 | extended_winter | 11 | 335 | 299.127445117 | 299.127445117 | 12.891612747 | 12.891612747 |

All 24 feature comparisons passed (3 years x 4 windows x 2 features). Maximum absolute precipitation difference: 2.84e-14 mm. Maximum absolute temperature difference: 3.55e-15 degC. Allowed absolute difference: 1e-10 in each feature's unit. Displayed figures are rounded; CSV exports use 17 significant digits and inherit source measurement precision.

### Additional implementation checks

On 1 December 2026, 14 separate in-memory checks passed. They covered exact window month lists; known precipitation sums and leap-day temperature weights; missing or duplicate months; incorrect February day counts; missing/infinite temperatures; negative precipitation; wrong units; incomplete geographical coverage; duplicate keys on either side of the merge; an unmatched year; and a changed wheat quality flag. Invalid examples were rejected as expected. These expected test exceptions were not errors found in the real inputs. Modified examples were never written to any data file. These checks were run separately from the script's automatic per-run validation.

## 7. Important functions in simple English

| Function | What it does |
| --- | --- |
| input_hashes / verify_inputs | Fingerprint the ten protected files and check that their bytes do not change. |
| finite_numbers / validate_monthly | Reject bad numbers, missing months, wrong units, wrong day counts, or incomplete coverage. |
| read_inputs | Preserve original wheat cell text and validate the two processed input tables. |
| window_keys | List the calendar months associated with one harvest year and window. |
| build_seasonal | Sum monthly precipitation amounts and calculate day-weighted temperature means. |
| merge_with_wheat | Join on harvest year and reject duplicate or unmatched keys. |
| validate_outputs | Check the final structure, complete years, finite values, and unchanged wheat cells. |
| independent_checks | Recalculate the requested three years through a separate arithmetic and date-selection path. |
| make_report / markdown_table | Document the actual run results without another formatting dependency. |
| require / main | Stop on failed checks and run the ordered pipeline, including saved-file verification. |

## 8. Decisions, assumptions, and methodological limitations

- The four month windows and their roles are exactly those requested for Phase 7. The optional March-May diagnostic from the research report was not added. All endpoints are inclusive, and crop timing is represented by fixed national approximations.
- The climate series uses **national land-area weights**. It does **not represent wheat-field-specific climate exposure**. Mountains, deserts, and non-wheat land contribute to the national averages. Temporal aggregation does not correct this spatial limitation.
- Calendar-year variables include **post-harvest weather**, including the next autumn's establishment conditions. They are suitable for **retrospective comparison, not pre-harvest forecasting**. The primary and secondary windows also include post-harvest months for some earlier-harvested fields. No real-time prediction claim is made.
- The national wheat outcome mixes regions, winter and spring sowing, irrigation systems, and source-quality levels. A spring climate window does not isolate a spring-only yield series. Source flags are retained without treating all records as equally certain.
- The windows overlap, so the features share months. They are alternative or sensitivity summaries; storing them together does not justify combining all of them into one statistical model. No correlations or models were calculated.
- Monthly means cannot establish daily heatwave, frost, or dry-spell exposure. Precipitation amounts inherit earlier rate conversion, rounding, and reanalysis uncertainty; they are not effective crop water or irrigation volumes.
- A seasonal weighted mean assumes that each monthly mean represents its calendar days. Actual Gregorian month lengths, including leap years, are used consistently.
- There are 34 harvest-year observations after the merge. The 420 monthly inputs and eight climate columns do not create additional independent annual wheat observations.
- CSVs are exported with 17 significant digits for feature reproducibility. This numerical precision does not imply equivalent observational accuracy. Wheat cell text is preserved exactly; climate round-trip comparisons allow only small floating-point differences.

## 9. Errors and input preservation

Errors in the successful pipeline run: **none**. No records were repaired, imputed, removed, or silently duplicated. Missing required data, inconsistent units or dates, bad numbers, repeated/unmatched years, or a changed input fingerprint cause an explicit error instead of a successful report. Scientific validation is completed before CSV export; saved-file validation follows export. A `finally` block checks input integrity even if an exception occurs.

All ten existing data files had identical SHA-256 fingerprints before and after execution. Newly generated seasonal and merged files are intentionally excluded from this protected list so reruns remain possible:

| Protected input | SHA-256 before and after | Result |
| --- | --- | --- |
| data/wheat_yield.csv | `75e746af0950176bba4d82eae2558b104ff12f13e2c2ac3a8e7ed7da6459d044` | Unchanged |
| data/eastern_temperature.csv | `ab6ec6c939da9935888633b47c3fac88c4a145921314393d5aba77dc5f78f1e4` | Unchanged |
| data/western_temperature.csv | `34fa8b83ad54ec5c0bd265014119c4e4453b07e7db3de7638533ad078eddfa2a` | Unchanged |
| data/eastern_rainfall.csv | `5e19fcd8e4863b18899614a3cd736b0914f8de3fea701f44f0b1fbc9a9bc7bee` | Unchanged |
| data/western_rainfall.csv | `2f155f0096572c0cd352d4954385ca8213563768b4ec2cf7e2bb4b16dc90ed61` | Unchanged |
| data/boundaries/afghanistan.geojson | `46f8465da74ecf9da8c1421f699259c48dea9ebf0ff23ef53c4a1c3e63f4a4fb` | Unchanged |
| data/boundaries/afghanistan_source_metadata.json | `0300c6522e55f55a50375894a3c9ad14a5be64bab23c94a8ba9c068a2adfe745` | Unchanged |
| data/processed/wheat_annual.csv | `8777e2c9f3773e6bd2bd955169e47b4fb345e41234039f0cf7a3cd2ba1e339d2` | Unchanged |
| data/processed/climate_monthly.csv | `34fe26e696b1eeedfc40749bfec99d6dc866fdc8aa95af33fa5f480ae2d7bfe8` | Unchanged |
| data/processed/geographical_weights.csv | `78a7210018d88d4231d14d50d7c3ad4c080c408fe1045611194afff8e896b819` | Unchanged |

Phase 7 is complete. Only `build_dataset.py`, `climate_seasonal.csv`, `final_dataset.csv`, and this report were created for this phase. No prior dataset or report was changed. Stop here before charts, correlations, statistical modelling, machine learning, or web development.
