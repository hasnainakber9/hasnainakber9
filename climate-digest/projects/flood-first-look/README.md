# Flood first look: could radar have told aid teams where to go first?

After the 2025 floods in Punjab, IOM teams needed almost eight weeks (8 September – 31 October) to assess 6,528 villages. This project asks
whether a free satellite list, ready within days, would have put the worst-hit union councils at the top. It checks the list
against what the villages themselves reported.

**Page:** `page/index.html` (interactive map; one file).

## Result
172 union councils, 5,672 villages, 611,026 houses, 102,468 of them reported damaged.

| List | Agreement with reported damage (Spearman, 95% interval) | Damaged houses found in the first 20% of councils |
|---|---|---|
| **Radar: share of land under new water** | **0.58 (0.35 to 0.72)** | **54%** |
| Radar: people near water | 0.43 (0.16 to 0.62) | 44% |
| Close to a large river | 0.20 (−0.08 to 0.48) | 31% |
| Flood-hazard map | 0.12 (−0.15 to 0.40) | 25% |
| Population | 0.10 (−0.08 to 0.28) | 33% |
| Order in which teams really visited | 0.16 | 17% |
| Best possible list | 1 | 72% |

- It meets the bar set in advance in `PLAN.md` (0.5 or more, lower bound above 0.3, better than every pre-flood input).
- **It was useful early.** With images up to 6 September, before the first visit, the first 20% of councils already held 38% of the damage (population: 33%).
  The final 54% needed images to 20 September, because the flood was still moving south. This part was not planned in advance.
- **Machine learning did not help.** Models with all seven inputs reached 0.43 at best in districts they had not seen.
- **It failed in Sudan.** For the record Nile flood of 2020, the same recipe reached only 0.16 (−0.15 to 0.41) across 188 localities and 171,000 damaged
  houses. A better seasonal comparison did not rescue it (0.16). The reason is not settled; see `PLAN.md`.
- **It fails in flash floods.** In Balochistan and Khyber Pakhtunkhwa (2024), agreement was 0.53 overall but 0.10 within districts (Punjab: 0.45).
  It found the right districts, not the right councils. Only 20% of those villages could be matched to a boundary.

- **Update, 23 December 2026.** The free official Copernicus flood map does even better in Punjab than the rule built here: agreement 0.70 (0.56 to 0.79), and 0.67 with images up to 6 September.
  A test on 137 other floods shows that this is an exception: see [`../flood-benchmark/`](../flood-benchmark/).

## Limits
- Village reports come from a few residents per village. They are not house-by-house surveys.
- IOM chose which villages to assess, so councils with no assessment are missing here.
- Villages were linked to boundaries from 2017 by name. `out/matching.csv` lists every match, accepted or not.
- It worked in one flood season in one province and failed in two other events. Nobody should rely on it outside Punjab.
- Radar misses water under trees and between buildings, and floods that drain between passes.

## Run
```bash
pip install earthengine-api geopandas rapidfuzz scikit-learn openpyxl
python3 match_councils.py round7.xlsx Union_Council.shp round6.xlsx   # data/councils.geojson, out/matching.csv
python3 extract_ee.py 7 && python3 extract_ee.py 6                    # data/signals_*.csv (Earth Engine)
python3 extract_dates.py                                              # data/by_date_7.csv
python3 analyse.py                                                    # out/
python3 sudan.py Sudan_Floods_Affected_Localities_10Nov2020.xlsx sdn_admin2.geojson && python3 sudan_test.py   # third event
python3 page/build_data.py Union_Council.shp ne_10m_rivers.zip && python3 page/build.py
```
Data: [IOM DTM Community Needs Identification](https://data.humdata.org/dataset/pakistan-displacement-idps-community-needs-identification-iom-dtm)
(© IOM; village records are not stored here),
[Sudan flood-affected localities 2020](https://data.humdata.org/dataset/sudan-flood-affected-areas-2020) (OCHA, CC BY), [union council boundaries](https://data.humdata.org/dataset/pakistan-union-council-boundaries-along-with-other-admin-boundaries-dataset)
(Alhasan Systems, CC0), Copernicus Sentinel-1, JRC flood hazard and surface water, MERIT Hydro, WorldPop, Google Open Buildings, Natural Earth.
