# Afghanistan Wheat Yield Analysis: Preprocessing Report

Prepared after reading `data_inspection_report.md` and `geographical_report.md`.

## 1. Scope, execution, and output files

This phase prepares national annual wheat statistics, national calendar-month climate observations, and geographical weights as separate datasets. Wheat and climate are not merged. No growing season is selected. No charts, machine learning, or web application are created.

Run from the project root with the existing virtual environment:

```powershell
.\venv\Scripts\python.exe .\preprocess_data.py
```

The script reads source files only, validates the results before saving, writes the three CSVs to `data/processed`, reloads the saved files to validate them, and checks source SHA-256 fingerprints again. Rerunning replaces these derived outputs and this report; it does not replace source data. No packages or external data were downloaded for preprocessing.

Environment: pandas 3.1.2, NumPy 2.4.6, GeoPandas 1.2.0.

| Output | Records | Columns | Coverage |
| --- | --- | --- | --- |
| wheat_annual.csv | 34 | 17 | 1991-2024, one record per year |
| climate_monthly.csv | 420 | 14 | 1990-01 through 2024-12, one record per month |
| geographical_weights.csv | 253 | 9 | All positively overlapping native cells |

## 2. Wheat transformations and validation

The FAOSTAT source contains 102 records: 34 each for yield, production, and harvested area. The script verifies Afghanistan (`004`), Wheat (`0111`), element names, and Year/Year Code agreement. It preserves leading-zero identifiers as text, sorts each element by year, and puts the three measurements in separate columns for exactly 1991-2024. It does not reconstruct yield from production and area or alter reported numerical values.

| Measurement | Value column | Original and retained unit |
| --- | --- | --- |
| Yield | yield_kg_ha | kg/ha |
| Production | production_t | t |
| Area harvested | harvested_area_ha | ha |

Ordinary missing cells: 102, all 102 in `Note`. Missing required identity/unit/flag fields and missing measurement values: 0. Checked `-999` measurement codes: 0. Exact duplicate rows: 0; repeated year/element identifiers: 0. All measurements are finite and non-negative. No wheat rows were removed or imputed. Duplicates or missing required observations would stop the script instead of being silently averaged or filled.

The entirely empty `Note` column and redundant source classification/year-code columns are not copied to the annual output. The raw file remains available with every original column. Source units, quality flag codes, and their descriptions are preserved for each measurement separately. The source contains these flag counts:

| Element | Flag | Description | Records |
| --- | --- | --- | --- |
| Area harvested | A | Official value | 28 |
| Area harvested | E | Estimated value | 4 |
| Area harvested | I | Value imputed by a receiving agency | 1 |
| Area harvested | X | Value from external organization | 1 |
| Production | A | Official value | 31 |
| Production | E | Estimated value | 1 |
| Production | X | Value from external organization | 2 |
| Yield | A | Official value | 28 |
| Yield | E | Estimated value | 5 |
| Yield | X | Value from external organization | 1 |

## 3. Climate loading, numerical checks, and regional combination

The shared `read_dataset` reader detects the NASA `-BEGIN HEADER-` / `-END HEADER-` block and skips its actual length. Each input's parameter, monthly/annual product label, source resolution, original measurement unit, and declared sentinel code are checked. Each currently declares `-999`.

| Source CSV | Rows | Metadata lines | Original unit | Missing monthly cells | Sentinel monthly cells | Repeated year/location keys |
| --- | --- | --- | --- | --- | --- | --- |
| eastern_temperature.csv | 7980 | 9 | C | 0 | 0 | 0 |
| western_temperature.csv | 7980 | 9 | C | 0 | 0 | 0 |
| eastern_rainfall.csv | 7980 | 9 | mm/day | 0 | 0 | 0 |
| western_rainfall.csv | 7980 | 9 | mm/day | 0 | 0 | 0 |

All four files also have zero exact duplicates, zero ordinary missing `ANN` values, and zero sentinel `ANN` values. `pd.to_numeric` validates the year, coordinates, all twelve monthly fields, and `ANN`. Unrecognized non-numeric text and infinity cause an error. Explicit sentinel codes are converted to missing values only in working copies; none were present in this run. Negative temperatures are retained. Negative precipitation causes an error; zero precipitation is valid. No outliers are clipped, winsorized, or automatically removed.

