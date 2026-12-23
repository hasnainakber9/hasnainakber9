# Results: when does the snow clear from the high roads, and can it be forecast?

23 December 2026. Every number comes from a script in this folder. The plan and the rule for the verdict were written first, in `PLAN.md`.

## Verdict by the pre-set rule
**No forecast date passes.** The main model (a straight-line fit on the ERA5-Land snowfall since 1 October) had to beat the plain average date by 15% or more, with an interval above zero.

| Forecast made on | Miss of the average date | Miss of the model | Gain (5th to 95th percentile) | Verdict |
|---|---|---|---|---|
| 23 December | 10.7 days | 10.8 days | −2% (−8 to +4) | Not useful |
| 1 February | 10.7 days | 11.2 days | −5% (−12 to 0) | Not useful |
| 1 March | 10.7 days | 10.0 days | +6% (−12 to +20) | Unclear |
| 1 April | 10.7 days | 9.7 days | +9% (−6 to +22) | Unclear |

Four roads pooled (Babusar, Deosai, Shandur, Burzil), 26 years, each year left out in turn. "Miss" is the mean absolute error. Source: `out/hindcast_skill.csv`.

- As expected, December shows nothing. Skill grows towards April but stays under the bar.
- Road by road, the best case is Burzil on 1 April: 9.1 against 11.2 days, a gain of 18% (−3 to +35). Its interval still includes zero. No road is "useful" on any date.
- Khunjerab on 23 December shows +9% (−4 to +23). The plan says to treat a December result that beats March as chance.
- The verdict does not depend on the definition of the date. With D2 the pooled gains are −2%, −5%, +3%, +7%. With D3 they are −3%, −5%, +5%, +9%.

## The other models (pooled gain over the average date)

| Model | 23 Dec | 1 Feb | 1 Mar | 1 Apr |
|---|---|---|---|---|
| Snow water now (ERA5-Land) | 0% | −3% | +7% | +11% |
| Snow cover since 1 Oct (MODIS) | +2% | +1% | +1% | 0% |
| Snow cover, last 30 days (MODIS) | +1% | −7% | −4% | +3% |
| ONI alone | +5% | +6% | +7% | +6% |
| RONI alone | +5% | +7% | +8% | +7% |
| Snowfall + snow cover + ONI | −2% | −6% | +2% | +11% |
| Analogs, 5 most similar winters | +1% | −8% | −2% | +8% |
| Pick-the-best predictor | −2% | +3% | −1% | −2% |

Every interval includes zero, except three that are wholly negative: snow cover over the last 30 days on 1 February and on 1 March, and the snowfall model on 1 February when it is run on the 24-year sample. MODIS models use 24 years (2003 to 2026).
Near Deosai and Burzil the land within 25 km is fully snow-covered from January to April in every year, so snow cover cannot tell the winters apart there.

## Snow-free dates, 2001 to 2026 (the target)

| Road | Top (OpenStreetMap line, Copernicus height) | Stretch watched | Middle date | Usual window (8 of 10 years) | Earliest, latest | Spread |
|---|---|---|---|---|---|---|
| Babusar Top | 35.1456 N, 74.0436 E, 4,172 m | 7.5 km above 3,872 m | 7 June | 15 May to 23 June | 7 May 2022, 8 July 2009 | 15 days |
| Deosai plains road | 35.0007 N, 75.2264 E, 4,193 m | 40.8 km above 3,893 m | 9 June | 25 May to 22 June | 11 May 2022, 8 July 2010 | 13 days |
| Shandur Pass | 36.0892 N, 72.5468 E, 3,716 m | 15.3 km above 3,416 m | 2 May | 14 April to 14 May | 7 April 2018, 24 May 2009 | 12 days |
| Burzil Pass | 34.9013 N, 75.0849 E, 4,201 m | 8.3 km above 3,901 m | 27 June | 13 June to 17 July | 1 June 2001, 2 August 2010 | 14 days |
| Khunjerab Pass (context) | 36.8500 N, 75.4283 E, 4,703 m | 8.8 km above 4,403 m | 28 May | 27 April to 18 June | 10 April 2001, 25 June 2005 | 20 days |

Spread is the standard deviation. All 130 road-years gave a date. No date had a cloud gap above 10 days. The usual gap was 1 day. Source: `out/snow_free_dates.csv`, `fig/fig1_snow_free_dates.png`.

**How much the definition moves the date.** D2 (half the stretch clear) falls 3 to 9 days before D1 on the four roads, and 15 days at Khunjerab. D3 (nearly all snow gone) falls 6 to 17 days after D1, and 34 days at Khunjerab.
The order of the years is mostly kept: rank correlation with D1 is 0.88 to 0.97 for D2 and 0.74 to 0.98 for D3.

**Two satellites.** Terra's view is used when it is clear, otherwise Aqua's. Over 2003 to 2026, Aqua alone gives dates 0.6 to 2.1 days later on the four roads (0.4 days earlier at Khunjerab).
The spread of that difference is 2 to 6 days and the correlation 0.93 to 0.99. So Aqua can carry 2027, with about 2 to 6 days of extra noise. Terra alone differs from the merged date by 0.5 days or less on average.

