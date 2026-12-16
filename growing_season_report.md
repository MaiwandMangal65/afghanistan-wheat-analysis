# Afghanistan Wheat Yield Analysis: Growing Seasons and Methodology Plan

Research and local verification date: 1 December 2026 (Asia/Kabul).

## 1. Recommendation and scope

Use **October of the previous year through June of the harvest year** as the primary, winter-oriented national climate window. Initially recommend just two variables for this window: total precipitation in mm and a day-weighted mean temperature in degrees Celsius. Compare them with the same two summaries for **January-December of the harvest year** as a simple calendar-year baseline.

Keep **March-September of the harvest year** as a separate spring-sown wheat comparison. These are fixed project windows supported by the evidence below, not claims that every Afghan wheat field follows the same dates. A national yield observation includes different regions and sowing seasons; it is not a winter-only or spring-only yield observation.

`preprocessing_report.md` was read and all three processed datasets were inspected. Online research was conducted after the user's permission. This phase creates this report only: it does not change data, calculate seasonal climate summaries, merge wheat and climate, select a growing season by its correlation with yield, create charts, train models, or develop an application.

## 2. What the existing processed data contain

| Dataset inspected | Rows x columns | Verified contents relevant to this plan |
|---|---|---|
| `wheat_annual.csv` | 34 x 17 | One national wheat record per year, 1991-2024; separate yield, production, harvested-area values, units, and flags |
| `climate_monthly.csv` | 420 x 14 | Complete chronological January 1990-December 2024 calendar; monthly temperature, precipitation rate and converted monthly amount, month lengths, and coverage diagnostics |
| `geographical_weights.csv` | 253 x 9 | Positive national overlap weights; sum = 1; 85 eastern and 168 western cells |

All three tables have zero missing cells and zero exact duplicate rows. The wheat years are unique. The climate year/month keys are unique and exactly match the expected 420-month index. Temperature is labelled `degC`, the original precipitation rate `mm/day`, and the derived monthly precipitation amount `mm`. All climate months report both coverage fractions as 1 and both contributing-cell counts as 253.

The weights represent national land area: eastern cells contribute about 28.817136% and western cells 71.182864%. These are not wheat-production shares. Yield quality flags are 28 official (`A`), five estimated (`E`), and one external-source (`X`); the planning stage preserves all of them.

## 3. Evidence about planting, growing, and harvesting

### 3.1 Reported calendars

| Evidence | Reported timing or relevant finding | Interpretation for this project |
|---|---|---|
| FEWS NET, February 2011, national calendar, p. 9 [S1] | Autumn/winter planting September-December; spring planting March-April; main harvest May-August, varying with elevation | A broad national calendar, not one province's exact dates |
| MAIL, *National Wheat Policy*, September 2013, introduction, printed p. 3 [S2] | Winter sowing September-December and harvest May-June; spring sowing April-May and harvest July-August | An additional national description; spring dates differ from some other references |
| USDA FAS, 11 May 2010 [S3] | Typical national harvest mid-May to mid-July; upland flowering mid-May-June, later than lowlands | Supports elevation-related timing and a later end-of-season check |
| FAO GIEWS, 28 May 2024, archive PDF p. 7 [S4] | The 2024 winter crop was planted by November 2023; harvest began in early May 2024. Spring planting ended in April; harvest was expected from August | Direct evidence of previous-autumn planting and later spring-crop harvest |
| FAO GIEWS, 12 July 2010, PDF p. 70, and 25 September 2017, PDF p. 29 [S4] | Spring harvest in August-September; northeastern mountainous harvest could continue to the end of September | A spring comparison should allow a later harvest tail |

The date ranges in these references are not identical. That variation is retained explicitly. It is not resolved by inventing a single national sowing or harvest date, averaging incompatible calendars, or assuming that one year's operational report gives a permanent rule for 1991-2024.

### 3.2 Practical interpretation of growing months

- **Autumn-sown/winter-season wheat:** establishment follows autumn sowing; growth slows or becomes dormant where winter conditions are cold; spring growth resumes before harvest. The 2024 FAO brief reports emergence from dormancy in early March [S4]. USDA describes lowland reproductive development around late April and later upland flowering in May-June [S3]. These are documented examples of timing differences, not exact stage dates imposed on every year.
- **Spring-sown wheat:** establishment occurs after spring sowing, followed by development through spring and summer. An approximate April-August development interval is a project-level interpretation of the sourced planting/harvest ranges, not an independently observed national growth-stage calendar. Earlier and later fields coexist.

