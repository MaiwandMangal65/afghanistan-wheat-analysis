# Afghanistan Wheat Yield Analysis: Geographical Preparation Report

Date: 1 December 2026 (Asia/Kabul).

## 1. Purpose and work completed

`data_inspection_report.md` was read before making changes. That report identified national wheat statistics and regional climate grids whose relationship to Afghanistan's border had not yet been checked.

This phase downloaded a public national boundary, checked its geometry, compared the NASA coordinates, counted points inside and outside the country, and assessed grid-cell coverage. No climate measurement tables were merged, no climate averages were calculated, and no cleaning, charts, machine learning, or application development was performed.

Files added:

- `data/boundaries/afghanistan.geojson`: the full-resolution boundary, saved as downloaded.
- `data/boundaries/afghanistan_source_metadata.json`: the source API response, saved as downloaded.
- `inspect_geography.py`: a commented, repeatable geographical inspection that prints JSON results and does not write to its inputs.
- `geographical_report.md`: this report.

## 2. Boundary source, license, and suitability

### Source and provenance

The selected dataset is geoBoundaries **gbOpen Afghanistan ADM0**, from numbered release **gb80**. ADM0 means the national boundary. geoBoundaries is maintained by William & Mary geoLab and contributors. Its API supplies source and license metadata alongside the download. [Provider](https://www.geoboundaries.org/), [API documentation](https://www.geoboundaries.org/api).

| Source field | Recorded value |
|---|---|
| Country / ISO code | Afghanistan / AFG |
| Administrative level | ADM0 |
| Boundary identifier | AFG-ADM0-96229030 |
| Original source listed | ArcGIS Hub |
| Year represented | 2014 |
| Source integration date reported | 9 May 2024 |
| Build date reported | 6 November 2026 |
| Original boundary license field | Public Domain |
| Metadata API used | https://www.geoboundaries.org/api/gb80/gbOpen/AFG/ADM0/ |

The numbered API was used instead of relying on a changing `current` link. The saved metadata identifies the exact snapshot download below. The represented year describes the boundary; it is not the year of the climate or wheat observations. [Current AFG source record](https://www.geoboundaries.org/api/current/gbOpen/AFG/ADM0/).

Full-resolution file downloaded, not the simplified variant:

[geoBoundaries AFG ADM0 snapshot GeoJSON](https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/AFG/ADM0/geoBoundaries-AFG-ADM0.geojson).

Original source linked by the provider:

[ArcGIS Hub source record](https://hub.arcgis.com/datasets/2b63527870ef416bacf83bcaf388685f_0).

### License and attribution

The saved per-boundary metadata reports the original geometry as **Public Domain**. Separately, geoBoundaries' collection page lists **CC BY 4.0 / ODbL** and requires provider attribution. This report records both statements rather than labelling every collection entry exclusively CC BY 4.0. Original-source licensing is reported from the saved provider record; the ArcGIS page was not independently retrieved. [Provider license and attribution](https://www.geoboundaries.org/#license).

Project attribution: Boundary provided by [geoBoundaries](https://www.geoboundaries.org/), gbOpen AFG ADM0, gb80; original source listed as ArcGIS Hub. Runfola et al. (2020), *geoBoundaries: A global database of political administrative boundaries*, PLOS ONE, [doi:10.1371/journal.pone.0231866](https://doi.org/10.1371/journal.pone.0231866).

### Coordinate reference system

The downloaded GeoJSON explicitly declares `urn:ogc:def:crs:OGC:1.3:CRS84`: WGS84 longitude and latitude in decimal degrees. GeoPandas reads it as `EPSG:4326`. The same horizontal WGS84 coordinates are used for this check, with points constructed as `Point(longitude, latitude)`. Do not reverse them because the CSV lists `LAT` before `LON`. [GeoJSON coordinate order and CRS specification](https://datatracker.ietf.org/doc/html/rfc7946#section-4).

Point containment was checked in geographic coordinates. Physical areas were calculated after an in-memory transformation to the equal-area CRS `EPSG:6933`; square degrees were not treated as square kilometres. A separate WGS84 geodesic area calculation was also made. Neither operation rewrote the GeoJSON.

### Suitability for this project

The dataset is a documented, openly accessible national polygon with source metadata and a fixed download snapshot. It is suitable for a reproducible national climate mask at the much coarser NASA grid scale. The full geometry also retains the narrow eastern extension of the country rather than replacing Afghanistan with a rectangle.

This project uses a fixed 2014-representative boundary for the climate period. It does not reconstruct historical boundaries for each year. geoBoundaries describes individual country downloads as country-representation boundaries; this inspection validates the supplied Afghanistan feature, not every international border against an independent survey. All coverage claims below are relative to this specific downloaded polygon. [Country download policy](https://www.geoboundaries.org/countryDownloads).

## 3. Download and reproducible commands

The initial download was blocked by the execution sandbox's network restriction. It was retried with approved network access. No account, API key, or paid data service was used.

The PowerShell commands used this pattern:

```powershell
New-Item -ItemType Directory -Path .\data\boundaries -Force
Invoke-WebRequest -Uri 'https://www.geoboundaries.org/api/gb80/gbOpen/AFG/ADM0/' -OutFile .\data\boundaries\afghanistan_source_metadata.json -UseBasicParsing
$boundaryMetadata = Get-Content -LiteralPath .\data\boundaries\afghanistan_source_metadata.json -Raw | ConvertFrom-Json
Invoke-WebRequest -Uri $boundaryMetadata.gjDownloadURL -OutFile .\data\boundaries\afghanistan.geojson -UseBasicParsing
```

`New-Item` creates the boundary folder. The first `Invoke-WebRequest` saves source metadata. `Get-Content` and `ConvertFrom-Json` read that metadata so the second request uses the provider's full-resolution download link. The actual download also checked that the response identified `AFG` and `ADM0` before fetching the geometry.

To repeat the geographical checks using the existing virtual environment:

```powershell
.\venv\Scripts\python.exe .\inspect_geography.py
```

The script reuses the NASA metadata reader from `inspect_data.py`. No extra Python packages were installed for this phase. It operates on coordinate sets independently; taking a union of coordinate sets for a coverage audit does not join the temperature, precipitation, or yield measurement tables.

## 4. Boundary verification

| Check | Result |
|---|---|
| JSON structure | FeatureCollection with one feature |
| Feature identifiers | shapeName = Afghanistan; shapeISO = AFG; shapeGroup = AFG; shapeType = ADM0 |
| Geometry type | Polygon |
| Empty geometry | No |
| Geometry validity | Valid; Shapely reports `Valid Geometry` |
| Rings | One exterior ring, no interior holes |
| Coordinate positions actually present | 24,099, including ring closure |
| Raw JSON geometry versus GeoPandas geometry | Exactly equal; no coordinate repair or alteration |
| Westernmost longitude | 60.472083 degrees east |
| Southernmost latitude | 29.377065 degrees north |
| Easternmost longitude | 74.889451 degrees east |
| Northernmost latitude | 38.490792 degrees north |
| Area in EPSG:6933 | 641,868.335560 km2 |
| WGS84 geodesic area | 641,868.303621 km2 |

The bounds and identifiers describe the Afghanistan national feature, including its eastern extension. The two area calculations are close and positive. These are measurements of this digital polygon, not a claim about an official statistical national area. No geometry repair was needed or performed.

There is one source metadata discrepancy: the API lists **24,152 vertices**, while both the raw downloaded GeoJSON and GeoPandas contain **24,099 coordinate positions**. The reason for the difference is not established. The API's reported area, 641,868.333619 km2, is within 0.002 km2 of the equal-area calculation. The discrepancy is recorded for provenance; the downloaded file was not edited to match the metadata count.

## 5. Temperature and precipitation coordinate matching

The comparison uses both unique `(LAT, LON)` pairs and `(YEAR, LAT, LON)` identifiers. Matching only a few rows or matching only the minimum and maximum coordinates would not be sufficient.

| Check | Eastern files | Western files |
|---|---|---|
| Unique temperature coordinates | 228 | 228 |
| Unique precipitation coordinates | 228 | 228 |
| Coordinate sets exactly equal | Yes | Yes |
| Coordinates only in temperature | 0 | 0 |
| Coordinates only in precipitation | 0 | 0 |
| Year-coordinate identifiers exactly equal | Yes | Yes |
| Distinct years in each file | 35: 1990-2024 | 35: 1990-2024 |
| Same full coordinate set every year | Yes | Yes |
| Repeated year-coordinate identifiers in each file | 0 | 0 |
| Complete rectangle of 19 latitudes by 12 longitudes | Yes | Yes |
| Observed spacing | 0.5 degrees latitude, 0.625 degrees longitude | 0.5 degrees latitude, 0.625 degrees longitude |

All coordinates are within valid geographic degree ranges and align with the native MERRA-2 lattice. Every file has 7,980 rows, equal to 228 points over 35 years. Eastern and western coordinate sets share **zero** centres; the temperature and precipitation variables occupy the same locations within each region.

Centre latitude bounds in both regions are 29.5-38.5 degrees north. Centre longitude bounds are 68.125-75 degrees east for the eastern files and 60.625-67.5 degrees east for the western files. The regional labels refer to these download extents, not official administrative divisions.

## 6. Unique grid points inside and outside Afghanistan

For each unique centre, the script constructs `Point(LON, LAT)` and tests the actual national polygon. `contains` identifies strictly interior points; `covers` also includes a point exactly on the border. Border points are shown separately so the rule is explicit. Counts do not multiply locations by 35 years.

| Dataset | Unique centres | Strictly inside | Exactly on border | Outside |
|---|---:|---:|---:|---:|
| eastern_temperature.csv | 228 | 57 | 0 | 171 |
| eastern_rainfall.csv | 228 | 57 | 0 | 171 |
| western_temperature.csv | 228 | 141 | 0 | 87 |
| western_rainfall.csv | 228 | 141 | 0 | 87 |
| Both regions, counted once per location | **456** | **198** | **0** | **258** |

The last row describes unique geography. It is the same for each climate variable; temperature and precipitation are not counted as different geographical points. Because every year has the same coordinates, these counts apply to every year from 1990 through 2024.

## 7. Does the downloaded grid cover all of Afghanistan?

### Point centres and cell footprints are different

NASA documents meteorological data at 0.5 degrees latitude by 0.625 degrees longitude and describes these parameters as spatial grid averages. The native lattice is anchored at 90 degrees south and 180 degrees west. The observed coordinates match that lattice. [NASA POWER methodology](https://power.larc.nasa.gov/docs/methodology/data/sources_meteorology/), [NASA MERRA-2 grid specification](https://ntrs.nasa.gov/api/citations/20220016908/downloads/m2climate_filespec_v2_final.pdf).

For this coverage test, each native centre is represented by the rectangle extending **0.25 degrees north/south** and **0.3125 degrees east/west**. These edges are halfway between adjacent centres. The rectangles are calculated in memory from the documented grid; they are explicitly derived cell footprints, not downloaded boundary features or invented observations.

The boundary extends a little south and west of the outermost centres. Comparing only centre bounds would therefore give a misleading coverage assessment. What matters is whether the surrounding native cells cover the country.

### Footprint results

| Region | Cell footprint longitude range, east | Cell footprint latitude range, north | Share of selected Afghanistan polygon covered |
|---|---|---|---:|
| Eastern | 67.8125-75.3125 degrees | 29.25-38.75 degrees | 28.817136% |
| Western | 60.3125-67.8125 degrees | 29.25-38.75 degrees | 71.182864% |
| Both regions together | 60.3125-75.3125 degrees | 29.25-38.75 degrees | **100.000000%** |

The two regions meet at longitude **67.8125 degrees east**. There is no positive-width gap or positive-area overlap between their native cell footprints. Neither regional subset alone covers the whole country; both together do.

The script also independently enumerates native cells around the national boundary and checks which have a positive-area intersection with it. This checks actual required cells, not just the outer rectangle.

| Coverage check | Temperature | Precipitation |
|---|---:|---:|
| Unique supplied centres across both regions | 456 | 456 |
| Native cells with positive-area national overlap | 253 | 253 |
| Required cells absent from the downloads | **0** | **0** |
| Full country polygon covered by cell footprints | Yes | Yes |
| Uncovered polygon geometry | Empty | Empty |
| Uncovered area | 0 km2 | 0 km2 |

Coverage is complete **relative to the selected boundary and the native-cell interpretation above**. The result applies across all 35 years because the coordinate set is unchanged in every file and year. It does not imply field-level resolution or that a grid average exactly represents local wheat-growing conditions.

### Border cells that a centre-only mask would discard

| Region | Cells with positive-area national overlap | Overlapping cells whose centres are outside |
|---|---:|---:|
| Eastern | 85 | 28 |
| Western | 168 | 27 |
| Both regions | **253** | **55** |

The 198 inside centres are therefore not the complete list of useful cells for an area-based national mean. Another 55 outside-centre cells cover parts of Afghanistan. The remaining 203 supplied cells have no positive-area overlap with the selected national polygon. These are geographical classifications only; no rows were removed.

## 8. Recommended spatial aggregation for the next phase

### Preferred method for national wheat yield

Use **wheat harvested-area weighting** when a reliable spatial wheat-area dataset is available. Weight each climate cell by wheat area within Afghanistan and that cell, preferably accounting for the relevant growing season and, where supported, irrigation/rainfed differences. This focuses the national climate indicator on where wheat is grown instead of giving mountains, deserts, and wheat fields the same influence. Crop-area-weighted country climate averages are an established approach in climate-yield research. [Matiu, Ankerst and Menzel (2017)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5446168/).

No spatial wheat-area dataset is currently present. National FAOSTAT harvested-area totals cannot establish how wheat is distributed across grid cells. Do not invent regional wheat weights from those national totals. A fixed crop-area map, if used later, must be documented as an assumption for a changing 1990-2024 agricultural landscape.

### Defensible baseline using the current geographical inputs

Use a **national area-weighted mean based on each cell's overlap with Afghanistan**:

```text
weight_i = area(cell_i intersect Afghanistan)
national_climate(t) = sum(weight_i * climate_i(t)) / sum(weight_i)
```

Calculate overlap areas in an equal-area projection such as EPSG:6933, or with a suitable geodesic method. Include all 253 positively overlapping cells, including the 55 with outside centres; a cell entirely outside has zero weight. This respects unequal physical cell areas and partial border overlap. Clipping a cell's weight does not create subcell climate observations: its climate value remains the source grid average.

Apply the same geographical weighting rule to both climate variables. Do not simply average all 456 rectangle points, count repeated years as new locations, sum climate rates across locations, or average the eastern and western regional means with arbitrary 50/50 weights. The regions cover different national areas. The existing matching coordinate sets make consistent spatial treatment possible, without requiring any measurement merge during this phase.

Area weighting is a national land-area climate baseline, not a substitute for wheat-area weighting. A later comparison of both methods would help assess sensitivity if suitable crop-area data are obtained. Any later missing measurements should trigger an explicit check of represented weight/area before a mean is accepted, rather than silent renormalization. Spatially averaging temperature retains degrees Celsius; spatially averaging precipitation retains mm/day. Temporal conversion or crop-season aggregation is a separate later step.

Only the method is recommended here. No spatial climate averages, crop masks, or climate-yield comparisons have been calculated.

## 9. File integrity, limitations, and phase outcome

SHA-256 fingerprints were checked before and after geographical inspection. All five original CSVs, the downloaded GeoJSON, and its source metadata remained byte-for-byte unchanged. The five CSV fingerprints also match those recorded during the earlier inspection phase.

| Original CSV | SHA-256 |
|---|---|
| wheat_yield.csv | `75e746af0950176bba4d82eae2558b104ff12f13e2c2ac3a8e7ed7da6459d044` |
| eastern_temperature.csv | `ab6ec6c939da9935888633b47c3fac88c4a145921314393d5aba77dc5f78f1e4` |
| western_temperature.csv | `34fa8b83ad54ec5c0bd265014119c4e4453b07e7db3de7638533ad078eddfa2a` |
| eastern_rainfall.csv | `5e19fcd8e4863b18899614a3cd736b0914f8de3fea701f44f0b1fbc9a9bc7bee` |
| western_rainfall.csv | `2f155f0096572c0cd352d4954385ca8213563768b4ec2cf7e2bb4b16dc90ed61` |

Boundary SHA-256: `46f8465da74ecf9da8c1421f699259c48dea9ebf0ff23ef53c4a1c3e63f4a4fb`.

Source metadata SHA-256: `0300c6522e55f55a50375894a3c9ad14a5be64bab23c94a8ba9c068a2adfe745`.

The remaining methodological limits are the fixed boundary vintage, the provider's vertex-count discrepancy, coarse grid averages, and the absence of spatial wheat-area weights. No geometry defect, coordinate mismatch, missing required native cell, or geographical coverage gap was detected relative to the selected national polygon.

Geographical preparation is complete. The original datasets and previous inspection files were preserved. This phase stops here, before cleaning, measurement merging, climate aggregation, model training, or application development.
