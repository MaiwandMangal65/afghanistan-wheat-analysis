# Afghanistan Wheat Yield Analysis: Data Inspection Report

Inspection date: 1 December 2026 (Asia/Kabul).

This report records the complete results of `inspect_data.py` for the five original CSV files. It documents structure, data quality, time coverage, units, and geography. It does not evaluate climate-yield relationships or establish that all observations are scientifically correct.

## Execution and scope

The inspection was run with the existing virtual environment:

```powershell
.\venv\Scripts\python.exe .\inspect_data.py
```

Environment: Python 3.11.1; pandas 3.1.2.

The dataset sections below preserve the full printed results in text blocks, including every column in the first five rows. Row counts exclude column headers and NASA metadata. Ordinary missing cells are counted separately from numeric missing-value codes. Duplicate counts mean extra copies after the first occurrence.

The NASA reader detects `-BEGIN HEADER-` and reads through `-END HEADER-`, then passes the remaining table to pandas. All four NASA files contain nine metadata lines. Their metadata declares `-999` as the missing-data code; the inspection also checks for this code in FAOSTAT. A code mentioned in metadata is not itself counted as a missing table value.

The script reads identifier codes as text where appropriate, preserving leading zeros such as Afghanistan's `004` and wheat's `0111`. No original file is rewritten. SHA-256 checks before and after execution confirmed that all five CSV files were unchanged.

## Overview

| Dataset | Rows | Columns | Year range | Distinct years | Ordinary missing cells | Exact duplicate rows | Cells equal to -999 |
|---|---:|---:|---|---:|---:|---:|---:|
| wheat_yield.csv | 102 | 15 | 1991-2024 | 34 | 102, all in Note | 0 | 0 |
| eastern_temperature.csv | 7,980 | 17 | 1990-2024 | 35 | 0 | 0 | 0 |
| western_temperature.csv | 7,980 | 17 | 1990-2024 | 35 | 0 | 0 | 0 |
| eastern_rainfall.csv | 7,980 | 17 | 1990-2024 | 35 | 0 | 0 | 0 |
| western_rainfall.csv | 7,980 | 17 | 1990-2024 | 35 | 0 | 0 | 0 |

There are no absent years within the reported range of any dataset and no missing or non-numeric year entries. There are also no repeated record identifiers: `Area, Item, Element, Year` for FAOSTAT and `PARAMETER, YEAR, LAT, LON` for NASA.

## Measurement units and geographical coverage

| Dataset | Measurement and unit | Geographical coverage |
|---|---|---|
| wheat_yield.csv | Area harvested: ha (hectares), 34 rows; yield: kg/ha (kilograms per hectare), 34 rows; production: t (tonnes), 34 rows | Afghanistan, national records; no latitude or longitude columns |
| eastern_temperature.csv | T2M: temperature at 2 metres, degrees Celsius | Latitude 29.5-38.5 degrees north; longitude 68.125-75 degrees east; 228 distinct coordinate pairs |
| western_temperature.csv | T2M: temperature at 2 metres, degrees Celsius | Latitude 29.5-38.5 degrees north; longitude 60.625-67.5 degrees east; 228 distinct coordinate pairs |
| eastern_rainfall.csv | PRECTOTCORR: corrected precipitation, mm/day | Latitude 29.5-38.5 degrees north; longitude 68.125-75 degrees east; 228 distinct coordinate pairs |
| western_rainfall.csv | PRECTOTCORR: corrected precipitation, mm/day | Latitude 29.5-38.5 degrees north; longitude 60.625-67.5 degrees east; 228 distinct coordinate pairs |

Each NASA file has 19 distinct latitudes and 12 distinct longitudes. The metadata describes a 0.5 by 0.625 degree latitude/longitude source region. These rectangular coordinate bounds describe downloaded grids, not an Afghanistan boundary mask. The metadata reports elevation as `na`; this is unavailable metadata, separate from missing values in the climate tables.

NASA records contain monthly columns `JAN` through `DEC` and an annual column `ANN`. Precipitation values retain the unit mm/day, including the annual column; these values must not be read as accumulated rainfall totals in mm.

## Complete inspection output

Program introduction:

```text
Afghanistan Wheat Yield Analysis - Scientific Data Inspection
Read-only inspection: no cleaning, merging, charts, or model training.
```

### wheat_yield.csv

