# Test on a flood that is happening now: Paraguay, December 2026

Written at 02:12 UTC on 23 December 2026, **before the reports by place were joined with the satellite list.** What I had seen by then: the first run of the tool
(8 to 22 December, districts ordered by flooded share), the table by department in UN situation report 8, and news about single towns. I had only seen the column names of the table by place.

**Question.** Does the list made from space in one minute point to the districts where people are reported affected?

- **Satellite side:** the official Copernicus flood map, every image from 8 to 22 December, share of observed ground under flood water, for the 250 districts with UN codes.
- **Ground side:** the daily report no. 70 of Desastres Anunciados (22 December), which lists every place with published effects in the last week and every published figure with its source.
  Places are matched to districts by name. Places that cannot be matched are counted and left out.

**Main measure.** The chance that a district with reported effects stands higher on the list than one without (AUC, 0.5 is chance). **0.7 or more: useful. Below 0.6: not useful.** 95% interval by resampling districts.
**Second measure.** Among the first 25 districts on the list, how many have reported effects, against the share in the whole country.
**Third measure.** Rank agreement between flooded share and the largest published number of families per 1,000 people, over all districts, with zero where nothing is reported.

**Comparison lists:** rain (most in three days), population, people on flood-prone land. All get the same test.
**Split:** districts where the satellite sees (under 50% hidden) and districts where it does not.

**What would mislead.** The reports come from news and officials. Towns with roads and radio are reported more, and "no report" does not mean "no flood". The test can show whether the list agrees with what is known. It cannot show that a district without a report is dry.
