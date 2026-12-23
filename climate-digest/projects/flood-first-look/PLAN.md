# Plan, written before any satellite number was compared with the village reports

22 December 2026, 22:35 UTC. At this point only the village reports had been summarised by council; no flood map had been computed.

**Question.** After a flood, could a satellite-only list have told aid teams which union councils to reach first?

**Ground truth.** IOM village assessments, Punjab, 8 Sep – 31 Oct 2025 (Round 7): 5,672 villages in 172 union councils whose
names match a published boundary.
- Primary outcome: share of houses reported partly damaged or destroyed.
- Secondary: share destroyed; people displaced as a share of the population.

**Satellite signal, fixed now.** Sentinel-1 radar (VV and VH, 10 m, sampled at 30 m), each flight path compared with its own
median of 1 Jun – 15 Aug 2025. A pixel is flooded if, in any image from 25 Aug to 20 Sep 2025, VH falls by 3 dB or more and VH is
below −20 dB, or VV falls by 3 dB or more and VV is below −15 dB. Permanent and seasonal water (JRC occurrence above 25%) and slopes above
5 degrees are left out.
1. `flood_share`: flooded share of the council's land. **Primary predictor.**
2. `flood_buildings`: share of buildings within 60 m of flooded land (Google Open Buildings, 2023).
3. `flood_people`: share of people within 60 m of flooded land (WorldPop).

**What it must beat** (all known before the flood): population; the 1-in-100-year flood-hazard map (JRC); height above the nearest
river (MERIT Hydro); distance to the nearest large river.

**Measures.**
- Rank agreement (Spearman) with the primary outcome, 95% interval from resampling the 20 tehsils.
- If teams start with the top 20% of councils on each list: the share of all reported damaged houses found there. Chance and the best
  possible list are given for comparison, and so is the order in which teams actually first visited.
- A model with all inputs (ridge regression and gradient boosting), always tested on a district it was not trained on. It is worth using only
  if it beats the best single input there.

**Reading rule.** Useful: the primary predictor reaches a Spearman of 0.5 or more with a lower bound above 0.3, and beats every pre-flood input.
Not useful: below 0.3. Otherwise: partly useful.

**Second event.** The same recipe, unchanged, on Round 6 (Balochistan and Khyber Pakhtunkhwa, mid 2024; 122 councils), with images from
1 Jul to 31 Aug 2024 against 1 Apr – 20 Jun 2024. Flash floods drain within hours, so radar passing every 6 to 12 days is expected to miss
many of them. This tests where the method stops working.

## Changes made after the first run (22 December 2026)

0. **Time corrected.** The time in the first line was a guess. The plan was committed at 22:28 UTC (commit 09352d3d) and the flood extraction started after that.
1. **Population source corrected.** The first run took population from IOM's own village headcounts. Those cover only the villages IOM visited, so
   they were not known before the flood. The population list now uses WorldPop.
2. **Gaps filled.** Where a council has no buildings or people in the open layers (1 in Punjab, 5 in the second event), the flooded share of its land is used.
3. **Added later, exploratory:** how early the list would have been ready (images up to six dates), and a list that multiplies the flooded share by
   population. Neither was in the plan.

## Third event: Sudan, the record Nile flood of 2020 (written before any radar number for Sudan was computed)

**Why.** The Punjab result comes from one flood. Sudan 2020 is another large river flood with public damage counts for every locality.

**Ground truth.** OCHA Sudan, "Sudan flood affected localities", 10 November 2020: houses destroyed and partly destroyed in 190 localities (99 with
damage, 177,096 houses). The table has no total number of houses, so the outcome is damaged and destroyed houses per 1,000 people (WorldPop 2020).
Boundaries: OCHA COD-AB, joined by official code.

**Same recipe**, with three forced changes, fixed now:
1. Images from 15 July to 15 October 2020, against 1 April to 15 June 2020 (dry season, same flight path).
2. Sampling at 100 m instead of 30 m, because localities are on average about 100 times larger than Punjab's councils.
3. Buildings are left out (they add little and are slow at this scale).

**Comparisons.** Population, flood-hazard map, low ground, closeness to a large river, as before.

**What I expect.** Localities are huge and mostly empty, so the share of land under water should be a weaker guide than in Punjab. The share of
people near new water (`flood_people`) should do better. The primary predictor stays `flood_share`, so that the recipe is not chosen after the fact.
In the states along the Nile (Khartoum, River Nile, Northern, Aj Jazirah, White Nile, Blue Nile, Sennar) agreement should be higher than in Darfur and
Kordofan, where most floods come down dry valleys within hours.

**Reading rule.** Unchanged: useful at 0.5 or more with a lower bound above 0.3 and better than every list known before the flood; not useful below 0.3.

### Result of the third event, as planned

**Not useful.** Flooded share of land against damage per 1,000 people: 0.16 (95% interval −0.15 to 0.41) in 188 localities. In the Nile states, where I
expected the best agreement, it is negative (−0.32). No list known before the flood does well either (closeness to a large river: 0.21).
The first 20% of localities on the radar list hold 26% of the damaged houses; population gives 38%. Full table: `out/lists_sdn.csv`.

### Looking for the reason (exploratory, after the result)

- **Season of the comparison.** Against the rainy season of 2018 instead of the dry season of 2020, the Nile states change from −0.32 to 0.25, so the
  dry-season comparison was counting irrigated fields and ordinary rainy-season water as flood. The overall result stays at 0.16 (−0.03 to 0.36).
- **Size of the areas and the outcome.** In Punjab, merging councils into 20 tehsils still gives 0.52, and using damage per 1,000 people, as in Sudan,
  gives 0.50. Neither explains the failure.
- **Not settled.** Rain that destroys mud houses without standing water, floods in dry valleys, and uneven reporting by state remain possible.