```text
Rows: 102 | Columns: 15
Column names: ['Domain Code', 'Domain', 'Area Code (M49)', 'Area', 'Element Code', 'Element', 'Item Code (CPC)', 'Item', 'Year Code', 'Year', 'Unit', 'Value', 'Flag', 'Flag Description', 'Note']

First five rows:
Domain Code                       Domain Area Code (M49)        Area Element Code        Element Item Code (CPC)  Item  Year Code  Year  Unit     Value Flag Flag Description  Note
        QCL Crops and livestock products             004 Afghanistan         5312 Area harvested            0111 Wheat       1991  1991    ha 1690000.0    A   Official value   NaN
        QCL Crops and livestock products             004 Afghanistan         5412          Yield            0111 Wheat       1991  1991 kg/ha    1021.3    A   Official value   NaN
        QCL Crops and livestock products             004 Afghanistan         5510     Production            0111 Wheat       1991  1991     t 1726000.0    A   Official value   NaN
        QCL Crops and livestock products             004 Afghanistan         5312 Area harvested            0111 Wheat       1992  1992    ha 1600000.0    E  Estimated value   NaN
        QCL Crops and livestock products             004 Afghanistan         5412          Yield            0111 Wheat       1992  1992 kg/ha    1031.3    E  Estimated value   NaN

Data types (as read by pandas):
Domain Code          string
Domain                  str
Area Code (M49)      string
Area                    str
Element Code         string
Element                 str
Item Code (CPC)      string
Item                    str
Year Code             int64
Year                  int64
Unit                    str
Value               float64
Flag                    str
Flag Description        str
Note                float64

Ordinary missing values per column (excluding numeric sentinel codes):
Domain Code           0
Domain                0
Area Code (M49)       0
Area                  0
Element Code          0
Element               0
Item Code (CPC)       0
Item                  0
Year Code             0
Year                  0
Unit                  0
Value                 0
Flag                  0
Flag Description      0
Note                102
Total ordinary missing cells: 102

Special missing-value code -999, counts per column:
Domain Code         0
Domain              0
Area Code (M49)     0
Area                0
Element Code        0
Element             0
Item Code (CPC)     0
Item                0
Year Code           0
Year                0
Unit                0
Value               0
Flag                0
Flag Description    0
Note                0
Total cells containing -999: 0

Exact duplicate rows (extra copies after the first): 0
Record identifier columns: ['Area', 'Item', 'Element', 'Year']
Repeated identifiers (extra rows): 0

Missing or non-numeric year entries: 0
Year range: 1991-2024
Number of distinct years: 34
Years absent from this range: []

Measurement units and record counts by FAOSTAT element:
       Element  Unit  Rows
Area harvested    ha    34
    Production     t    34
         Yield kg/ha    34
Units: ha = hectares; kg/ha = kilograms per hectare; t = tonnes.
Geographical areas: ['Afghanistan']
No latitude/longitude columns are present; these are national records.

Source quality flags (retain these for later scientific interpretation):
Flag                    Flag Description
   A                      Official value
   E                     Estimated value
   I Value imputed by a receiving agency
   X    Value from external organization
```

### eastern_temperature.csv

