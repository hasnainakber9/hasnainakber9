# When a flood does harm, how often does the official satellite map show it?

**In 6 places out of 100.** In the same days of another year the map shows a flood in 2 out of 100.

This is a test on 7,302 towns and villages in 2,551 floods and 163 countries, from January 2020 to 23 December 2026. The places come from the UN and EU alert system (GDACS), which lists where a flood killed, displaced or affected people or damaged homes. For each place we read every image of the Copernicus Global Flood Monitoring map in the days after the report.

**Page:** `page/index.html` (one file): all places on a world map, and a table of the 80 places reported in the last two weeks.

## Result (the plan was fixed before any map was read, see [`PLAN.md`](PLAN.md))

| | After the report | Same days, another year | Difference (95% interval) |
|---|---|---|---|
| **All places** | **6.0%** | **2.2%** | **3.8 points (3.1 to 4.6)** |
| Under 30% of the ground hidden from the radar | 27.7% | 11.8% | 15.9 (11.9 to 20.0) |
| 30 to 60% hidden | 11.0% | 4.2% | 6.8 (4.9 to 8.6) |
| 60% or more hidden | 2.7% | 0.7% | 1.9 (1.4 to 2.5) |
| 1,000 or more people affected or displaced | 9.8% | 2.7% | 7.1 (4.9 to 9.4) |

The plan said that 40 points would be enough to confirm reports with the map, and 10 or less would not. My guess was 20% against 8%. **By that rule the map cannot be used to confirm where ordinary floods do harm.**

Why the map shows nothing, in all 7,302 places:

| | Places |
|---|---|
| Flood shown | 6% |
| No usable image in the days after the report | 17% |
| 60% or more of the ground is hidden from the radar | 56% |
| The satellite saw the ground, and the map is blank | 21% |

- The chance that the flood window has more water than its own control window is 0.59 (0.58 to 0.60), and 0.5 would be no information.
- With a circle of 10 km it is 12.1% against 5.5%.
- In no split of the plan (kind of harm, size of place, region, year, days to the first image) does the difference reach 16 points.
- Looked at afterwards (`extra.py`): with under 30% hidden **and** an image it is 35.9% against 15.0%. A bar of 0.1 km² instead of 0.5 gives 11.6% against 5.2%. Orange and red alerts do no better than green ones (5.5% against 2.5%).

## Limits
- **The largest disasters are mostly missing.** For Libya 2023, Pakistan 2022 and Valencia 2024 the list gives a number for a whole province and no town. Only 6 of 13 red alerts have a named town. This is a test of ordinary floods. In large river floods the map can be good: it reached 0.69 on the plains of Punjab in 2025 ([`../flood-benchmark/`](../flood-benchmark/)).
- Many of these floods last hours, and a satellite passes every few days. That is part of the answer, because the flood officer sees the same blank map.
- "Flood" in the reports includes landslides, blocked drains and single houses.
- Places were matched by name. In a check on 150 floods, 81% lay inside or within 5 km of the areas that GDACS draws, and 88% within 25 km. Among matches where the region also agrees the result is the same (5.6% against 1.8%).
- The control year can have a flood that nobody reported. In open country 12% to 15% of control windows show water, much of it seasonal.
- Reports come from news and officials, so places with journalists are listed more.
- Only the automatic Sentinel-1 map was tested. Expert maps for single disasters use sharper satellites.

A related study for Europe compares this flood map with a catalogue of reported impacts ([NHESS 26, 6257, 2026](https://nhess.copernicus.org/articles/26/6257/2026/)).

## Files
`list_events.py`, `details.py` (events and reports from GDACS), `geocode.py`, `check_places.py` (places and their check), `rows.py` (one row per place and flood), `read_maps.py` (131,000 readings in 89,000 images, 32 minutes, one image missing on the server), `analyse.py` (the planned analysis), `extra.py`, `out/places.csv` (every place with its result), `out/result.json`, `page/build.py`.

Sources: GDACS (European Commission Joint Research Centre and United Nations), Copernicus Global Flood Monitoring through [EODC](https://stac.eodc.eu/), GeoNames (CC BY 4.0), Natural Earth.
