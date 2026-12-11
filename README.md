# Michigan Bridge Condition Change Analysis (2019–2025)

**Miriam Meda · Michigan Technological University**

This project uses Python and GIS to analyze changes in Michigan bridge conditions between 2019 and 2025 using FHWA National Bridge Inventory (NBI) data. It also examines bridge age, traffic volume and potential maintenance priorities.

## Interactive Dashboard

Explore bridge condition changes, geographic patterns, traffic volume and maintenance priorities using the interactive dashboard.

[Launch Interactive Dashboard](https://michigan-bridge-analysis-2019-2025.streamlit.app/)

## Project StoryMap

Explore the complete project methodology, results, maps, limitations and personal reflection through the ArcGIS StoryMap.

[View Project StoryMap](https://storymaps.arcgis.com/stories/bf841508e80c4c049b6f4447b8201757)

## Results

FHWA’s 2019 inventory contains **11,244** records and its 2025 inventory contains **11,397**. A one-to-one join matched **11,143** records. All matched records have an overall rating in both years. The unmatched ID audit lists **101** 2019-only and **254** 2025-only records.

| Overall rating change | Matched records | Share of matched records |
| --- | ---: | ---: |
| Declined | 3,606 | 32.36% |
| Improved | 1,061 | 9.52% |
| Unchanged | 6,476 | 58.12% |
| No comparable rating | 0 | 0.00% |

| Cohort | Good | Fair | Poor | Total |
| --- | ---: | ---: | ---: | ---: |
| 2019 statewide | 4,304 | 5,723 | 1,217 | 11,244 |
| 2019 matched | 4,296 | 5,675 | 1,172 | 11,143 |
| 2025 matched | 3,610 | 6,311 | 1,222 | 11,143 |
| 2025 statewide | 3,778 | 6,369 | 1,250 | 11,397 |

The preliminary screen assigns **3,803 High**, **3,681 Medium**, **3,610 Low** and **49 Needs data review**. The separate high-traffic/decline view contains **1,179** bridges. The matched maps display **11,142** points. 

## Data and definitions

- 2019 Michigan highway bridge file in FHWA’s comma-delimited legacy NBI format. [Inventory landing page](https://www.fhwa.dot.gov/bridge/nbi/ascii2019.cfm) · [MI19.txt](https://www.fhwa.dot.gov/bridge/nbi/2019/delimited/MI19.txt)
- 2025 Michigan highway bridge file in SNBI GeoJSON format. [Inventory landing page](https://www.fhwa.dot.gov/bridge/nbi/nbi_data_2025.cfm) · [MI25.geojson](https://www.fhwa.dot.gov/bridge/nbi/2025/GeoJSON/MI25.geojson)
- FHWA defines the condition score as the minimum valid deck, superstructure, substructure or culvert rating. Good is 7–9, Fair is 5–6 and Poor is 0–4. This project counts bridge records. FHWA’s NHS performance measures use deck area. [FHWA condition definitions](https://www.fhwa.dot.gov/tpm/faq.cfm) · [SNBI specifications](https://www.fhwa.dot.gov/bridge/snbi/snbi_march_2022_publication.pdf) · [Legacy Coding Guide](https://www.fhwa.dot.gov/BRIDGE/mtguide.pdf)
  
## Methodology

The project followed a six-stage Python and GIS workflow:

1. **Data collection and preparation:** Imported the 2019 and 2025 FHWA bridge inventory datasets using Pandas and GeoPandas.
2. **Data cleaning and matching:** Standardized field names, validated data values and matched records using unique bridge structure identification numbers.
3. **Condition change analysis:** Calculated overall condition ratings using the lowest applicable component rating and classified bridges as improved, declined or unchanged.
4. **Age, traffic and maintenance priority analysis:** Examined bridge age, average daily traffic and condition ratings to develop preliminary maintenance priority categories.
5. **Spatial analysis and visualization:** Generated maps, statistical charts, CSV files and GeoPackage datasets.
6. **Dashboard development:** Developed an interactive dashboard using Streamlit, Folium and Altair, deployed through Streamlit Community Cloud.

### Maintenance Priority Criteria

| Priority | Criteria |
| --- | --- |
| High | Poor condition or Fair condition with more than 5,000 vehicles per day |
| Medium | Fair condition with up to 5,000 vehicles per day |
| Low | Good condition |
| Needs data review | Missing condition rating or Fair condition with unavailable traffic information |

These criteria provide a preliminary screening approach rather than an official engineering assessment.

## Assumptions and Limitations

- Bridge structure identification numbers were used to match records between the two inventory years.
- Condition changes were calculated using numerical condition ratings rather than changes in Good, Fair and Poor categories alone.
- One matched bridge record with invalid coordinates was retained in the attribute analysis but excluded from spatial visualization.
- A total of 82 matched records with missing or invalid 2025 traffic information were excluded from the traffic analysis.
- Reported traffic counts may have been collected before 2025.
- Comparing two inventory years does not capture intermediate condition changes.
- The maintenance priority classification does not account for detailed engineering assessments, maintenance history or repair costs.
- Relationships between bridge age, traffic volume and condition do not establish the causes of deterioration.

## Data Validation and Verification

Data validation and verification procedures were incorporated to improve the accuracy, consistency and reproducibility of the analysis.

The recorded verification results include:

- 11,143 successfully matched bridge records.
- 11,143 records with comparable condition ratings.
- 11,142 records with valid geographic coordinates for mapping.
- 11,061 records with valid 2025 traffic information.
- Zero differences between calculated 2025 overall condition ratings and FHWA ratings.
- Zero differences between calculated 2025 condition categories and FHWA categories.

The repository includes `verify_project.py` and `verify_dashboard.py` to support verification of the analytical outputs and dashboard.

Additional data documentation is available in `metadata.json` and `outputs/summary.json`.

## Run locally

Extract the ZIP, open a terminal in the project folder and use Python 3.12. Create and activate a virtual environment using your preferred shell, then run:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open [the local dashboard](http://localhost:8501). Its five tabs are **Overview**, **Interactive Map**, **Condition Analysis**, **Traffic & Priority** and **Downloads**. The dashboard uses the included exports. Internet access is required for the Folium map’s external browser resources and OpenStreetMap tiles.

To rebuild the exports, open the notebook in Jupyter and run all cells in order with the project folder as the working directory. You can also run it from the terminal:

```sh
python -m nbconvert --to notebook --execute --inplace Bridge_Condition_Analysis.ipynb
python verify_project.py
python verify_dashboard.py
```

The notebook imports `bridge_analysis.py` and writes generated files under `outputs/`. Source files under `Data/` are checked against their verified SHA-256 hashes. Set the bridge ID column to **text** when importing a CSV to preserve leading zeros.

## Delivered files

| File or folder | Contents |
| --- | --- |
| `Data/` | Original FHWA input files |
| `Bridge_Condition_Analysis.ipynb` | Executed analysis, counts and visual previews |
| `bridge_analysis.py` | Source validation, matching, ratings, screening and exports |
| `app.py`, `.streamlit/config.toml` | Dashboard and original visual theme |
| `outputs/Michigan_Bridge_Analysis_2019_2025.csv` | All matched records with conditions, change and data-quality fields |
| `outputs/Michigan_Bridge_Priority_Analysis.csv` | Same matched cohort with screening fields |
| `outputs/Michigan_Bridge_Conditions_2025.gpkg` | Matched `bridge_conditions` and full `statewide_2025` layers. Rejected locations have null geometry |
| `outputs/Michigan_Bridge_Conditions_2025_Clean.gpkg` | Matched `bridge_conditions` layer with valid points only |
| `outputs/*.png` | Three maps and four charts |
| `outputs/summary.json` and supplemental CSVs | Cohort counts, age and traffic summaries, unmatched bridge IDs and rejected 2025 coordinates |
| `metadata.json` | Source hashes, field mappings and data documentation |
| `verify_project.py`, `verify_dashboard.py` | Export and dashboard verification |

## Use and interpretation

The screening categories are exploratory academic results. They do not determine safety, closures, inspection requirements or actual maintenance schedules. A bridge’s condition reflects the latest observation available in each inventory, and traffic may come from an earlier count year. Unmatched IDs can reflect inventory or identifier changes as well as real changes in the bridge population.

## AI Assistance Disclosure

AI tools assisted with coding, debugging, code revision, execution, validation and project documentation.