```text
NASA metadata (9 lines skipped when reading the table):
-BEGIN HEADER-
NASA/POWER Source Native Resolution Monthly and Annual
Dates (month/day/year): 01/01/1990 through 12/31/2024 in LST
Location: Regional
Elevation from MERRA-2: Average for 0.5 x 0.625 degree lat/lon region = na meters
The value for missing source data that cannot be computed or is outside of the sources availability range: -999
Parameter(s):
T2M     MERRA-2 Temperature at 2 Meters (C)
-END HEADER-

Rows: 7,980 | Columns: 17
Column names: ['PARAMETER', 'YEAR', 'LAT', 'LON', 'JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC', 'ANN']

First five rows:
PARAMETER  YEAR  LAT    LON   JAN   FEB   MAR   APR   MAY   JUN   JUL   AUG   SEP   OCT   NOV   DEC   ANN
      T2M  1990 29.5 68.125 14.74 15.62 20.52 27.67 35.87 37.05 37.83 35.59 33.81 26.50 21.00 15.26 26.85
      T2M  1990 29.5 68.750 12.01 12.56 17.49 23.62 32.13 33.08 34.01 31.19 30.11 23.32 17.98 12.40 23.38
      T2M  1990 29.5 69.375 11.86 12.48 17.40 23.82 32.16 33.29 33.90 31.35 30.11 23.01 17.88 12.40 23.36
      T2M  1990 29.5 70.000 14.77 15.33 20.40 26.79 35.08 36.04 36.12 33.39 32.85 25.79 20.72 14.85 26.06
      T2M  1990 29.5 70.625 16.70 17.60 22.32 29.44 37.74 38.91 38.71 36.40 35.50 28.11 22.85 16.71 28.47

Data types (as read by pandas):
PARAMETER        str
YEAR           int64
LAT          float64
LON          float64
JAN          float64
FEB          float64
MAR          float64
APR          float64
MAY          float64
JUN          float64
JUL          float64
AUG          float64
SEP          float64
OCT          float64
NOV          float64
DEC          float64
ANN          float64

Ordinary missing values per column (excluding numeric sentinel codes):
PARAMETER    0
YEAR         0
LAT          0
LON          0
JAN          0
FEB          0
MAR          0
APR          0
MAY          0
JUN          0
JUL          0
AUG          0
SEP          0
OCT          0
NOV          0
DEC          0
ANN          0
Total ordinary missing cells: 0

Special missing-value code -999, counts per column:
PARAMETER    0
YEAR         0
LAT          0
LON          0
JAN          0
FEB          0
MAR          0
APR          0
MAY          0
JUN          0
JUL          0
AUG          0
SEP          0
OCT          0
NOV          0
DEC          0
ANN          0
Total cells containing -999: 0

Exact duplicate rows (extra copies after the first): 0
Record identifier columns: ['PARAMETER', 'YEAR', 'LAT', 'LON']
Repeated identifiers (extra rows): 0

Missing or non-numeric year entries: 0
Year range: 1990-2024
Number of distinct years: 35
Years absent from this range: []

Parameter descriptions and units from NASA metadata:
T2M     MERRA-2 Temperature at 2 Meters (C)

Latitude and longitude are in geographic degrees:
LAT: 29.5 to 38.5; 19 distinct values
LON: 68.125 to 75; 12 distinct values
Distinct LAT/LON pairs: 228
One row represents a parameter, year, and grid coordinate pair.
JAN-DEC are monthly values; ANN is the annual value.
Coordinate bounds describe the downloaded grid, not a country boundary.
```

### western_temperature.csv

```text
NASA metadata (9 lines skipped when reading the table):
-BEGIN HEADER-
NASA/POWER Source Native Resolution Monthly and Annual
Dates (month/day/year): 01/01/1990 through 12/31/2024 in LST
Location: Regional
Elevation from MERRA-2: Average for 0.5 x 0.625 degree lat/lon region = na meters
The value for missing source data that cannot be computed or is outside of the sources availability range: -999
Parameter(s):
T2M     MERRA-2 Temperature at 2 Meters (C)
-END HEADER-

Rows: 7,980 | Columns: 17
Column names: ['PARAMETER', 'YEAR', 'LAT', 'LON', 'JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC', 'ANN']

First five rows:
PARAMETER  YEAR  LAT    LON   JAN   FEB   MAR   APR   MAY   JUN   JUL   AUG   SEP   OCT   NOV   DEC   ANN
      T2M  1990 29.5 60.625  6.65  8.37 12.66 19.66 25.11 28.04 28.15 28.14 23.25 18.47 13.64  8.22 18.41
      T2M  1990 29.5 61.250  9.18 10.89 14.80 22.63 27.86 30.97 31.23 30.98 25.66 20.70 15.74 10.59 20.99
      T2M  1990 29.5 61.875 11.44 13.23 17.45 25.78 31.53 34.60 35.16 34.52 28.82 23.37 18.17 12.72 23.95
      T2M  1990 29.5 62.500 10.46 12.12 16.04 24.42 30.19 32.88 33.60 32.94 27.19 21.75 16.83 11.51 22.55
      T2M  1990 29.5 63.125  9.01 10.58 14.48 22.72 28.52 31.13 31.90 31.45 26.23 20.20 15.44 10.00 21.03

Data types (as read by pandas):
PARAMETER        str
YEAR           int64
LAT          float64
LON          float64
JAN          float64
FEB          float64
MAR          float64
APR          float64
MAY          float64
JUN          float64
JUL          float64
AUG          float64
SEP          float64
OCT          float64
NOV          float64
DEC          float64
ANN          float64

Ordinary missing values per column (excluding numeric sentinel codes):
PARAMETER    0
YEAR         0
LAT          0
LON          0
JAN          0
FEB          0
MAR          0
APR          0
MAY          0
JUN          0
JUL          0
AUG          0
SEP          0
OCT          0
NOV          0
DEC          0
ANN          0
Total ordinary missing cells: 0

Special missing-value code -999, counts per column:
PARAMETER    0
YEAR         0
LAT          0
LON          0
JAN          0
FEB          0
MAR          0
APR          0
MAY          0
JUN          0
JUL          0
AUG          0
SEP          0
OCT          0
NOV          0
DEC          0
ANN          0
Total cells containing -999: 0

Exact duplicate rows (extra copies after the first): 0
Record identifier columns: ['PARAMETER', 'YEAR', 'LAT', 'LON']
Repeated identifiers (extra rows): 0

Missing or non-numeric year entries: 0
Year range: 1990-2024
Number of distinct years: 35
Years absent from this range: []

Parameter descriptions and units from NASA metadata:
T2M     MERRA-2 Temperature at 2 Meters (C)

Latitude and longitude are in geographic degrees:
LAT: 29.5 to 38.5; 19 distinct values
LON: 60.625 to 67.5; 12 distinct values
Distinct LAT/LON pairs: 228
One row represents a parameter, year, and grid coordinate pair.
JAN-DEC are monthly values; ANN is the annual value.
Coordinate bounds describe the downloaded grid, not a country boundary.
```

