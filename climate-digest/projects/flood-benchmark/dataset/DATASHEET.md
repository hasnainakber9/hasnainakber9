# FloodHomes: which places did a flood damage most?

An open benchmark. For 137 floods in the United States and Brazil since October 2016 it joins **official counts of damaged homes** in ZIP code areas and municipalities with what satellites, rain and
terrain say about the same places. The task is to put the areas of a flood in order of damage. Four floods in Pakistan and Sudan are a distant test.

```
python3 baseline.py                      # every list and the model to beat, 16 seconds
python3 score.py predictions.csv         # your own: columns flood, area, score
```

## Tables
| File | Rows | One row is |
|---|---|---|
| `floods.csv` | 137 | a flood: dates, state, storm, test fold, and `scored` = 1 if the radar had enough images |
| `areas.csv.gz` | 20,253 | one area in one flood (areas with at least 100 people) |
| `areas_abroad.csv` | 496 | the same for Punjab 2025, Khyber Pakhtunkhwa and Balochistan 2024, Sindh 2022, Sudan 2020 |

| Column | Meaning |
|---|---|
| `homes_damaged`, `damage_per_1000` | **the outcome**: homes with flood damage, and per 1,000 people |
| `people`, `area_km2` | WorldPop 2020 population, land and water area |
| `radar_flooded`, `radar_people_near_water` | share of land, and of people, with new water in a simple Sentinel-1 rule |
| `radar_seen`, `radar_images`, `radar_first_day` | share of the area seen in the flood window, number of passes, days from the start to the first one |
| `copernicus_flooded` | share of observed ground under flood water on the official map (Global Flood Monitoring) |
| `copernicus_hidden` | share of ground that the official map cannot check |
| `copernicus_same_days_before` | `copernicus_flooded` in the same days of the one and two years before, on average |
| `rain_3_days_mm` | most rain in any three days (IMERG) |
| `flood_zone`, `flood_zone_people` | share of land, and of people, that a river floods about once in 100 years |
| `height_above_river_m`, `flat`, `trees`, `built` | terrain (MERIT Hydro, Copernicus DEM) and land cover (WorldCover) |
| `homes_damaged_before` | homes damaged in all earlier disasters on record (only United States and Brazil) |

`area` is a ZIP code tabulation area (2020), a Brazilian IBGE municipality code, or the code of the source abroad.

## Tasks and score
1. **Storms not seen.** Five fixed folds in `floods.csv`. All floods of one storm are in the same fold.
2. **Country not seen.** Train on one country, test on the other.
3. **Far away.** Train on both, test on Pakistan and Sudan.

Every flood has the same weight. `agreement` is Spearman's rank correlation with damage per 1,000 people. `found` is the share of all damaged homes in the first fifth of areas when they are ordered by score × people.
The intervals come from resampling storms.

| Task | List or model | Agreement | Damaged homes found in the first fifth |
|---|---|---|---|
| 1 storms not seen | population only | none | 46% (42 to 50) |
| 1 storms not seen | simple radar rule | 0.05 (0.01 to 0.09) | 40% (37 to 44) |
| 1 storms not seen | flood zone | 0.06 (0.02 to 0.09) | 41% (37 to 45) |
| 1 storms not seen | Copernicus flood map | 0.09 (0.05 to 0.13) | 41% (37 to 45) |
| 1 storms not seen | rain | 0.16 (0.12 to 0.20) | 47% (44 to 51) |
| 1 storms not seen | homes damaged before | 0.26 (0.22 to 0.30) | 50% (46 to 54) |
| 1 storms not seen | gradient boosting | 0.33 (0.30 to 0.37) | 52% (48 to 55) |
| 2 trained on BRA, tested on USA | gradient boosting | 0.14 (0.12 to 0.17) | 47% (43 to 50) |
| 2 trained on USA, tested on BRA | gradient boosting | 0.22 (0.16 to 0.28) | 57% (44 to 70) |
| 3 Pakistan and Sudan | population only | none | 30% (21 to 36) |
| 3 Pakistan and Sudan | flood zone | 0.11 (0.04 to 0.17) | 32% (24 to 44) |
| 3 Pakistan and Sudan | rain | 0.22 (0.16 to 0.29) | 36% (35 to 39) |
| 3 Pakistan and Sudan | gradient boosting | 0.37 (0.26 to 0.51) | 41% (32 to 50) |
| 3 Pakistan and Sudan | simple radar rule | 0.43 (0.26 to 0.55) | 38% (30 to 52) |
| 3 Pakistan and Sudan | Copernicus flood map | 0.48 (0.34 to 0.62) | 44% (32 to 56) |

The best possible list would find about 83% in task 1. Areas without an observation count as dry, and equal scores are put in order of population. That is why the official map finds 41% here and 32% in the paper, where equal areas share a place.

Use `homes_damaged`, `damage_per_1000` and other floods of the same storm only for training. `homes_damaged_before` looks only at earlier disasters.

## Where the outcome comes from
- **United States:** Individuals and Households Program of FEMA (OpenFEMA, version 2). A record is a household that applied for help. We count homes where the inspection found flood damage, and keep only the count per ZIP code.
  All ZIP codes in the declared counties are included, also those without a damaged home.
- **Brazil:** Atlas Digital de Desastres no Brasil (copy on [Zenodo](https://doi.org/10.5281/zenodo.23857290)). Homes damaged and destroyed, declared by municipalities. Only municipalities that reported are included.
- **Pakistan:** village assessments of the International Organization for Migration (2024, 2025), final report of the disaster authority of Sindh (2022). **Sudan:** counts of the UN humanitarian office (2020).

## Who is missing
- People who did not apply for help, or could not. In the United States access to this help is uneven ([Drakes et al., 2021](https://doi.org/10.1016/j.ijdrr.2020.102010)).
- Brazilian municipalities that never filed a report.
- Damage from rain, sewers and landslides is mixed with flood damage. No satellite map could reach a perfect score, and we do not know how high the ceiling is.

## Do not use it to
- decide who gets help, or to score single households. The rows are areas.
- say that a place without a count had no damage.

## Versions, licence, contact
Version 1.0, December 2026. The author will set the licence when the dataset is released with a DOI. Proposed: CC BY 4.0 for the tables and MIT for the code, with one exception.
**The exception:** `height_above_river_m` comes from [MERIT Hydro](https://global-hydrodynamics.github.io/MERIT_Hydro), which allows either CC BY-NC 4.0 or ODbL 1.0. Leave that column out for a release under CC BY.

Terms of the sources to check again before release: FEMA (this product uses the FEMA OpenFEMA API, but is not endorsed by FEMA), the Brazilian atlas on Zenodo, IOM, OCHA and PDMA Sindh reports, Copernicus and the Joint Research Centre,
NASA IMERG, WorldPop, ESA WorldCover.

Paper: `../paper/paper.pdf`. Plan written before the tests: `../PLAN.md`. Questions: open an issue in the repository.
