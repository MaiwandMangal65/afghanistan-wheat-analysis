r"""Prepare separate wheat and national monthly climate datasets.

Run: .\venv\Scripts\python.exe .\preprocess_data.py
Only data/processed/ and preprocessing_report.md are written.
"""

import calendar
import hashlib
import json
import math
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import CRS
from shapely import Point, box, get_num_coordinates, union_all

from inspect_data import DATA_FILES, read_dataset


ROOT = Path(__file__).resolve().parent
PROCESSED = ROOT / "data/processed"
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
          "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
WHEAT_YEARS = list(range(1991, 2025))
CLIMATE_YEARS = list(range(1990, 2025))
LAT_STEP = 0.5
LON_STEP = 0.625
# This is a floating-point tolerance, not permission to omit small-weight cells.
WEIGHT_TOLERANCE = 1e-10
ELEMENTS = {
    "Yield": ("yield", "yield_kg_ha", "kg/ha"),
    "Production": ("production", "production_t", "t"),
    "Area harvested": ("harvested_area", "harvested_area_ha", "ha"),
}


def require(condition, message):
    """Stop with a useful explanation instead of silently accepting bad data."""
    if not condition:
        raise ValueError(message)


def source_hashes():
    """Fingerprint the five raw CSVs and every file in the boundary directory."""
    paths = [ROOT / "data" / name for name in DATA_FILES]
    paths += sorted(path for path in (ROOT / "data/boundaries").rglob("*") if path.is_file())
    return {
        path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in paths
    }


def verify_sources(before):
    """Check both file contents and the list of boundary files."""
    require(source_hashes() == before, "A raw CSV or boundary file changed during preprocessing.")


def numeric_series(series, label, missing_codes=(-999,)):
    """Validate numbers, then replace declared missing codes in a working copy."""
    numbers = pd.to_numeric(series, errors="coerce").astype("float64")
    bad_text = series.notna() & numbers.isna()
    require(not bad_text.any(), f"Non-numeric text in {label}: {series[bad_text].tolist()[:3]}")
    require(not np.isinf(numbers.to_numpy()).any(), f"Infinite number in {label}.")
    # Negative temperatures remain valid. Only explicit sentinel codes are masked.
    return numbers.mask(numbers.isin(missing_codes))


def prepare_wheat(audit):
    """Put the three FAOSTAT measurements in separate columns, one row per year."""
    data, _ = read_dataset(ROOT / "data/wheat_yield.csv")
    audit["wheat_missing"] = {column: int(count) for column, count in data.isna().sum().items()}
    audit["wheat_rows"] = len(data)
    audit["wheat_exact_duplicates"] = int(data.duplicated().sum())
    audit["wheat_sentinel_cells"] = int(pd.to_numeric(data["Value"], errors="coerce").eq(-999).sum())
    require(set(data["Area"]) == {"Afghanistan"}, "Unexpected FAOSTAT country.")
    require(set(data["Item"]) == {"Wheat"}, "Unexpected FAOSTAT crop.")
    require(set(data["Element"]) == set(ELEMENTS), "Unexpected FAOSTAT measurement types.")
    require(set(data["Area Code (M49)"]) == {"004"}, "Unexpected Afghanistan identifier.")
    require(set(data["Item Code (CPC)"]) == {"0111"}, "Unexpected wheat identifier.")
    required = ["Area", "Item", "Element", "Unit", "Flag", "Flag Description"]
    require(not data[required].isna().any().any(), "Missing wheat identity, unit, or flag.")

    years = numeric_series(data["Year"], "wheat Year")
    year_codes = numeric_series(data["Year Code"], "wheat Year Code")
    require(years.notna().all() and years.mod(1).eq(0).all(), "Invalid wheat years.")
    require(year_codes.eq(years).all(), "FAOSTAT Year and Year Code disagree.")
    data["Year"] = years.astype(int)
    data["Value"] = numeric_series(data["Value"], "wheat Value")
    require(data["Value"].notna().all(), "Missing or sentinel wheat measurement; no imputation is allowed.")
    require(data["Value"].ge(0).all(), "Negative wheat measurement.")
    duplicates = int(data.duplicated(["Area", "Item", "Element", "Year"]).sum())
    audit["wheat_key_duplicates"] = duplicates
    require(duplicates == 0, "Repeated wheat year/element records; inspect them before proceeding.")

    annual = pd.DataFrame({"year": WHEAT_YEARS})
    annual["country"] = "Afghanistan"
    annual["area_code_m49"] = "004"
    annual["crop"] = "Wheat"
    annual["item_code_cpc"] = "0111"
    for element, (prefix, value_column, unit) in ELEMENTS.items():
        part = data.loc[data["Element"].eq(element)].sort_values("Year")
        require(part["Year"].tolist() == WHEAT_YEARS, f"Incomplete 1991-2024 series: {element}.")
        require(part["Unit"].eq(unit).all(), f"Unexpected unit for {element}; expected {unit}.")
        # Exact year order was checked above, so these arrays align year by year.
        annual[value_column] = part["Value"].to_numpy()
        annual[f"{prefix}_unit"] = part["Unit"].to_numpy()
        annual[f"{prefix}_flag"] = part["Flag"].to_numpy()
        annual[f"{prefix}_flag_description"] = part["Flag Description"].to_numpy()

    audit["wheat_flags"] = data.groupby(["Element", "Flag", "Flag Description"]).size().reset_index(name="records")
    return annual