### eastern_rainfall.csv

```text
NASA metadata (9 lines skipped when reading the table):
-BEGIN HEADER-
NASA/POWER Source Native Resolution Monthly and Annual
Dates (month/day/year): 01/01/1990 through 12/31/2024 in LST
Location: Regional
Elevation from MERRA-2: Average for 0.5 x 0.625 degree lat/lon region = na meters
The value for missing source data that cannot be computed or is outside of the sources availability range: -999
Parameter(s):
PRECTOTCORR     MERRA-2 Precipitation Corrected (mm/day)
-END HEADER-

Rows: 7,980 | Columns: 17
Column names: ['PARAMETER', 'YEAR', 'LAT', 'LON', 'JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC', 'ANN']

First five rows:
  PARAMETER  YEAR  LAT    LON  JAN  FEB  MAR  APR  MAY  JUN  JUL  AUG  SEP  OCT  NOV  DEC  ANN
PRECTOTCORR  1990 29.5 68.125 0.82 1.37 0.62 0.70 0.23 0.40 0.16 1.12 0.07 0.00 0.04 0.04 0.46
PRECTOTCORR  1990 29.5 68.750 0.54 0.96 0.61 1.34 0.39 1.00 0.34 2.12 0.13 0.00 0.01 0.02 0.62
PRECTOTCORR  1990 29.5 69.375 0.60 1.06 0.59 1.06 0.33 0.74 0.26 1.69 0.11 0.00 0.02 0.03 0.54
PRECTOTCORR  1990 29.5 70.000 0.41 0.72 0.50 1.17 0.35 0.94 0.35 2.17 0.20 0.01 0.00 0.01 0.57
PRECTOTCORR  1990 29.5 70.625 0.29 0.65 0.37 0.63 0.22 0.51 0.29 1.93 0.25 0.02 0.00 0.01 0.43

Data types (as read by pandas):
PARAMETER        str
YEAR           int64
LAT          float64
LON          float64
JAN          float64
FEB          float64
MAR          float64
APR          float64
MAY          float64
JUN          float64
JUL          float64
AUG          float64
SEP          float64
OCT          float64
NOV          float64
DEC          float64
ANN          float64

Ordinary missing values per column (excluding numeric sentinel codes):
PARAMETER    0
YEAR         0
LAT          0
LON          0
JAN          0
FEB          0
MAR          0
APR          0
MAY          0
JUN          0
JUL          0
AUG          0
SEP          0
OCT          0
NOV          0
DEC          0
ANN          0
Total ordinary missing cells: 0

Special missing-value code -999, counts per column:
PARAMETER    0
YEAR         0
LAT          0
LON          0
JAN          0
FEB          0
MAR          0
APR          0
MAY          0
JUN          0
JUL          0
AUG          0
SEP          0
OCT          0
NOV          0
DEC          0
ANN          0
Total cells containing -999: 0

Exact duplicate rows (extra copies after the first): 0
Record identifier columns: ['PARAMETER', 'YEAR', 'LAT', 'LON']
Repeated identifiers (extra rows): 0

Missing or non-numeric year entries: 0
Year range: 1990-2024
Number of distinct years: 35
Years absent from this range: []

Parameter descriptions and units from NASA metadata:
PRECTOTCORR     MERRA-2 Precipitation Corrected (mm/day)

Latitude and longitude are in geographic degrees:
LAT: 29.5 to 38.5; 19 distinct values
LON: 68.125 to 75; 12 distinct values
Distinct LAT/LON pairs: 228
One row represents a parameter, year, and grid coordinate pair.
JAN-DEC are monthly values; ANN is the annual value.
Precipitation reported in mm/day is a rate, not a total in mm.
Coordinate bounds describe the downloaded grid, not a country boundary.
```

