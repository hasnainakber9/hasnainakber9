# The second visit: learn after the first few places, then choose the rest

After a flood, assessment teams can visit only some places. The list is usually made once, from maps and population. This project asks how much is gained when the list is made again after each round of visits, and gives a page that does it.

**Page:** `page/index.html`, one file, English and Urdu, works offline. It opens on a practice flood with real reports from Punjab in September 2025. You can switch to the St. Louis flood of July 2022, where after 16 of 74 ZIP codes it has seen 58% of the damaged homes, against 26% for the largest first. Paste your own list (name, lat, lon, people), type in what each round found, and it says where to go next and why.

## Results
A team visits a fifth of the places. The score is the share of all damaged homes in the places it visited. Both plans were written before the numbers ([`PLAN.md`](PLAN.md)).

| | Largest places first | Learning in ten rounds | Best possible |
|---|---|---|---|
| 122 floods, United States and Brazil | 46.8% | **59.3%** (gain 12.5 points, 9.4 to 15.6) | 84.1% |
| 5,672 villages, Punjab 2025 | 51.8% | **66.6%** | 87.5% |
| 172 councils, Punjab 2025 | 34.8% | **53.6%** | 73.3% |
| 113 councils, Khyber Pakhtunkhwa and Balochistan 2024 | 16.7% | **30.7%** | 73.3% |
| 188 localities, Sudan 2020 | 37.7% | 37.8% | 79.1% |
| 23 districts, Sindh 2022 (too few to say much) | 32.9% | 34.6% | 42.0% |

The last five were never used to set anything. They are single floods, so they have no interval.

- **It needs no satellite and no trained model**, only people and positions. Damage at a visited place says something about places within about 30 km.
- **A satellite adds nothing here once teams report back.** With a trained model on all signals, two rounds find 56.8%. Without the satellite signals they find 56.3% (difference 0.5, −1.7 to 2.7). Three quarters of the ground in these floods is hidden from the radar. On the Indus plain, where it is not, the map alone is a good guide ([`../flood-benchmark/`](../flood-benchmark/)).
- **More rounds are better than two.** With the trained model, stopping once gains 3.4 points (1.4 to 5.3), which the plan called neither worth it nor useless. Ten rounds gain 8.2 (6.1 to 10.3).
- **Visiting a few places only to learn pays off a little** (+1.7, 0.6 to 2.9). My written guess was that it would not.
- **The check:** when the places of a flood swap positions, the gain should be gone, because it can only come from neighbours. In the first test (trained model, two rounds) it falls from 3.4 to −1.5 points. In the version in the table (people and positions only, ten rounds) it falls from 12.5 to −1.3 (−2.3 to −0.3, mean of five swaps, each between −1.6 and −1.0). The second check was not in the plan. It was added on 25 December 2026, after a reader noticed that it was missing.

## With driving, late reports and wrong counts
A second test gives every plan the same number of working hours: 3 hours for a visit, and driving at 35 km an hour (planned as Amendment 2). The simple version, on the 122 floods:

| Plan | Damaged homes found |
|---|---|
| Largest places first, driven on a short tour | 46.8% |
| Always the place with the most people for the time it costs | 43.0% |
| **Always the place with the most expected damage for the time it costs, learning from reports** | **53.5%** |
| The same, with reports one step late and counts wrong by about 50% | 50.0% |

- **More than half of the gain is left by the rule of the plan:** 10.5 points more than the same method without learning (7.3 to 13.9), and 7.0 with late and wrong reports (4.2 to 9.9).
- **Against the best plain plan it is less:** 6.7 points (3.4 to 10.2), and 3.2 points (0.3 to 5.9) with late and wrong reports. The plan had not foreseen that "largest first" would be the stronger one, so this comparison was added afterwards.
- At 15 km an hour the numbers are nearly the same.
- **In the 172 councils of Punjab the gain did not survive.** Learning found 32.9% and the plain plan 34.8%. With late or wrong reports it found 45 to 49%, which says how much luck there is in a single flood.
- The page does not know roads yet. It lists the most expected damage and leaves the route to the team.

## What others did before
Assessing in stages is not a new idea. [Adsanver, Çoban and Balcik (2024)](https://doi.org/10.1111/itor.13429) plan drone flights in stages and predict unseen areas from seen ones, for a simulated earthquake in Istanbul. [Bodenmann, Reuland and Stojadinović (2023)](https://doi.org/10.1016/j.ress.2023.109201) update earthquake damage estimates from inspections with the same kind of model used here.
[Xu et al. (2026)](https://doi.org/10.1137/1.9781611979329.50) let such a model steer a drone. New here, as far as I found: the test on the recorded damage of many real floods, the comparison with satellite maps, and a tool that a field office can open on a phone.

## Limits
- The first table ignores driving. The second one counts it in straight lines, for one team that never sleeps. Real roads, safety and several teams are still missing.
- A visit is taken to find the true number. Real reports have errors and take days to arrive.
- The gain differs a lot: 14 points in the United States, 4 in Brazil, none in Sudan, where one locality has almost 200,000 people on average.
- The first rounds bring nothing. In the Punjab practice the page is level with "largest first" after 12 visits.
- US damage records cover people who applied for help. The villages are the ones that IOM chose to assess, and they sit at the middle of their council because villages have no published coordinates.
- The real teams had found 32% of the damaged homes after the first fifth of villages. That is no fair comparison: they worked in many districts at once and went where roads were open.

## Files
`points.py` (middle point of each area), `run.py` (first test, `--shuffle` for the check), `simple.py` (the version without a model), `simple_swapped.py` (the check for it), `drive.py` (driving, late and wrong reports), `page/engine.js` (the same in JavaScript), `test_engine.py` (page 59.2% against 59.3% in Python), `test_page.py` (21 checks in a browser), `out/` (every flood).

```bash
python3 points.py ZCTA.parquet MUNICIPALITIES.parquet && python3 run.py && python3 run.py --shuffle
python3 simple.py ROUND7.xlsx SDN_ADMIN2.geojson && python3 simple_swapped.py && python3 test_engine.py && cd page && python3 build.py && cd .. && python3 test_page.py
```
Data: FloodHomes (`../flood-benchmark/dataset/`), village assessments of IOM's Displacement Tracking Matrix (not copied here), OCHA boundaries and counts for Sudan.
