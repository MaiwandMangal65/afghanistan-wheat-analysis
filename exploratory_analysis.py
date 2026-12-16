r"""Describe and plot the final wheat dataset without changing any datasets.

Run: .\venv\Scripts\python.exe .\exploratory_analysis.py
Outputs: eda_report.md and eleven 300-DPI PNGs in outputs/figures/eda/.
"""

import hashlib
import math
import os
from pathlib import Path
import statistics as standard_statistics
import tempfile

# Use a writable temporary font cache and a non-interactive plotting backend.
# This avoids opening GUI windows or needing a writable user-profile cache.
os.environ["MPLCONFIGDIR"] = str(Path(tempfile.gettempdir()) / "afghanistan_wheat_eda_matplotlib")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np
import pandas as pd
from PIL import Image


ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "data/processed/final_dataset.csv"
FIGURES = ROOT / "outputs/figures/eda"
YEARS = list(range(1991, 2025))
DPI = 300
FIGURE_SIZE = (9, 5.2)

# Each pair gives a readable name and the physical unit of the stored values.
VARIABLES = {
    "yield_kg_ha": ("Wheat yield", "kg/ha"),
    "winter_precip_mm": ("Winter-window precipitation", "mm"),
    "winter_temp_c": ("Winter-window mean temperature", "degC"),
    "calendar_precip_mm": ("Calendar-year precipitation", "mm"),
    "calendar_temp_c": ("Calendar-year mean temperature", "degC"),
    "spring_precip_mm": ("Spring-window precipitation", "mm"),
    "spring_temp_c": ("Spring-window mean temperature", "degC"),
    "extended_winter_precip_mm": ("Extended-winter precipitation", "mm"),
    "extended_winter_temp_c": ("Extended-winter mean temperature", "degC"),
}
PLOT_DETAILS = {
    "yield_kg_ha": ("wheat_yield", "Wheat yield", "kg/ha", "National harvest-year records", "#246A94"),
    "calendar_precip_mm": ("calendar_precipitation", "Calendar-year precipitation", "mm", "January-December; national land-area-weighted", "#23846A"),
    "calendar_temp_c": ("calendar_temperature", "Calendar-year mean temperature", "°C", "January-December; national land-area-weighted", "#B65E28"),
    "winter_precip_mm": ("winter_precipitation", "Winter-window precipitation", "mm", "October of previous year-June of harvest year", "#23846A"),
    "winter_temp_c": ("winter_temperature", "Winter-window mean temperature", "°C", "October of previous year-June of harvest year", "#B65E28"),
}
DISTRIBUTIONS = ["yield_kg_ha", "winter_precip_mm", "winter_temp_c"]


def require(condition, message):
    """Raise a clear error rather than silently omitting an observation."""
    if not condition:
        raise ValueError(message)


def dataset_hashes():
    """Fingerprint every existing file under data, including boundary metadata."""
    paths = sorted(path for path in (ROOT / "data").rglob("*") if path.is_file())
    return {
        path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in paths
    }


def verify_datasets(before):
    """Verify both the list of data files and their byte-for-byte contents."""
    require(dataset_hashes() == before, "A dataset or boundary file changed during EDA.")


