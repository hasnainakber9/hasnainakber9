# Plan, written before any result

23 December 2026, 05:30 UTC. At this point I had read the Mountain Watch files, three digest notes and their starter scripts.
No snow-free date had been computed, no report of an opening date had been collected and no forecast had been tested.

**Question.** How early in the winter can the date the snow clears from the high roads be estimated, and how large is the error?

## Roads
Babusar Top, Deosai plains road, Shandur Pass and Burzil Pass. Khunjerab Pass is added as context only: its opening date is set by agreement, not by snow.

- **Road line:** OpenStreetMap. The driving route across the top, found as the shortest path on the mapped roads.
- **Height:** a satellite height model (Copernicus GLO-30, 30 m), read along the line.
- **Highest stretch:** every part of the route that lies within 300 m in height of its highest point. For Khunjerab, the Pakistani side only.
- **Strip watched:** 500 m either side of that stretch. MODIS pixels are about 460 m wide. A pixel counts by the share of it inside the strip.
- The exact stretch is fixed from the map and the height data before any snow number is looked at.

## Snow-free date (the target)
Source: daily MODIS snow cover at 500 m, Terra `MOD10A1` and Aqua `MYD10A1`, version 6.1. Each pixel has an NDSI snow value
(NDSI is an index of how snow-like the surface looks, 0 to 100) or a flag for cloud, night or no data.

- **Clear view:** a day on which at least 60% of the strip is seen without cloud.
- **Snow share:** of the clear pixels, the share that are snow.
- **Search window:** 1 March to 30 September. If no date is found, the year is marked "not snow-free".

Three definitions, fixed now:
1. **D1 (main).** A pixel is snow if NDSI is 40 or more (mostly snow). The date is the first day of the first run of 3 clear views in a row with a snow share below 25%.
2. **D2 (early).** As D1, but below 50%. Half the stretch is clear.
3. **D3 (late).** A pixel is snow if NDSI is 10 or more (any snow seen). Snow share below 10%, run of 3 clear views. Nearly all snow is gone.

For each date I record the gap in days since the last clear view that still showed snow. A gap above 10 days is flagged.
I report how far D2 and D3 lie from D1 (mean and spread in days) and whether the order of years is kept (rank correlation).

**Two satellites.** On each day the Terra view is used if it is clear. If not, the Aqua view is used if it is clear. This is the "merged" record.
- 2001 and 2002 have Terra only (Aqua starts in July 2002). 2003 to 2026 have both. Terra stopped on 1 December 2026, so 2027 will have Aqua only.
- To see what that costs, I compute 2003 to 2026 three ways: Terra only, Aqua only, merged. The mean difference "Aqua only minus merged"
  is the correction for 2027, and its spread is added to the stated error.
- The gap-filled product `MOD10A1F` is not used.

## Ground truth
Reported opening dates from news reports and official notices, for every year I can find, each with its link and the exact wording.
- Kinds: opened for light traffic, opened for all traffic, "opened" with no detail, or only the date of the report.
- Compared with D1, D2 and D3: difference in days (report minus satellite), and correlation by road where there are at least 5 years.
- **Rule.** If a road has at least 8 reported years and the correlation with a satellite date is 0.5 or more, I also give a likely
  opening window (satellite date plus the median difference). Otherwise the satellite date stays the only target, and I say the reports are too few.

