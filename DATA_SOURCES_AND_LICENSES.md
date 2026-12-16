# Data sources, attribution, and redistribution review

Reviewed on 2 December 2026 (Asia/Kabul). This record describes third-party inputs
and publication conditions. It does not assign a new license to them or certify
rights that the source metadata do not establish. The original data are unchanged.

## FAOSTAT crop statistics

Files: `data/wheat_yield.csv`, `data/processed/wheat_annual.csv`, and the wheat
fields in `data/processed/final_dataset.csv`. The saved export is Afghanistan,
wheat, 1991–2024, from FAOSTAT's Crops and livestock products domain (QCL).

FAO's database terms default to CC BY 4.0 unless dataset metadata specify otherwise,
with attribution and additional conditions. They also identify possible third-party
exceptions. Check the specific export's metadata before redistribution; its X
provenance flag alone neither grants nor removes rights.
[FAO Statistical Database Terms of Use](https://www.fao.org/contact-us/terms/db-terms-of-use/)

Attribution record: FAO, FAOSTAT: Crops and livestock products, Afghanistan wheat
statistics, 1991–2024. [Official data portal](https://www.fao.org/faostat/en/#data/QCL).
The original download/access date and dataset last-update year were not recorded;
do not substitute the date of this licensing review. Restore those fields from
the original retrieval record to complete FAO's prescribed citation format.
No FAO endorsement is implied. Dataset-specific third-party metadata were not
independently recovered through the portal's JavaScript interface.

**Release status:** conditional. Default reuse terms were verified, but the missing
export metadata/citation fields must be resolved or explicitly addressed in the
release decision. The numerical archive is not silently edited or partially
deleted to avoid that issue.

## NASA POWER climate data

Files: the four `data/eastern_*` and `data/western_*` climate CSVs, prepared
monthly/seasonal climate tables, and climate fields of the final dataset.
Headers identify source-native-resolution monthly/annual data for 1990–2024,
T2M temperature and PRECTOTCORR corrected precipitation, with MERRA-2 provenance.

POWER provides free access and publishes a referencing guide that asks for
project credit, the service/version, and access date. It also requests notification
when data are redistributed. No notification was sent: this phase does not publish
or contact providers. A request for notification is distinguished from an invented
account requirement or new license grant.
[POWER homepage](https://power.larc.nasa.gov/) ·
[POWER referencing and redistribution guidance](https://power.larc.nasa.gov/docs/referencing/)

Credit NASA Langley Research Center's Prediction Of Worldwide Energy Resources
(POWER) project, supported by NASA's Earth Science Division. Retain the saved
parameter/unit headers and state the spatial/temporal transformations. The exact
original service release and download date are unavailable. Free access and an
acknowledgment page are not, by themselves, a product-specific license record;
the archived CSVs contain no separate redistribution-license statement. Relevant
NASA policy endpoints attempted during review were not retrievable. No generic
CC license or unconditional public-domain label is assigned here.

**Release status:** attribution guidance verified; retain a definitive applicable
product-use/redistribution policy record before declaring raw-data release fully
cleared. This is a bounded evidence gap, not a claim that NASA prohibits research
sharing or that all NASA-hosted third-party content has identical terms.

## geoBoundaries Afghanistan national polygon

Files: `data/boundaries/afghanistan.geojson`, its accompanying source metadata,
`data/processed/geographical_weights.csv`, and geographical illustrations.
The archived product is gbOpen AFG ADM0, gb80, boundary ID
`AFG-ADM0-96229030`, represented year 2014. The provider lists ArcGIS Hub as
the original source and **Public Domain** in its per-boundary license field.

Separately, geoBoundaries describes collection-level CC BY 4.0/ODbL terms and
requires attribution. Preserve both records; do not relabel every gbOpen boundary
as exclusively CC BY 4.0. The current API reconfirmed the boundary ID, represented
year, source and per-boundary license. The source ArcGIS item and archived download
could not be independently retrieved through the browsing tool during this review.
[geoBoundaries license and attribution](https://www.geoboundaries.org/) ·
[Current matching boundary metadata](https://www.geoboundaries.org/api/current/gbOpen/AFG/ADM0/) ·
[Saved source metadata](data/boundaries/afghanistan_source_metadata.json)

Attribution: Boundary provided by geoBoundaries, gbOpen AFG ADM0, gb80; original
source listed as ArcGIS Hub. Runfola, D., et al. (2020), *geoBoundaries: A global
database of political administrative boundaries*, PLOS ONE 15(4), e0231866.
[Verified journal record](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0231866).
The original geometry is unchanged; projection, intersection and illustrations
are project-derived operations. The map's national land-area weights do not
represent wheat-area shares or official regional yield estimates.

**Release status:** provider metadata support reuse with retained attribution
and notices; underlying source evidence was not independently reconfirmed. Keep
this limitation visible during final release review.

## Derived data, figures, and original project code

Derived tables, figures, and numerical excerpts inherit relevant source
attribution/conditions. Publicly accessible does not mean every input or derived
database can be relicensed under one blanket project license. The preservation
manifests are identity records, not permission certificates.

No project-wide software/documentation license existed before this preparation,
and none is granted on the owner's behalf here. The owner should select a license
for original code and writing before inviting reuse; it must expressly separate
third-party data. An MIT code license and a suitable documentation license are
possible choices for manual consideration, not permissions already applied.

This review supports an informed manual release decision. It does not describe
the current project as unconditionally cleared for redistribution.