def read_data():
    """Read and validate the completed dataset; preserve text identifier codes."""
    data = pd.read_csv(INPUT, dtype={"area_code_m49": "string", "item_code_cpc": "string"})
    needed = set(VARIABLES) | {"year", "country", "crop", "yield_unit", "production_unit", "harvested_area_unit"}
    for prefix in ["yield", "production", "harvested_area"]:
        needed.update([f"{prefix}_flag", f"{prefix}_flag_description"])
    require(needed.issubset(data.columns), "Required EDA fields are missing.")
    require(not data.isna().any().any(), "Missing value in final dataset; inspect it before EDA.")
    for column in ["year"] + list(VARIABLES):
        data[column] = pd.to_numeric(data[column], errors="raise")
        require(np.isfinite(data[column].to_numpy(dtype=float)).all(), f"Non-finite number in {column}.")
    require(data["year"].mod(1).eq(0).all(), "Harvest years must be integers.")
    data["year"] = data["year"].astype(int)
    data = data.sort_values("year").reset_index(drop=True)
    require(data["year"].tolist() == YEARS, "Expected one observation for each year 1991-2024.")
    require(not data.duplicated().any(), "Duplicate final-dataset records.")
    require(data["country"].eq("Afghanistan").all() and data["crop"].eq("Wheat").all(), "Unexpected country or crop.")
    require(not data[list(VARIABLES)].eq(-999).any().any(), "Missing-data sentinel remains in the final data.")
    for column in ["yield_kg_ha"] + [name for name in VARIABLES if name.endswith("precip_mm")]:
        require(data[column].ge(0).all(), f"Negative yield or precipitation in {column}.")
    for column, unit in {"yield_unit": "kg/ha", "production_unit": "t", "harvested_area_unit": "ha"}.items():
        require(data[column].eq(unit).all(), f"Unexpected source unit: {column}.")
    return data


def descriptive_statistics(data):
    """Describe yield and all eight features; std is sample SD, using n-1."""
    return data[list(VARIABLES)].describe(percentiles=[0.25, 0.5, 0.75]).T


def iqr_outliers(data):
    """Flag values beyond Q1/Q3 +/- 1.5 IQR without removing or changing them."""
    fences = []
    observations = []
    for column, (_, unit) in VARIABLES.items():
        q1 = float(data[column].quantile(0.25, interpolation="linear"))
        q3 = float(data[column].quantile(0.75, interpolation="linear"))
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        mask = data[column].lt(lower) | data[column].gt(upper)
        fences.append({
            "variable": column, "q1": q1, "q3": q3, "iqr": iqr,
            "lower": lower, "upper": upper, "count": int(mask.sum()),
        })
        for year, value in data.loc[mask, ["year", column]].itertuples(index=False, name=None):
            observations.append({
                "variable": column, "year": int(year), "value": float(value),
                "unit": unit, "side": "below lower fence" if value < lower else "above upper fence",
            })
    return pd.DataFrame(fences), pd.DataFrame(
        observations, columns=["variable", "year", "value", "unit", "side"]
    )


def quality_flags(data):
    """Count original FAOSTAT flags separately for each wheat measurement."""
    records = []
    for prefix in ["yield", "production", "harvested_area"]:
        grouped = data.groupby([f"{prefix}_flag", f"{prefix}_flag_description"]).size()
        for (flag, description), count in grouped.items():
            records.append({
                "measurement": prefix, "flag": flag, "description": description,
                "count": int(count), "percent": 100 * count / len(data),
            })
        require(int(grouped.sum()) == len(data), f"Some {prefix} flags were not counted.")
    return pd.DataFrame(records)


def verify_statistics(data, statistics, outliers):
    """Check all statistics and IQR flags through Python's standard library."""
    for column in VARIABLES:
        values = data[column].tolist()
        # Inclusive quartiles match the linear percentile rule used above.
        q1, median, q3 = standard_statistics.quantiles(values, n=4, method="inclusive")
        reference = {
            "count": len(values), "mean": standard_statistics.mean(values),
            "std": standard_statistics.stdev(values), "min": min(values),
            "25%": q1, "50%": median, "75%": q3, "max": max(values),
        }
        for name, value in reference.items():
            require(math.isclose(float(statistics.loc[column, name]), value, rel_tol=0, abs_tol=1e-9),
                    f"Independent {name} check failed for {column}.")
        lower, upper = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
        expected_years = [year for year, value in zip(data["year"], values) if value < lower or value > upper]
        actual_years = outliers.loc[outliers["variable"].eq(column), "year"].tolist()
        require(actual_years == expected_years, f"Independent IQR flag check failed for {column}.")


def save_figure(figure, filename, title):
    """Save a fully labelled, fixed-size 300-DPI PNG, then release its memory."""
    path = FIGURES / filename
    figure.savefig(path, dpi=DPI, facecolor="white", metadata={"Title": title})
    plt.close(figure)
    return path