## Predictors, known on each forecast date
Forecast dates: 23 December, 1 February, 1 March, 1 April. Each uses only data that would be in hand on that day.
1. **Snowfall so far (main predictor).** ERA5-Land snowfall summed from 1 October to the cut-off, over the area within 10 km of the stretch.
   ERA5-Land is a weather model re-run over past years. It is biased in the Karakoram, so it enters only as an anomaly
   (difference from that place's own average).
2. **Snow water now.** ERA5-Land snow water equivalent (the depth of water the snowpack would give if melted) on the cut-off day, as an anomaly.
   If a cell never melts out in summer, the gain since 1 October is used instead.
3. **Snow cover so far.** Aqua MODIS: share of clear views with snow (NDSI 10 or more, as in Mountain Watch) from 1 October to the cut-off,
   within 25 km of the top. Aqua only, so that 2027 is measured the same way. Starts with winter 2002-03.
4. **Snow cover lately.** The same share for the 30 days before the cut-off.
5. **ENSO.** The latest ONI and RONI season published by the forecast date: Sep-Nov for 23 December, Oct-Dec for 1 February,
   Nov-Jan for 1 March, Dec-Feb for 1 April. ONI is the Pacific sea-temperature index for El Niño. RONI is the same with the tropical average removed.

**Cut-offs.** ERA5-Land and MODIS arrive some days late. The cut-off is the forecast date minus the delay measured today, the same for every year.

## Models
- **M0, average date.** The mean date of the other years. This is what every model must beat.
- **M1, main model.** A straight-line fit of the date on predictor 1 (snowfall so far).
- **M2.** Straight-line fits on each other predictor alone.
- **M3.** A fit on snowfall so far, snow cover lately and ONI together.
- **M4, analogs.** The 5 past winters most similar in the same three predictors (each scaled to its own spread). The forecast is their mean date.
- **M5, pick-the-best.** Within each training set, the single predictor with the lowest error is chosen, then used on the year left out.
  This shows what a data-led choice is worth without fooling myself.

## Test
- Leave one year out: fit on the other years, predict the year left out, for every year.
- Score: mean absolute error (MAE) in days. Gain = 1 − MAE of the model / MAE of the average date.
- Interval: 10,000 bootstrap samples of years (years drawn with replacement, the same years for model and average date), 5th to 95th percentile.
- Years: M0 and M1 use 2001 to 2026 (26 years). Models with MODIS predictors use 2003 to 2026 (24 years) and are compared with the average date on those same years.
- **Pooled test:** the four snow-governed roads together. Errors are pooled in days with no rescaling, and years are resampled jointly across roads.
  Khunjerab is tested but kept out of the pooled figure.

## Rule for the verdict (fixed now)
For each forecast date, the verdict rests on **M1** only.
- **Useful:** the gain is 15% or more and the interval of the gain excludes zero.
- **Not useful:** the gain is below 5%, or negative.
- **Unclear:** anything else.

The pooled verdict is the headline. Road-by-road verdicts are given too. There are 16 road-by-date tests, so one "useful" by chance is likely
even with no real skill. A road result counts only if the pooled result for that date agrees.

## Rule for the 2027 outlook (fixed now)
- If M1 is "useful" for a road on 23 December (road and pooled both), the window is the M1 forecast with an 80% interval from the
  leave-one-out errors (10th to 90th percentile).
- If not, the outlook is the usual window: the middle 80% of the past dates (10th to 90th percentile), centred on the median.
  I then state which way this winter leans (the sign of the M1, M3 and M4 forecasts) and label that lean as untested.
- The same rule is applied again on 1 February, 1 March and 1 April with the script `outlook.py`.

## What I expect
- December: little or no skill. An earlier test in this repository found that early-winter snow cover does not predict spring cover, while October to February snowfall does.
- Skill should grow from December to April. If December looks better than March, I will treat it as chance.
- The satellite date should fall later than the reported opening, because road crews cut through the snow before it melts.
- ENSO alone: weak or nothing.

## Limits known in advance
- 26 years is a small sample.
- MODIS cannot see through cloud, and at 500 m it sees the slopes beside the road, not the road surface.
- A road opens when authorities say so. Clearing work, landslides, avalanches and policy move the date as much as snow does.

## Changes and notes after the plan (23 December 2026)

Fixed before any snow number was read:
1. **Data delay.** Measured at about 05:35 UTC: Aqua snow maps reached 17 December (6 days late) and ERA5-Land reached 14 December (9 days late).
   So every MODIS predictor ends 6 days before its forecast date and every ERA5-Land predictor 9 days before, in every year.
2. **Road lines.** The Overpass service for OpenStreetMap did not answer through this network. The lines were read from the main OpenStreetMap map service instead.
3. **Stretches.** Babusar 7.5 km, Deosai 40.8 km (3 pieces), Shandur 15.3 km, Burzil 8.3 km, Khunjerab 8.8 km (2 pieces). See `data/roads.csv`.
4. **Clear share.** Lake pixels never give a snow value. The share of the strip that is clear is therefore counted against the largest number of pixels ever seen at once on that strip.

Followed from the plan's own rules:
5. **Snow water.** ERA5-Land never melts out at Khunjerab (about 4,500 mm stays all summer) and rarely at Shandur (30 mm). For these two the gain since 1 October is used, as the plan says.
6. **Opening window for Babusar.** Babusar reached 8 reported years with a correlation of 0.91, so the rule for a likely opening window applies. One of the 8 years rests on a travel blog.

Added after the results (exploratory, they do not change any verdict):
7. `08_extra.py`: a fifth forecast date (1 May), spring temperature known in hindsight, the trend, and El Niño winters against other winters.
   I first grouped El Niño winters at an ONI of 1.0 or more, which gave only 2 winters. I then used the standard 0.5 (9 winters) and 1.5 (2 winters). That choice was made after a first look.
8. The whole test was repeated with D2 and D3 as the target (`out/hindcast_skill_D2.csv`, `_D3.csv`).

Not done:
9. Reports of opening dates were found for 8 years at Babusar, 2 at Shandur and 1 at Deosai. Burzil has only army clearances in March. A first search by year returned mostly noise, so an automated web research run did most of the finding. Rows I did not open myself are marked in `data/reported_openings.csv`.
