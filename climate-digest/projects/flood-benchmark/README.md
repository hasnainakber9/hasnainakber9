# Flood benchmark: do satellite flood maps show where homes were damaged?

Flood maps from radar satellites against official counts of damaged homes, in every flood since October 2016 with open records for small areas in the United States and Brazil:
**137 floods, 13,713 ZIP code areas and municipalities, 1.5 million damaged homes.** (Some areas flood more than once, which gives 20,826 rows.) Planned in writing before any flood number was computed (`PLAN.md`).

**Dataset:** [`dataset/`](dataset/DATASHEET.md), ready for models, with fixed test folds, a scoring script, a baseline and a notebook. **Page:** `page/index.html` (one file, pick any flood). **Paper:** `paper/paper.pdf`.

## Result

| List | Agreement with damaged homes per 1,000 people (average of 122 floods, 95% interval) | Damaged homes in the first fifth of areas |
|---|---|---|
| Official Copernicus flood map (GFM) | 0.10 (0.06 to 0.14) | 32% |
| Simple radar rule (the one from Punjab) | 0.05 (0.01 to 0.09) | 41% |
| Flood-hazard map | 0.06 (0.02 to 0.10) | 40% |
| Rain | 0.16 (0.12 to 0.20) | 48% |
| **Homes damaged in earlier disasters** | **0.26 (0.22 to 0.30)** | **50%** |
| Population | | 46% |
| Model on all signals, storms not seen | 0.31 (0.27 to 0.35) | 49% |

- **Flood maps are a poor guide to damage in general.** By the rule fixed in advance, both maps fall far below the bar (0.3 for "poor", 0.5 for "good").
- **The radar is blind where most people live.** The Copernicus exclusion mask covers 75% of the ground in the area where the average person lives. In the five floods where it covers less than half,
  the official map reaches 0.39.
  How common such ground is in the rest of the world, district by district: [`../radar-blind/`](../radar-blind/).
- **Adding the map to population makes the list worse.** Ordered by flooded share × people, with dry-looking areas by population, the first fifth holds 41% of damaged homes. Population alone gives 46%.
- **Taking away the water of a normal year does not help** (+0.003, planned as Amendment 3 in `PLAN.md`).
- **On the Indus plain the map works.** Punjab 2025: 0.69, and 0.67 with images from before the first village visit. Sindh 2022: 0.55 (0.11 to 0.86, only 23 districts). The mask covers 8% and 25% there.
  Khyber Pakhtunkhwa and Balochistan 2024: 0.40. Sudan 2020: 0.30.
- **A trained model gains little** (+0.05 over earlier damage) and does not carry over from one country to the other.
- **15 floods could not be tested**, because there were too few radar images. Among them is the largest one in Brazil (Rio Grande do Sul 2024).

Exact values, with every flood: `out/`.

## Limits
- FEMA counts homes of people who applied for help and were inspected. Brazilian towns report their own numbers. Rain, sewers and landslides are mixed into both.
- Only free Sentinel-1 radar was tested. Satellites that pass more often, or maps drawn by experts, may do better.
- Areas are large. A map can still be useful inside one of them.
- What the mask covers, open areas, the Punjab timing and `checks.py` are exploratory. The official map was added after 66 floods, before any of its numbers were seen (Amendment 1). Sindh was planned before
  its numbers were seen (Amendment 2).

## Run
```bash
pip install earthengine-api geopandas pyarrow rasterio scikit-learn statsmodels python-docx
python3 events.py RAW                                   # choose floods from the damage records -> data/events.csv, data/areas.csv
python3 extract.py ZCTA.parquet MUNICIPALITIES.parquet  # radar rule, rain, hazard and more (Earth Engine) -> data/sig/
python3 gfm.py ZCTA.parquet MUNICIPALITIES.parquet      # official Copernicus map and its mask (EODC, no key) -> data/gfm/
python3 extract_iom.py SDN.geojson && python3 gfm_iom.py SDN.geojson && python3 punjab_official.py && python3 sindh.py Tehsil_Boundary.shp
sh run_all.sh ZCTA.parquet MUNICIPALITIES.parquet SDN.geojson   # all results, page and paper from data/
```
`RAW` holds the FEMA records by disaster (`fema/<number>.csv`), the FEMA declarations and housing summaries, the Census ZIP to county table, and the Brazilian atlas. `events.py` lists the exact files.

## Data
[OpenFEMA](https://www.fema.gov/about/openfema) (Individuals and Households Program valid registrations v2, housing assistance, declarations), [Atlas Digital de Desastres no Brasil](https://doi.org/10.5281/zenodo.23857290) (CC BY),
[Global Flood Monitoring](https://global-flood.emergency.copernicus.eu/) through [EODC](https://stac.eodc.eu/), Copernicus Sentinel-1, JRC flood hazard map, NASA IMERG, WorldPop, ESA WorldCover, MERIT Hydro, IBGE and US Census
boundaries, IOM DTM, OCHA, PDMA Sindh. This product uses the FEMA OpenFEMA API, but is not endorsed by FEMA. No household records are stored here, only counts per area.
