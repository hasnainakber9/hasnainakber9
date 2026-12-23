# Plan: when does a satellite flood map find the damaged homes?

Written 22 December 2026, before any radar number was computed for a flood in the United States or Brazil. The damage records had been
downloaded and counted. The commit time of this file is the proof of order.

## Question

The Punjab test (`../flood-first-look/`) found that new water seen by radar was a good guide to which union councils had the most damaged houses.
The same recipe failed in Sudan. Two floods cannot tell us when to trust such a map. This test runs the same recipe on every flood since
October 2016 with open damage counts for small areas in two countries that publish them, and asks:

1. How often does a radar flood map find the places with the most damage?
2. Does it beat what is known without a satellite: where people live, the flood-hazard map, the rain, where homes were damaged before?
3. Can we tell in advance whether to trust it?
4. Does one model, trained on many floods, do better on floods and countries it has never seen?

## Damage records

**United States.** FEMA, Individuals and Households Program, valid registrations (OpenFEMA, v2). Counted: homes where the inspection found flood damage,
by ZIP code. Floods: every major disaster declaration with individual assistance, any incident type, that began between 1 October 2016 and
30 September 2026 in the 50 states, DC or Puerto Rico. Areas: every ZIP code area (Census ZCTA, 2010) with most of its people in a county declared for
individual assistance, including those with no damaged home.

**Brazil.** Atlas Digital de Desastres (S2iD records, national civil defence; copy on Zenodo, 10.5281/zenodo.23857290). Counted: homes damaged plus homes destroyed, by
municipality. Types: floods, flash floods, urban flooding and heavy rain (COBRADE 12100, 12200, 12300, 13214). Reports from one state less than four days
apart are one chain. From each chain I keep the 21 days with the most damaged homes. Areas: the municipalities that reported in those days. A municipality
that did not report is left out, because no report does not mean no damage.

**Both.** A flood is kept if it has at least 300 damaged homes, at least 30 areas and at least 20 areas with damage, and if it lasted 80 days or less. Areas with fewer
than 100 people are left out. Outcome: damaged homes per 1,000 people (WorldPop 2020).

## Radar signal, unchanged

Sentinel-1, each flight path against its own median before the flood. New water: VH falls by 3 dB or more to below −20 dB, or VV falls by 3 dB or more to below −15 dB, in any
image. Permanent and seasonal water and slopes above 5 degrees are left out. It is read at 100 m. In Punjab the 100 m and 30 m readings agree at 0.99 and give the same result
(0.58), checked before this plan.

- Flood images: from the first day of the flood to 12 days after its last day, so that every flight path passes at least once.
- Comparison images: 76 days that end 10 days before the first day, as in Punjab.
- An area counts as seen if radar images cover at least half of it. A flood counts as seen if at least 70% of its areas, and at least 30 areas, are seen. Floods that are not seen are reported as misses, and are
  not part of the averages.

## Lists that are compared

| | Where is damage most severe? (rate) | Where are most damaged homes? (count) |
|---|---|---|
| **Radar** | `flood_share`: share of land under new water. **Primary.** | `flood_share` × people. **Primary.** |
| Radar and people | `flood_people`: share of people within 100 m of new water | people within 100 m of new water |
| Hazard map | share of land in the 1-in-100-year flood zone (JRC) | people in that zone |
| Rain | most rain in 3 days (IMERG) | rain × people |
| Before | homes damaged in earlier disasters per 1,000 people | homes damaged in earlier disasters |
| People | | population |

Rate lists are judged by Spearman agreement with the outcome. Count lists are judged by the share of all damaged homes found in the first 20% of areas.

## Reading rule

Averages give each flood the same weight. Intervals come from resampling storms (declarations of the same storm in several states move together).

- **Radar is a good guide in general** if the average agreement is 0.5 or more with a lower bound above 0.3, and it beats every other rate list.
- **Radar is a poor guide in general** if the average is below 0.3.
- Otherwise **it depends**.
- **Radar is worth adding to a population list** if the radar count list finds at least 5 points more of the damaged homes than population does, on average, with a lower bound above 0.
- For single floods, "good guide" keeps the old meaning: 0.5 or more with a lower bound above 0.3.

## When to trust the map

Tested one at a time against the radar's agreement in each flood, with Holm's correction. All can be known on the day the map is made:
share of land under new water across all areas (log); built-up share; tree share; flat share; median size of the areas (log); number of days from the first day of the flood to the first
image (median over areas); length of the flood; tropical storm or not. Then one rule, a decision tree with at most two splits, is fitted on the United States and
tested on Brazil, Punjab, Khyber Pakhtunkhwa and Balochistan, and Sudan.

## One model for all floods

Gradient-boosted trees with default settings. Inputs: every signal in the table above plus slope, height above the river, trees, buildings, people per km². Inputs and outcome are turned into ranks
within each flood, so that the model learns which areas come first and not how large a flood is. Tests:

1. leave one storm out, United States and Brazil together;
2. train on the United States, test on Brazil, and the other way round;
3. train on both, test on Punjab, Khyber Pakhtunkhwa and Balochistan, and Sudan, without the list of earlier damage.

It is worth using if, on storms it has not seen, it beats the best single list by an average with a lower bound above 0. For counts, the predicted rate rank times people is compared with
the best single count list.

## What I expect

Lower agreement than in Punjab: about 0.2 to 0.3 in the United States, where ZIP codes are wooded or built up, many floods last one day and the satellite passes every 6 to 12 days. Better in long floods
on flat, open land. Rain and earlier damage should be strong. The model should reach about 0.5.

