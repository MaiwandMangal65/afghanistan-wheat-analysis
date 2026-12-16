# Research Report Validation — Phase 12

Validation date: **2 December 2026 (Asia/Kabul)**. This document accompanies
[research_report.md](research_report.md) and [research_summary.md](research_summary.md).
The scope is consistency with the archived project and the stated references,
not independent certification of every historical agricultural or climate value.

## Outcome and preservation

- All **25 requested report sections** are present, in the requested order.
- The admissions summary is checked to remain within a concise one-page target
  of 400–550 words; physical pagination depends on the Markdown renderer.
- **100 pre-existing research files** are protected by before/after
  SHA-256 comparison, including all datasets, earlier scripts/reports, dependency
  pins, figures, numerical tables, and existing verification records.
- No original file is rewritten, removed, renamed, or replaced. No model fitting,
  hyperparameter search, new hypothesis test, dependency change, Phase 13 work,
  or GitHub publication occurs.
- New support artifacts are confined to `outputs/research_report/`. The report-only
  geographical map was needed because no earlier map image was saved; it uses
  the existing geometry and weights and does not alter the aggregation.

## Review trail

Every earlier root Python script was read and parsed, and all earlier Markdown
reports were read. All original/processed datasets and all saved statistical,
machine learning, and evaluation CSV tables were inspected. All earlier PNGs were
decoded and inventoried, with selected report figures visually inspected.
[artifact_review.json](outputs/research_report/artifact_review.json) records the
file paths, table dimensions, code structure, and hashes. This is an artifact
review, not a claim that prior analyses were rerun in place.

## Numerical checks and provenance

The builder generated **267 numerical ledger entries** and
**14 source-generated empirical/method tables**. Entries include exact
artifact values, source row/column descriptions, display formats, and rounded
strings. Table rendering is checked against the assembled report. Project
counts and method constants are checked against schemas, raw headers, metadata,
and parsed source settings. Years, reference publication dates, section numbers,
and algebraic constants are not treated as newly estimated empirical findings.

The completed numerical, artifact, and link audit includes
**1321 passed checks** and **3764 scalar numerical comparisons**.
Machine-readable totals are recorded in
[validation_results.json](outputs/research_report/validation_results.json).
These are software
and arithmetic checks, not independent observations, inferential tests, or
certification of future predictive performance.

The independent calculations include:

1. Raw FAOSTAT yield/production/area values, units, flags, annual coverage,
   prepared-table dimensions, missingness, and source identity.
2. The stored national weights and positive-area cell counts; boundary validity,
   EPSG:6933 intersection areas, national area partition, and the recorded
   coordinate-count discrepancy.
3. Raw-to-national monthly temperature and precipitation-rate calculations for
   every saved month, using scalar summation; calendar-day precipitation conversion;
   and all seasonal precipitation/temperature summaries for every harvest year.
4. All saved raw/partial Pearson and Spearman coefficients; raw Pearson p-values
   and Fisher intervals; full-record trend and single-climate year-adjusted
   coefficients, scalar HAC standard errors, p-values, and pointwise intervals.
5. Holm global and stated family adjustments throughout the statistical tables.
   Previously saved permutation/BCa/block-bootstrap results are checked against
   their original files and hashes; their stochastic intervals are **not newly
   resimulated** or claimed independently reproduced here.
6. All eight held-out MAE/RMSE/R² values, baseline RMSE skills, signed residuals,
   annual squared-error shares, and bias/variance accounting; CV mean/SD RMSE
   from the saved fold predictions; unchanged selected model identity.
7. Existing all-year and without-2024 sensitivity metrics, exact Ridge
   prediction-term sums, and training/holdout distribution summaries.

An example distinction is maintained throughout: selected Ridge’s 2020
overprediction is a positive absolute error, while its residual is negative
under the actual-minus-predicted convention. RMSE skill uses an RMSE ratio;
its denominator is not MSE. Test-period R² uses the test mean, whereas the
training-mean baseline uses only training outcomes. Mean fold RMSE is not
silently replaced by pooled RMSE. Full-record sample SD uses ddof=1; exposure
and distribution population SD use ddof=0.