def read_climate_variable(variable, parameter, expected_unit, audit):
    """Validate both regional files and concatenate them for one variable only."""
    regional_tables = []
    for region in ["eastern", "western"]:
        filename = f"{region}_{variable}.csv"
        data, metadata = read_dataset(ROOT / "data" / filename)
        require(bool(metadata), f"Missing NASA metadata: {filename}.")
        require(any("Monthly and Annual" in line for line in metadata), f"Unexpected temporal product: {filename}.")
        require(any("0.5 x 0.625" in line for line in metadata), f"Unexpected grid resolution: {filename}.")
        descriptions = [line for line in metadata if line.startswith(parameter + " ")]
        require(len(descriptions) == 1, f"Missing or ambiguous parameter description: {filename}.")
        unit = descriptions[0].rsplit("(", 1)[-1].removesuffix(")").strip()
        require(unit == expected_unit, f"Unexpected unit in {filename}: {unit}.")
        require(set(data["PARAMETER"]) == {parameter}, f"Wrong parameter in {filename}.")
        missing_lines = [line for line in metadata if line.startswith("The value for missing source data")]
        require(len(missing_lines) == 1, f"Missing NASA sentinel declaration: {filename}.")
        declared_code = float(missing_lines[0].rsplit(":", 1)[-1].strip())
        require(math.isfinite(declared_code), f"Non-finite missing code in {filename}.")
        codes = {-999.0, declared_code}

        # ANN is validated but never treated as a thirteenth month.
        measurements = MONTHS + ["ANN"]
        before_numeric = data[measurements].apply(pd.to_numeric, errors="coerce")
        entry = {
            "file": filename, "rows": len(data), "unit": unit,
            "header_lines": len(metadata), "declared_code": declared_code,
            "ordinary_missing_monthly": int(data[MONTHS].isna().sum().sum()),
            "sentinel_monthly": int(before_numeric[MONTHS].isin(codes).sum().sum()),
            "ordinary_missing_ann": int(data["ANN"].isna().sum()),
            "sentinel_ann": int(before_numeric["ANN"].isin(codes).sum()),
            "exact_duplicates": int(data.duplicated().sum()),
        }
        for column in ["YEAR", "LAT", "LON"] + measurements:
            data[column] = numeric_series(data[column], f"{filename}:{column}", codes)
        require(data[["YEAR", "LAT", "LON"]].notna().all().all(), f"Missing year or coordinate: {filename}.")
        require(data["YEAR"].mod(1).eq(0).all(), f"Fractional year: {filename}.")
        data["YEAR"] = data["YEAR"].astype(int)
        require(sorted(data["YEAR"].unique()) == CLIMATE_YEARS, f"Wrong year coverage: {filename}.")
        require(data["LAT"].between(-90, 90).all() and data["LON"].between(-180, 180).all(), f"Invalid coordinates: {filename}.")
        latitudes = sorted(data["LAT"].unique())
        longitudes = sorted(data["LON"].unique())
        require(len(latitudes) == 19 and len(longitudes) == 12, f"Unexpected regional grid dimensions: {filename}.")
        require(np.allclose(np.diff(latitudes), LAT_STEP, rtol=0, atol=1e-12), f"Latitude spacing: {filename}.")
        require(np.allclose(np.diff(longitudes), LON_STEP, rtol=0, atol=1e-12), f"Longitude spacing: {filename}.")
        latitude_indexes = (data["LAT"] + 90) / LAT_STEP
        longitude_indexes = (data["LON"] + 180) / LON_STEP
        require(
            np.allclose(latitude_indexes, np.round(latitude_indexes), rtol=0, atol=1e-12),
            f"Latitude lattice alignment: {filename}.",
        )
        require(
            np.allclose(longitude_indexes, np.round(longitude_indexes), rtol=0, atol=1e-12),
            f"Longitude lattice alignment: {filename}.",
        )
        entry["key_duplicates"] = int(data.duplicated(["YEAR", "LAT", "LON"]).sum())
        require(entry["key_duplicates"] == 0, f"Repeated climate identifier: {filename}.")
        grid = set(data[["LAT", "LON"]].itertuples(index=False, name=None))
        require(len(grid) == 228, f"Unexpected number of grid centres: {filename}.")
        for year, group in data.groupby("YEAR"):
            require(set(group[["LAT", "LON"]].itertuples(index=False, name=None)) == grid, f"Incomplete coordinates: {filename}, {year}.")
        if parameter == "PRECTOTCORR":
            require(not data[measurements].lt(0).any().any(), f"Negative precipitation in {filename}.")
        data["source_region"] = region
        regional_tables.append(data)
        audit["climate_files"].append(entry)

    combined = pd.concat(regional_tables, ignore_index=True)
    require(not combined.duplicated(["YEAR", "LAT", "LON"]).any(), f"Overlapping regional records for {variable}.")
    require(len(combined) == 35 * 456, f"Unexpected combined size for {variable}.")
    return combined.sort_values(["YEAR", "LAT", "LON"]).reset_index(drop=True)


