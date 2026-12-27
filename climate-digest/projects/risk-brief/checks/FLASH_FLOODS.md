# Flash floods: what this screen cannot see

Written by `python3 checks/flash_floods.py` (added on 27 December 2026).

## 1. From which river size do the flood maps show water?

Random stream cells in the mountains of Pakistan (ground above 500 m). A cell counts when the maps show 0.1 m or more within 500 m in the 1-in-100 year flood.

| Area that the stream drains | Cells | Maps show water |
|---|---|---|
| 10 to 50 km² | 61 | 8% |
| 50 to 100 km² | 53 | 9% |
| 100 to 200 km² | 51 | 6% |
| 200 to 300 km² | 56 | 14% |
| 300 to 400 km² | 45 | 29% |
| 400 to 500 km² | 47 | 15% |
| 500 to 750 km² | 54 | 93% |
| 750 to 1,000 km² | 56 | 88% |
| 1,000 to 2,000 km² | 56 | 86% |
| 2,000 to 5,000 km² | 62 | 100% |

Below 500 km² the maps show water near 13% of the streams, probably where a larger river is close. From 500 km² it is 92%. The map makers write that islands with basins under 500 km² are left out. In practice the same limit holds for small mountain rivers.

## 2. Twelve places that were hit

I first listed the places from memory. Then I looked for a source for each one. For the three Swat towns on the main river the source is about the flood of 2022.

| Place | Flood | Largest stream within 500 m | River flood (modelled) | Flood water seen | Flash flood note |
|---|---|---|---|---|---|
| Qadar Nagar (Buner) | [15 August 2025](https://reliefweb.int/report/pakistan/pakistan-rapid-needs-assessment-report-district-buner-20-august-2025) | 2 km² | low | low | yes |
| Malik Pur (Buner) | [15 August 2025](https://reliefweb.int/report/pakistan/rapid-needs-assessment-report-flash-flood-district-buner-khyber-pakhtunkhwa-kp-august-2025) | 59 km² | low | low | yes |
| Gokand (Buner) | [15 August 2025](https://reliefweb.int/report/pakistan/pakistan-rapid-needs-assessment-report-district-buner-20-august-2025) | 35 km² | low | low | yes |
| Batai (Buner) | [15 August 2025](https://reliefweb.int/report/pakistan/pakistan-rapid-needs-assessment-report-district-buner-20-august-2025) | 45 km² | low | low | yes |
| Pacha Kalle, Pir Baba (Buner) | [15 August 2025](https://reliefweb.int/report/pakistan/rapid-needs-assessment-report-flash-flood-district-buner-khyber-pakhtunkhwa-kp-august-2025) | 90 km² | low | low | yes |
| Jabrarai (Bajaur) | [15 August 2025](https://radio.gov.pk/15-08-2025/kp-15-killed-in-rain-related-incidents) | 28 km² | low | low | yes |
| Mingora (Swat) | [15 August 2025](https://www.euronews.com/2025/08/15/flash-floods-in-india-and-pakistan-kill-over-200-people-scores-remain-missing) | 1 km² | low | low | yes |
| Bahrain (Swat) | [August 2022](https://tribune.com.pk/story/2373387/deadly-floods-uproot-millions) | 2,939 km² | very high | low | no |
| Madyan (Swat) | [August 2022](https://tribune.com.pk/story/2373387/deadly-floods-uproot-millions) | 3,161 km² | very high | low | no |
| Kalam (Swat) | [August 2022](https://tribune.com.pk/story/2373387/deadly-floods-uproot-millions) | 3 km² | low | low | yes |
| Khalti (Ghizer) | [14 August 2025](https://arabnews.com/node/2611878/amp) | 4,433 km² | very high | low | no |
| Babusar | [21 July 2025](https://dailytimes.com.pk/1340391/flash-floods-in-babusar-leave-3-dead-15-tourists-missing) | 41 km² | low | low | yes |

**9 of the 12 places get "low" on both flood ratings.** A reader could take that for safe. So the report now says at such sites that flash floods are not covered. The note appears at 9 of the 12 places. The other 3 lie on a large river and are rated for that.

The note is not a danger sign. It appears where the maps show no river flood and the ground within 5 km differs by 150 m or more. 219 of 250 random villages in the same districts get it too.

## 3. Can a simple terrain sign find the dangerous villages? No.

The 12 places against 250 random villages of Buner, Swat, Bajaur, Shangla and Ghizer. "Score" is the chance that a flooded place ranks above a random one: 0.5 is useless, 1 is perfect.

| Sign | Flooded places | Random villages | Score |
|---|---|---|---|
| Height above the nearest river, median | 20 m | 38 m | 0.66 |
| At most 5 m above the river | 17% | 14% | |
| Largest stream within 500 m drains 10 km² or more | 75% | 57% | 0.61 |

Both signs point the right way, but they are far too weak for a rating. Many villages lie low and near a stream and were not hit. What decides is where the storm falls, and a map of the ground cannot tell that. So the screen has no flash flood rating. Twelve places are also too few for a finer test.