def time_series(data, column):
    """Connect observed annual values; do not fit or smooth a trend."""
    stem, label, unit, period, color = PLOT_DETAILS[column]
    figure, axis = plt.subplots(figsize=FIGURE_SIZE, layout="constrained")
    axis.plot(data["year"], data[column], color=color, linewidth=1.7,
              marker="o", markersize=4.5, markeredgecolor="white", markeredgewidth=0.5)
    axis.set_title(f"{label} in Afghanistan\n{period}; 1991-2024", pad=12)
    axis.set_xlabel("Calendar year (same label as harvest year)" if column.startswith("calendar") else "Harvest year")
    axis.set_ylabel(f"{label} ({unit})")
    axis.set_xticks([1991, 1995, 2000, 2005, 2010, 2015, 2020, 2024])
    axis.set_xlim(1990.25, 2024.75)
    if column == "yield_kg_ha" or column.endswith("precip_mm"):
        axis.set_ylim(bottom=0)
    axis.grid(axis="y", linestyle="--", alpha=0.3)
    return save_figure(figure, f"time_series_{stem}.png", label)


def histogram(data, column):
    """Show all 34 observations in eight equal-width bins, with count on the y-axis."""
    stem, label, unit, period, color = PLOT_DETAILS[column]
    figure, axis = plt.subplots(figsize=FIGURE_SIZE, layout="constrained")
    counts, _, _ = axis.hist(data[column], bins=8, color=color, edgecolor="white", linewidth=1)
    require(int(counts.sum()) == len(data), f"Histogram omitted observations for {column}.")
    axis.set_title(f"Distribution of {label.lower()}\nAfghanistan, 1991-2024; {period}", pad=12)
    axis.set_xlabel(f"{label} ({unit})")
    axis.set_ylabel("Number of harvest years (count)")
    axis.yaxis.set_major_locator(MaxNLocator(integer=True))
    axis.grid(axis="y", linestyle="--", alpha=0.25)
    axis.set_axisbelow(True)
    return save_figure(figure, f"histogram_{stem}.png", f"Distribution of {label.lower()}")


def boxplot(data, column, outliers):
    """Keep outlier markers visible; annotate their harvest years if present."""
    stem, label, unit, period, color = PLOT_DETAILS[column]
    figure, axis = plt.subplots(figsize=FIGURE_SIZE, layout="constrained")
    axis.boxplot(
        data[column], orientation="horizontal", whis=1.5, showfliers=True,
        patch_artist=True, widths=0.35,
        boxprops={"facecolor": color, "alpha": 0.6, "edgecolor": color},
        medianprops={"color": "#202020", "linewidth": 2},
        whiskerprops={"color": color, "linewidth": 1.5},
        capprops={"color": color, "linewidth": 1.5},
        flierprops={"marker": "o", "markerfacecolor": "white", "markeredgecolor": color, "markersize": 7},
    )
    axis.set_title(f"Boxplot of {label.lower()}\nAfghanistan, 1991-2024; {period}", pad=12)
    axis.set_xlabel(f"{label} ({unit})")
    axis.set_ylabel("Harvest-year sample")
    axis.set_yticks([1], ["1991-2024 (n=34)"])
    axis.grid(axis="x", linestyle="--", alpha=0.3)
    for row in outliers.loc[outliers["variable"].eq(column)].itertuples(index=False):
        axis.annotate(str(row.year), (row.value, 1), xytext=(0, 32), textcoords="offset points",
                      ha="center", fontsize=10, arrowprops={"arrowstyle": "-", "color": "#555555"})
    return save_figure(figure, f"boxplot_{stem}.png", f"Boxplot of {label.lower()}")