### western_rainfall.csv

```text
NASA metadata (9 lines skipped when reading the table):
-BEGIN HEADER-
NASA/POWER Source Native Resolution Monthly and Annual
Dates (month/day/year): 01/01/1990 through 12/31/2024 in LST
Location: Regional
Elevation from MERRA-2: Average for 0.5 x 0.625 degree lat/lon region = na meters
The value for missing source data that cannot be computed or is outside of the sources availability range: -999
Parameter(s):
PRECTOTCORR     MERRA-2 Precipitation Corrected (mm/day)
-END HEADER-

Rows: 7,980 | Columns: 17
Column names: ['PARAMETER', 'YEAR', 'LAT', 'LON', 'JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC', 'ANN']

First five rows:
  PARAMETER  YEAR  LAT    LON  JAN  FEB  MAR  APR  MAY  JUN  JUL  AUG  SEP  OCT  NOV  DEC  ANN
PRECTOTCORR  1990 29.5 60.625 0.04 0.40 0.03 0.04 0.30  0.0 0.00 0.01  0.0  0.0 0.18 0.37 0.11
PRECTOTCORR  1990 29.5 61.250 0.04 0.35 0.03 0.03 0.30  0.0 0.00 0.01  0.0  0.0 0.18 0.37 0.11
PRECTOTCORR  1990 29.5 61.875 0.06 0.22 0.02 0.04 0.20  0.0 0.01 0.01  0.0  0.0 0.14 0.30 0.08
PRECTOTCORR  1990 29.5 62.500 0.11 0.10 0.02 0.03 0.10  0.0 0.02 0.03  0.0  0.0 0.12 0.22 0.06
PRECTOTCORR  1990 29.5 63.125 0.24 0.12 0.03 0.01 0.03  0.0 0.05 0.05  0.0  0.0 0.19 0.14 0.07

Data types (as read by pandas):
PARAMETER        str
YEAR           int64
LAT          float64
LON          float64
JAN          float64
FEB          float64
MAR          float64
APR          float64
MAY          float64
JUN          float64
JUL          float64
AUG          float64
SEP          float64
OCT          float64
NOV          float64
DEC          float64
ANN          float64

Ordinary missing values per column (excluding numeric sentinel codes):
PARAMETER    0
YEAR         0
LAT          0
LON          0
JAN          0
FEB          0
MAR          0
APR          0
MAY          0
JUN          0
JUL          0
AUG          0
SEP          0
OCT          0
NOV          0
DEC          0
ANN          0
Total ordinary missing cells: 0

Special missing-value code -999, counts per column:
PARAMETER    0
YEAR         0
LAT          0
LON          0
JAN          0
FEB          0
MAR          0
APR          0
MAY          0
JUN          0
JUL          0
AUG          0
SEP          0
OCT          0
NOV          0
DEC          0
ANN          0
Total cells containing -999: 0

Exact duplicate rows (extra copies after the first): 0
Record identifier columns: ['PARAMETER', 'YEAR', 'LAT', 'LON']
Repeated identifiers (extra rows): 0

Missing or non-numeric year entries: 0
Year range: 1990-2024
Number of distinct years: 35
Years absent from this range: []

Parameter descriptions and units from NASA metadata:
PRECTOTCORR     MERRA-2 Precipitation Corrected (mm/day)

Latitude and longitude are in geographic degrees:
LAT: 29.5 to 38.5; 19 distinct values
LON: 60.625 to 67.5; 12 distinct values
Distinct LAT/LON pairs: 228
One row represents a parameter, year, and grid coordinate pair.
JAN-DEC are monthly values; ANN is the annual value.
Precipitation reported in mm/day is a rate, not a total in mm.
Coordinate bounds describe the downloaded grid, not a country boundary.
```

