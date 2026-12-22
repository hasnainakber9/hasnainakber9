# Hot is not the same as poor: surface heat and neighbourhood wealth in nine Pakistani cities

**Question.** Heat action plans often assume that a city's poorest neighbourhoods are its hottest, and use satellite
heat maps to decide where shade, trees and cooling centres go. Does that hold in Pakistan's large cities when open
satellite heat data is laid over an open wealth map?

**Short answer (23 Dec 2026).** No, not at the scale open data allows. On Meta's Relative Wealth Index (cells of about
2.4 km), the "richest" cells are the dense city core, and the core is the heat island. Results and limits:
[`results.md`](results.md). Abstract built from them: [`../../applications/jccpe-2027/abstract.md`](../../applications/jccpe-2027/abstract.md).

## Data
| What | Source | Notes |
|---|---|---|
| Neighbourhood wealth | Meta Relative Wealth Index (HDX, "India and Pakistan" file) | Bing tiles at zoom 14, about 2.1 × 2.4 km here; each cell has an error estimate (mean 0.51, as large as the spread inside a city) |
| Surface temperature | MODIS Aqua MYD11A2, day (about 13:30) and night (about 01:30), April–June 2021–2025; Landsat 8/9 as a daytime check | Land-surface temperature, not air temperature |
| Greenness and land cover | MODIS Aqua MYD13Q1 NDVI; ESA WorldCover 2021 | Built-up, tree, crop and bare shares per cell |
| People | WorldPop 2020, 100 m | Lower than the 2023 census in Karachi |
| Geography | SRTM elevation; distance to water (JRC Global Surface Water) | Controls |

Cities: Karachi, Lahore, Faisalabad, Rawalpindi-Islamabad, Multan, Peshawar, Gujranwala, Hyderabad, Quetta.
Urban cells are those with 1,000 or more residents per km²: 1,227 cells, 38.3 million people.

## How to run
```bash
pip install -q --ignore-installed httplib2 earthengine-api && pip install -q scipy statsmodels matplotlib
# 1. Download the wealth index (about 20 MB) from https://data.humdata.org/dataset/relative-wealth-index
#    ("India and Pakistan_relative_wealth_index.csv") and save it as data/ind_pak_rwi.csv
python3 extract_ee.py     # Earth Engine; needs EE_SERVICE_ACCOUNT_KEY and EE_PROJECT; about 3 minutes
python3 analysis.py       # about 1 minute; writes out/ and figures/
```
The wealth index file and the cell-level tables that carry it are not stored in this repository; check its licence
on the HDX page before sharing cell-level data. Aggregate results are in `out/`.

## Method in brief
- Every comparison is **inside a city** (city fixed effects) and weighted by population.
- Wealth fifths are formed inside each city so that each holds a fifth of its residents.
- Intervals come from a **spatial block bootstrap**: cells are grouped into 3 × 3 blocks of neighbours (about 6.5 km)
  and whole blocks are resampled inside each city (2,000 draws for the headline gaps), because neighbours are not independent.
