# Hidden from radar: where satellite flood maps cannot see

When a flood hits, relief teams look at free maps made from radar satellites. Radar sees water on open ground. It misses water among
buildings and trees. This atlas gives, for 49,349 districts in 218 countries and territories, the share of ground around people's homes
that the Copernicus Global Flood Monitoring service cannot check for floods.

## What it shows
- **The average person lives where 64% of the nearby ground is hidden.** For people on land that a river floods about once in 100 years it is 43%.
- 71% of people live in a district where more than half of the ground around homes is hidden.
- **Pakistan has both extremes.** On its flood plains only 15% is hidden: 8% in Muzaffargarh, 4% in Jacobabad.
  In the north it is 87% in Gilgit, 91% in Chitral and 97% in Kohistan.
- Other flood-plain figures: India 29%, Bangladesh 33%, China 44%, United States 60%, Philippines 67%, Nigeria 69%, Brazil 78%.

Why it matters: in [our test on damaged homes](../flood-benchmark/), the official flood map ranked places well only where little ground was hidden.
Agreement was 0.52 in floods with under 25% hidden (5 floods) and 0.06 in floods with over 75% hidden (69 floods).

## Files
| File | What is in it |
|---|---|
| `out/districts.csv` | One row per district: people, people on flood-prone land, and the three shares below |
| `out/districts_pcode.csv` | The same for 30,674 districts with UN codes (P-codes) in 157 countries and territories, for joining with humanitarian data |
| `out/countries.csv` | The same by country |
| `out/world.json` | World totals |
| `out/check_recent.csv` | 25 places, 2021 mask against summer 2026 |

`hidden_where_people_live` is the share of ground hidden within each square kilometre, averaged over people. `hidden_in_flood_zone` is the same
for people on flood-prone land. `hidden_ground` is the plain share of land area. A value is left empty when the images cover less than half of the people.

## How it was made
1. `list_scenes.py`, `list_scenes_2.py`: list the images of three satellite cycles (1–12 August, 13–24 August and 1–12 February 2021), when two satellites were flying.
   The list comes from the open [EODC catalogue](https://stac.eodc.eu).
2. `read_masks.py`, `read_masks_2.py`: read the exclusion mask of 36,706 images at 160 m. Ground counts as seen if at least one image could see it.
   The second and third cycles are used only where the first left gaps.
3. `population.py`: people (GHS-POP 2020) and people on flood-prone land (JRC river flood hazard, 1 in 100 years), from Google Earth Engine.
4. `combine.py`: join both on a 0.01 degree grid and add up by district (geoBoundaries CGAZ, level 2).
5. `by_codes.py`: the same on the UN common operational boundaries (fieldmaps.io).
6. `check.py`, `check_recent.py`: the two checks below. `page/`: the map page.

## Checks
- Against the masks we read flood by flood for the benchmark: correlation 0.98 over 21 districts of Sindh, average gap 2 points.
- Against images from July and August 2026 in 25 places: 99.7% of the ground has the same answer (55% hidden in both).

## Limits
- One service, one kind of radar. Other satellites, drones and aerial photos see other things.
- Ground that is not hidden can still be missed, because the water may drain before the next pass (6 to 12 days).
- Flood-prone land means rivers. Coastal and street flooding are not in it.
- 97% of people are covered. The main gaps are in Peru, DR Congo, Cameroon and Ghana.
- "Hidden" is what the service itself says it cannot check. It does not measure errors on the rest of the ground.

Data: Copernicus Global Flood Monitoring (EODC / Joint Research Centre), GHS-POP and river flood hazard maps (Joint Research Centre), geoBoundaries (CC BY 4.0).