## Data quality findings and inspection limits

1. **Missing notes, but no missing measurements detected.** All 102 FAOSTAT `Note` entries are empty. All `Value` entries are present, and no ordinary missing cells were detected in the four climate tables. The entirely empty `Note` column is inferred as `float64` by pandas because it contains only missing values; this does not mean notes are numeric measurements.
2. **No detected duplicate or sentinel-code problems.** Every dataset has zero exact duplicate rows, zero repeated record identifiers, and zero table cells equal to the checked `-999` code. This does not prove that every possible undocumented placeholder or source error has been ruled out.
3. **The wheat file mixes three measurements.** Its 102 rows comprise 34 harvested-area, 34 yield, and 34 production records. Treating all 102 values as wheat yield would mix incompatible quantities and units.
4. **FAOSTAT values have different provenance.** Observed flags are `A` (Official value), `E` (Estimated value), `I` (Value imputed by a receiving agency), and `X` (Value from external organization). These flags describe source quality and should not be discarded or treated automatically as errors.
5. **Time coverage differs between sources.** NASA includes 1990; FAOSTAT begins in 1991. Their overlapping calendar-year range is 1991-2024, or 34 years.
6. **Spatial scales differ between sources.** Wheat records are national; NASA records describe grid coordinates in eastern and western rectangular downloads. Multiple rows per climate year are expected and are not duplicate national observations. Country membership, boundary overlap, and representative spatial weighting have not been established by this inspection.
7. **Precipitation is reported as a rate.** The mm/day unit must be respected. Monthly rates cannot simply be summed and labelled annual rainfall in mm. The precise meaning and weighting of `ANN` should be checked before deriving new quantities.
8. **Basic completeness is not full scientific validation.** This inspection does not assess outliers, physical plausibility, source revisions, interpolation, coordinate reference details beyond the provided metadata, or how crop years should match climate periods. These are later validation decisions, not evidence that the current files are invalid.

## Recommended preprocessing steps for a later phase

The following are recommendations only. None has been performed.

1. **Keep the raw CSVs unchanged.** Write any future cleaned or derived datasets separately and document source files, parameters, units, flags, and processing choices.
2. **Load metadata and identifiers consistently.** Continue detecting the NASA header end marker. Retain the metadata separately, preserve identifier codes as strings, and validate expected columns, numeric fields, and year/coordinate identifiers before processing.
3. **Select the intended wheat measurement.** For yield analysis, select Afghanistan/Wheat records where `Element` is `Yield` and verify `Unit` is `kg/ha`. Keep harvested area and production separate if they are later needed. The inspected file has 34 yield records.
4. **Handle missing information according to meaning.** Keep or omit the empty `Note` column in a derived table as appropriate; do not impute yield because a note is absent. Preserve quality flags. If declared sentinel codes appear in future files, count them and convert them to missing values in working copies before any calculations. Current inspection provides no reason for measurement imputation or duplicate removal.
5. **Establish a spatial selection and aggregation method.** Use a suitable Afghanistan boundary to determine relevant grid cells or overlap weights, document how eastern and western areas are defined, and choose an appropriate spatial summary before comparing gridded climate to national yield. Do not count each grid row as an independent national yield observation.
6. **Define temporal variables and units before aggregation.** Decide whether calendar-year or crop-season climate is scientifically appropriate. Check the product's monthly and annual aggregation definitions. If monthly precipitation totals are required and the monthly values are confirmed mean daily rates, multiply by the actual number of days in each month, accounting for leap years; do not sum the rates directly. Keep temperature and precipitation units explicit.
7. **Plan year alignment after the temporal definition is settled.** The current calendar-year overlap is 1991-2024. Define how any crop-season window relates to the yield reporting year before choosing final matching periods. Confirm one row per intended year or season after spatial and temporal aggregation and before a future merge.
8. **Run further quality checks before analysis.** Assess physically plausible ranges and unusual observations, investigate rather than automatically deleting outliers, retain source-quality information, and check year-by-coordinate coverage explicitly before future aggregation. Recheck missing values, sentinel codes, duplicates, and units on any derived outputs.

This phase created a report only. No data cleaning, dataset merging, charts, or machine learning was performed.