See [numerical_ledger.csv](outputs/research_report/numerical_ledger.csv) and
[audit_checks.json](outputs/research_report/audit_checks.json). Tolerances allow
only documented floating-point differences; they do not improve or alter
reported model performance. Each formatted number must occur in the report or
summary and must equal the formatter applied to its recorded exact value.

## Reference verification

The references below were checked online against primary provider, institutional,
journal, or official documentation pages. Titles, institutional authors or
named authors, publication years, and identifiers were verified where stated.
No publication date is inferred from a search engine’s crawl/age label. Direct
quotations are avoided. The online check is recorded separately from the
offline report builder, which does not access the network.

| Reference key | Use in the report | Verification result |
| --- | --- | --- |
| faostat | Crop definitions, production/area basis of yield, and harvest-year convention | Full primary PDF read; reference-period section verified |
| portal | Official platform identification; local export is the numerical source | Official landing page reached; JavaScript data content not retrievable; no online observation-level verification claimed |
| power-monthly | Monthly data service and native-resolution delivery | Primary documentation retrieved |
| power-met | Reanalysis provenance and distinction from station observations | Primary documentation retrieved; supplied CSV headers establish the archived parameter labels |
| geob-paper | Boundary database provenance | Journal title, authorship, year, volume/article identifier and DOI verified |
| geob-api | Boundary metadata fields and versioned-release approach | Primary documentation retrieved; archived gb80 endpoint not retrievable through the browsing tool |
| geob-license | Provider attribution and collection/source license distinction | Primary provider page and license section retrieved |
| mail | Historical importance of wheat and illustrative sowing/harvest seasons | Primary policy PDF read; title/date and crop-calendar passage verified |
| fews | National seasonal calendar and elevation-related harvest variation | Primary report PDF read; national calendar on PDF page 9 verified |
| usda | Elevation, harvest timing and snowmelt context in a dated assessment | Primary assessment title/date and relevant text retrieved |
| giews | Previous-autumn planting, early main harvest and later spring crops | Dated brief located in archive, PDF page 7; not inferred from newest brief |
| chen | Regional drought/water-supply context; not independent validation of this national series | All author names, title, date, journal identifier and snowmelt context verified on journal page |
| ridge-paper | Regularization and sensitivity to correlated predictors | Primary article scan retrieved; author/title/year confirmed; publisher metadata confirms pages/DOI |
| forest-paper | Original ensemble-tree concept | Author-hosted manuscript title, author, date and regression applicability verified |
| ridge-doc | Implemented penalized least-squares model | Official documentation retrieved |
| forest-doc | Implemented forest parameters and bootstrap behavior | Official documentation retrieved |
| tscv | Expanding chronological validation | Official documentation retrieved |
| leakage | Training-only preprocessing and leakage prevention | Official documentation retrieved |
| r2 | R-squared denominator and negative scores | Official documentation retrieved |
| pearson | Pearson coefficient, conventional inference and Fisher intervals | Official documentation retrieved; current web documentation is not the archived run’s package version |
| bootstrap | Paired BCa interval implementation | Official documentation retrieved |
| hac | HAC covariance methodological reference; project implementation uses NumPy | Official documentation retrieved; statsmodels is not a project runtime dependency |
| holm | Holm multiplicity adjustment methodological reference | Official documentation retrieved |

The FAOSTAT portal returned its official JavaScript shell; this is not an online
verification of the individual yield observations. Crop-year methodology was
verified in the primary PDF, and all reported numerical observations use the
saved export. The geoBoundaries numbered endpoint and snapshot URL stored in
the old metadata were attempted but were not retrievable through the browsing
tool. The report links to verified provider documentation and the local saved
metadata/geometry, and does not claim a fresh successful boundary download.
The DOI resolver for the geoBoundaries paper was unavailable, so the verified
PLOS journal page is the cited link instead.