def verify_figures(paths):
    """Decode each PNG, check its DPI, pixel dimensions, and non-blank content."""
    require(len(paths) == 11 and len(set(paths)) == 11, "Expected eleven distinct charts.")
    results = []
    for path in paths:
        with Image.open(path) as image:
            require(image.format == "PNG", f"Not a PNG: {path.name}")
            image.verify()  # Check that the saved PNG is structurally readable.
        with Image.open(path) as image:
            image.load()
            width, height = image.size
            dpi = image.info.get("dpi", (0, 0))
            require((width, height) == (2700, 1560), f"Wrong pixel dimensions: {path.name}")
            require(all(math.isclose(value, DPI, abs_tol=0.1) for value in dpi), f"Wrong DPI: {path.name}")
            require(any(low < high for low, high in image.convert("RGB").getextrema()), f"Blank image: {path.name}")
        results.append({"path": path.relative_to(ROOT).as_posix(), "width": width, "height": height, "dpi": dpi[0]})
    return results


def markdown_table(headers, rows):
    """Make report tables using the existing Python environment only."""
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(str(value).replace("|", "\\|") for value in row) + " |")
    return "\n".join(lines)


def make_report(data, statistics, fences, outliers, flags, images, before):
    """Document computed findings without inferring relationships or causes."""
    report = r"""# Afghanistan Wheat Yield Analysis: Exploratory Data Analysis

## 1. Scope and execution

Input: `data/processed/final_dataset.csv`, containing 34 harvest years (1991-2024) and 25 columns. This phase describes the data one variable at a time. It does not calculate correlations, fit regression or trend models, train machine learning, or develop an application.

Run with the existing virtual environment:

```powershell
.\venv\Scripts\python.exe .\exploratory_analysis.py
```

Only this report and eleven PNG charts in `outputs/figures/eda/` are written. The input is checked for complete unique years, required columns, units, finite numbers, missing-value codes, and non-negative yield/precipitation. All checks passed. No observations were removed, imputed, capped, transformed, or reweighted. In-memory type conversion and year sorting do not rewrite the input.

"""
    report += f"Environment: pandas {pd.__version__}; NumPy {np.__version__}; Matplotlib {matplotlib.__version__}. Matplotlib's Agg backend saves figures without a GUI. Its font cache uses a temporary directory, not a dataset directory.\n\n"
    report += "## 2. Variables, windows, and units\n\n"
    report += "Wheat yield is measured in kg/ha. All precipitation features are totals in mm over their named windows, not mm/day rates. Temperature features are day-weighted means in degrees Celsius (labelled degC in tables and °C in figures).\n\n"
    report += markdown_table(["Feature group", "Role", "Window for harvest year Y"], [
        ["winter", "Primary", "October Y-1 through June Y (9 months)"],
        ["calendar", "Annual baseline", "January-December Y (12 months)"],
        ["spring", "Secondary", "March-September Y (7 months)"],
        ["extended_winter", "Sensitivity", "September Y-1 through July Y (11 months)"],
    ])
    report += "\n\nThe requested annual rainfall and temperature charts use `calendar_precip_mm` and `calendar_temp_c`. Charts use the source-consistent term **precipitation**, rather than claiming that all atmospheric water input is liquid rainfall. Winter here means the October-June window, not just December-February. No seasonal aggregation, geographical weighting, or precipitation conversion was repeated.\n\n"
    report += "## 3. Descriptive statistics: yield and all eight climate variables\n\n"
    report += "Each row uses all 34 observations. SD is sample standard deviation (denominator n-1). Q1, median, and Q3 are the 25th, 50th, and 75th percentiles; pandas uses linear interpolation. Values are displayed to three decimals for readability, not as a claim of measurement accuracy.\n\n"
    report += markdown_table(["Variable", "Unit", "n", "Mean", "Sample SD", "Minimum", "Q1", "Median", "Q3", "Maximum"], [
        [column, VARIABLES[column][1], int(row["count"])] + [f"{row[key]:.3f}" for key in ["mean", "std", "min", "25%", "50%", "75%", "max"]]
        for column, row in statistics.iterrows()
    ])
    report += "\n\n### Observed minima, maxima, and endpoints\n\n"
    report += "These are descriptive observations, not trend estimates or significance tests. A first-versus-last difference does not establish a monotonic or statistically significant trend.\n\n"
    report += markdown_table(["Time-series variable", "First value (1991)", "Last value (2024)", "Minimum: value (year)", "Maximum: value (year)"], [
        [column, f"{data[column].iloc[0]:.3f}", f"{data[column].iloc[-1]:.3f}",
         f"{data[column].min():.3f} ({', '.join(map(str, data.loc[data[column].eq(data[column].min()), 'year']))})",
         f"{data[column].max():.3f} ({', '.join(map(str, data.loc[data[column].eq(data[column].max()), 'year']))})"]
        for column in PLOT_DETAILS
    ])
    y = statistics.loc["yield_kg_ha"]
    p = statistics.loc["winter_precip_mm"]
    t = statistics.loc["winter_temp_c"]
    report += f"\n\nWheat yield has a mean of {y['mean']:.2f} kg/ha, median {y['50%']:.2f} kg/ha, and sample SD {y['std']:.2f} kg/ha. Winter-window precipitation has mean {p['mean']:.2f} mm and SD {p['std']:.2f} mm; its upper tail includes the observation identified below. Winter-window mean temperature has mean {t['mean']:.3f} degC and SD {t['std']:.3f} degC. These summaries describe variation within each series; they do not establish associations between climate and yield.\n\n"
    report += "## 4. Potential outliers: the IQR rule\n\nFor each of the nine variables independently:\n\n```text\nIQR = Q3 - Q1\nlower fence = Q1 - 1.5 * IQR\nupper fence = Q3 + 1.5 * IQR\nflag if value < lower fence or value > upper fence\n```\n\n"
    report += "Values exactly on a fence are not flagged. Quartiles use linear interpolation. Negative lower precipitation fences can result mathematically; they do not make negative precipitation physically valid. This rule identifies candidates for review, not proven errors. No flagged point is removed or altered, and every chart retains all 34 values.\n\n"
    report += markdown_table(["Variable", "Unit", "Q1", "Q3", "IQR", "Lower fence", "Upper fence", "Flagged count"], [
        [row.variable, VARIABLES[row.variable][1], f"{row.q1:.3f}", f"{row.q3:.3f}", f"{row.iqr:.3f}", f"{row.lower:.3f}", f"{row.upper:.3f}", row.count]
        for row in fences.itertuples(index=False)
    ])
    report += "\n\nFlagged observations:\n\n"
    if outliers.empty:
        report += "None under this rule.\n"
    else:
        report += markdown_table(["Variable", "Harvest year", "Value", "Unit", "Reason"], [
            [row.variable, row.year, f"{row.value:.6f}", row.unit, row.side]
            for row in outliers.itertuples(index=False)
        ]) + "\n"
    report += f"\nThere are {len(outliers)} variable/year flags across {outliers['year'].nunique()} distinct harvest years. Counts across overlapping climate windows are not independent events.\n\n"
    precipitation_flags = outliers.loc[outliers["variable"].str.endswith("precip_mm")]
    for year, group in precipitation_flags.groupby("year"):
        report += f"- Harvest year {year}: precipitation is flagged in {len(group)} of the four windows.\n"
    for column in ["yield_kg_ha", "winter_temp_c", "spring_temp_c"]:
        flagged_years = outliers.loc[outliers["variable"].eq(column), "year"].tolist()
        report += f"- `{column}`: {len(flagged_years)} potential outliers; years {flagged_years}.\n"
    report += "\nThis does not prove flagged values wrong or unflagged observations error-free.\n\n"
    report += "Possible follow-up would inspect original monthly/grid values and independent meteorological evidence before interpreting an unusual climate year. No such external validation, attribution to a weather event, or relationship with yield is claimed in this phase.\n\n"
    report += "## 5. FAOSTAT source quality flags\n\nA means official value, E estimated value, and X value from an external organization. I, also present for harvested area, means a value imputed by a receiving agency. The source descriptions below are retained from the dataset. Percentages have a denominator of 34 for each measurement, not 102 independent harvest years.\n\n"
    report += markdown_table(["Wheat measurement", "Flag", "Original description", "Records", "Percent"], [
        [row.measurement, row.flag, row.description, row.count, f"{row.percent:.2f}%"]
        for row in flags.itertuples(index=False)
    ])
    report += "\n\nYield provenance by harvest year:\n\n"
    report += markdown_table(["Yield flag", "Years"], [[flag, ", ".join(map(str, group["year"]))] for flag, group in data.groupby("yield_flag")])
    last = data.iloc[-1]
    report += f"\n\nThe 2024 yield observation ({last['yield_kg_ha']:.1f} kg/ha) carries flag {last['yield_flag']} ({last['yield_flag_description']}). All A/E/X yield values are included in every descriptive calculation and yield plot. Source flags describe provenance, not guaranteed uncertainty bounds or permission to discard a record. FAOSTAT flags belong to wheat measurements; they are not climate quality flags. No quality flag was changed or inferred for climate data.\n\n"
    report += "## 6. Figures, interpretation, and output checks\n\nFive time-series charts connect observed annual values with points and lines; they contain no smoothing, fitted trend, or forecast. Each of the three requested distributions has both a histogram and a horizontal boxplot. Histograms use eight equal-width bins and counts (not estimated probability densities); each was checked to include all 34 years. With this small sample, changing bin boundaries can change the apparent shape. No normality conclusion is made.\n\n"
    report += "Boxplots show Q1-Q3, the median, whiskers ending at the most extreme observed values within 1.5 IQR, and separate markers for more extreme observations. The whiskers are not confidence intervals and do not necessarily end exactly on the calculated fences. Potential outlier years are annotated when present; all remain in the plotted data.\n\n"
    report += "Every chart has a title, period description, axis labels, and physical units on its measurement axis. Counts and harvest years are labelled on the other axes as appropriate. Each image is 9 x 5.2 inches, exported at **300 DPI**, producing **2700 x 1560 pixels**. Pillow decoded and verified all eleven PNGs, checked pixel dimensions, checked DPI metadata within 0.1 DPI, and confirmed non-uniform image content. PNG stores pixels-per-metre, so its recovered DPI can be approximately 299.9994 rather than exactly 300.\n\n"
    descriptions = {}
    for column, (stem, label, _, _, _) in PLOT_DETAILS.items():
        descriptions[f"time_series_{stem}.png"] = f"Observed {label.lower()} by year; endpoints and extremes appear in Section 3."
    for column in DISTRIBUTIONS:
        stem, label, _, _, _ = PLOT_DETAILS[column]
        descriptions[f"histogram_{stem}.png"] = f"Eight-bin distribution of {label.lower()}, retaining every year."
        descriptions[f"boxplot_{stem}.png"] = f"Median, middle 50%, whiskers, and potential IQR outliers for {label.lower()}."
    report += markdown_table(["Generated PNG", "What it shows", "Verified pixels", "DPI"], [
        [f"[{Path(image['path']).name}]({image['path']})", descriptions[Path(image["path"]).name],
         f"{image['width']} x {image['height']}", f"{image['dpi']:.4f}"]
        for image in images
    ])
    report += "\n\n## 7. Important functions in simple English\n\n"
    report += markdown_table(["Function", "Purpose"], [
        ["dataset_hashes / verify_datasets", "Prove that every file in data stays unchanged, including the file list."],
        ["read_data", "Check the final table and read numbers and text identifiers correctly."],
        ["descriptive_statistics", "Summarize yield and all eight climate variables without pairing or correlating them."],
        ["iqr_outliers", "Calculate quartiles and review fences, then list unusual values without deleting them."],
        ["quality_flags", "Count FAOSTAT provenance labels separately for each wheat measurement."],
        ["verify_statistics", "Independently check all nine variables using standard-library means, sample SDs, inclusive quartiles, and IQR flags."],
        ["time_series / histogram / boxplot", "Plot observed time patterns and distributions with labels and units."],
        ["save_figure / verify_figures", "Save 300-DPI PNGs and inspect the actual saved files."],
        ["make_report / markdown_table", "Write computed findings, chart links, methods, and limitations."],
        ["require / main", "Stop on failed checks and run the steps in order with final input-integrity checks."],
    ])
    report += "\n\n## 8. Limitations and boundaries of this phase\n\n"
    report += "- There are only 34 annual observations. Histograms, boxplots, and IQR fences are sensitive to sample size, binning, and quartile definitions. The records are ordered in time; this is not an assumption of independent, identically distributed samples.\n- National **land-area-weighted** climate does not represent wheat-field-specific exposure. Mountains, deserts, and non-wheat land affect it; local weather, crop distribution, irrigation, and regional calendars are not resolved by these national figures.\n- The climate windows overlap. Four precipitation flags in the same year do not demonstrate four separate weather events, and the feature columns do not increase the number of independent annual wheat observations.\n- Calendar-year variables include post-harvest weather and are suitable for retrospective comparison, **not pre-harvest forecasting**. Other common windows can also include post-harvest months for early fields.\n- Winter and spring windows are national calendar approximations; the yield outcome combines multiple sowing seasons, elevations, and management systems.\n- Monthly and seasonal means cannot reveal daily heatwaves, frost, precipitation timing, or dry spells. IQR flags do not by themselves establish a drought, flood, climate anomaly relative to a separate reference climatology, or a source error.\n- Measurement rounding, reanalysis error, and FAOSTAT provenance remain relevant. An official label does not guarantee that every value is correct, and an estimated/external label does not establish that a value should be removed.\n- Endpoint differences and visible fluctuations are descriptive only. No slope, significance test, correlation, regression, causal relationship, or predictive performance was calculated.\n\n"
    report += "## 9. Dataset integrity and phase result\n\n"
    report += "Independent numerical verification passed for all nine variables: Python's `statistics` module reproduced count, mean, sample SD, minimum, quartiles/median, and maximum, allowing absolute floating-point differences up to 1e-9 in each variable's units. Its inclusive-quartile IQR calculation reproduced every flagged harvest year. All eleven image files also passed decoding, dimensions, DPI, and non-blank-content checks.\n\n"
    report += f"All {len(before)} pre-existing data files, including the final and seasonal datasets, original CSVs, geographical weights, boundary, and source metadata, have unchanged SHA-256 fingerprints. The file list under `data` also remains unchanged. Fingerprints were checked before/after the work and in a `finally` block.\n\n"
    report += markdown_table(["Existing file", "SHA-256 before and after", "Result"], [[path, f"`{digest}`", "Unchanged"] for path, digest in before.items()])
    report += "\n\nThe successful run found no missing observations, duplicate records, infinite analysis values, or negative yield/precipitation amounts. All 34 rows were retained. Potential outliers were flagged only; none was removed. Eleven high-resolution charts and this report were created. This phase stops before correlation analysis, regression, machine learning, or application development.\n"
    return report


