# Which districts come next? A forecast written before the peak

Written at about 05:00 UTC on 23 December 2026. The Paraguay river flood is expected to peak around 27 December. On 22 December, 78 of the 250 districts had published effects in the daily report no. 70 of Desastres Anunciados. **172 did not. This file says which of those 172 will be reported next.**

The first test in [`PLAN_PARAGUAY.md`](../PLAN_PARAGUAY.md) looked back. This one looks forward, so nobody can say that the list was made to fit.

**The lists** (`PRY_2026-12-23.csv`, one row per district, order fixed now):

- **A, satellite:** share of observed ground under flood water, official Copernicus map, 8 to 22 December
- **B, people:** people living on flood-prone land
- **C, both:** the average of the two orders

**My main bet is C.** The first version of this file, pushed at 04:59 UTC, named B, because B did best in the first test (0.77 against 0.66 for A). I changed it minutes later, before any new report, for one reason that can be seen on the map: most districts that are high on B and not yet reported lie in the Chaco or on the Paraná, away from the Paraguay river. All three lists are unchanged and all three will be scored.

**How it is scored.** The next reports of the same author, from 23 December to 10 January, matched with the same script. A district counts as reported if at least one place in it has published effects in that time.

- Main measure: the chance that a newly reported district stands higher on the list than one that stays unreported (0.5 is chance), with a 95% interval.
- Second: how many of the first 20 on each list are newly reported.
- **0.65 or more: the list helps to look ahead. Below 0.55: it does not.** Fewer than 8 newly reported districts: too few to say.

**What would mislead.** "Not reported" is not "not flooded". If the author stops or changes the report, there is no score, and this file will say so.
