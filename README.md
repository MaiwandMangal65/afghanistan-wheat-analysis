# Afghanistan Wheat Yield Analysis

**Climate Variability and Wheat Yield in Afghanistan (1991–2024):
A Statistical and Machine Learning Analysis**

A reproducible research portfolio connecting agricultural statistics, gridded
climate data, geographical processing, and temporal model evaluation. The project
emphasizes transparent data engineering and scientific interpretation: the
CV-selected model performed poorly on later observations, and those unsuccessful
results are retained.

Start with the [449-word research summary](research_summary.md), the
[full scientific report](research_report.md), or the
[numerical/reference validation record](research_report_validation.md).

## Research objectives and questions

The study asks how national wheat yield and seasonal climate varied across the
record; how raw associations change after linear year adjustment; and whether
restrained prediction models improve on historical mean/trend baselines.
It also examines unusual inputs, temporal distribution changes, and source
provenance when interpreting prediction errors.

These questions organize the completed research. They are not presented as a
newly invented preregistration or as evidence of a causal identification design.
The earlier growing-season plan preceded the project's correlation analysis.

## Data sources and coverage

| Source | Input and scope | Role |
| --- | --- | --- |
| FAOSTAT QCL | Afghanistan wheat yield, production and harvested area, 1991–2024 | Yield target and preserved provenance |
| NASA POWER | Monthly T2M temperature and PRECTOTCORR precipitation, 1990–2024 | National seasonal climate indicators |
| geoBoundaries gbOpen | Archived Afghanistan ADM0 polygon, gb80; represented year 2014 | Native-grid coverage and area weights |

The final analytical table has **34 annual observations and 25 columns**.
Monthly/gridded inputs do not create additional independent national yield
observations. Source flags remain intact, including the external-source 2024 yield.

Dataset terms, required attributions, and remaining provenance/redistribution
questions are recorded in [DATA_SOURCES_AND_LICENSES.md](DATA_SOURCES_AND_LICENSES.md).
The archived data and evidence should be retained together. This preparation does
not assign a blanket license or claim unconditional publication clearance.

## Research methodology

1. Inspect NASA headers, source units, missing-value codes, chronological coverage,
   coordinates, and FAOSTAT provenance fields.
2. Intersect native climate cells with the national polygon in **EPSG:6933**.
   Normalize physical overlap areas to construct national land-area weights.
3. Retain **253 overlapping cells**, including **55 with centres outside** the
   boundary. These are land-area weights, not wheat-field or production weights.
4. Convert precipitation rates (mm/day) to monthly amounts using actual month
   lengths; compute day-weighted temperature means and fixed seasonal summaries.
5. Merge one-to-one on harvest year. The primary climate window is **October of
   the previous year through June of the harvest year**. Other overlapping windows
   remain separate descriptive/sensitivity comparisons.
6. Separate full-record statistics from chronological prediction development and
   preserve all observations in the primary evaluation.

![National grid coverage and land-area weights](outputs/research_report/figures/geographical_coverage_and_weights.png)

Boundary: geoBoundaries gbOpen AFG ADM0, gb80; original source listed as ArcGIS Hub.
The figure represents aggregation geography, not spatial wheat yields.

## Statistical analysis

The statistical phase includes Pearson and Spearman associations, linear year
adjustment, descriptive trends, HAC uncertainty estimates, multiplicity correction,
and dependence/sensitivity checks. Raw permutation and IID bootstrap calculations
retain their stated exchangeability/independence limitations. Holm correction
applies to documented families; it cannot repair invalid component tests.

Winter precipitation has raw Pearson **r=0.598**, falling to **0.246** after
linear year adjustment. Its year-adjusted climate coefficient has **HAC p=0.431**.
The descriptive full-period yield slope is **41.372 kg/ha/year**. These findings
do not identify a causal climate contribution to yield growth.

Sources: [raw correlations](outputs/tables/statistical/raw_correlations.csv),
[year-adjusted HAC results](outputs/tables/statistical/year_adjusted_hac.csv),
and [trends](outputs/tables/statistical/trends.csv).

## Machine learning models and validation

The eight configurations comprise a training-mean baseline, a historical linear
trend, and Linear Regression, Ridge Regression, and Random Forest with either
the two primary climate predictors or climate plus year.

