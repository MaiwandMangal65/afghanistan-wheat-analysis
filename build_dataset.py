r"""Build seasonal climate features and merge them with annual wheat records.

Run with: .\venv\Scripts\python.exe .\build_dataset.py
Only climate_seasonal.csv, final_dataset.csv, and dataset_merging_report.md
are written. The ten existing data files are protected by SHA-256 checks.
"""

import calendar
import csv
import hashlib
from decimal import Decimal, localcontext
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
PROCESSED = ROOT / "data/processed"
YEARS = list(range(1991, 2025))
WHEAT_PATH = PROCESSED / "wheat_annual.csv"
CLIMATE_PATH = PROCESSED / "climate_monthly.csv"
CHECK_YEARS = [1991, 2000, 2024]
CHECK_TOLERANCE = 1e-10

# Endpoints include the full month. Offsets are relative to the harvest year.
WINDOWS = {
    "winter": {"role": "Primary", "offset": -1, "start": 10, "end": 6, "months": 9},
    "calendar": {"role": "Calendar baseline", "offset": 0, "start": 1, "end": 12, "months": 12},
    "spring": {"role": "Secondary spring", "offset": 0, "start": 3, "end": 9, "months": 7},
    "extended_winter": {"role": "Winter sensitivity", "offset": -1, "start": 9, "end": 7, "months": 11},
}
FEATURES = [f"{window}_{suffix}" for window in WINDOWS for suffix in ["precip_mm", "temp_c"]]
PROTECTED_FILES = [
    "data/wheat_yield.csv",
    "data/eastern_temperature.csv", "data/western_temperature.csv",
    "data/eastern_rainfall.csv", "data/western_rainfall.csv",
    "data/boundaries/afghanistan.geojson",
    "data/boundaries/afghanistan_source_metadata.json",
    "data/processed/wheat_annual.csv",
    "data/processed/climate_monthly.csv",
    "data/processed/geographical_weights.csv",
]


def require(condition, message):
    """Stop on a failed check instead of silently filling or dropping records."""
    if not condition:
        raise ValueError(message)


def input_hashes():
    """Fingerprint the ten original inputs; new outputs are deliberately excluded."""
    return {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        for name in PROTECTED_FILES
    }


def verify_inputs(before):
    """Make sure that none of the protected input bytes changed."""
    require(input_hashes() == before, "A protected input file changed during Phase 7.")


def finite_numbers(series, label):
    """Check numeric text and reject missing values and positive/negative infinity."""
    try:
        numbers = pd.to_numeric(series, errors="raise")
    except (ValueError, TypeError) as error:
        raise ValueError(f"Non-numeric value in {label}.") from error
    require(np.isfinite(numbers.to_numpy(dtype=float)).all(), f"Missing or infinite value in {label}.")
    return numbers


