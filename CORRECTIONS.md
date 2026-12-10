# Corrections, verification and limitations

## Source verification

On December 5, 2026, the two included input files were independently downloaded from the FHWA URLs listed in `metadata.json`. Both downloaded copies matched their corresponding ZIP inputs byte for byte by SHA-256. The row counts match FHWA’s Michigan download listings. The 2019 statewide condition counts agree with FHWA’s published all-highway-system counts. The 2025 computed score and class agree with published BC13 and BC12 for every row. [FHWA 2019 condition table](https://www.fhwa.dot.gov/bridge/nbi/no10/condition19.cfm) · [FHWA 2025 downloads](https://www.fhwa.dot.gov/bridge/nbi/nbi_data_2025.cfm)

## What changed

| Area | Correction |
| --- | --- |
| Notebook and project paths | Replaced the incremental notebook with one ordered workflow. Fixed the case-sensitive `Data/` path. Removed package-install cells and cells that rewrote `app.py`. |
| Overall condition | Replaced competing three- and four-component calculations with a single minimum of valid deck, superstructure, substructure and culvert codes. Zero is a valid rating. `N` is not applicable. Blank, null and unexpected codes provide no numeric rating. A record needs at least one valid component for an overall score. Unexpected-code counters distinguish invalid nonblank codes from not-applicable and blank values. |
| Matching | Kept the structure identifier as text, stripped surrounding whitespace and validated uniqueness before a one-to-one exact join within Michigan. A duplicate or empty ID stops processing. The unmatched CSV retains IDs from both inventories for review. |
| Change | Subtracted 2019 from 2025. Negative is Declined, positive is Improved, and zero is Unchanged. A missing score in either inventory is No comparable rating. The transition matrix instead compares Good/Fair/Poor classes, so a numeric change within one class remains on the matrix diagonal. |
| Mapping | Validated 2025 GeoJSON Point coordinates against their reported longitude/latitude and checked them against a broad Michigan envelope of −91 to −82° longitude and 41.5 to 49° latitude. The point at −9.030556°, 42.2078° for bridge `000000000000999` is excluded from spatial display. Its bridge record remains in the comparison and the full GeoPackage with null geometry. The 2019 coordinate for that ID was available but was not substituted. Two 2019 locations also failed the coordinate screen. The 2019 coordinates are diagnostic only. |
| Traffic | Changed the screening and dashboard to the carried highway traffic reported in the 2025 inventory. Each 2025 bridge has exactly one highway feature whose relationship is carried. Preserved raw traffic values and count years from both snapshots in the exports. Use nonnegative whole-vehicle traffic only when the count year is a whole year between 1900 and the inventory year. This keeps valid, dated zeros and treats undated zeros as unknown. Counts are vehicles/day. Among matched bridges, 82 lack usable 2025 traffic and 88 lack usable 2019 traffic under this rule. |
| Age | Used 2025 minus the 2025 inventory’s year built. Kept years from 1800 through the inventory year for this dataset. All matched records have a usable 2025 construction year. Age does not reset automatically at rehabilitation and represents a whole-year approximation. |
| Outputs and dashboard | Rebuilt the maps, charts, tables and spatial exports from the same records. Removed the alternate scoring system and repeated app calculations. The original five tabs, teal/navy theme, header, sidebar, metrics, filters, maps, transition table and downloads remain. The Overview’s condition chart uses the statewide 2025 inventory and explicitly labels its denominator. |

## Preliminary maintenance screening

| 2025 condition | Usable traffic reported in 2025 inventory | Category |
| --- | --- | --- |
| Poor | Any or unavailable | High |
| Fair | Above 5,000 vehicles/day | High |
| Fair | At or below 5,000 vehicles/day | Medium |
| Fair | Unavailable | Needs data review |
| Good | Any or unavailable | Low |
| No rating | Any or unavailable | Needs data review |

The 5,000 vehicles/day threshold follows the boundary used in the original dashboard’s high-traffic exploration. This revision uses a single fixed rule with 2025 inventory traffic for consistency. The high-traffic decline table and map apply the same traffic threshold but describe the subset with a declining numeric rating. They are separate from the screening categories.

## Verification and remaining limits

- Ran each code cell in order in an in-process IPython session and stored the outputs in the notebook. The standard subprocess kernel could not open its ZeroMQ transport in this environment. The analysis and verification scripts completed successfully.
- Checked the CSV and GeoPackage attributes against the rebuilt tables, and checked point geometry, coordinate values, CRS, row counts and membership. Checked the age and traffic CSV aggregates and opened the PNGs programmatically for integrity.
- Ran Streamlit’s AppTest against all five tabs. It verified the headline totals, transition total, download controls, map record counts, filter results and empty selections. Live browser rendering, tile loading, and actual download clicks were not verified. The local browser binary was unavailable and the browser download was blocked. ArcGIS Pro import and cloud deployment were outside the test environment.
- The ID match establishes inventory continuity by identifier only. There was no external structure-by-structure confirmation of renamed, replaced or reconstructed bridges. The coordinate envelope and agreement check catch obvious anomalies. They do not establish surveyed accuracy or confirm that every point lies within Michigan’s legal boundary.
- Construction year, inspections and traffic counts were not independently field-verified. Old traffic counts can be valid reports while being poor proxies for current usage. Recorded condition changes can reflect inspection timing, reporting changes or work performed. A two-snapshot comparison cannot determine causes or continuous trends.
- FHWA rating definitions support inventory condition categories. Actual maintenance and safety decisions require engineering review and additional information such as inspection findings, load restrictions and detour consequences. The screen has no official agency endorsement.

## AI assistance disclosure

ChatGPT assisted in auditing the original project, checking FHWA documentation and downloaded input files, restructuring the Python and notebook workflow, revising the existing dashboard, building tests, and drafting the documentation. Counts, figures and tables were generated from the included FHWA records by the executed code. Miriam Meda is the original project author.

## Expanded academic notebook
The notebook now exposes the analysis in 44 cells and was executed successfully in a standard Python kernel. The original corrected summary.json was reproduced exactly. Dashboard code and maintenance screening rules were retained. Live dashboard browser behavior was not retested in this revision.
