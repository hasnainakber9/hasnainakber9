# Second test of the size rule, planned on 1 January 2027

The first test (one flood, July 2026) suggested: do not remove fields that are often wet, compare the size of the wet area with the district's usual size.
That rule was found on that flood. This test uses other years. Written before any map of August or September was analysed.
What I had seen: July 2021 to 2026 for six districts, and the official damage by province (from `../flood-triggers`).

**Data.** NASA's daily flood map (MODIS, 2-day window), 1 July to 30 September, 2021 to 2026, every district of Pakistan in the map window (66.5 to 75.5 E).
The peak of a district-year is the largest marked area on one day with at least 30% clear view.

**Three rules.**
- **A, plain size:** the peak as a share of the district.
- **B, the usual mask:** the same, but only on cells that were wet in the same month in at most a fifth of the years 2010 to 2025.
- **C, size against usual:** a district counts only if its peak is at least twice the largest peak of the other years (2021 to 2025, leaving the year itself out) and at least 0.5% of the district.

**Truth.** Houses damaged by province and year, 2021 to 2025 (Punjab, Sindh, Balochistan, Khyber Pakhtunkhwa: 20 province-years).

**Measures.**
1. Rank agreement (Spearman) between each rule's marked area, as a share of the province, and houses damaged.
2. Needless alarms: how many districts pass the rule in the ten province-years with the least damage. For A and B the line is set so that they pass as many district-years in total as C does.

**What would count as a win for C.** At least the rank agreement of A, and fewer needless alarms than A and B. If C loses on both, I say so and withdraw the advice.

**Known limits.** Only six years. Two giant years (2022 and 2025) dominate. Damage in the mountains comes from flash floods, which this map cannot see.
