# Pakistan by tehsil: where to trust the flood map, and where to send people

A page and a table for the months before the monsoon, in English and Urdu. For each of the 576 tehsils it answers three questions: can the satellite see the ground, how many people live where a river can flood, and in how many of the last ten monsoons did the official map show water.

## What it shows

- **68 of the 78 million people on flood-prone land live in tehsils where the map can be used** (less than 30% of the ground near them is hidden from the radar).
- **In 199 tehsils, home to 47 million people, a blank map means nothing.** These are the hills of Gilgit-Baltistan, Khyber Pakhtunkhwa and Azad Kashmir, and the big cities. All four tehsils of Buner have a clean record of 0 in 10 monsoons. Flash floods killed at least 228 people there in August 2025.
- **In 97 tehsils the map shows water in at least 8 of 10 monsoons.** Water there is the usual state, and it can be rice or irrigation. Compare with a usual year before calling it a flood.

## The test, planned before the maps were made (`PLAN.md`)

Would a list made in May have found the places that were damaged later? The history stops before each flood. Rank agreement with damaged homes per person, 1 is perfect, 0 is chance:

| List | Punjab 2025, 172 councils | Sindh 2022, 23 districts |
|---|---|---|
| Water in an average past monsoon | 0.28 (0.14 to 0.42) | 0.25 (−0.22 to 0.66) |
| Number of past monsoons with water | 0.31 (0.16 to 0.44) | 0.36 (−0.07 to 0.74) |
| Share of people on flood-prone land | 0.10 (−0.06 to 0.26) | 0.36 (−0.07 to 0.69) |
| *The map of the flood itself, for comparison* | *0.64 (0.53 to 0.73)* | *0.56 (0.14 to 0.87)* |

The plan said that 0.4 is worth using and 0.2 is not. The past lies between the two, so it is a weak guide to who will be hit. The page is for planning who looks at the map and who goes out. It is no forecast.

## Files

- `data/tehsils.csv`: one row per tehsil with UN code, people, hidden ground, water in each monsoon 2017 to 2026, and the advice
- `data/test.csv`: the table above
- `page/index.html`: the page (one file)
- `areas.py`, `yearly_water.py`, `table.py`, `test_history.py`, `page/build.py`: run in this order. The water maps take about 4 minutes for each year.

## Limits

- Rivers and standing water only. A flash flood in the hills is over before the satellite passes.
- The hidden share comes from the masks of 2021. In 25 places they were 99.7% the same in summer 2026.
- Population is from 2020. Tehsils created after the UN boundaries of December 2026 are inside the old ones.
- The Urdu text was not checked by an Urdu editor.

Sources: Copernicus Global Flood Monitoring (EODC), UN common operational boundaries (OCHA, CC BY-IGO), GHS-POP and river flood hazard map (Joint Research Centre), damage counts from IOM (Punjab councils) and PDMA Sindh.
