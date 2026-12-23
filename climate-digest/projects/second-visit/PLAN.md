# The second visit: should assessment teams stop and learn after the first few places?

Written on 23 December 2026, 10:36 UTC, **before any number of this test was computed.** What I knew: the results of [`../flood-benchmark/`](../flood-benchmark/) (population finds 46% of damaged homes in the first fifth of areas, a model on all signals 52%, the best possible list 83%).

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

---

# Amendment 1: the version a field office can use

Written on 23 December 2026, 10:39 UTC, after the first test was read and before any number of this part.

**First test, for the record:** two rounds are 3.4 points better than one list (1.4 to 5.3), so between the two bars. My guess that a first round to learn is no better was wrong (+1.7, 0.6 to 2.9). Ten rounds are 8.2 points better (6.1 to 10.3). The satellite adds 0.5 (−1.7 to 2.7). When the places of a flood swap positions, the gain is gone (−1.5).

A field office has no trained model. It has a list of places with people and a position. **The simple version** uses only that:

- First round by people. From then on, the damage rate at visited places is carried over to places nearby (same Gaussian process, starting from the same average rate everywhere).
- The reach and the strength of the neighbour effect are estimated again after each round, and pulled towards the values from the United States and Brazil (0.85, 28 km, noise 0.22; log scale, standard deviation 0.7).
- Versions: two rounds, ten rounds, and both with a first round to learn.

**Main result: simple version in ten rounds minus the list by people,** same score, same 20%, same bars (5 and 2 points).

**Where:**
1. The 122 floods again
2. Four floods it has never seen: Punjab 2025 (172 councils), Khyber Pakhtunkhwa and Balochistan 2024 (113), Sudan 2020 (188 localities), Sindh 2022 (23 districts, too few to say much)
3. **Villages.** The villages that the International Organization for Migration assessed in Punjab in 2025. A visit shows one village. Its position is the middle of its council, because villages have no published coordinates. The order in which they were really visited is shown for comparison, and not as a criticism: teams go where roads are open.

**My guess:** +6 points on the 122 floods, +10 points for the villages.

---

# Amendment 2: driving, late reports and wrong counts

Written on 23 December 2026, 10:52 UTC, before any number of this part.

**The question:** how much of the gain (12.5 points) is left when a team has to drive, when reports arrive late, and when counts are wrong?

**Time.** One visit takes 3 hours. Driving is the straight distance times 1.3 at 35 km an hour. The budget of a flood is the time that the plain plan needs: the largest 20% of places, each reached from the nearest one before it. Every policy gets the same number of hours. The start is the place nearest to the middle of the population. Days, nights and several teams are left out: only the sum of hours counts.

**Policies,** all with population and positions only:
1. **Largest first:** the plain plan
2. **People per hour:** always the place with the most people for the time it takes to get there and do the visit
3. **Damage per hour:** the same with expected damaged homes, learned from the reports so far. The estimate is made again after every 2% of places
4. As 3, **reports one step late:** the last 2% of places are not known yet
5. As 3, **wrong counts:** every report is multiplied by a random error (log scale, standard deviation 0.5, so two in three reports lie between 0.6 and 1.6 times the truth)
6. As 3 with both

**Main result: policy 3 minus policy 2.** They differ only in learning.
- 6 points or more: at least half of the gain is left
- 2 points or less: it is lost

**Second:** policy 6 minus policy 2. **Third:** the same main result at 15 km an hour, for broken roads.

**Where:** the 122 floods, and the 172 councils of Punjab 2025.

**My guess:** 7 points are left, and 4 with late and wrong reports.