In beginner terms: autumn-sown wheat crosses New Year; spring-sown wheat is normally planted and harvested within the same Gregorian year. In this report, "winter" and "spring" describe sowing seasons. A cultivar called spring-type wheat need not establish the same calendar definition as a spring-sown crop.

The policy and monitoring references also use different type/season labels and area/production denominators. They do not establish a fixed national winter/spring mixture throughout our study period. No 80/20 or other constant mixture is assumed or used to combine seasonal variables.

## 4. Assign climate to the wheat harvest year

### 4.1 The year convention

FAOSTAT's crop methodology allocates crop area and production to the calendar year in which all or most of the harvest occurred, even when national sources originally use a split crop year [S5, PDF p. 3, reference-period section]. The project's FAOSTAT `year` is therefore treated as harvest year `Y`, rather than shifting the wheat observations back to planting year.

Do not automatically take the first or second number of every external split-year label. Crop-year and marketing-year labels can use different conventions. For example, the USDA report published during May 2010 calls its production outlook 2010/11 [S3]; that label is not a reason to assign the crop's autumn planting to 2010. This project uses the documented FAOSTAT convention and explicit climate dates.

### 4.2 Explicit matching rules, for a later implementation

For the primary October-June window:

```text
Harvest year Y uses:
    October, November, December in Y - 1
    January, February, March, April, May, June in Y
```

Only the listed months belong to this window. Do not apply a blanket year-shift rule to July-September and accidentally include them. October-December in year `Y` describe establishment for the next autumn-sown harvest, `Y+1`, under this convention.

| Wheat harvest year | Primary winter-oriented climate dates | Spring-sown comparison | Calendar-year baseline |
|---|---|---|---|
| 1991 | October 1990-June 1991 | March-September 1991 | January-December 1991 |
| 2000 | October 1999-June 2000 | March-September 2000 | January-December 2000 |
| 2024 | October 2023-June 2024 | March-September 2024 | January-December 2024 |

The previous autumn is relevant to establishment and water availability. Antecedent winter precipitation can also matter for a spring-sown crop through soil moisture or irrigation supply; the spring comparison alone does not capture that carry-over mechanism [S6].

## 5. Proposed windows: a small, pre-specified comparison

All endpoints below include the whole named month. They are **methodological choices**, not dates quoted as a universal crop calendar.

| Priority | Window for harvest year Y | Months | Reason and main limitation |
|---|---|---:|---|
| Primary | October Y-1-June Y | 9 | Represents autumn establishment, winter conditions, spring development, and much of the main harvest; misses September establishment and later July or spring-crop development |
| Baseline | January-December Y | 12 | Familiar, reproducible comparison; omits previous autumn and includes weather after much of the harvest |
| Secondary spring comparison | March-September Y | 7 | Broadly covers reported spring sowing through late spring-crop harvest; includes post-harvest months for many autumn-sown fields and omits antecedent winter water supply |
| One broader winter sensitivity check | September Y-1-July Y | 11 | Tests the effects of an earlier planting month and a later harvest month; also adds post-harvest weather for early fields |
| Optional development-period diagnostic | March-May Y | 3 | A spring-development proxy motivated by spring regrowth and rainfall timing; not a universal flowering or spring-sown crop season |

The primary window is a transparent national approximation. It is not proven optimal and does not fully represent every wheat system. Using June as its endpoint balances the May-June harvest descriptions with the need for a simple common window; the broader winter check addresses the documented timing uncertainty. Choosing the spring alternative does not turn the national yield series into spring-only yield data.

For the first later analysis, compare the **two primary variables** with the **two baseline variables** as alternative summaries. Keep the spring alternative and broader winter check separate. Do not put every overlapping variable into one analysis or search all possible start/end months for the strongest yield relationship. The optional development diagnostic is a later, explicitly labelled question, not a required expansion of the first comparison.

## 6. Recommended precipitation and temperature variables

### 6.1 Two variables per chosen window

| Proposed field | Definition | Unit |
|---|---|---|
| `winter_precip_mm` | Sum of monthly `precipitation_mm` over October Y-1-June Y | mm over that window |
| `winter_temp_c` | Day-weighted mean of monthly `temperature_c` over the same nine months | degrees Celsius |
| `calendar_precip_mm` | Sum of monthly amounts over January-December Y | mm/year |
| `calendar_temp_c` | Day-weighted mean over January-December Y | degrees Celsius |
| `spring_precip_mm`, `spring_temp_c` | The same operations over March-September Y, for a separate spring comparison | mm and degrees Celsius |