Each regional file has 228 coordinates in every year from 1990 to 2024. Coordinates are checked for geographic bounds, 0.5-degree latitude spacing, 0.625-degree longitude spacing, and alignment to the native global lattice. Eastern and western tables are concatenated separately for temperature and precipitation: each variable has 15,960 annual grid records (456 centres x 35 years). Repeated year/location keys are rejected, including overlaps between regional inputs. The two variables' year/latitude/longitude identifiers match exactly.

Only `JAN` through `DEC` are used in monthly calculations. `ANN` is an annual summary, so it is validated and then excluded from monthly outputs. All 420 months are retained; 1990 is not discarded to match the shorter wheat record. The result is chronological calendar-month data, not a selected wheat season. The original grid observations remain in the unchanged raw CSVs.

## 4. Geographical intersections and normalized weights

The existing valid Afghanistan ADM0 boundary is used unchanged. It is WGS84/CRS84 in GeoJSON and read as EPSG:4326. Native cells extend 0.25 degrees north/south and 0.3125 degrees east/west of each centre. These are derived cell footprints from the documented grid, not fabricated observations. Cells and the boundary are both projected to **EPSG:6933 before intersection**. Intersection areas in square metres are divided by 1,000,000 to obtain square kilometres.

For cell i:

```text
A_i = area(projected_cell_i intersect projected_Afghanistan)
w_i = A_i / sum(A_i)
```

All 253 strictly positive overlaps are retained, including 55 cells whose centres are outside Afghanistan and 198 whose centres are inside. The other 203 rectangle cells have zero national overlap and are excluded from the national calculation, not deleted from source data. Eastern overlapping cells: 85; western: 168.

Projected country area: **641868.335559709 km2**. Sum of cell intersection areas: **641868.335559709 km2**. The supplied footprints cover the entire selected boundary; the overlap areas partition it without a coverage gap. Normalized weight sum: **1**, accepted within absolute tolerance 1e-10. Every retained weight is finite and positive.

Eastern national-area weight: 28.817136009%; western: 71.182863991%. These are geographical area shares, not wheat-area shares and not arbitrary equal regional weights.

## 5. National monthly averages and coverage policy

For every year and month, climate rows are aligned to the weight table using exact `(LAT, LON)` identifiers. Positional matching of unsorted files is not used. For each variable separately:

```text
coverage = sum(w_i for cells with a finite monthly observation)
national_monthly_value = sum(w_i * monthly_value_i) / coverage
```

An average is accepted only if **all 253 retained cells have finite observations**, and coverage is 1 within absolute tolerance 1e-10. Even a missing cell with a very small positive weight causes failure. The division handles floating-point summation only; it is never used to accept incomplete geography. No spatial or temporal interpolation, imputation, or partial-coverage renormalization is performed.

| Variable | Monthly averages accepted | Minimum coverage | Maximum coverage | Valid cells in every month |
| --- | --- | --- | --- | --- |
| temperature | 420 | 1.000000000000000 | 1.000000000000000 | 253 |
| precipitation | 420 | 1.000000000000000 | 1.000000000000000 | 253 |

The same static national-area weights are used for both variables and all months. Monthly temperature is in degrees Celsius. National monthly precipitation is first retained as a mean daily rate in mm/day. The two national climate series are aligned by year/month in `climate_monthly.csv`; neither is joined to wheat.

## 6. Precipitation units, conversion, and leap years

Both precipitation source headers explicitly say `PRECTOTCORR ... (mm/day)`. They do not say monthly accumulated mm. NASA's monthly service describes year/month average values, supporting this interpretation of the supplied rate fields. [NASA Monthly API](https://power.larc.nasa.gov/docs/services/api/temporal/monthly/). The conversion is:

```text
monthly_precipitation_mm = national_mean_rate_mm_day * days_in_calendar_month
```

`calendar.monthrange(year, month)[1]` supplies the exact Gregorian month length, including 29 days in leap-year February. Spatial averaging and multiplication by days commute here because all cells in a given year/month use the same day count. Monthly totals are derived from the supplied monthly mean rates, not independently recomputed from daily observations. They inherit source CSV rounding.

