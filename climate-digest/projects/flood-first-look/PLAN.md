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