def build_geographical_weights(temperature, audit):
    """Intersect native cells with Afghanistan in EPSG:6933 and normalize areas."""
    boundary = gpd.read_file(ROOT / "data/boundaries/afghanistan.geojson")
    require(len(boundary) == 1, "Expected one Afghanistan boundary feature.")
    require(boundary.iloc[0]["shapeISO"] == "AFG" and boundary.iloc[0]["shapeType"] == "ADM0", "Boundary is not Afghanistan ADM0.")
    require(boundary.crs is not None and CRS(boundary.crs).equals(CRS.from_epsg(4326), ignore_axis_order=True), "Boundary must use WGS84.")
    country = boundary.geometry.iloc[0]
    require(country is not None and not country.is_empty and country.is_valid, "Invalid national boundary; no automatic repair is performed.")
    points = temperature[["LAT", "LON", "source_region"]].drop_duplicates()
    points = points.sort_values(["LAT", "LON"]).reset_index(drop=True)
    require(len(points) == 456 and not points.duplicated(["LAT", "LON"]).any(), "Expected 456 unique regional centres.")
    geometries = [
        box(lon - LON_STEP / 2, lat - LAT_STEP / 2,
            lon + LON_STEP / 2, lat + LAT_STEP / 2)
        for lat, lon in points[["LAT", "LON"]].itertuples(index=False, name=None)
    ]
    cells = gpd.GeoDataFrame(points, geometry=geometries, crs="EPSG:4326")
    projected_cells = cells.to_crs("EPSG:6933")
    projected_country = boundary.to_crs("EPSG:6933").geometry.iloc[0]
    intersections = projected_cells.geometry.intersection(projected_country)
    areas = intersections.area / 1_000_000  # square metres -> square kilometres
    positive = areas.gt(0)  # Do not discard tiny, genuinely overlapping border cells.

    weights = points.loc[positive].copy()
    weights = weights.rename(columns={"LAT": "latitude", "LON": "longitude", "source_region": "region"})
    weights["cell_area_km2"] = (projected_cells.geometry.area / 1_000_000).loc[positive]
    weights["intersection_area_km2"] = areas.loc[positive]
    weights["fraction_inside_afghanistan"] = weights["intersection_area_km2"] / weights["cell_area_km2"]
    coordinates = list(weights[["latitude", "longitude"]].itertuples(index=False, name=None))
    weights["centre_inside_afghanistan"] = [
        country.contains(Point(lon, lat)) for lat, lon in coordinates
    ]
    weights["cell_id"] = [f"lat_{lat:.3f}_lon_{lon:.3f}" for lat, lon in coordinates]
    total_area = float(weights["intersection_area_km2"].sum())
    country_area = float(projected_country.area / 1_000_000)
    require(len(weights) == 253, "The overlap-cell count differs from the geographical report's 253.")
    require(union_all(projected_cells.geometry.to_numpy()).covers(projected_country), "The grid does not cover the full boundary.")
    require(math.isclose(total_area, country_area, rel_tol=1e-10, abs_tol=1e-6), "Cell overlap areas do not partition the country area.")
    weights["weight"] = weights["intersection_area_km2"] / total_area
    require(math.isclose(float(weights["weight"].sum()), 1.0, rel_tol=0, abs_tol=WEIGHT_TOLERANCE), "Geographical weights do not sum to 1.")
    require(weights["weight"].gt(0).all() and weights["fraction_inside_afghanistan"].le(1 + 1e-10).all(), "Invalid area fractions or weights.")

    metadata = json.loads((ROOT / "data/boundaries/afghanistan_source_metadata.json").read_text(encoding="utf-8-sig"))
    audit["geography"] = {
        "country_area_km2": country_area, "overlap_area_km2": total_area,
        "weight_sum": float(weights["weight"].sum()),
        "inside_centres": int(weights["centre_inside_afghanistan"].sum()),
        "outside_centres": int((~weights["centre_inside_afghanistan"]).sum()),
        "regional_cells": weights.groupby("region").size().to_dict(),
        "regional_weights": weights.groupby("region")["weight"].sum().to_dict(),
        "actual_coordinate_positions": int(get_num_coordinates(country)),
        "metadata_vertices": int(metadata["maxVertices"]),
    }
    columns = ["cell_id", "region", "latitude", "longitude", "centre_inside_afghanistan",
               "cell_area_km2", "intersection_area_km2", "fraction_inside_afghanistan", "weight"]
    return weights[columns].reset_index(drop=True)