If a secondary window is examined later, use the same two definitions and name its exact months in the output metadata. A March-May temperature mean can describe broad spring warmth; it must not be labelled a measured heat-stress count or a verified flowering-stage temperature.

The processed climate table is already geographically weighted. The next aggregation, if authorized, would be across **time**, not another geographical averaging step:

```text
Seasonal precipitation = sum(monthly_precipitation_mm)

Seasonal mean temperature =
    sum(monthly_temperature_c * days_in_month) / sum(days_in_month)
```

Use `days_in_month` from the processed table. This gives February the correct contribution, including 29 days in leap years. An unweighted mean of monthly temperatures gives short and long months equal influence, so the day-weighted version is preferable for a period mean.

Do not sum the original mm/day rates, average the monthly totals and call the result a seasonal total, or multiply `precipitation_mm` by days a second time. The rate-to-amount conversion was already performed during preprocessing. A national precipitation depth in mm is also not a national water volume.

### 6.2 Interpretation and variables to avoid with these inputs

Precipitation totals are simple indicators of atmospheric water input; they are not measurements of effective crop water, irrigation deliveries, soil moisture, or the timing of snowmelt. The supplied precipitation fields do not separate those processes. Seasonal temperature means describe broad thermal conditions, including winter months in the primary window; they can obscure short, harmful warm or cold episodes. USDA's account of heat and snowmelt stresses illustrates why this distinction matters [S3].

The available monthly mean-temperature and precipitation data cannot directly establish counts of hot days, frost days, dry spells, heatwave duration, or daily crop heat accumulation. Do not invent daily extremes, growth-stage thresholds, snow-water volumes, or irrigation observations from monthly national means. More complex drought indices would need their own justified inputs and method; they are unnecessary for this beginner-level comparison.

### 6.3 Why retain a calendar-year baseline?

It tests whether a simple annual summary tells a different story from a crop-oriented summary. It does not imply wheat grows uniformly through all twelve months. In particular, October-December after the harvest largely describes the next autumn-sown crop. A full calendar-year baseline is therefore a **retrospective descriptive comparison**, not a pre-harvest forecasting feature. Even the common October-June window includes some post-harvest weather for earlier fields.

No seasonal climate values or relationships with yield were computed for this report.

## 7. Regional differences and national-area weighting limits

### Regional calendar differences

- **Warmer lowlands:** development and harvest generally occur earlier than in cooler uplands. USDA's 2010 observations distinguish lowland reproductive development from later upland flowering [S3].
- **Central and northeastern highlands:** cold conditions, snow, and access to land can delay operations. The 1998 FAO/WFP mission describes mixed autumn/spring sowing in Ghor and Bamyan [S7]; the 2017 GIEWS account documents a late northeastern harvest [S4].
- **Northern rainfed areas:** seasonal precipitation timing is important; irrigation changes the connection between local precipitation and crop water. The Afghanistan station-based study links winter snow, spring melt, and agricultural water availability [S6].

Autumn/spring sowing and irrigated/rainfed management are separate classifications. The 1998 assessment reports both irrigated and rainfed spring wheat [S7]. Do not assume that every autumn-sown field is irrigated or every spring-sown field rainfed. Geography, varieties, water availability, and management can change planting decisions across years.

### Limits of the current national climate series

1. **Land area differs from wheat area.** Every square kilometre inside the boundary contributes through its grid-cell weight, including mountains, deserts, and non-wheat land. The national mean is not a measured average over wheat fields. National harvested-area totals do not reveal where wheat is grown.
2. **Useful water signals and irrelevant crop exposure can mix.** Mountain conditions can matter for downstream irrigation [S6], but mountain temperatures are not necessarily temperatures experienced by lowland wheat. The present dataset cannot separate these mechanisms.
3. **Regional conditions are smoothed.** A country mean can conceal local drought or heat and contrasting regional seasons. The eastern/western download division is not a wheat-season or administrative-zone classification. The two files must not be assigned different crop calendars merely because of their filenames.
4. **Coverage is not representativeness.** All 253 cells having complete data proves geographical coverage of the selected polygon; it does not establish ideal crop weights or station-level accuracy. The fixed boundary and coarse native-cell averages retain the limitations already documented during preprocessing.
5. **The outcome mixes sowing systems and source quality.** National yield combines winter- and spring-season production without a separate annual yield for either group. Estimated and external-source flags remain relevant. Annual shares cannot be inferred from one historical percentage in a reference.

Later improvements could use validated wheat-area weights, relevant regional calendars, and separate irrigation or snow information. Those inputs were not obtained or invented here.