def validate_monthly(climate):
    """Validate the complete monthly index, original units, days, and coverage."""
    numeric_columns = [
        "year", "month", "days_in_month", "temperature_c",
        "precipitation_mm_day", "precipitation_mm",
        "temperature_weight_coverage", "precipitation_weight_coverage",
        "temperature_valid_cells", "precipitation_valid_cells",
    ]
    units = {
        "temperature_unit": "degC", "precipitation_rate_unit": "mm/day",
        "precipitation_total_unit": "mm",
    }
    required = numeric_columns + list(units) + ["date"]
    require(set(required).issubset(climate.columns), "Required monthly columns are missing.")
    require(not climate.isna().any().any(), "Missing value in monthly climate input.")
    for column in numeric_columns:
        climate[column] = finite_numbers(climate[column], f"monthly {column}")
    for column in ["year", "month", "days_in_month"]:
        require(climate[column].mod(1).eq(0).all(), f"Fractional monthly {column}.")
        climate[column] = climate[column].astype(int)
    require(not climate.duplicated(["year", "month"]).any(), "Duplicate monthly year/month key.")
    for column, expected in units.items():
        require(climate[column].eq(expected).all(), f"Unexpected monthly unit in {column}.")

    expected_dates = pd.date_range("1990-01-01", "2024-12-01", freq="MS")
    ordered = climate.sort_values(["year", "month"]).reset_index(drop=True)
    expected_keys = [(date.year, date.month) for date in expected_dates]
    actual_keys = list(ordered[["year", "month"]].itertuples(index=False, name=None))
    require(len(ordered) == 420 and actual_keys == expected_keys, "Climate must contain all 420 months in 1990-2024.")
    require(ordered["date"].tolist() == expected_dates.strftime("%Y-%m-%d").tolist(), "Monthly date labels disagree with year/month.")
    expected_days = [calendar.monthrange(year, month)[1] for year, month in actual_keys]
    require(ordered["days_in_month"].tolist() == expected_days, "Incorrect month lengths, including leap years.")
    require(ordered["precipitation_mm"].ge(0).all(), "Negative monthly precipitation amount.")
    require(ordered["precipitation_mm_day"].ge(0).all(), "Negative source precipitation rate.")
    require(not ordered["temperature_c"].eq(-999).any(), "Missing-data sentinel in monthly temperature.")
    for prefix in ["temperature", "precipitation"]:
        require(
            np.allclose(ordered[f"{prefix}_weight_coverage"], 1, rtol=0, atol=1e-10),
            f"Incomplete monthly geographical coverage for {prefix}.",
        )
        require(ordered[f"{prefix}_valid_cells"].eq(253).all(), f"Incomplete contributing-cell count for {prefix}.")
    return ordered


def read_inputs():
    """Keep wheat cell text unchanged and validate measurements in temporary Series."""
    # CSV has no inherent column types. Text reading preserves original numbers,
    # unit labels, flag descriptions, and identifiers such as 004 and 0111.
    original_wheat = pd.read_csv(WHEAT_PATH, dtype="string", keep_default_na=False)
    needed = {"year", "country", "crop", "area_code_m49", "item_code_cpc"}
    for prefix, value_column in [
        ("yield", "yield_kg_ha"), ("production", "production_t"),
        ("harvested_area", "harvested_area_ha"),
    ]:
        needed.update([value_column, f"{prefix}_unit", f"{prefix}_flag", f"{prefix}_flag_description"])
    require(needed.issubset(original_wheat.columns), "Required wheat columns are missing.")
    for column in original_wheat:
        require(original_wheat[column].str.strip().ne("").all(), f"Blank wheat field: {column}.")
    wheat = original_wheat.copy()
    years = finite_numbers(wheat["year"], "wheat year")
    require(years.mod(1).eq(0).all(), "Wheat years must be integers.")
    wheat["year"] = years.astype(int)
    wheat = wheat.sort_values("year").reset_index(drop=True)
    require(wheat["year"].tolist() == YEARS, "Expected exactly one wheat record for every year 1991-2024.")
    for column in ["yield_kg_ha", "production_t", "harvested_area_ha"]:
        values = finite_numbers(wheat[column], column)
        require(values.ge(0).all(), f"Negative wheat measurement: {column}.")
    for column, unit in {"yield_unit": "kg/ha", "production_unit": "t", "harvested_area_unit": "ha"}.items():
        require(wheat[column].eq(unit).all(), f"Unexpected wheat unit: {column}.")
    require(wheat["country"].eq("Afghanistan").all() and wheat["crop"].eq("Wheat").all(), "Unexpected wheat country or crop.")
    climate = validate_monthly(pd.read_csv(CLIMATE_PATH))
    return original_wheat, wheat, climate


def window_keys(harvest_year, window):
    """List exact calendar months for one inclusive harvest-year window."""
    first = f"{harvest_year + window['offset']}-{window['start']:02d}-01"
    last = f"{harvest_year}-{window['end']:02d}-01"
    dates = pd.date_range(first, last, freq="MS")
    return [(date.year, date.month) for date in dates]