Current web documentation may describe newer package versions or products.
The report distinguishes those explanations from the archived headers and run
versions; it does not relabel the saved climate data or recalculate old results
using a newly downloaded series. Original download dates and revision histories
are explicitly acknowledged as unavailable. Full reference checks are in
[reference_checks.json](outputs/research_report/reference_checks.json).

## Figures and links

All **28 PNGs** (earlier figures plus the new report map) were decoded,
checked for nonuniform content and readable dimensions, and verified at 300 DPI
within PNG metadata rounding. [figure_inventory.csv](outputs/research_report/figure_inventory.csv)
records dimensions, DPI, and hashes. The report embeds selected existing EDA,
statistical, and evaluation figures; it does not label them as new independent
analyses. Captions identify full-record versus holdout content and the selected
model. The map labels national land-area weights and attributes geoBoundaries;
it does not depict wheat geography or regional model effects.

All Markdown local file/image targets are checked for existence within the
workspace. External report links are matched to the individually checked
reference registry. Duplicate reference links are consolidated in the registry;
provider retrieval limitations remain explicit rather than being labelled
successful full-content checks. [link_checks.csv](outputs/research_report/link_checks.csv)
records every checked occurrence across all three Markdown documents.

## Scientific-claim review

| Claim area | Verification and reporting decision |
| --- | --- |
| Hypothesis history | Research questions organize completed work. Only the documented earlier seasonal plan is described as preceding association analysis; no formal preregistration or invented pre-analysis hypothesis is asserted. |
| Raw association | Positive raw rainfall association is reported with its original interval/p-value assumptions and multiplicity family. It is not described as an independent climate effect. |
| Time adjustment | The weaker partial coefficient and broad HAC interval are retained. Non-significance is not interpreted as proof of no climate influence. |
| Trend | Full-period trends are distinguished from training-period and holdout descriptive slopes. No adjusted significant temperature-window trend or climate attribution of yield growth is invented. |
| Model choice | The training-CV-selected Ridge remains selected. Forest’s lower observed holdout error is a descriptive comparison, not a replacement or claim of general superiority. |
| Negative R² | All eight values remain visible; the test-mean denominator and its distinction from the fitted training-mean baseline are explained. |
| 2020 precipitation | It is unusual in the stored series and outside the training range. Error contribution is verified arithmetically. No data repair, event attribution, or unperformed station validation is claimed. |
| 2024 provenance | X is retained; the sensitivity uses unchanged predictions and identical subset baselines. All primary results retain the observation. |
| Model explanations | Exact additive terms explain Ridge’s prediction, not the biological cause of observed yield. Distribution differences and instability are evidence compatible with multiple explanations. |
| Causation | No intervention, causal identification strategy, or field-level treatment effect is estimated. Correlation, prediction, and causation have separate scope. |
| Forecasting | Previously exposed holdout, realized weather, mixed harvest timing, absent data vintages and release lags prevent a claim of reliable operational forecasts. |
| Practical recommendations | Suggested data and validation improvements are future research directions, not tested agricultural interventions or policy prescriptions. |

## Prior tests and reproducible Phase 12 audit

Existing verification records report 33 Phase 11 tests and nested regression
results of 66 earlier tests plus 14 subtests. Their hashes and recorded zero
failures/errors are checked, not represented as newly executed Phase 12 tests.
Rerunning older root suites directly after adding later-phase files can violate
their historical file-scope assertions; earlier documented isolated-copy runs
addressed that issue without modifying their source. Re-running old analysis
pipelines in the approved archive is unnecessary for this writing phase.

The independent Phase 12 audit and report assembly can be repeated with:

```powershell
.\venv\Scripts\python.exe .\outputs\research_report\build_research_report.py
```

The builder checks the original preservation manifest before and after work,
including on exceptions. Final document/support hashes and check totals are
saved in [validation_results.json](outputs/research_report/validation_results.json).
Network references are not silently reclassified as freshly verified on an
offline rerun; the recorded verification date remains 2 December 2026.

**Phase 12 only is completed. No Phase 13 work or GitHub publication is performed.**