## 8. Verified climate availability for all 34 harvest years

The availability check used the existing Python virtual environment and pandas. It enumerated every required `(year, month)` key for each harvest year from 1991 through 2024. It checked presence, finite temperature and precipitation, non-negative precipitation, both coverage fractions equal to 1 within numerical tolerance, 253 valid contributing cells for each variable, and correct calendar month lengths. It did not calculate seasonal summaries or join the measurement tables.

| Window checked | Months required for each harvest year | First harvest-year window | Last harvest-year window | Complete harvest years | Missing required months |
|---|---:|---|---|---:|---:|
| Primary winter-oriented | 9 | Oct 1990-Jun 1991 | Oct 2023-Jun 2024 | 34/34 | 0 |
| Spring comparison | 7 | Mar-Sep 1991 | Mar-Sep 2024 | 34/34 | 0 |
| Calendar baseline | 12 | Jan-Dec 1991 | Jan-Dec 2024 | 34/34 | 0 |
| Broader winter sensitivity | 11 | Sep 1990-Jul 1991 | Sep 2023-Jul 2024 | 34/34 | 0 |
| Optional spring development | 3 | Mar-May 1991 | Mar-May 2024 | 34/34 | 0 |

**Conclusion: the available climate data support every proposed window for all 34 wheat harvest years, 1991-2024.** Keeping 1990 climate was necessary for the first harvest's preceding autumn. It does not add a 1990 wheat observation. No proposed window requires 1989 or 2025 data.

The completeness conclusion is temporal and geographical. It does not validate a single crop calendar for every location, establish the quality of each FAOSTAT estimate, or prove that a seasonal climate variable explains yield. Although 420 climate months exist, a later national annual comparison still has **34 harvest-year observations**, not 420 independent yield observations.

## 9. Methodological assumptions and decisions to retain

- Use the FAOSTAT harvest-year convention and explicit month lists. Preserve the existing wheat year labels and flags.
- Fix the main window, baseline, and limited secondary comparisons from the literature before inspecting yield-climate associations. Record differences between results rather than declaring the largest correlation the true season.
- Use actual month lengths, precipitation amounts already in mm, and day-weighted mean temperatures. Do not repeat spatial weighting or rainfall conversion.
- Treat all fixed windows as national approximations. Crop calendars can vary with elevation, water availability, variety, weather, and farming decisions; the cited documents do not provide a yearly field calendar covering 1991-2024.
- Keep the first future comparison small. Overlapping seasonal variables are correlated and 34 annual records provide limited evidence. Longer-term yield changes, irrigation, inputs, technology, and disruption can also affect yield; a later association alone would not prove a climate effect.
- No window here is claimed to be a ready-to-use forecast cutoff. A forecasting study would need information-availability rules and a separately justified pre-harvest date.

## 10. Verified sources and what each supports

All links below were checked online with permission on 1 December 2026. Relevant document text was retrieved and read. The publication/reference dates below come from the documents, not search-engine age estimates. PDF page numbers refer to the versions inspected; the reference date identifies each brief if the archive is repaginated. Dates were not inferred from an inaccessible calendar image.