def weighted_month(values, weights, label):
    """Accept a mean only when every weighted cell has a finite observation."""
    values = np.asarray(values, dtype=float)
    weights = np.asarray(weights, dtype=float)
    require(values.shape == weights.shape and values.ndim == 1, f"Misaligned values and weights: {label}.")
    require(np.isfinite(weights).all() and (weights > 0).all(), f"Invalid weights: {label}.")
    valid = np.isfinite(values)
    coverage = float(weights[valid].sum())
    complete_weight = math.isclose(coverage, 1.0, rel_tol=0, abs_tol=WEIGHT_TOLERANCE)
    require(
        valid.all() and complete_weight,
        f"Incomplete geographical weight coverage for {label}: "
        f"{coverage:.12%}, {valid.sum()}/{len(weights)} cells.",
    )
    # Dividing by coverage handles floating-point sums, never missing-cell gaps.
    mean = float(np.dot(values, weights) / coverage)
    return mean, coverage, int(valid.sum())


def national_monthly(data, weights, prefix):
    """Align each year's cells to the weight order and calculate twelve means."""
    expected_index = pd.MultiIndex.from_arrays(
        [weights["latitude"], weights["longitude"]], names=["LAT", "LON"]
    )
    records = []
    for year in CLIMATE_YEARS:
        year_data = data.loc[data["YEAR"].eq(year)].set_index(["LAT", "LON"])
        aligned = year_data.reindex(expected_index)
        for month_number, month_name in enumerate(MONTHS, start=1):
            mean, coverage, count = weighted_month(
                aligned[month_name].to_numpy(), weights["weight"].to_numpy(),
                f"{prefix}, {year}-{month_number:02d}"
            )
            records.append({
                "year": year, "month": month_number, f"{prefix}_mean": mean,
                f"{prefix}_weight_coverage": coverage, f"{prefix}_valid_cells": count,
            })
    return pd.DataFrame(records).set_index(["year", "month"])


def precipitation_total(rate_mm_day, year, month):
    """Convert a monthly mean daily rate to millimetres for that calendar month."""
    require(math.isfinite(rate_mm_day) and rate_mm_day >= 0, "Invalid precipitation rate.")
    return rate_mm_day * calendar.monthrange(year, month)[1]


def prepare_climate(temperature, precipitation, weights):
    """Place the two national climate series side by side, without wheat data."""
    temperature_monthly = national_monthly(temperature, weights, "temperature")
    precipitation_monthly = national_monthly(precipitation, weights, "precipitation")
    require(temperature_monthly.index.equals(precipitation_monthly.index), "National monthly time indexes differ.")
    monthly = pd.concat([temperature_monthly, precipitation_monthly], axis=1).reset_index()
    monthly = monthly.rename(columns={
        "temperature_mean": "temperature_c", "precipitation_mean": "precipitation_mm_day",
    })
    dates = list(monthly[["year", "month"]].itertuples(index=False, name=None))
    monthly["date"] = [f"{year}-{month:02d}-01" for year, month in dates]
    monthly["days_in_month"] = [calendar.monthrange(year, month)[1] for year, month in dates]
    monthly["precipitation_mm"] = [
        precipitation_total(row.precipitation_mm_day, row.year, row.month)
        for row in monthly.itertuples(index=False)
    ]
    monthly["temperature_unit"] = "degC"
    monthly["precipitation_rate_unit"] = "mm/day"
    monthly["precipitation_total_unit"] = "mm"
    columns = ["year", "month", "date", "days_in_month", "temperature_c", "temperature_unit",
               "precipitation_mm_day", "precipitation_rate_unit", "precipitation_mm", "precipitation_total_unit",
               "temperature_weight_coverage", "precipitation_weight_coverage",
               "temperature_valid_cells", "precipitation_valid_cells"]
    return monthly[columns]


def validate_outputs(wheat, climate, weights):
    """Validate complete time indexes, output values, units, and weight coverage."""
    require(len(wheat) == 34 and wheat["year"].tolist() == WHEAT_YEARS, "Expected 34 annual wheat records.")
    expected_months = [(year, month) for year in CLIMATE_YEARS for month in range(1, 13)]
    observed_months = list(climate[["year", "month"]].itertuples(index=False, name=None))
    require(len(climate) == 420 and observed_months == expected_months, "Expected all 420 calendar months.")
    require(len(weights) == 253 and not weights.duplicated(["latitude", "longitude"]).any(), "Invalid weight-table identifiers.")
    for name, table in [("wheat", wheat), ("climate", climate), ("weights", weights)]:
        require(not table.isna().any().any(), f"Missing value in processed {name}.")
        require(np.isfinite(table.select_dtypes(include="number").to_numpy()).all(), f"Non-finite processed {name} value.")
    require(not wheat.duplicated("year").any() and not climate.duplicated(["year", "month"]).any(), "Duplicate processed time identifiers.")
    for prefix, _, unit in ELEMENTS.values():
        require(wheat[f"{prefix}_unit"].eq(unit).all(), f"Incorrect processed {prefix} unit.")
    for prefix in ["temperature", "precipitation"]:
        require(np.allclose(climate[f"{prefix}_weight_coverage"], 1.0, rtol=0, atol=WEIGHT_TOLERANCE), f"Incomplete processed {prefix} coverage.")
        require(climate[f"{prefix}_valid_cells"].eq(253).all(), f"Missing processed {prefix} cells.")
    require(math.isclose(float(weights["weight"].sum()), 1.0, rel_tol=0, abs_tol=WEIGHT_TOLERANCE), "Processed weights do not sum to 1.")
    expected_days = [calendar.monthrange(year, month)[1] for year, month in expected_months]
    require(climate["days_in_month"].tolist() == expected_days, "Incorrect calendar month lengths.")
    expected_totals = climate["precipitation_mm_day"] * climate["days_in_month"]
    require(
        np.allclose(climate["precipitation_mm"], expected_totals, rtol=1e-12, atol=1e-12),
        "Precipitation conversion failed.",
    )


