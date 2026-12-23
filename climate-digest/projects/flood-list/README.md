# Flood list: from two dates to two lists of districts, in one minute

```
pip install numpy pandas pyproj rasterio
python3 flood_list.py PRY 2026-12-08 2026-12-22
python3 flood_list.py PAK 2025-08-26 2025-09-20 --box 69 27.5 75.5 33 --normal 2
```

No key and no account. It reads every map of the Copernicus flood service for those days and writes one table and two lists:

1. **Where the satellite can see:** districts in order of the share of ground under flood water.
2. **Where a blank map means nothing:** districts where more than half of the ground near homes is hidden from radar (buildings, trees, slopes; see [`../radar-blind/`](../radar-blind/)).
   They are in order of the number of people on land that a river floods about once in 100 years.

It works for 157 countries and territories with UN district codes (P-codes), so the table joins other humanitarian data directly.
All of Paraguay takes 45 seconds on four cores.

`--normal 2` takes away the water that the same days had in the last two years. In September 2025 the map shows 24% of Shikarpur (Sindh) under water. In the same weeks of 2023 and 2024 it was 9% and 15%,
probably rice. In Sialkot, which did flood, it was 0.2%. **Use it to look for false water, and not to rank places.** In a planned test on 109 floods it did not improve the order (+0.003), and in one flood it ruined it
([Amendment 3](../flood-benchmark/PLAN.md)).

## A test on a flood that was happening: Paraguay, December 2026
The plan was written before the comparison ([`PLAN_PARAGUAY.md`](PLAN_PARAGUAY.md)). The lists cover 8 to 22 December. The ground side is
[report no. 70 of Desastres Anunciados](https://desastresanunciados.org/situacion/2026-12-22-diario/) by Dr Angelina Trinidad Da Silva, which names every place with published effects in the last week.
Matched by name, that is 78 of 250 districts.

| List | Chance that a reported district stands above an unreported one (0.5 is chance) | Reported among the first 25 |
|---|---|---|
| Share of ground under water (satellite) | 0.66 (0.58 to 0.73) | 18 |
| **People on flood-prone land (no satellite)** | **0.77 (0.71 to 0.83)** | **20** |
| Rain, most in three days (model) | 0.60 (0.52 to 0.67) | 7 |
| Population | 0.54 (0.46 to 0.62) | 17 |

- By the rule fixed in advance, 0.66 lies between "useful" (0.7) and "not useful" (0.6).
- In the 24 districts where the satellite can see it reaches 0.74, but with so few districts the interval is wide (0.49 to 0.95).
- 89% of the reported families live in the other 226 districts, where it mostly cannot see (highest published figure per district).
- After this test, list 2 was changed from rain to people on flood-prone land. That choice was made on this flood and needs another one to confirm it.
- The rain model misses the extremes: 102 mm in Villalbín, where 462 mm were measured.

Page for Paraguay, in Spanish and English: `page/paraguay.html`. The table of reported places is not copied here because it belongs to its author.

## Files
| File | What it does |
|---|---|
| `flood_list.py` | The tool |
| `data/districts.tif`, `data/districts.csv` | 30,674 districts on a 0.01 degree grid (4 MB), with people, flood-prone people and hidden ground. Built by `make_districts.py` |
| `match_paraguay.py`, `test_paraguay.py`, `test/` | The test |
| `page/` | Builds a page from one run and a text file |

## Limits
- It counts water and people at risk. It does not count damaged homes. In [137 floods](../flood-benchmark/) this map said almost nothing about damage where the ground was mostly hidden.
- Water that drains before the satellite passes (every 6 to 12 days) is missed. Rice fields and wetlands can look like a flood.
- The map of flood-prone land covers rivers, and ignores dams and flood walls. Coasts and city streets are not in it.
- 1,455 very small districts (city wards, small islands) are smaller than one grid cell and do not appear.
- New municipalities are inside the old ones until the UN boundaries are updated.

Sources: Copernicus Global Flood Monitoring (EODC), UN common operational boundaries (OCHA, edge-matched by fieldmaps.io), GHS-POP 2020 and flood hazard map (Joint Research Centre), rain from Open-Meteo.