def main():
    before = dataset_hashes()
    try:
        data = read_data()
        statistics = descriptive_statistics(data)
        fences, outliers = iqr_outliers(data)
        flags = quality_flags(data)
        verify_statistics(data, statistics, outliers)

        FIGURES.mkdir(parents=True, exist_ok=True)
        plt.rcParams.update({
            "font.family": "DejaVu Sans", "font.size": 11,
            "axes.titlesize": 13, "axes.labelsize": 11,
            "axes.spines.top": False, "axes.spines.right": False,
            "savefig.dpi": DPI,
        })
        paths = [time_series(data, column) for column in PLOT_DETAILS]
        for column in DISTRIBUTIONS:
            paths.append(histogram(data, column))
            paths.append(boxplot(data, column, outliers))
        images = verify_figures(paths)
        verify_datasets(before)
        report = make_report(data, statistics, fences, outliers, flags, images, before)
        (ROOT / "eda_report.md").write_text(report, encoding="utf-8")
    finally:
        verify_datasets(before)

    print(f"Analyzed {len(data)} harvest years and {len(VARIABLES)} numerical variables.")
    print(f"Potential IQR outliers: {len(outliers)} variable/year flags; none removed.")
    print(f"Verified {len(images)} PNG charts at 300 DPI, each 2700 x 1560 pixels.")
    print(f"All {len(before)} existing data files have unchanged SHA-256 fingerprints.")
    print("Created eda_report.md. No correlation analysis, regression, or models performed.")


if __name__ == "__main__":
    main()