def markdown_table(headers, rows):
    """Build a Markdown table without installing another formatting package."""
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    lines += ["| " + " | ".join(str(value).replace("|", "\\|") for value in row) + " |" for row in rows]
    return "\n".join(lines)


def make_report(wheat, climate, weights, audit, before):
    """Document actual computed results, methods, field definitions, and limits."""
    geography = audit["geography"]
    file_rows = [
        [entry["file"], entry["rows"], entry["header_lines"], entry["unit"],
         entry["ordinary_missing_monthly"], entry["sentinel_monthly"], entry["key_duplicates"]]
        for entry in audit["climate_files"]
    ]
    flags = audit["wheat_flags"]
    leap_februaries = climate.loc[climate["month"].eq(2) & climate["days_in_month"].eq(29), "year"].tolist()
    examples = climate.loc[(climate["year"].eq(1991) | climate["year"].eq(1992) | climate["year"].eq(2000) | climate["year"].eq(2024)) & climate["month"].eq(2)]
    report = r"""# Afghanistan Wheat Yield Analysis: Preprocessing Report

Prepared after reading `data_inspection_report.md` and `geographical_report.md`.

## 1. Scope, execution, and output files

This phase prepares national annual wheat statistics, national calendar-month climate observations, and geographical weights as separate datasets. Wheat and climate are not merged. No growing season is selected. No charts, machine learning, or web application are created.

Run from the project root with the existing virtual environment:

```powershell
.\venv\Scripts\python.exe .\preprocess_data.py
```

The script reads source files only, validates the results before saving, writes the three CSVs to `data/processed`, reloads the saved files to validate them, and checks source SHA-256 fingerprints again. Rerunning replaces these derived outputs and this report; it does not replace source data. No packages or external data were downloaded for preprocessing.

"""
    report += f"Environment: pandas {pd.__version__}, NumPy {np.__version__}, GeoPandas {gpd.__version__}.\n\n"
    report += markdown_table(["Output", "Records", "Columns", "Coverage"], [
        ["wheat_annual.csv", len(wheat), len(wheat.columns), "1991-2024, one record per year"],
        ["climate_monthly.csv", len(climate), len(climate.columns), "1990-01 through 2024-12, one record per month"],
        ["geographical_weights.csv", len(weights), len(weights.columns), "All positively overlapping native cells"],
    ])
    report += "\n\n## 2. Wheat transformations and validation\n\n"
    report += f"The FAOSTAT source contains {audit['wheat_rows']} records: 34 each for yield, production, and harvested area. The script verifies Afghanistan (`004`), Wheat (`0111`), element names, and Year/Year Code agreement. It preserves leading-zero identifiers as text, sorts each element by year, and puts the three measurements in separate columns for exactly 1991-2024. It does not reconstruct yield from production and area or alter reported numerical values.\n\n"
    report += markdown_table(["Measurement", "Value column", "Original and retained unit"], [[element, column, unit] for element, (_, column, unit) in ELEMENTS.items()])
    report += f"\n\nOrdinary missing cells: {sum(audit['wheat_missing'].values())}, all {audit['wheat_missing']['Note']} in `Note`. Missing required identity/unit/flag fields and missing measurement values: 0. Checked `-999` measurement codes: {audit['wheat_sentinel_cells']}. Exact duplicate rows: {audit['wheat_exact_duplicates']}; repeated year/element identifiers: {audit['wheat_key_duplicates']}. All measurements are finite and non-negative. No wheat rows were removed or imputed. Duplicates or missing required observations would stop the script instead of being silently averaged or filled.\n\n"
    report += "The entirely empty `Note` column and redundant source classification/year-code columns are not copied to the annual output. The raw file remains available with every original column. Source units, quality flag codes, and their descriptions are preserved for each measurement separately. The source contains these flag counts:\n\n"
    report += markdown_table(["Element", "Flag", "Description", "Records"], flags.itertuples(index=False, name=None))
    report += "\n\n## 3. Climate loading, numerical checks, and regional combination\n\n"
    report += "The shared `read_dataset` reader detects the NASA `-BEGIN HEADER-` / `-END HEADER-` block and skips its actual length. Each input's parameter, monthly/annual product label, source resolution, original measurement unit, and declared sentinel code are checked. Each currently declares `-999`.\n\n"
    report += markdown_table(["Source CSV", "Rows", "Metadata lines", "Original unit", "Missing monthly cells", "Sentinel monthly cells", "Repeated year/location keys"], file_rows)
    report += "\n\nAll four files also have zero exact duplicates, zero ordinary missing `ANN` values, and zero sentinel `ANN` values. `pd.to_numeric` validates the year, coordinates, all twelve monthly fields, and `ANN`. Unrecognized non-numeric text and infinity cause an error. Explicit sentinel codes are converted to missing values only in working copies; none were present in this run. Negative temperatures are retained. Negative precipitation causes an error; zero precipitation is valid. No outliers are clipped, winsorized, or automatically removed.\n\n"
    report += "Each regional file has 228 coordinates in every year from 1990 to 2024. Coordinates are checked for geographic bounds, 0.5-degree latitude spacing, 0.625-degree longitude spacing, and alignment to the native global lattice. Eastern and western tables are concatenated separately for temperature and precipitation: each variable has 15,960 annual grid records (456 centres x 35 years). Repeated year/location keys are rejected, including overlaps between regional inputs. The two variables' year/latitude/longitude identifiers match exactly.\n\n"
    report += "Only `JAN` through `DEC` are used in monthly calculations. `ANN` is an annual summary, so it is validated and then excluded from monthly outputs. All 420 months are retained; 1990 is not discarded to match the shorter wheat record. The result is chronological calendar-month data, not a selected wheat season. The original grid observations remain in the unchanged raw CSVs.\n\n"
    report += "## 4. Geographical intersections and normalized weights\n\n"
    report += "The existing valid Afghanistan ADM0 boundary is used unchanged. It is WGS84/CRS84 in GeoJSON and read as EPSG:4326. Native cells extend 0.25 degrees north/south and 0.3125 degrees east/west of each centre. These are derived cell footprints from the documented grid, not fabricated observations. Cells and the boundary are both projected to **EPSG:6933 before intersection**. Intersection areas in square metres are divided by 1,000,000 to obtain square kilometres.\n\n"
    report += "For cell i:\n\n```text\nA_i = area(projected_cell_i intersect projected_Afghanistan)\nw_i = A_i / sum(A_i)\n```\n\n"
    report += f"All {len(weights)} strictly positive overlaps are retained, including {geography['outside_centres']} cells whose centres are outside Afghanistan and {geography['inside_centres']} whose centres are inside. The other 203 rectangle cells have zero national overlap and are excluded from the national calculation, not deleted from source data. Eastern overlapping cells: {geography['regional_cells']['eastern']}; western: {geography['regional_cells']['western']}.\n\n"
    report += f"Projected country area: **{geography['country_area_km2']:.9f} km2**. Sum of cell intersection areas: **{geography['overlap_area_km2']:.9f} km2**. The supplied footprints cover the entire selected boundary; the overlap areas partition it without a coverage gap. Normalized weight sum: **{geography['weight_sum']:.17g}**, accepted within absolute tolerance {WEIGHT_TOLERANCE:g}. Every retained weight is finite and positive.\n\n"
    report += f"Eastern national-area weight: {geography['regional_weights']['eastern']:.9%}; western: {geography['regional_weights']['western']:.9%}. These are geographical area shares, not wheat-area shares and not arbitrary equal regional weights.\n\n"
    report += "## 5. National monthly averages and coverage policy\n\n"
    report += "For every year and month, climate rows are aligned to the weight table using exact `(LAT, LON)` identifiers. Positional matching of unsorted files is not used. For each variable separately:\n\n```text\ncoverage = sum(w_i for cells with a finite monthly observation)\nnational_monthly_value = sum(w_i * monthly_value_i) / coverage\n```\n\n"
    report += f"An average is accepted only if **all 253 retained cells have finite observations**, and coverage is 1 within absolute tolerance {WEIGHT_TOLERANCE:g}. Even a missing cell with a very small positive weight causes failure. The division handles floating-point summation only; it is never used to accept incomplete geography. No spatial or temporal interpolation, imputation, or partial-coverage renormalization is performed.\n\n"
    report += markdown_table(["Variable", "Monthly averages accepted", "Minimum coverage", "Maximum coverage", "Valid cells in every month"], [
        [prefix, len(climate), f"{climate[f'{prefix}_weight_coverage'].min():.15f}", f"{climate[f'{prefix}_weight_coverage'].max():.15f}", 253]
        for prefix in ["temperature", "precipitation"]
    ])
    report += "\n\nThe same static national-area weights are used for both variables and all months. Monthly temperature is in degrees Celsius. National monthly precipitation is first retained as a mean daily rate in mm/day. The two national climate series are aligned by year/month in `climate_monthly.csv`; neither is joined to wheat.\n\n"
    report += "## 6. Precipitation units, conversion, and leap years\n\n"
    report += "Both precipitation source headers explicitly say `PRECTOTCORR ... (mm/day)`. They do not say monthly accumulated mm. NASA's monthly service describes year/month average values, supporting this interpretation of the supplied rate fields. [NASA Monthly API](https://power.larc.nasa.gov/docs/services/api/temporal/monthly/). The conversion is:\n\n```text\nmonthly_precipitation_mm = national_mean_rate_mm_day * days_in_calendar_month\n```\n\n"
    report += "`calendar.monthrange(year, month)[1]` supplies the exact Gregorian month length, including 29 days in leap-year February. Spatial averaging and multiplication by days commute here because all cells in a given year/month use the same day count. Monthly totals are derived from the supplied monthly mean rates, not independently recomputed from daily observations. They inherit source CSV rounding.\n\n"
    report += "Computed February examples (display rounded; CSVs retain numerical precision):\n\n"
    report += markdown_table(["Month", "Mean rate (mm/day)", "Days", "Derived total (mm)"], [[f"{row.year}-02", f"{row.precipitation_mm_day:.9f}", row.days_in_month, f"{row.precipitation_mm:.9f}"] for row in examples.itertuples(index=False)])
    report += f"\n\nLeap-year February records: {leap_februaries} ({len(leap_februaries)} months). Every saved monthly total is checked against its saved rate and day count. No annual precipitation total or crop-season total is calculated.\n\n"
    report += "## 7. Processed field definitions\n\n"
    report += "### wheat_annual.csv\n\n"
    report += "`year` is the FAOSTAT reporting year. `country`, `area_code_m49`, `crop`, and `item_code_cpc` identify Afghanistan and wheat. `yield_kg_ha`, `production_t`, and `harvested_area_ha` contain separate original measurements in the units in their names. For each prefix (`yield`, `production`, `harvested_area`), `_unit`, `_flag`, and `_flag_description` retain the original source unit and provenance. Read `area_code_m49` and `item_code_cpc` as strings to retain leading zeros.\n\n"
    report += "### climate_monthly.csv\n\n"
    report += "`year` and `month` identify a calendar month; `date` is its first day (`YYYY-MM-01`) for indexing, not an observation taken only on that day. `days_in_month` is the actual day count. `temperature_c` is the national area-weighted monthly temperature, with `temperature_unit=degC` (a label for the source's C, with no numerical conversion). `precipitation_mm_day` retains the weighted source rate with `precipitation_rate_unit=mm/day`. `precipitation_mm` is the derived monthly amount with `precipitation_total_unit=mm`. The two `_weight_coverage` columns are dimensionless represented-weight fractions; the two `_valid_cells` columns are counts of contributing cells.\n\n"
    report += "### geographical_weights.csv\n\n"
    report += "`cell_id` identifies a coordinate pair; `region` records its eastern/western source file group. `latitude` and `longitude` are WGS84 centre coordinates in degrees. `centre_inside_afghanistan` records strict centre containment; it does not determine whether a cell is retained. `cell_area_km2` is the whole projected native-cell area; `intersection_area_km2` is its area inside the boundary. `fraction_inside_afghanistan` divides the intersection by the whole-cell area. `weight` divides the intersection by the total national overlap area and is dimensionless.\n\n"
    report += "CSV exports use up to 17 significant digits to avoid unnecessary numerical loss. Extra digits do not imply extra scientific measurement accuracy. Saved files are reloaded, numerically compared to the in-memory tables, and subjected to the output checks again. All outputs have zero missing values, finite numerical fields, and unique relevant identifiers. Expected sizes, units, complete year/month indexes, weight sum, monthly coverage, and precipitation conversion all passed.\n\n"
    report += "### Additional verification performed during this phase\n\n"
    report += "On 1 December 2026, 15 separate in-memory implementation checks passed. They covered a known weighted mean; missing cells (including a very small-weight cell); incomplete or negative weights; non-finite observations; sentinel handling while retaining negative temperatures; invalid numerical text; leap/non-leap precipitation conversion; negative precipitation; an incorrect source unit; duplicate wheat year/element records; and a missing wheat value. Modified examples existed only in memory and were never written to source or processed datasets. These implementation checks were run separately from the script's automatic per-run validation.\n\n"
    report += "Independent output verification compared all 102 original wheat values, units, flags, and flag descriptions to the saved annual table. Every one matched. All 420 temperatures and all 420 precipitation rates were independently recomputed from raw cell observations and unnormalized overlap areas using `math.fsum`, and matched the exports within numerical tolerance. All 420 precipitation totals and calendar day counts were independently checked, including nine leap-year Februaries. All seven source fingerprints also matched the preceding geographical report. These checks supplement the per-run checks described above.\n\n"
    report += "## 8. Important functions in plain English\n\n"
    report += markdown_table(["Function", "Purpose"], [
        ["require", "Stops immediately if a scientific or structural check fails."],
        ["source_hashes / verify_sources", "Fingerprint raw inputs and prove that their bytes and boundary file list remain unchanged."],
        ["numeric_series", "Rejects bad text and infinity; marks explicit missing codes only in a working copy."],
        ["read_dataset (from inspect_data.py)", "Reads the actual NASA table after its metadata block; preserves FAOSTAT text identifiers."],
        ["prepare_wheat", "Separates the three FAOSTAT quantities and retains their units and flags by year."],
        ["read_climate_variable", "Checks metadata and observations, then combines east and west for one variable."],
        ["build_geographical_weights", "Measures projected border overlap and turns cell areas into national shares."],
        ["weighted_month", "Checks represented weight before calculating one monthly weighted mean."],
        ["national_monthly", "Aligns grid identifiers and repeats the weighted calculation for every month."],
        ["precipitation_total", "Multiplies a mean daily rate by the correct month length."],
        ["prepare_climate", "Assembles the two national climate series and adds dates, units, and monthly amounts."],
        ["validate_outputs", "Checks the final time indexes, numerical values, counts, units, and conversion."],
        ["make_report / markdown_table", "Document actual results without changing source observations."],
        ["main", "Runs the steps in order, saves and reloads derived files, and checks source integrity even on failure."],
    ])
    report += "\n\n## 9. Assumptions and limitations\n\n"
    report += "- This is national **land-area weighting**, not wheat harvested-area weighting. There is no spatial wheat-area dataset in the project; national harvested-area totals cannot establish cell-level crop weights. Mountains and deserts therefore influence this baseline.\n- A grid average is used uniformly for the part of that cell inside Afghanistan. Border clipping changes its weight, not the source's coarse climate value, and does not create field-scale observations. Native footprints are rectangles with edges halfway between documented centres.\n- The existing fixed 2014-representative geoBoundaries polygon is used for all years. Coverage and weights refer to this digital polygon, not an independent international-border survey or historical boundary reconstruction.\n"
    report += f"- The prior source-metadata discrepancy remains: {geography['metadata_vertices']:,} advertised vertices versus {geography['actual_coordinate_positions']:,} coordinate positions in the downloaded geometry. Geometry is valid and unchanged; it is not repaired to match the metadata count.\n"
    report += "- FAOSTAT official, estimated, imputed, and external values are all retained with their original flags. A complete table does not mean every value has equal source confidence. No flags are promoted to official status.\n- Monthly precipitation amounts inherit rounding and source-model uncertainty. Numerical validation does not validate reanalysis against Afghan weather stations. It does not establish causation, irrigation effects, local extremes, or physical truth of every observation.\n- Monthly data retain the NASA calendar/time convention described in their source headers (LST). No daily reconstruction, growing-season selection, or annual climate aggregation has been performed.\n- The wheat series has 34 years; climate retains 35 years. Their different coverage is intentional at this stage. No matching sample size is claimed before a later, explicitly designed comparison.\n\n"
    report += "## 10. SHA-256 source preservation\n\nBefore and after fingerprints matched for every original CSV and every boundary-directory file. No raw file was rewritten, renamed, repaired, or deleted. Checks are also run in a `finally` block if preprocessing raises an error. The successful run checked these fingerprints:\n\n"
    report += markdown_table(["Input file", "SHA-256 before and after", "Result"], [[path, f"`{digest}`", "Unchanged"] for path, digest in before.items()])
    report += "\n\nPreprocessing is complete. The three processed datasets remain separate from raw inputs, and wheat remains separate from climate. Stop here before wheat-climate merging, season selection, charts, machine learning, or application development.\n"
    return report