def build_seasonal(climate):
    """Sum existing monthly mm and average temperature with calendar-day weights."""
    by_month = climate.set_index(["year", "month"])
    records = []
    checks = []
    for year in YEARS:
        record = {"year": year}
        for name, window in WINDOWS.items():
            keys = window_keys(year, window)
            require(len(keys) == window["months"], f"Wrong month count for {year} {name}.")
            missing = [key for key in keys if key not in by_month.index]
            require(not missing, f"Missing required months for {year} {name}: {missing}")
            selected = by_month.loc[keys]
            require(len(selected) == window["months"], f"Repeated or missing months for {year} {name}.")
            days = selected["days_in_month"]
            # Precipitation is already a monthly amount. Do not convert it again.
            record[f"{name}_precip_mm"] = float(selected["precipitation_mm"].sum())
            record[f"{name}_temp_c"] = float(
                (selected["temperature_c"] * days).sum() / days.sum()
            )
            checks.append({
                "year": year, "window": name, "months": len(selected),
                "days": int(days.sum()), "first": selected.index[0], "last": selected.index[-1],
            })
        records.append(record)
    return pd.DataFrame(records, columns=["year"] + FEATURES), checks


def merge_with_wheat(wheat, seasonal):
    """Require one matching climate row and one wheat row for each harvest year."""
    require(set(wheat.columns).intersection(seasonal.columns) == {"year"}, "Unexpected overlapping column names.")
    # Outer merge exposes unmatched keys on either side; none may be accepted.
    final = wheat.merge(seasonal, on="year", how="outer", validate="one_to_one", indicator=True, sort=True)
    require(final["_merge"].eq("both").all(), "Some harvest years are unmatched in the merge.")
    return final.drop(columns="_merge")


def validate_outputs(seasonal, final, wheat):
    """Check complete years, finite features, non-negative totals, and wheat identity."""
    require(seasonal.columns.tolist() == ["year"] + FEATURES, "Unexpected seasonal columns.")
    require(final.columns.tolist() == wheat.columns.tolist() + FEATURES, "Unexpected final columns.")
    for name, data in [("seasonal", seasonal), ("final", final)]:
        require(len(data) == 34 and data["year"].tolist() == YEARS, f"Wrong years or row count in {name}.")
        require(not data["year"].duplicated().any(), f"Duplicate harvest year in {name}.")
        require(not data.isna().any().any(), f"Missing value in {name}.")
        require(np.isfinite(data[FEATURES].to_numpy(dtype=float)).all(), f"Infinite climate feature in {name}.")
        for column in [f"{window}_precip_mm" for window in WINDOWS]:
            require(data[column].ge(0).all(), f"Negative total in {name}: {column}.")
    # Exact text equality protects all original wheat values, not just flag counts.
    pd.testing.assert_frame_equal(final[wheat.columns], wheat, check_exact=True)
    pd.testing.assert_frame_equal(final[["year"] + FEATURES], seasonal, check_exact=True)


def independent_checks(seasonal):
    """Recalculate 1991, 2000, and 2024 using CSV text, Decimal, and explicit months.

    This does not call window_keys or reuse the pandas summation. Month lengths
    come independently from calendar.monthrange, not the input's day column.
    """
    with CLIMATE_PATH.open(encoding="utf-8", newline="") as source:
        monthly = {(int(row["year"]), int(row["month"])): row for row in csv.DictReader(source)}
    results = []
    for year in CHECK_YEARS:
        explicit_months = {
            "winter": [(year - 1, month) for month in [10, 11, 12]] + [(year, month) for month in range(1, 7)],
            "calendar": [(year, month) for month in range(1, 13)],
            "spring": [(year, month) for month in range(3, 10)],
            "extended_winter": [(year - 1, month) for month in range(9, 13)] + [(year, month) for month in range(1, 8)],
        }
        actual = seasonal.set_index("year").loc[year]
        for name, keys in explicit_months.items():
            with localcontext() as context:
                context.prec = 40
                precip = sum(Decimal(monthly[key]["precipitation_mm"]) for key in keys)
                total_days = sum(calendar.monthrange(*key)[1] for key in keys)
                temperature = sum(
                    Decimal(monthly[key]["temperature_c"]) * calendar.monthrange(*key)[1]
                    for key in keys
                ) / total_days
            actual_p = float(actual[f"{name}_precip_mm"])
            actual_t = float(actual[f"{name}_temp_c"])
            p_error = abs(actual_p - float(precip))
            t_error = abs(actual_t - float(temperature))
            require(p_error <= CHECK_TOLERANCE and t_error <= CHECK_TOLERANCE,
                    f"Independent calculation failed for {year} {name}.")
            results.append({
                "year": year, "window": name, "months": len(keys), "days": total_days,
                "precip_mm": actual_p, "reference_precip_mm": float(precip),
                "temp_c": actual_t, "reference_temp_c": float(temperature),
                "precip_error": p_error, "temp_error": t_error,
            })
    return results


