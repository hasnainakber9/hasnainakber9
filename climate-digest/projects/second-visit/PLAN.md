# The second visit: should assessment teams stop and learn after the first few places?

Written on 23 December 2026, 10:40 UTC, **before any number of this test was computed.** What I knew: the results of [`../flood-benchmark/`](../flood-benchmark/) (population finds 46% of damaged homes in the first fifth of areas, a model on all signals 52%, the best possible list 83%).

## The question
After a flood, teams can visit only some places. Today the list is made once, from maps and population. The first visits tell the truth about a few places, and probably something about their neighbours. How many more damaged homes are reached if the list is made again after the first visits?

## Data
The 122 scored floods of FloodHomes in the United States and Brazil. A visit to an area shows its true number of damaged homes. Distances are between the middle points of areas.

## Rules of the game
- A team visits 20% of the areas of a flood, rounded up. Travel time is ignored.
- **Score:** the share of all damaged homes of the flood that lie in the visited areas. Every flood has the same weight. 95% interval by resampling storms.
- Everything that is learned from other floods comes from other storms (the five fixed folds, nested for the settings of the neighbour model).

## The policies
1. **People:** the largest places.
2. **Map:** official flood map × people. Blank areas count as dry and follow in order of people.
3. **One list:** a model (gradient boosting on all signals, log of damaged homes per 1,000 people), expected homes, one order.
4. **Two rounds:** the first 5% of areas (at least 3) from the top of list 3. Then the difference between truth and model at the visited places is carried over to the others (Gaussian process: one shift for the whole flood, plus one that fades with distance). The other visits follow the new list.
5. **Two rounds, first round to learn:** as 4, but the first 5% are chosen to lower the uncertainty about homes the most.
6. **Ten rounds** of 2% each, as 4.
7. **Two rounds without satellites:** as 4, with rain, terrain, population and earlier damage only.
8. **Perfect knowledge,** as the ceiling.

## What decides
**Main result: policy 4 minus policy 3,** in points of damaged homes.
- 5 points or more: stopping to learn is worth it
- 2 points or less: it is not

**Second:** policy 5 minus 4 (is it worth visiting places only to learn?), and policy 4 minus 7 (does the satellite still add something once teams report back?).

**Splits fixed now:** country, floods with 100 or more areas against fewer, more or less than half of the ground hidden on average.

**My guess:** policy 4 is 4 points better than policy 3. Policy 5 is not better than 4.

## What would mislead
- A real team sees part of an area, not all of it, and it needs time to report. The gain here is an upper value.
- Damage in the US records means people who applied for help. A visit would also find those who did not.