**No trend.** The change is between −4.2 days per decade (Shandur, p = 0.19) and +0.8 (Khunjerab). None is clear.

## Reported openings against the satellite date

| Road | Years with a dated report | Report minus satellite date D1 | Correlation |
|---|---|---|---|
| Babusar Top | 8 (2018, 2019, 2021 to 2026) | mean −2 days, median −1, spread 9, mean absolute 8 | 0.91 (D2 0.82, D3 0.94) |
| Shandur Pass | 2 (2019, 2023) | −14 and −29 days | too few |
| Deosai | 1 (2026, Skardu side only) | −23 days | too few |
| Burzil | 0 seasonal openings | The two reports found are army clearances in March 2023 and 2024 | not compared |
| Khunjerab | border dates only | 1 April by agreement to 2024, all year since December 2024 | not compared |

- **Babusar matches well.** Reports and satellite dates rise and fall together, and the road was reported open on average 2 days before the snow share fell below a quarter.
  The pre-set rule (8 years, correlation 0.5 or more) is met, by exactly one year. One of the 8 is a travel blog with only its post date. Without it the correlation is 0.93 on 7 years, one short of the rule.
- **Elsewhere the reports are too few**, so the satellite date is the target. At Shandur and Deosai the few reports fall 2 to 4 weeks before the satellite date. Crews and jeeps get through long before the slopes clear.
- Wording differs by year: light traffic (2018, 2019, 2024), tourists or one-way (2021, 2026), all or routine traffic (2022, 2023, 2025). The date used is the first day traffic could cross.
- In 2026 Babusar opened one-way on 25 May and was shut again until 6 June for full clearing. The satellite date was 6 June.
- Sources, quotes and how each row was checked: `data/reported_openings.csv`. Comparison: `out/ground_truth_comparison.csv`, `fig/fig2_reported_vs_satellite.png`.

## The 2027 outlook, as of 23 December 2026
December has no tested skill, so by the rule the outlook is the usual window.

| Road | 2027 snow-free window (8 in 10) | Middle | Against usual | Lean (untested) |
|---|---|---|---|---|
| Babusar Top | 15 May to 23 June | 7 June | same | later |
| Deosai plains road | 25 May to 22 June | 9 June | same | later |
| Shandur Pass | 14 April to 14 May | 2 May | same | later |
| Burzil Pass | 13 June to 17 July | 27 June | same | later |
| Khunjerab Pass (context) | 27 April to 18 June | 28 May | same | mixed |

- **Likely opening at Babusar:** 14 May to 21 June, middle 6 June. This is the snow window moved by the median gap of −1 day between reports and satellite dates.
- **Which way this winter leans.** All three models point later at the four roads: the snowfall model by 0 to 1 day, the analogs by 5 to 13 days, the three-predictor fit by 11 to 21 days.
  The larger shifts come from ONI. This autumn's ONI (+2.73 for September to November) is above every value in the record, so the fit is stretched beyond what it has seen.
- **What is known so far.** ERA5-Land snowfall from 1 October to 14 December is near or a little above normal: +0.5 standard deviations at Babusar, +0.3 at Burzil, +0.1 at Deosai, 0.0 at Shandur, −0.4 at Khunjerab.
  Snow cover within 25 km of Babusar Top is the second highest of 25 winters. The analog winters are 2010, 2016, 2019 and 2024 at every road, plus one more.
- **El Niño pattern (exploratory).** In the 9 winters with an autumn ONI of 0.5 or more, the snow cleared 10 to 12 days later than in other winters at the four roads, and later than the middle date in 7 or 8 of the 9.
  ONI alone still gains only 5% in the leave-one-out test (−5 to +14), so this stays a lean and not a forecast.
- **When it tightens.** 1 March and 1 April are the first dates with any gain, and that gain is unproven. Run `python3 06_outlook.py` on 1 February, 1 March and 1 April.
- In 2027 the date will come from Aqua alone. Expect it 1 to 2 days later than the merged record would give.

Source: `out/outlook_2027.csv`.

## Exploratory checks, added after the plan
- **1 May forecast:** pooled gain +14% (−4 to +28). Still under the bar.
- **Spring weather.** Adding the April to May temperature, known only afterwards, to the 1 April model gives +18% (+4 to +29), a miss of 8.8 days.
  Even with the spring known, most of the miss remains. ERA5-Land at one pass, late snowfalls and the date itself are all noisy.

## Limits
- 26 years. Intervals are wide, and 16 road-by-date tests were run.
- The satellite sees slopes beside the road at 500 m, not the road. It sees nothing under cloud.
- ERA5-Land is a model with known errors in these mountains. Only its anomalies are used.
- Opening is a decision by authorities. Machinery, avalanches, landslides and policy move it.
- Reported dates come from news items of uneven quality. Of the 11 rows compared, I opened 4 pages myself. The other 7 rest on search snippets or on the automated research run, and are marked.
- Terra has stopped. From 2027 the record rests on Aqua, which is ageing.