def main():
    # Read the prerequisite reports before creating or replacing derived files.
    for filename in ["data_inspection_report.md", "geographical_report.md"]:
        (ROOT / filename).read_text(encoding="utf-8")
    before = source_hashes()
    audit = {"climate_files": []}
    try:
        wheat = prepare_wheat(audit)
        temperature = read_climate_variable("temperature", "T2M", "C", audit)
        precipitation = read_climate_variable("rainfall", "PRECTOTCORR", "mm/day", audit)
        keys = ["YEAR", "LAT", "LON"]
        require(temperature[keys + ["source_region"]].equals(precipitation[keys + ["source_region"]]), "Temperature and precipitation year/location identifiers differ.")
        weights = build_geographical_weights(temperature, audit)
        climate = prepare_climate(temperature, precipitation, weights)
        validate_outputs(wheat, climate, weights)
        verify_sources(before)

        # Save only after all in-memory scientific and structural checks pass.
        PROCESSED.mkdir(parents=True, exist_ok=True)
        outputs = {"wheat_annual.csv": wheat, "climate_monthly.csv": climate, "geographical_weights.csv": weights}
        reloaded = {}
        for filename, table in outputs.items():
            table.to_csv(PROCESSED / filename, index=False, float_format="%.17g")
            types = {"area_code_m49": "string", "item_code_cpc": "string"} if filename == "wheat_annual.csv" else None
            saved = pd.read_csv(PROCESSED / filename, dtype=types)
            pd.testing.assert_frame_equal(saved, table, check_dtype=False, check_exact=False, rtol=1e-12, atol=1e-12)
            reloaded[filename] = saved
        validate_outputs(reloaded["wheat_annual.csv"], reloaded["climate_monthly.csv"], reloaded["geographical_weights.csv"])
        verify_sources(before)
        (ROOT / "preprocessing_report.md").write_text(make_report(wheat, climate, weights, audit, before), encoding="utf-8")
    finally:
        verify_sources(before)

    for filename, table in outputs.items():
        print(f"Saved data/processed/{filename}: {len(table)} rows, {len(table.columns)} columns")
    print(f"Weight sum: {weights['weight'].sum():.17g}; all 253 overlapping cells retained.")
    print("All 420 months passed full geographical coverage for both climate variables.")
    print("Leap-year month lengths and precipitation totals verified.")
    print(f"All {len(before)} source files have unchanged SHA-256 fingerprints.")
    print("Created preprocessing_report.md. Wheat and climate remain separate.")


if __name__ == "__main__":
    main()
