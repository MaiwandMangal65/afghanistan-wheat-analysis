"""Inspect the five original CSV files without changing or combining them."""

from pathlib import Path

import pandas as pd


# Find data relative to this script, even when run from another directory.
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_FILES = [
    "wheat_yield.csv",
    "eastern_temperature.csv",
    "western_temperature.csv",
    "eastern_rainfall.csv",
    "western_rainfall.csv",
]


def read_dataset(path):
    """Read NASA metadata separately so pandas reads the real column header."""
    metadata = []

    # utf-8-sig also handles a possible invisible marker at the file's start.
    with path.open("r", encoding="utf-8-sig") as source:
        first_line = source.readline().strip()
        if first_line == "-BEGIN HEADER-":
            metadata.append(first_line)
            for line in source:
                metadata.append(line.strip())
                if line.strip() == "-END HEADER-":
                    break
            else:
                raise ValueError(f"NASA metadata has no end marker: {path.name}")

    # Keep FAOSTAT identifiers as text so leading zeros are not lost.
    code_types = None
    if not metadata:
        code_types = {
            "Domain Code": "string",
            "Area Code (M49)": "string",
            "Item Code (CPC)": "string",
            "Element Code": "string",
        }

    # Skip only the detected metadata lines, not a fixed number of lines.
    # Leave -999 unchanged so we can count it separately from ordinary nulls.
    data = pd.read_csv(
        path,
        skiprows=len(metadata),
        encoding="utf-8-sig",
        dtype=code_types,
    )
    return data, metadata


def inspect_dataset(path):
    """Print structure, data quality, time coverage, units, and location."""
    data, metadata = read_dataset(path)
    print("\n" + "=" * 80)
    print(f"DATASET: {path.name}")
    print("=" * 80)

    if metadata:
        print(f"\nNASA metadata ({len(metadata)} lines skipped when reading the table):")
        print("\n".join(metadata))

    # 1-4. Show the table's size, names, example rows, and pandas data types.
    print(f"\nRows: {data.shape[0]:,} | Columns: {data.shape[1]}")
    print("Column names:", data.columns.tolist())
    print("\nFirst five rows:")
    print(data.head(5).to_string(index=False))
    print("\nData types (as read by pandas):")
    print(data.dtypes.to_string())

    # 5. Ordinary nulls and numeric missing-data codes are different checks.
    # pandas recognizes empty cells and standard markers such as NaN and N/A.
    missing_counts = data.isna().sum()
    print("\nOrdinary missing values per column (excluding numeric sentinel codes):")
    print(missing_counts.to_string())
    print("Total ordinary missing cells:", int(missing_counts.sum()))

    # Always check -999; also include a different code if NASA declares one.
    missing_codes = {-999.0}
    for line in metadata:
        if line.startswith("The value for missing source data"):
            missing_codes.add(float(line.rsplit(":", 1)[1].strip()))

    for code in sorted(missing_codes):
        code_counts = {}
        for column in data.columns:
            # Convert a temporary Series only; do not change the loaded table.
            numeric_values = pd.to_numeric(data[column], errors="coerce")
            code_counts[column] = int(numeric_values.eq(code).sum())
        print(f"\nSpecial missing-value code {code:g}, counts per column:")
        print(pd.Series(code_counts).to_string())
        print(f"Total cells containing {code:g}:", sum(code_counts.values()))

    print("\nExact duplicate rows (extra copies after the first):", int(data.duplicated().sum()))

    # Repeated years are expected: climate has grid cells; FAOSTAT has elements.
    if metadata:
        record_key = ["PARAMETER", "YEAR", "LAT", "LON"]
    else:
        record_key = ["Area", "Item", "Element", "Year"]
    print("Record identifier columns:", record_key)
    print("Repeated identifiers (extra rows):", int(data.duplicated(subset=record_key).sum()))

    # 6. Check the years in the actual table rather than only trusting metadata.
    year_column = "YEAR" if "YEAR" in data.columns else "Year"
    years = pd.to_numeric(data[year_column], errors="coerce")
    valid_years = years.dropna()
    print("\nMissing or non-numeric year entries:", int(years.isna().sum()))
    if valid_years.empty:
        print("Year range: unavailable")
    else:
        first_year = int(valid_years.min())
        last_year = int(valid_years.max())
        expected_years = set(range(first_year, last_year + 1))
        missing_years = sorted(expected_years - set(valid_years))
        print(f"Year range: {first_year}-{last_year}")
        print("Number of distinct years:", valid_years.nunique())
        print("Years absent from this range:", missing_years)

    # 7-8. Report source units and geography without calculating new values.
    if metadata:
        print("\nParameter descriptions and units from NASA metadata:")
        parameters_started = False
        for line in metadata:
            if line == "Parameter(s):":
                parameters_started = True
            elif parameters_started and line != "-END HEADER-":
                print(line)

        print("\nLatitude and longitude are in geographic degrees:")
        for column in ["LAT", "LON"]:
            coordinates = pd.to_numeric(data[column], errors="coerce")
            print(
                f"{column}: {coordinates.min():g} to {coordinates.max():g}; "
                f"{coordinates.nunique()} distinct values"
            )
        print("Distinct LAT/LON pairs:", len(data[["LAT", "LON"]].drop_duplicates()))
        print("One row represents a parameter, year, and grid coordinate pair.")
        print("JAN-DEC are monthly values; ANN is the annual value.")
        if "PRECTOTCORR" in data["PARAMETER"].values:
            print("Precipitation reported in mm/day is a rate, not a total in mm.")
        print("Coordinate bounds describe the downloaded grid, not a country boundary.")
    else:
        print("\nMeasurement units and record counts by FAOSTAT element:")
        unit_summary = data.groupby(["Element", "Unit"]).size().reset_index(name="Rows")
        print(unit_summary.to_string(index=False))
        print("Units: ha = hectares; kg/ha = kilograms per hectare; t = tonnes.")
        print("Geographical areas:", data["Area"].dropna().unique().tolist())
        print("No latitude/longitude columns are present; these are national records.")
        print("\nSource quality flags (retain these for later scientific interpretation):")
        print(data[["Flag", "Flag Description"]].drop_duplicates().to_string(index=False))


def main():
    """Inspect each dataset independently; write no files."""
    print("Afghanistan Wheat Yield Analysis - Scientific Data Inspection")
    print("Read-only inspection: no cleaning, merging, charts, or model training.")
    for filename in DATA_FILES:
        inspect_dataset(PROJECT_ROOT / "data" / filename)


if __name__ == "__main__":
    main()
