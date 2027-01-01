# A flooded rice field is not a flood

> **Correction, 27 December 2026.** The finding below stands: much of the July water is planting water. **The fix we recommended has a blind spot.**
> Leaving out fields that are often wet in July would have deleted 94% of the real flood near Muridke in late July 2026. Rice grows on low ground,
> and floods go there too. **Update, 1 January 2027:** over the whole country the fix still works better than the rule we proposed in its place on 27 December.
> Use it, but not for rice land in July: [both tests](../recurring-water/).

A new paper maps how much of Pakistan's summer crop is exposed to floods
([Askari et al., Scientific Reports, 18 December 2026](https://doi.org/10.1038/s41598-026-64609-2)). It finds 938,951
hectares of rice exposed, 17% of the crop, against 1.4% of cotton. Gujranwala comes first and Sheikhupura second.

Farmers fill rice paddies with water in July to plant them. A satellite sees that water too. So I asked: how much of
this "flood" is ordinary planting water?

## Answer

In the two Punjab districts at the top of the list, more than half.

| District | Share of the June to October water that returns in the same month in at least 7 of 14 years | July: cropland wet, mean | July: driest of 14 years |
|---|---|---|---|
| Gujranwala | **66%** | 59% | 21% |
| Sheikhupura | **59%** | 47% | 21% |
| Qambar Shahdadkot | 46% | 31% | 16% |
| Jhal Magsi | 3% | 11% | 0% |

- In Gujranwala the water comes every July and is gone by September. In every one of the 14 Julys, at least a fifth
  of the cropland was wet.
- Real floods look different. In August 2013, 66% of Gujranwala's cropland was wet, against 10% on average in the
  other Augusts.
- Jhal Magsi's water comes in some years and not in others, as floods do. The paper's result looks sound there.
- Qambar Shahdadkot has both kinds. In August 2022, during the great flood, almost all of its cropland was wet.
- A stricter water limit helps, but not enough. The paper also tries limits of 0.1 and 0.2. The share that returns then
  falls to 53% and 33% in Gujranwala, 53% and 37% in Sheikhupura, and 9% and 1% in Qambar Shahdadkot.

## What the paper says

- It counts how often each cell is wet, and a higher count gives a higher hazard. So a field that fills every July
  scores high.
- Its rice exposure peaks in July (742,446 ha), then falls to 392,492 ha in August and 213,856 ha in September. It
  links July to rice transplanting, as a stage when the crop is at risk.
- It calls its flood layer "inclusive": the layer overlaps a global flood database by only 10%. It asks for checks
  against flood records.
- I could read the paper only in parts: the methods, the results and the limits. I did not find the paddy question there.

## Why it matters

Flood maps like this one feed insurance and relief plans. If a map counts paddies, it would point to Gujranwala almost
every July. The [flood payout triggers](../flood-triggers/) in this repository count a cell only if it was wet in at most
20% of the other years. That avoids paying for paddies, but it misses real floods on the same fields in July (see the
correction above).

**Where the money is:** nobody pays for this alone. It is evidence for the flood insurance proposal to the
[Asia House fellowship](../../applications/asia-house-2027/) (£24,000, 31 January). It could also become a short comment
to the journal.

## Limits

- I used the paper's rule as its text describes it: an 8-day MODIS step is flooded when the water index MNDWI is above
  0, with wetland, snow and open water left out. I did not see the authors' code or their supplement. They may handle
  paddies in a step that I missed.
- I looked at cropland in six districts, not at the whole country and not at their rice map.
- "7 of 14 years" is my cut-off. A place that really floods every second year would also count as usual.
- I used no cloud mask. Clouds can hide water, and cloud shadow can look like water.
- Cells are 500 m wide. One cell can hold paddies, a village and a canal.
- The authors call their numbers a screening of exposure, not damage. That is fair. The paddies change the ranking of
  the districts.

## Run it

```bash
python3 paddy_water.py     # Earth Engine, about 20 seconds; writes data/wet_cropland.csv
```

Data: MODIS MOD09A1 and MCD12Q1 (NASA), geoBoundaries districts.