Training uses **1991–2017 (27 years)**. The frozen-model holdout is **2018–2024
(seven years)**. Four expanding-window CV folds validate on three-year blocks
within training; historical observations are never randomly shuffled. Scaling is
inside the training pipelines. Forests use shallow trees and a small parameter
grid. Model selection minimizes mean validation RMSE; no holdout-driven retuning
or replacement is performed.

**The original CV-selected model remains Ridge with climate and year, alpha=1.**

| Configuration | CV RMSE | Holdout MAE | Holdout RMSE | Holdout R² |
| --- | ---: | ---: | ---: | ---: |
| Training mean | 587.23 | 615.24 | 625.23 | -30.566 |
| Historical linear trend | 230.23 | 203.44 | 222.86 | -3.011 |
| Linear: climate | 333.46 | 461.93 | 677.42 | -36.055 |
| Ridge: climate | 316.16 | 437.03 | 648.87 | -32.998 |
| Forest: climate | 435.45 | 335.19 | 454.16 | -15.655 |
| Linear: climate + year | 231.63 | 488.93 | 547.96 | -23.246 |
| **Ridge: climate + year (CV-selected)** | **213.58** | **469.72** | **531.56** | **-21.817** |
| Forest: climate + year | 279.02 | 152.70 | 198.91 | -2.195 |

Error units are kg/ha. CV RMSE is the mean of four fold RMSEs, not pooled RMSE.
Source: [model-selection results](outputs/tables/machine_learning/model_selection.csv)
and [saved holdout metrics](outputs/tables/machine_learning/performance_metrics.csv).

## Key findings and visualizations

- The selected Ridge model does not beat the historical trend on the holdout.
  Forest plus year has the lowest observed holdout RMSE, without becoming the
  selected model or demonstrating general superiority.
- Every holdout R² is negative: errors exceed those of a constant set to the
  holdout observations' own mean. That reference mean was not available in advance
  and differs from the fitted training-mean baseline.
- The unusual 2020 precipitation value lies outside the training range. Selected
  Ridge overpredicts yield by **1,000.34 kg/ha** that year, accounting for **50.59%**
  of its holdout squared error. Model-term decomposition explains the prediction's
  arithmetic, not a causal effect on the actual crop.
- The descriptive sensitivity without 2024 raises Ridge RMSE to **565.40 kg/ha**.
  That external-source observation does not explain the overall failure; it remains
  in all primary results.

![All-model performance comparison](outputs/figures/model_evaluation/performance_comparison.png)

![Annual signed prediction errors](outputs/figures/model_evaluation/annual_prediction_errors.png)

More figures and exact source tables are linked in the
[comprehensive evaluation](model_evaluation_report.md) and
[final report](research_report.md).

## Scientific limitations

The holdout had already been exposed during earlier EDA and statistical analysis;
computational separation does not make it a pristine prospective test. The short
national record, land-area weighting, coarse seasonal indicators, unmeasured
agricultural/social influences, and temporal changes constrain interpretation.
Seasonal summaries do not measure field-specific extremes or irrigation delivery.

Predictions condition on **observed weather** and sometimes include months after
local harvest. Forecast-time information, release delays, historical vintages,
and genuinely unseen future evaluation are absent. The results establish neither
causal relationships nor reliable operational forecasts.

## Installation

The archived analysis environment is **Python 3.11.1 on Windows**. All 32 pins in
`requirements.txt` match that environment; the public-PyPI resolver and `pip check`
were checked during preparation. A newly installed environment and non-Windows
platforms were not exercised, so identical cross-platform output is not claimed.
The file preserves the historical environment, including packages not directly
used by the scientific scripts. Pytest's support dependencies are resolved
transitively; the file is not a complete hash-locked environment specification.

Run from the project root. On Windows:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/validate_repository.py --all
```

Equivalent commands on a POSIX system, provided compatible wheels are available:

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/validate_repository.py --all
```

No provider credentials or external data download are needed to reproduce the
archived numerical experiment with the existing inputs. The original download
requests/vintages are incomplete; a fresh download is not guaranteed to match
this archive. Data redistribution remains subject to the source review.

## Execution and complete existing test suite

Use the new validation runner to protect approved research artifacts:

```bash
python scripts/validate_repository.py --audit
python scripts/validate_repository.py --tests
python scripts/validate_repository.py --pipeline
```

`--all` combines the three modes. It writes machine-specific logs under the
ignored `outputs/github_preparation/` directory and cleans its disposable copies.
The runner works with paths anchored to the scripts and can be invoked from a
different working directory using its full path.

- `--audit` checks imports/dependency pins, syntax, portable paths, and the full
  Phase 12 documentation/numerical audit in a copy.
- `--tests` runs the existing Phase 11 suite and its nested, unmodified Phase 9/10
  suites in the historical file scopes expected by their assertions. All three
  existing test modules are exercised.
- `--pipeline` removes only prepared CSVs in a disposable copy, rebuilds from the
  archived raw inputs and boundary, runs the analysis and tests in phase order,
  regenerates new-run verification records in that copy, and compares every
  prepared/statistical/model/evaluation CSV to the approved archive.

The older hash checks are intentionally tied to historical file sets. Running
bare `pytest` or the Phase 12 builder directly in the expanded root can therefore
fail file-scope checks after new documentation is added. The runner addresses
that constraint without weakening old assertions or altering their source.
It never edits approved model predictions, data, reports, or verification records.

For a read-only publication inventory, link/figure checks, ignore-rule checks and
README result verification, run `python scripts/audit_publication.py`.
This additional audit requires Git on `PATH`; it creates a temporary Git directory
for rule checks and does not initialize or publish the project.

The research script sequence is `inspect_data.py` → `inspect_geography.py` →
`preprocess_data.py` → `build_dataset.py` → `exploratory_analysis.py` →
`statistical_analysis.py` → `machine_learning.py` → `model_evaluation.py`, followed
by the report builder. Run those stages manually only in a separate copy: their
main functions regenerate their own artifacts. No web application is part of
this research project.

## Repository structure

```text
.
├── README.md
├── DATA_SOURCES_AND_LICENSES.md
├── github_preparation_report.md
├── requirements.txt
├── .gitignore / .gitattributes
├── scripts/
│   ├── validate_repository.py       # Isolated test/pipeline reconstruction
│   ├── audit_publication.py         # Read-only documentation/ignore audit
│   └── research_archive_manifest.json # Exact identities of 114 approved files
├── inspect_data.py / inspect_geography.py
├── preprocess_data.py / build_dataset.py
├── exploratory_analysis.py / statistical_analysis.py
├── machine_learning.py / model_evaluation.py
├── test_statistical_analysis.py
├── test_machine_learning.py / test_model_evaluation.py
├── research_report.md / research_summary.md / research_report_validation.md
├── earlier phase reports (*.md)
├── data/
│   ├── original FAOSTAT and NASA POWER CSVs
│   ├── boundaries/                  # Archived geometry and source metadata
│   └── processed/                   # Validated monthly/seasonal/annual tables
└── outputs/
    ├── figures/{eda,statistical,machine_learning,model_evaluation}/
    ├── tables/{statistical,machine_learning,model_evaluation}/
    ├── research_report/             # Report builder, map, audit and manifests
    └── github_preparation/          # Local-only preparation evidence; ignored
```

Earlier figures, tables, reports, and hash-linked test records are scientific
evidence. Do not exclude all of `outputs/`. Historical JUnit/verification records
contain a machine hostname and timestamps; review that metadata before release
rather than silently redacting files and breaking their recorded hashes.
`.gitattributes` prevents Git line-ending normalization from invalidating the
archived byte-level hashes.

## References and publication status

The [full reference list](research_report.md#24-references) and
[reference validation](research_report_validation.md) document genuine provider,
journal, and software-method sources. Core sources include
[FAOSTAT crop methodology](https://files-faostat.fao.org/production/QCL/QCL_methodology_e.pdf),
[NASA POWER Monthly API](https://power.larc.nasa.gov/docs/services/api/temporal/monthly/),
[geoBoundaries](https://www.geoboundaries.org/), and
[scikit-learn TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html).

See the [GitHub preparation report](github_preparation_report.md) for executed
validation results, publication inventory, and remaining release decisions.
No project-wide code/documentation license has been selected by the owner.
This is a prepared local portfolio awaiting manual review; **nothing has been
committed, pushed, or published by this preparation phase**.