def markdown_table(headers, rows):
    """Format a table without an extra dependency."""
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(str(value).replace("|", "\\|") for value in row) + " |")
    return "\n".join(lines)


def make_report(wheat, seasonal, final, checks, reference, before):
    """Describe actual results, calculations, preserved fields, and limitations."""
    report = r"""# Afghanistan Wheat Yield Analysis: Feature Engineering and Merging Report

## 1. Phase 7 outcome and execution

`growing_season_report.md` and `preprocessing_report.md` were read before implementation. This phase implements only the four requested windows and a validated harvest-year merge. No additional season was selected from yield correlations. No charts, correlations, statistical models, machine learning, or web application were created.

Run using the existing virtual environment:

```powershell
.\venv\Scripts\python.exe .\build_dataset.py
```

`build_dataset.py` reads the existing annual wheat and monthly climate tables. It does not rerun preprocessing, repeat geographical weighting, or reconvert precipitation units. All protected sources are read-only. Rerunning replaces only the two Phase 7 CSVs and this report.

"""
    report += f"Environment: pandas {pd.__version__}; NumPy {np.__version__}.\n\n"
    report += markdown_table(["Output", "Rows", "Columns", "Meaning"], [
        ["data/processed/climate_seasonal.csv", len(seasonal), len(seasonal.columns), "Harvest year plus eight climate features"],
        ["data/processed/final_dataset.csv", len(final), len(final.columns), "All original wheat fields plus eight climate features"],
    ])
    report += "\n\n## 2. Exact windows and year-matching logic\n\nAll endpoints include the whole month. `year` continues to mean wheat harvest year Y. Wheat years are not shifted. The winter windows select their previous-autumn months explicitly, using Y-1. Calendar and spring windows stay in Y.\n\n"
    report += markdown_table(["Prefix", "Role", "Months selected for harvest Y", "Required months", "Features and units"], [
        ["winter", "Primary", "Oct-Dec Y-1 and Jan-Jun Y", 9, "winter_precip_mm (mm), winter_temp_c (degC)"],
        ["calendar", "Baseline", "Jan-Dec Y", 12, "calendar_precip_mm (mm), calendar_temp_c (degC)"],
        ["spring", "Secondary comparison", "Mar-Sep Y", 7, "spring_precip_mm (mm), spring_temp_c (degC)"],
        ["extended_winter", "Sensitivity comparison", "Sep-Dec Y-1 and Jan-Jul Y", 11, "extended_winter_precip_mm (mm), extended_winter_temp_c (degC)"],
    ])
    report += "\n\nFor harvest 1991, winter uses October 1990-June 1991 and extended winter uses September 1990-July 1991. For harvest 2024, those windows use October 2023-June 2024 and September 2023-July 2024. Autumn 2024 is not used for the 2024 winter features; it belongs to a later harvest under this convention. It is included in the 2024 calendar baseline. Preserving 1990 climate therefore supports the first required harvest year without requiring a 1990 wheat observation.\n\n"
    report += "## 3. Scientific calculations\n\nFor each year and window, the code first lists the exact required `(calendar year, month)` keys and checks that each is present once. It then calculates:\n\n```text\nseasonal_precip_mm = sum(existing monthly precipitation_mm)\nseasonal_temp_c = sum(monthly temperature_c * days_in_month) / sum(days_in_month)\n```\n\n"
    report += "The precipitation column already contains monthly amounts in mm. The original mm/day rate is not summed or multiplied by days again. Temperature is averaged, not summed: longer months contribute more days than shorter months. The saved day counts are checked against Python's Gregorian `calendar.monthrange`, so February 2000 and February 2024 contribute 29 days. No geographical weights, crop-area weights, or new rainfall conversions are applied in this phase.\n\n"
    report += "The totals describe national average precipitation depth over each time window, not a volume of water. The mean temperature retains degrees Celsius. Negative temperatures are valid; precipitation amounts and totals must be non-negative. No missing data are filled or silently skipped.\n\n"
    report += "## 4. Dataset structure and preservation of wheat fields\n\n"
    report += f"`climate_seasonal.csv` has {len(seasonal)} rows and {len(seasonal.columns)} columns: `year` followed by these features in role order:\n\n"
    report += "\n".join(f"- `{column}`" for column in FEATURES) + "\n\n"
    report += f"`final_dataset.csv` has {len(final)} rows and {len(final.columns)} columns. Its first {len(wheat.columns)} columns are the complete original wheat table, including yield, production, harvested area, all measurement units, all flag codes and descriptions, country/crop identifiers, and harvest year. The final eight columns are the climate features above. The primary, baseline, secondary, and sensitivity roles are identified by prefixes and the window table; they are not combined into a model.\n\n"
    report += "All wheat fields are initially read as text so original number spellings and leading zeros (`004`, `0111`) remain unchanged in the exported CSV. Measurements are validated numerically using temporary Series; they are not recalculated or reformatted. Only the working year key is converted to integer for the merge. CSV files do not store Python dtypes: downstream readers can parse measurements as numbers and should retain the identifier-code columns as text. Exact comparisons of every saved wheat cell against the original CSV verify preservation, including unit labels and quality flags.\n\n"
    report += "## 5. Strict one-to-one merging and validation\n\nThe script performs an outer merge on `year` with pandas `validate=\"one_to_one\"`. This rejects duplicated keys. An indicator column exposes unmatched years on either side; every row must match both tables. The temporary indicator is then removed. A complete 1991-2024 year index is required before and after export. No row is silently dropped by an inner join, and no duplicate years are averaged or deduplicated.\n\n"
    report += markdown_table(["Validation", "Actual result"], [
        ["Annual wheat input", f"{len(wheat)} records; unique harvest years 1991-2024"],
        ["Monthly climate input", "420 unique, complete months, Jan 1990-Dec 2024"],
        ["Monthly units", "degC for temperature, mm for amounts, mm/day for original rates"],
        ["Monthly spatial coverage diagnostics", "100% represented weight and 253 valid cells for both variables in every month"],
        ["Window checks", f"{len(checks)} of 136 year/window combinations passed; zero required months missing"],
        ["Seasonal and merged rows", f"{len(seasonal)} and {len(final)}; each required year occurs once"],
        ["Merge cardinality", "Strict one-to-one; zero unmatched years"],
        ["Missing/infinite feature values", "0"],
        ["Negative seasonal precipitation totals", "0"],
        ["Wheat measurements, units, and flags", "All original cells preserved exactly in memory and saved CSV"],
        ["Saved output checks", "Both CSVs reloaded and validated against the in-memory results"],
    ])
    report += "\n\nThe actual month and day counts across all 34 harvest years were:\n\n"
    count_rows = []
    for name in WINDOWS:
        selected = [item for item in checks if item["window"] == name]
        count_rows.append([
            name, ", ".join(str(value) for value in sorted({item["months"] for item in selected})),
            ", ".join(str(value) for value in sorted({item["days"] for item in selected})),
            f"{len(selected)}/34",
        ])
    report += markdown_table(["Window", "Observed months", "Observed calendar-day totals", "Complete harvest years"], count_rows)
    report += "\n\n## 6. Independent calculation checks: 1991, 2000, and 2024\n\nThe reference calculation separately reads the original monthly CSV with Python's `csv.DictReader`. It uses explicit month lists rather than the main window-selection function, Decimal arithmetic with 40-digit precision rather than pandas summation, and day counts independently obtained from `calendar.monthrange`. This checks month selection and leap-year handling as well as arithmetic.\n\n"
    report += markdown_table(["Harvest year", "Window", "Months", "Days", "Calculated precipitation mm", "Independent mm", "Calculated temperature degC", "Independent degC"], [
        [item["year"], item["window"], item["months"], item["days"],
         f"{item['precip_mm']:.9f}", f"{item['reference_precip_mm']:.9f}",
         f"{item['temp_c']:.9f}", f"{item['reference_temp_c']:.9f}"]
        for item in reference
    ])
    report += f"\n\nAll 24 feature comparisons passed (3 years x 4 windows x 2 features). Maximum absolute precipitation difference: {max(item['precip_error'] for item in reference):.3g} mm. Maximum absolute temperature difference: {max(item['temp_error'] for item in reference):.3g} degC. Allowed absolute difference: {CHECK_TOLERANCE:g} in each feature's unit. Displayed figures are rounded; CSV exports use 17 significant digits and inherit source measurement precision.\n\n"
    report += "### Additional implementation checks\n\nOn 1 December 2026, 14 separate in-memory checks passed. They covered exact window month lists; known precipitation sums and leap-day temperature weights; missing or duplicate months; incorrect February day counts; missing/infinite temperatures; negative precipitation; wrong units; incomplete geographical coverage; duplicate keys on either side of the merge; an unmatched year; and a changed wheat quality flag. Invalid examples were rejected as expected. These expected test exceptions were not errors found in the real inputs. Modified examples were never written to any data file. These checks were run separately from the script's automatic per-run validation.\n\n"
    report += "## 7. Important functions in simple English\n\n"
    report += markdown_table(["Function", "What it does"], [
        ["input_hashes / verify_inputs", "Fingerprint the ten protected files and check that their bytes do not change."],
        ["finite_numbers / validate_monthly", "Reject bad numbers, missing months, wrong units, wrong day counts, or incomplete coverage."],
        ["read_inputs", "Preserve original wheat cell text and validate the two processed input tables."],
        ["window_keys", "List the calendar months associated with one harvest year and window."],
        ["build_seasonal", "Sum monthly precipitation amounts and calculate day-weighted temperature means."],
        ["merge_with_wheat", "Join on harvest year and reject duplicate or unmatched keys."],
        ["validate_outputs", "Check the final structure, complete years, finite values, and unchanged wheat cells."],
        ["independent_checks", "Recalculate the requested three years through a separate arithmetic and date-selection path."],
        ["make_report / markdown_table", "Document the actual run results without another formatting dependency."],
        ["require / main", "Stop on failed checks and run the ordered pipeline, including saved-file verification."],
    ])
    report += "\n\n## 8. Decisions, assumptions, and methodological limitations\n\n"
    report += "- The four month windows and their roles are exactly those requested for Phase 7. The optional March-May diagnostic from the research report was not added. All endpoints are inclusive, and crop timing is represented by fixed national approximations.\n- The climate series uses **national land-area weights**. It does **not represent wheat-field-specific climate exposure**. Mountains, deserts, and non-wheat land contribute to the national averages. Temporal aggregation does not correct this spatial limitation.\n- Calendar-year variables include **post-harvest weather**, including the next autumn's establishment conditions. They are suitable for **retrospective comparison, not pre-harvest forecasting**. The primary and secondary windows also include post-harvest months for some earlier-harvested fields. No real-time prediction claim is made.\n- The national wheat outcome mixes regions, winter and spring sowing, irrigation systems, and source-quality levels. A spring climate window does not isolate a spring-only yield series. Source flags are retained without treating all records as equally certain.\n- The windows overlap, so the features share months. They are alternative or sensitivity summaries; storing them together does not justify combining all of them into one statistical model. No correlations or models were calculated.\n- Monthly means cannot establish daily heatwave, frost, or dry-spell exposure. Precipitation amounts inherit earlier rate conversion, rounding, and reanalysis uncertainty; they are not effective crop water or irrigation volumes.\n- A seasonal weighted mean assumes that each monthly mean represents its calendar days. Actual Gregorian month lengths, including leap years, are used consistently.\n- There are 34 harvest-year observations after the merge. The 420 monthly inputs and eight climate columns do not create additional independent annual wheat observations.\n- CSVs are exported with 17 significant digits for feature reproducibility. This numerical precision does not imply equivalent observational accuracy. Wheat cell text is preserved exactly; climate round-trip comparisons allow only small floating-point differences.\n\n"
    report += "## 9. Errors and input preservation\n\nErrors in the successful pipeline run: **none**. No records were repaired, imputed, removed, or silently duplicated. Missing required data, inconsistent units or dates, bad numbers, repeated/unmatched years, or a changed input fingerprint cause an explicit error instead of a successful report. Scientific validation is completed before CSV export; saved-file validation follows export. A `finally` block checks input integrity even if an exception occurs.\n\n"
    report += "All ten existing data files had identical SHA-256 fingerprints before and after execution. Newly generated seasonal and merged files are intentionally excluded from this protected list so reruns remain possible:\n\n"
    report += markdown_table(["Protected input", "SHA-256 before and after", "Result"], [[path, f"`{digest}`", "Unchanged"] for path, digest in before.items()])
    report += "\n\nPhase 7 is complete. Only `build_dataset.py`, `climate_seasonal.csv`, `final_dataset.csv`, and this report were created for this phase. No prior dataset or report was changed. Stop here before charts, correlations, statistical modelling, machine learning, or web development.\n"
    return report