## Limits known now

FEMA counts homes of people who applied and were inspected. Richer and insured households apply less. Brazilian counts are declared by municipalities, and small ones report less. Damage from rain, wind-driven
rain and landslides is mixed into some counts. ZIP codes and municipalities differ in size by a factor of a thousand.

## Amendment 1 (22 December 2026, 23:50 UTC): the same test with the official Copernicus flood map

**Why.** I looked at the first 66 floods before writing this. The radar list was close to useless (average agreement 0.06). A fair objection is that my simple rule is the problem and
not satellites. So the test is repeated with the product that aid agencies use: Global Flood Monitoring (GFM) of the Copernicus Emergency Management Service, which combines three flood
algorithms on every Sentinel-1 image. No GFM number had been compared with damage when this was written.

- **Map:** GFM ensemble flood extent (EODC archive), every image from the first day of the flood to 12 days after the last. A pixel is flooded if any image shows flood. Read at 80 m.
- `gfm_share`: flooded share of the pixels that were observed. Judged exactly like `flood_share`: agreement with damage per 1,000 people, and `gfm_share` × people as a count list.
- `blind_share`: share of pixels that the GFM exclusion mask leaves out in every image (towns, dense plants, steep or very flat dry ground). The mask is the official statement of where this radar cannot see
  a flood.
- **Reading rule:** as for the radar list. If GFM also stays below 0.3, the poor result is not caused by my rule.
- **Second question:** in areas where the mask leaves out less than half of the ground, is the agreement higher?

## Amendment 2 (23 December 2026, 00:50 UTC): a second test in Pakistan, the 2022 floods in Sindh

**Why.** The official map did very well in Punjab in 2025 (0.69, exploratory). One flood is not enough to recommend it for the Indus plain. Sindh in 2022 is the largest flood in
Pakistan's records of damaged homes, on similar land. No flood number for Sindh had been computed when this was written.

- **Damage:** houses partly and fully damaged by district, from the final report of the provincial disaster authority ("Flood 2022 in Sindh", PDMA Sindh, 2023). Check: the later government survey, by district, as
  printed in The Nation on 31 October 2024. Karachi is left out (its districts are city wards with almost no damage). About 23 districts, so intervals will be wide.
- **Outcome:** damaged houses per 1,000 people (WorldPop 2020). Boundaries: district shapes from the tehsil file used for Punjab.
- **Images:** 1 July to 30 September 2022. Signals and lists as before, without earlier damage. Intervals from resampling districts.
- **Reading:** same rule. Useful at 0.5 or more with a lower bound above 0.3.
- **Correction, 23 December:** that Sindh 2022 is the largest flood in Pakistan's records of damaged homes is from memory and not checked.
- **What I expect:** 0.4 to 0.6. The land is open, so the radar can see it. But rain itself destroyed many mud houses, also where no water stood.

### Result of Amendment 2 (23 December 2026)

23 districts, 2,087,131 damaged houses. The official map agrees with damage at **0.55 (0.11 to 0.86)**, and at 0.60 with the later survey. The radar rule gives 0.55, rain 0.21, the hazard map 0.12.
The value is where I expected it. The interval is wide, so by the rule this is "partly useful": 0.5 is reached, the lower bound is not above 0.3. The mask covers 25% of the ground where the average person lives.
For finding the most damaged houses the map does not help here: its first fifth of districts holds 28% of them, and population gives 31%.

## Amendment 3 (23 December 2026, 02:25 UTC): does it help to take away the water of a normal year?

**Why.** While testing a flood-list tool I saw that the official map marks 24% of Shikarpur (Sindh) as flooded in September 2025, and also 9% and 15% in the same weeks of 2023 and 2024.
That is probably rice under water. Fields, wetlands and reservoirs that fill every year may hide the real flood on the map. No normal-year value had been computed for any flood of this benchmark when
this was written. What I had seen: the two Pakistani and Paraguayan examples in `../flood-list/`, where the correction changed the result for Paraguay very little (0.66 to 0.66).

- **Extra water:** `gfm_share` during the flood minus the mean `gfm_share` in the same days of the one or two years before (those with images in the area). Same archive, same resolution.
- **Judged like the official map:** agreement with damage per 1,000 people, on the floods where at least one earlier year has images in 70% of the areas. The comparison is made on the same floods and areas.
- **It helps** if the average agreement rises by 0.05 or more and the 95% interval of the difference (resampling storms) is above zero. Otherwise it does not.
- **Second look:** the four floods in Pakistan and Sudan, where rice and yearly flooding are common.
- **What I expect:** no real change in the United States and Brazil (+0.01 to +0.03), and a gain in Sindh, where rice is widespread.

### Result of Amendment 3 (23 December 2026)

**It does not help.** On 109 floods the agreement is 0.097 with the plain map and 0.100 after taking away the normal water. The difference is +0.003 (−0.024 to +0.029), far from the 0.05 that was asked for.
In the United States it is −0.001 and in Brazil +0.023, both with zero inside the interval.

Pakistan and Sudan did not go as expected either. Punjab 2025 stays at 0.69 and Sindh 2022 at 0.54 (0.55 before). In Khyber Pakhtunkhwa and Balochistan 2024 the correction ruins the list (0.40 to −0.34),
and in Sudan 2020 it removes the signal (0.30 to 0.04). In both, places that show some water every year are also the places with more damage. So the correction can clean a map of rice fields, as in Shikarpur,
but it should not be used to decide which places come first. The tool in `../flood-list/` keeps it switched off.