Computed February examples (display rounded; CSVs retain numerical precision):

| Month | Mean rate (mm/day) | Days | Derived total (mm) |
| --- | --- | --- | --- |
| 1991-02 | 0.690683518 | 28 | 19.339138515 |
| 1992-02 | 1.050205509 | 29 | 30.455959753 |
| 2000-02 | 0.220954780 | 29 | 6.407688620 |
| 2024-02 | 1.717255949 | 29 | 49.800422511 |

Leap-year February records: [1992, 1996, 2000, 2004, 2008, 2012, 2016, 2020, 2024] (9 months). Every saved monthly total is checked against its saved rate and day count. No annual precipitation total or crop-season total is calculated.

## 7. Processed field definitions

### wheat_annual.csv

`year` is the FAOSTAT reporting year. `country`, `area_code_m49`, `crop`, and `item_code_cpc` identify Afghanistan and wheat. `yield_kg_ha`, `production_t`, and `harvested_area_ha` contain separate original measurements in the units in their names. For each prefix (`yield`, `production`, `harvested_area`), `_unit`, `_flag`, and `_flag_description` retain the original source unit and provenance. Read `area_code_m49` and `item_code_cpc` as strings to retain leading zeros.

### climate_monthly.csv

`year` and `month` identify a calendar month; `date` is its first day (`YYYY-MM-01`) for indexing, not an observation taken only on that day. `days_in_month` is the actual day count. `temperature_c` is the national area-weighted monthly temperature, with `temperature_unit=degC` (a label for the source's C, with no numerical conversion). `precipitation_mm_day` retains the weighted source rate with `precipitation_rate_unit=mm/day`. `precipitation_mm` is the derived monthly amount with `precipitation_total_unit=mm`. The two `_weight_coverage` columns are dimensionless represented-weight fractions; the two `_valid_cells` columns are counts of contributing cells.

### geographical_weights.csv

`cell_id` identifies a coordinate pair; `region` records its eastern/western source file group. `latitude` and `longitude` are WGS84 centre coordinates in degrees. `centre_inside_afghanistan` records strict centre containment; it does not determine whether a cell is retained. `cell_area_km2` is the whole projected native-cell area; `intersection_area_km2` is its area inside the boundary. `fraction_inside_afghanistan` divides the intersection by the whole-cell area. `weight` divides the intersection by the total national overlap area and is dimensionless.

CSV exports use up to 17 significant digits to avoid unnecessary numerical loss. Extra digits do not imply extra scientific measurement accuracy. Saved files are reloaded, numerically compared to the in-memory tables, and subjected to the output checks again. All outputs have zero missing values, finite numerical fields, and unique relevant identifiers. Expected sizes, units, complete year/month indexes, weight sum, monthly coverage, and precipitation conversion all passed.

### Additional verification performed during this phase

On 1 December 2026, 15 separate in-memory implementation checks passed. They covered a known weighted mean; missing cells (including a very small-weight cell); incomplete or negative weights; non-finite observations; sentinel handling while retaining negative temperatures; invalid numerical text; leap/non-leap precipitation conversion; negative precipitation; an incorrect source unit; duplicate wheat year/element records; and a missing wheat value. Modified examples existed only in memory and were never written to source or processed datasets. These implementation checks were run separately from the script's automatic per-run validation.

Independent output verification compared all 102 original wheat values, units, flags, and flag descriptions to the saved annual table. Every one matched. All 420 temperatures and all 420 precipitation rates were independently recomputed from raw cell observations and unnormalized overlap areas using `math.fsum`, and matched the exports within numerical tolerance. All 420 precipitation totals and calendar day counts were independently checked, including nine leap-year Februaries. All seven source fingerprints also matched the preceding geographical report. These checks supplement the per-run checks described above.

## 8. Important functions in plain English

| Function | Purpose |
| --- | --- |
| require | Stops immediately if a scientific or structural check fails. |
| source_hashes / verify_sources | Fingerprint raw inputs and prove that their bytes and boundary file list remain unchanged. |
| numeric_series | Rejects bad text and infinity; marks explicit missing codes only in a working copy. |
| read_dataset (from inspect_data.py) | Reads the actual NASA table after its metadata block; preserves FAOSTAT text identifiers. |
| prepare_wheat | Separates the three FAOSTAT quantities and retains their units and flags by year. |
| read_climate_variable | Checks metadata and observations, then combines east and west for one variable. |
| build_geographical_weights | Measures projected border overlap and turns cell areas into national shares. |
| weighted_month | Checks represented weight before calculating one monthly weighted mean. |
| national_monthly | Aligns grid identifiers and repeats the weighted calculation for every month. |
| precipitation_total | Multiplies a mean daily rate by the correct month length. |
| prepare_climate | Assembles the two national climate series and adds dates, units, and monthly amounts. |
| validate_outputs | Checks the final time indexes, numerical values, counts, units, and conversion. |
| make_report / markdown_table | Document actual results without changing source observations. |
| main | Runs the steps in order, saves and reloads derived files, and checks source integrity even on failure. |

## 9. Assumptions and limitations

- This is national **land-area weighting**, not wheat harvested-area weighting. There is no spatial wheat-area dataset in the project; national harvested-area totals cannot establish cell-level crop weights. Mountains and deserts therefore influence this baseline.
- A grid average is used uniformly for the part of that cell inside Afghanistan. Border clipping changes its weight, not the source's coarse climate value, and does not create field-scale observations. Native footprints are rectangles with edges halfway between documented centres.
- The existing fixed 2014-representative geoBoundaries polygon is used for all years. Coverage and weights refer to this digital polygon, not an independent international-border survey or historical boundary reconstruction.
- The prior source-metadata discrepancy remains: 24,152 advertised vertices versus 24,099 coordinate positions in the downloaded geometry. Geometry is valid and unchanged; it is not repaired to match the metadata count.
- FAOSTAT official, estimated, imputed, and external values are all retained with their original flags. A complete table does not mean every value has equal source confidence. No flags are promoted to official status.
- Monthly precipitation amounts inherit rounding and source-model uncertainty. Numerical validation does not validate reanalysis against Afghan weather stations. It does not establish causation, irrigation effects, local extremes, or physical truth of every observation.
- Monthly data retain the NASA calendar/time convention described in their source headers (LST). No daily reconstruction, growing-season selection, or annual climate aggregation has been performed.
- The wheat series has 34 years; climate retains 35 years. Their different coverage is intentional at this stage. No matching sample size is claimed before a later, explicitly designed comparison.

## 10. SHA-256 source preservation

Before and after fingerprints matched for every original CSV and every boundary-directory file. No raw file was rewritten, renamed, repaired, or deleted. Checks are also run in a `finally` block if preprocessing raises an error. The successful run checked these fingerprints:

| Input file | SHA-256 before and after | Result |
| --- | --- | --- |
| data/wheat_yield.csv | `75e746af0950176bba4d82eae2558b104ff12f13e2c2ac3a8e7ed7da6459d044` | Unchanged |
| data/eastern_temperature.csv | `ab6ec6c939da9935888633b47c3fac88c4a145921314393d5aba77dc5f78f1e4` | Unchanged |
| data/western_temperature.csv | `34fa8b83ad54ec5c0bd265014119c4e4453b07e7db3de7638533ad078eddfa2a` | Unchanged |
| data/eastern_rainfall.csv | `5e19fcd8e4863b18899614a3cd736b0914f8de3fea701f44f0b1fbc9a9bc7bee` | Unchanged |
| data/western_rainfall.csv | `2f155f0096572c0cd352d4954385ca8213563768b4ec2cf7e2bb4b16dc90ed61` | Unchanged |
| data/boundaries/afghanistan.geojson | `46f8465da74ecf9da8c1421f699259c48dea9ebf0ff23ef53c4a1c3e63f4a4fb` | Unchanged |
| data/boundaries/afghanistan_source_metadata.json | `0300c6522e55f55a50375894a3c9ad14a5be64bab23c94a8ba9c068a2adfe745` | Unchanged |

Preprocessing is complete. The three processed datasets remain separate from raw inputs, and wheat remains separate from climate. Stop here before wheat-climate merging, season selection, charts, machine learning, or application development.
