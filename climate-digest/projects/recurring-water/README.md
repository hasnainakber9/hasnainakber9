# The rice mask would have hidden the flood

Farmers in Punjab fill their rice fields with water every July. A flood map can mistake that for a flood. The common advice, ours included, was: *leave out fields that are wet in the same month of many other years.*

We tested that advice on the flood of late July 2026 near Muridke and Ferozewala. **It would have deleted 94% of the flood.**

![Left: the flood on NASA's map. Middle: almost nothing is left after the mask. Right: the wet area on 27 July 2026 is more than twice that of any July day in the five years before](figures/rice_flood.png)

## What to do instead: not settled

On this flood, comparing the size of the wet area with earlier Julys works well. On NASA's daily map, the four rice districts Sheikhupura, Gujranwala, Sialkot and Narowal together show:

| July | Largest marked area on one day, km² | |
|---|---|---|
| 2021 | 252 | |
| 2022 | 196 | |
| 2023 | 147 | |
| 2024 | 382 | |
| 2025 | 262 | |
| **2026** | **877** | on 27 July, when AFP photographed the flood in Muridke |

**But a second test, on all districts and five years, did not confirm the rule as we first wrote it.** The plan was fixed before ([PLAN_2.md](PLAN_2.md)): a district counts only if its largest wet area from July to September is at least twice the largest of the other years. Truth: damaged houses in four provinces, 2021 to 2025 (20 province-years).

| Rule | Agreement with damaged houses (rank, 1 is perfect) | Needless alarms in the ten calmest province-years |
|---|---|---|
| A. Plain size of the wet area | 0.43 | 4 |
| B. The usual mask | **0.54** | **3** |
| C. At least twice the largest other year | 0.21 | 5 |

**Our rule lost on both measures, so we withdraw it.** Across a whole country the mask does better than we said on 27 December. It is blind in one place: rice land in July. There it sees 60 of the 911 km² of the flood above (all land; the 877 km² in the table count cropland only).

After the test we tried other versions (`explore_size.py`). Taking the wet area **above the middle value of the other years** reaches 0.56, like the mask, and it does see the flood near Muridke. But we found it after looking at the data, so it is only a guess. It is sealed in the [forecast register](../forecast-register/) and will be tested on the monsoon of 2027. With 20 points all of these numbers are uncertain: even for the mask the 95% range runs from −0.01 to 0.86.

## How we got here, including the wrong turn

1. In December 2025 NASA added a class "recurring flood" to its daily flood maps. We wanted to know if it recognises rice fields. The [plan](PLAN.md) was written before any result.
2. **By the plan's own rule, the class failed.** On fields that are usually wet in July, only 16% of the marked water was labelled "recurring" and 84% "flood" (`out/results.json`). We nearly wrote "NASA mistakes rice for floods".
3. **Then we looked day by day, and that was wrong.** While the fields were being filled (1 to 19 July, mostly clear sky), the map marked at most 23 km² in the four districts. After five days of cloud it marked 877 km². There had been a real flood: people near Muridke told AFP on 27 July that they had been cut off for four days ([Geo](https://www.geo.tv/latest/674990-flooding-forces-residents-to-flee-homes-by-boat-in-punjab)). The label "flood" was right.
4. The plan had a gap: it treated "usually wet in July" as "not a flood". Rice grows on low ground, and low ground is where floods go. 69% of the cropland there is often wet in July, but 94% of the flood was.

## A looser water index cannot tell the two apart

The index in many papers (MNDWI above 0) sees the planting water well: 29% of Gujranwala's cropland on 12 to 19 July 2026. That is why it cannot see the flood. In the flood week Gujranwala was *less* wet than in 10 of 13 earlier years, and Sheikhupura was second of 15 (`out/size_test.json`). After the mask, under 1% of Sheikhupura's cropland is left as flooded, against 58% before.

## Limits

- **The 94% is from one flood.** The second test uses five years, and two of them (2022 and 2025) had giant floods that weigh heavily.
- NASA's map can be compared for six Julys only. We did not check if 2021 to 2025 had smaller floods of their own. In 2021 and 2022 clouds hid most of the area even on the best day (36% and 18% clear), so those two peaks can be too low.
- Not all of the 877 km² is flood damage. The disaster authority counted 43,188 acres (175 km²) under water in Ferozewala and Muridke ([Dawn, 31 July](https://www.dawn.com/news/2019598), read in search excerpts only). Rain also filled fields elsewhere.
- Cells are 250 m wide on NASA's map and 500 m for the index. Clouds hid the first days of the flood completely (20 to 25 July).
- "Often wet" means wet in the same month in more than a fifth of the years 2010 to 2025, by the index, without a cloud mask. That is the rule our older projects used.
- NASA's guide to the new class refused automated reading. Its description here comes from search excerpts: a monthly mask from the archive 2003 to 2024.

## Who would pay for this

Nobody pays for it alone. It is evidence for flood insurance proposals, such as the IGC small grants (up to £30,000, call opens in late January 2027): a design that others recommend, with the one place where it fails. It also corrects two of our own projects, [paddy-water](../paddy-water/) and [flood-triggers](../flood-triggers/).

## Run it

```bash
python3 fetch_nasa.py CACHE     # 461 daily maps from NASA's open map service, about 13 minutes, no account
```

```bash
python3 usual_water.py CACHE    # 16 years of water counts, Earth Engine, about 2 minutes
```

```bash
python3 check.py CACHE; python3 history.py CACHE; python3 steps.py; python3 size.py; python3 figure.py CACHE
```

The second test: `python3 size_rule.py CACHE` (needs the maps of August and September 2021 to 2025 too, about 7 more minutes), then `python3 explore_size.py`.

`python3 -m pytest tests` compares every number above with the result files. Data: NASA LANCE flood maps through GIBS, MODIS MOD09A1 and MCD12Q1, district borders from geoBoundaries.