def main():
    # The prerequisite reports are read before any output is created or replaced.
    for name in ["growing_season_report.md", "preprocessing_report.md"]:
        (ROOT / name).read_text(encoding="utf-8")
    before = input_hashes()
    try:
        original_wheat, wheat, climate = read_inputs()
        seasonal, checks = build_seasonal(climate)
        final = merge_with_wheat(wheat, seasonal)
        validate_outputs(seasonal, final, wheat)
        reference = independent_checks(seasonal)
        verify_inputs(before)

        PROCESSED.mkdir(parents=True, exist_ok=True)
        seasonal.to_csv(PROCESSED / "climate_seasonal.csv", index=False, float_format="%.17g")
        final.to_csv(PROCESSED / "final_dataset.csv", index=False, float_format="%.17g")

        saved_seasonal = pd.read_csv(PROCESSED / "climate_seasonal.csv")
        wheat_types = {column: "string" for column in wheat.columns if column != "year"}
        saved_final = pd.read_csv(PROCESSED / "final_dataset.csv", dtype=wheat_types, keep_default_na=False)
        validate_outputs(saved_seasonal, saved_final, wheat)
        pd.testing.assert_frame_equal(saved_seasonal, seasonal, check_exact=False, rtol=1e-12, atol=1e-12)
        saved_text = pd.read_csv(PROCESSED / "final_dataset.csv", dtype="string", keep_default_na=False)
        pd.testing.assert_frame_equal(
            saved_text[original_wheat.columns],
            original_wheat.sort_values("year").reset_index(drop=True), check_exact=True,
        )
        # Repeat the independent check on the actual saved features, not just memory.
        reference = independent_checks(saved_seasonal)
        verify_inputs(before)
        report = make_report(wheat, saved_seasonal, saved_final, checks, reference, before)
        (ROOT / "dataset_merging_report.md").write_text(report, encoding="utf-8")
    finally:
        verify_inputs(before)

    print(f"Saved climate_seasonal.csv: {len(saved_seasonal)} rows, {len(saved_seasonal.columns)} columns.")
    print(f"Saved final_dataset.csv: {len(saved_final)} rows, {len(saved_final.columns)} columns.")
    print("All harvest years 1991-2024 appear exactly once; merge is strictly one-to-one.")
    print("All 136 year/window month checks passed; no required months are missing.")
    print("All 24 independent feature checks passed for 1991, 2000, and 2024.")
    print("All wheat cells preserved exactly; all ten protected input hashes unchanged.")
    print("Created dataset_merging_report.md. No charts, correlations, or models were created.")


if __name__ == "__main__":
    main()