- **S1 — FEWS NET (February 2011).** *Livelihoods Zoning “Plus” Activity in Afghanistan*, national seasonal calendar and text on p. 9. Supports broad sowing ranges and elevation-dependent harvest timing. [Verified report, PDF page 9](https://fews.net/sites/default/files/AF_livelihoods%20descriptions_English.pdf#page=9).
- **S2 — Ministry of Agriculture, Irrigation and Livestock (September 2013).** *National Wheat Policy of Afghanistan*, introduction, printed p. 3. Supports an alternative national planting/harvest description; its type/share statements are not used to impose fixed seasonal mixture weights. Hosted by FAOLEX. [Verified policy](https://faolex.fao.org/docs/pdf/afg189837.pdf).
- **S3 — USDA Foreign Agricultural Service (11 May 2010).** *Afghanistan: Above-Average Wheat Production Outlook in 2010/11*. Supports harvest timing, elevation differences, and the importance of spring warmth and snowmelt-related irrigation. It is a dated operational assessment, not a universal annual phenology map. [Verified USDA report](https://ipad.fas.usda.gov/highlights/2010/05/Afghanistan/).
- **S4 — FAO GIEWS, Afghanistan country briefs.** Reference dates **28 May 2024**, **25 September 2017**, and **12 July 2010**. Supports actual cross-year planting, spring-crop timing, and late northeastern harvesting. [2024 brief, PDF page 7](https://www.fao.org/giews/countrybrief/country/AFG/pdf_archive/AFG_Archive.pdf#page=7), [2017 brief, PDF page 29](https://www.fao.org/giews/countrybrief/country/AFG/pdf_archive/AFG_Archive.pdf#page=29), [2010 brief, PDF page 70](https://www.fao.org/giews/countrybrief/country/AFG/pdf_archive/AFG_Archive.pdf#page=70).
- **S5 — FAOSTAT, undated methodology document.** *Agricultural production — Crops primary*, reference-period section, PDF p. 3. Supports assigning area/production to the calendar year of the entire or bulk harvest. [Verified FAOSTAT methodology](https://files-faostat.fao.org/production/QCL/QCL_methodology_e.pdf#page=3).
- **S6 — Chen, Y., et al. (6 February 2023).** *Characterisation of meteorological drought at sub-catchment scale in Afghanistan using station-observed climate data*. PLOS ONE 18(2), e0280522. Supports seasonal and geographical water-supply differences and snowmelt dependence; it is not used as a field-specific wheat calendar. DOI: 10.1371/journal.pone.0280522. [Verified open-access article](https://pmc.ncbi.nlm.nih.gov/articles/PMC9901756/).
- **S7 — FAO/WFP (2 July 1998).** *Crop and Food Supply Assessment Mission to Afghanistan*, East-Central Region section. Supports historical variation in autumn/spring sowing and the presence of both irrigated and rainfed spring wheat. Its percentages are not extrapolated across the full project period. [Verified mission report](https://www.fao.org/4/w9095e/w9095e00.htm).

The sources support a defensible plan, with explicitly stated uncertainty. They do not supply exact sowing and harvest dates for every province and every project year. Recommendations such as October-June and March-September are this project's choices based on that evidence, not purported quotations from a source.

[S1]: https://fews.net/sites/default/files/AF_livelihoods%20descriptions_English.pdf#page=9
[S2]: https://faolex.fao.org/docs/pdf/afg189837.pdf
[S3]: https://ipad.fas.usda.gov/highlights/2010/05/Afghanistan/
[S4]: https://www.fao.org/giews/countrybrief/country/AFG/pdf_archive/AFG_Archive.pdf
[S5]: https://files-faostat.fao.org/production/QCL/QCL_methodology_e.pdf#page=3
[S6]: https://pmc.ncbi.nlm.nih.gov/articles/PMC9901756/
[S7]: https://www.fao.org/4/w9095e/w9095e00.htm

## 11. Dataset preservation and phase endpoint

SHA-256 fingerprints were taken for all ten files under `data`: five original CSVs, two boundary files, and three processed CSVs. They were checked again after writing this report. No data file was changed or added. The before-and-after fingerprints are:

| Existing data file | SHA-256 before and after |
|---|---|
| data/boundaries/afghanistan.geojson | `46f8465da74ecf9da8c1421f699259c48dea9ebf0ff23ef53c4a1c3e63f4a4fb` |
| data/boundaries/afghanistan_source_metadata.json | `0300c6522e55f55a50375894a3c9ad14a5be64bab23c94a8ba9c068a2adfe745` |
| data/eastern_rainfall.csv | `5e19fcd8e4863b18899614a3cd736b0914f8de3fea701f44f0b1fbc9a9bc7bee` |
| data/eastern_temperature.csv | `ab6ec6c939da9935888633b47c3fac88c4a145921314393d5aba77dc5f78f1e4` |
| data/processed/climate_monthly.csv | `34fe26e696b1eeedfc40749bfec99d6dc866fdc8aa95af33fa5f480ae2d7bfe8` |
| data/processed/geographical_weights.csv | `78a7210018d88d4231d14d50d7c3ad4c080c408fe1045611194afff8e896b819` |
| data/processed/wheat_annual.csv | `8777e2c9f3773e6bd2bd955169e47b4fb345e41234039f0cf7a3cd2ba1e339d2` |
| data/western_rainfall.csv | `2f155f0096572c0cd352d4954385ca8213563768b4ec2cf7e2bb4b16dc90ed61` |
| data/western_temperature.csv | `34fa8b83ad54ec5c0bd265014119c4e4453b07e7db3de7638533ad078eddfa2a` |
| data/wheat_yield.csv | `75e746af0950176bba4d82eae2558b104ff12f13e2c2ac3a8e7ed7da6459d044` |

Only `growing_season_report.md` was created. No seasonal dataset or merged table was saved, and no chart, model, or application was developed. This phase ends with the report and the verified methodology plan.
