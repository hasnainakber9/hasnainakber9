# Results: can El Niño, winter rain and February greenness forecast district wheat yields in Pakistan?

Every number here is written by `scripts/09_write_results.py` from the files in `out/`. The plan, the models and the verdict rule
were fixed in [`PLAN.md`](PLAN.md) before any yield was compared with any climate value. Run date: 23 December 2026.

## Verdict by the pre-set rule

**Not useful, at both forecast dates and in every group.** The rule asked for a leave-one-year-out error at least 10% below
"the district is on its own trend", with a 95% interval above zero. No model met it.

| Districts | Group | District-years | Error of trend baseline (points) | Error of model (points) | Error cut, with 95% interval | Verdict |
|---|---|---|---|---|---|---|
| Punjab, late December | rain-fed | 125 | 24.7 | 22.5 | 8.8% (-9.2% to 21.2%) | **not useful** |
| Punjab, late December | irrigated | 750 | 8.0 | 8.2 | -3.4% (-6.5% to -1.1%) | **not useful** |
| Punjab, late December | all | 875 | 11.9 | 11.4 | 3.9% (-6.7% to 12.1%) | **not useful** |
| Punjab, 1 March | rain-fed | 125 | 24.7 | 20.5 | 17.0% (-9.9% to 36.5%) | **not useful** |
| Punjab, 1 March | irrigated | 750 | 8.0 | 8.3 | -4.5% (-8.8% to -0.3%) | **not useful** |
| Punjab, 1 March | all | 875 | 11.9 | 10.9 | 8.1% (-7.6% to 20.1%) | **not useful** |
| Four provinces, late December | rain-fed | 597 | 34.2 | 33.9 | 0.9% (-0.6% to 4.5%) | **not useful** |
| Four provinces, late December | irrigated | 1951 | 13.6 | 13.7 | -0.7% (-2.6% to 0.8%) | **not useful** |
| Four provinces, late December | all | 2548 | 20.4 | 20.3 | 0.4% (-0.5% to 1.8%) | **not useful** |
| Four provinces, 1 March | rain-fed | 597 | 34.2 | 33.9 | 1.0% (-2.6% to 7.7%) | **not useful** |
| Four provinces, 1 March | irrigated | 1951 | 13.6 | 13.6 | -0.4% (-2.7% to 1.4%) | **not useful** |
| Four provinces, 1 March | all | 2548 | 20.4 | 20.3 | 0.5% (-1.6% to 3.6%) | **not useful** |

"Error" is the root mean squared error of the yield anomaly (the gap between a district's yield and its own trend, in percent).
The December model is ONI + October to December rain. The March model adds November to February rain, mid-February NDVI
(satellite greenness) and February maximum temperature. Harvest years 2001 to 2025. Full table: `out/skill.csv`.

**In plain words.**
- **Irrigated districts** grow about 94% of the wheat in this panel. There, every model was
  slightly worse than assuming the trend. Knowing the whole season's weather afterwards did not help either
  (rain to March and March heat: -3.0% (-6.1% to -0.1%)).
- **Rain-fed Punjab** (Attock, Chakwal, Jhelum, Rawalpindi, Islamabad) is where a signal should be, and there is a hint of one. By
  1 March the main model cut the error by 17.0% (-9.9% to 36.5%). Mid-February NDVI alone cut it by 19.5% (-0.1% to 34.1%). Both intervals
  include zero, so by the rule this is not yet usable.
- **El Niño on its own says very little.** ONI alone cut the error in rain-fed Punjab by 2.5% (-6.5% to 9.5%).
- **Province totals get worse, not better.** For Punjab's area-weighted yield, the December model raised the error by
  10.5% (95% interval 3.8% to 18.7%) and the March model by 17.5% (95% interval 5.5% to 30.2%).

## Data found

- **Source.** Pakistan Bureau of Statistics, agriculture statistics portal (https://na.data.gov.pk/crops/home): wheat area,
  production and yield for every district, 1981-82 to 2024-25 (harvest years 1982 to 2025). The 2025-26 harvest is
  not published there yet.
- **Gaps filled** from the PBS book *Crops Area and Production by Districts, 1981-82 to 2008-09* (Rawalpindi 1982 to 2009 and a
  few small districts). The portal returns nothing for those district-years.
- **Checks between sources.** Portal against the PBS book: 99.2% of 2590
  district-years have the same area and 98.0% the same production. Portal against the AMIS Punjab
  pages (2008 to 2014): 96.5% and 95.9%. Portal against the Crop
  Reporting Service Punjab final estimate (2024 and 2025): 100% for production.
- **Units.** 103 districts with constant borders and at least 15 harvest years: Punjab 35 (with
  Islamabad), Khyber Pakhtunkhwa 29, Balochistan 24, Sindh
  15. They hold 99.9% of national wheat production in 2021 to 2025.
  Left out for too few years: Gwadar, Kohistan, Chitral, Karachi. Crosswalk: `out/crosswalk.csv`.
- **Rain-fed flag.** Official un-irrigated share of wheat area, 2010-11 to 2013-14 (AMIS Punjab pages, all provinces). Rain-fed
  means half or more. 24 districts are rain-fed, 5 of them in Punjab. Rain-fed districts produce
  6.5% of the wheat. The satellite cropland map (GFSAD1000) agreed with the official flag in only
  54% of the districts, so it was not used.
- **Climate.** CHIRPS version 3 rain, ERA5-Land maximum temperature, MODIS Terra NDVI, all averaged over cropland, through Earth
  Engine. ONI and RONI from NOAA CPC. Every table and its address: `out/sources.csv`.

## Other models (shown, but they do not change the verdict)

Rain-fed Punjab, error cut with 95% interval: October to December rain alone 12.0% (-5.1% to 24.0%); NDVI alone 19.5% (-0.1% to 34.1%); rain + NDVI + February heat
19.0% (-7.4% to 37.7%); the same with CHIRPS version 2 rain 19.6% (-6.7% to 38.1%);
the main March model with RONI in place of ONI 17.8% (-8.6% to 37.3%).
Adding ONI to rain made the December forecast worse (8.8% (-9.2% to 21.2%) against 12.0% (-5.1% to 24.0%) for rain alone).

**Longer record** (in the plan: December models from the 1980s). Punjab with 1982 borders, harvests 1983 to 2025,
27 units, 3 of them rain-fed. ONI + October to December rain: rain-fed 6.1% (-6.3% to 17.4%), irrigated
-1.5% (-2.7% to -0.5%). ONI alone: rain-fed 0.3% (-6.6% to 6.8%). Forty-three years do not rescue it.

**Aqua check** (in the plan, because Terra stopped on 1 December 2026). Punjab, harvests 2003 to 2025, rain-fed districts: Aqua NDVI of
10 to 25 February alone 17.9% (1.7% to 31.0%); Terra NDVI on the same years 15.7% (-1.1% to 28.7%); the main March model with Aqua NDVI
8.8% (-9.5% to 22.0%). Aqua NDVI alone clears both bars of the rule on these 23 years. It is one of
several side models and not the model named in the plan, so the verdict stands. It is the best lead for the March update, and
Aqua can replace Terra there.

## What happened in El Niño, neutral and La Niña winters (description, not a forecast)

Mean yield anomaly, weighted by expected production, with a 95% interval from resampling years. Winters are classed by the
December to February ONI (El Niño at +0.5 °C or more, La Niña at −0.5 °C or less).

| Districts | Group | El Niño | Neutral | La Niña |
|---|---|---|---|---|
| Punjab 2001-2025 | rain-fed | +13.0% (-4.0 to +28.8), 9 years | -10.5% (-21.5 to +0.4), 6 years | -4.1% (-17.0 to +7.2), 10 years |
| Punjab 2001-2025 | irrigated | -0.5% (-4.0 to +3.3), 9 years | +1.4% (-0.3 to +3.3), 6 years | +0.0% (-2.5 to +2.3), 10 years |
| Punjab 2001-2025 | all | +0.0% (-3.7 to +4.2), 9 years | +0.9% (-0.7 to +2.7), 6 years | -0.2% (-2.6 to +2.0), 10 years |
| Punjab 1983-2025 (1982 borders) | rain-fed | +7.8% (-4.2 to +18.8), 15 years | -4.6% (-14.5 to +5.5), 12 years | -3.3% (-13.0 to +4.8), 16 years |
| Punjab 1983-2025 (1982 borders) | irrigated | -0.6% (-4.2 to +2.7), 15 years | +0.6% (-1.9 to +3.8), 12 years | +0.0% (-3.0 to +3.2), 16 years |
| Pakistan (4 provinces) 2001-2025 | rain-fed | +9.2% (-1.0 to +18.4), 9 years | -3.7% (-11.8 to +3.5), 6 years | -4.9% (-15.2 to +3.3), 10 years |
| Pakistan (4 provinces) 2001-2025 | all | +0.0% (-3.0 to +3.4), 9 years | -0.1% (-2.4 to +1.8), 6 years | +0.3% (-1.6 to +2.1), 10 years |

- Rain-fed yields were higher on average in El Niño winters, which fits the wetter winters found in `../enso-indus-ndvi`. Every
  interval includes zero.
- Winters with an ONI of +1.5 °C or more, rain-fed Punjab (1982 borders): 1983 (ONI +2.1): +11%, 1992 (ONI +1.5): +23%, 1998 (ONI +2.2): +43%, 2016 (ONI +2.5): +15%, 2024 (ONI +1.8): +28%.
  All five were above trend. But the El Niño winter of 2010 (ONI +1.5) gave -36% in
  rain-fed Punjab.
- The same winters for all of Punjab: 1983 (ONI +2.1): +7%, 1992 (ONI +1.5): +3%, 1998 (ONI +2.2): +6%, 2016 (ONI +2.5): -4%, 2024 (ONI +1.8): +7%. Irrigated yields did not follow ENSO.

## One regression table (all years, standard errors clustered by year)

Yield anomaly in percent. "x rain-fed" is the extra effect in rain-fed districts. Rain and heat are in standard deviations.

| Term | Punjab 2001 to 2025 (25 years) | Punjab 1983 to 2025 (43 years) |
|---|---|---|
| ONI, per °C, ENSO only | -0.4 (SE 1.2, p = 0.730) | -0.3 (SE 1.0, p = 0.771) |
| ONI x rain-fed, ENSO only | +5.9 (SE 3.8, p = 0.123) | +5.3 (SE 2.8, p = 0.053) |
| ONI x rain-fed, with rain and heat in the model | +0.9 (SE 5.0, p = 0.862) | +1.3 (SE 3.4, p = 0.705) |
| November to March rain | -0.9 (SE 1.2, p = 0.464) | -1.2 (SE 1.0, p = 0.248) |
| Rain x rain-fed | +14.6 (SE 4.0, p < 0.001) | +9.3 (SE 3.0, p = 0.002) |
| March maximum temperature | -1.2 (SE 1.0, p = 0.237) | -2.1 (SE 0.9, p = 0.020) |

- Winter rain clearly moves rain-fed yields. ENSO adds nothing once rain is in the model. The digest of 4 December found the same pattern for India's rice.
- A hot March goes with lower yields in the long record. March heat is not known on 1 March.
- These are fits to all years. They explain the past better than they forecast a year that was left out.

## Outlook for the harvest of April to May 2027, as of 23 December 2026

**No reliable signal yet.** By the rule, no district gets an expected anomaly, and no tonnes are given for provinces or the country.

What is known today:
- **ENSO.** September to November ONI is +2.73 °C, the highest in the record since 1950 (the next highest
  was +2.28 before the 2016 harvest). RONI is +2.15, the second
  highest (after +2.22 before the 1998 harvest).
- **Rain so far.** October to November 2026 over rain-fed Punjab cropland: 62 mm in CHIRPS version 3
  (normal 31 mm) and 46 mm in version 2 (normal
  33 mm). Weighted by wheat area, Punjab had 317%
  of normal (version 3) or 195% (version 2), and Sindh
  65% or 84%.
  The two versions disagree on size, so treat "wet autumn in Punjab" as the finding, not the exact figure. December is not in the archive yet.
- **The honest range.** In 80% of past years, a rain-fed Punjab district ended between about -29% and +30%
  of its trend, and a typical irrigated Punjab district between -8% and +9%. Punjab as a
  whole ended between -5.6% and +6.2%, and the four provinces
  together between -4.4% and +5.8%.
  One percent of the panel's trend production is about 0.29 million tonnes
  at the 2021 to 2025 mean area. This is a unit for reading the range, not a forecast.
- **What the failed December model would say**, for the record only: +11% for rain-fed Punjab with ONI
  (+10% with RONI) and -4.2% for irrigated Punjab. It is not used. It
  failed the test, and this winter's ONI lies beyond every value it was fitted on (highest in 2001 to 2025: +2.28).

District table: `out/outlook_2027.csv` (trend yield, past 80% range, rain so far, and the unused model number marked `not_reliable`).

**What 1 March can add.** In the test, the 80% range of errors in rain-fed Punjab was -30 to
+28 points with the trend alone and -25 to
+25 with the March model. For irrigated Punjab it stayed at about
-10 to +10. So the March update may narrow the picture
for the Potohar districts. It is not expected to say anything about the irrigated crop.

## Update calendar

| Date | What arrives | What to run |
|---|---|---|
| 5 to 10 January 2027 | NOAA CPC October to December ONI. CPC's ENSO discussion is on 14 January. | `05_get_enso.py` |
| 15 to 25 January 2027 | December rain in CHIRPS version 3 (on 23 December the Earth Engine archive ended on 30 November) | `YEARS=2027 python3 scripts/04_extract_climate.py`, then 06 to 10 |
| Late January 2027 | IGC call for proposals opens | see `FUNDING.md` |
| 8 to 12 March 2027 | Aqua NDVI composite of 10 to 25 February and February temperature, if the archive keeps its present delay | 04, then 06 to 10 (NDVI-only reading for rain-fed Punjab) |
| 20 to 25 March 2027 | February rain, so the full "1 March" model runs some weeks after its nominal date | 04, then 06 to 10 |
| 8 to 12 April 2027 | March temperature and hot days (description only) | 04, 06, 07 |
| Late 2027 | Official 2026-27 district yields | score this outlook against them and add the year to the test |

## Limits

- **Few years.** 25 harvests and 9 El Niño winters since 2001. The intervals are wide for that reason.
- **Few rain-fed districts in Punjab** (5), and they move together, so they count for much less than
  125 independent observations.
- **Official yields.** They are estimates from crop-cutting samples, are revised, and some series repeat a value across years.
  Yields in Khyber Pakhtunkhwa and Balochistan are very noisy (baseline error of 34
  points in rain-fed districts), which swamps the four-province test.
- **The newest harvest (2026) is missing**, so the 2027 trend is extended two years past the data.
- **Irrigated does not mean independent of weather.** Canal supply, groundwater, sowing dates after cotton and rice, fertiliser
  and prices all move yields and none are in the models.
- **Straight-line models, one slope per group.** A district-specific or non-linear response was not tested.
- **The "1 March" date is the date of the information.** With the archives used here it can be delivered around 22 March.
- **Rain products disagree.** CHIRPS versions 2 and 3 differ a lot for October 2026 in northern Punjab.
- The mid-March and after-season models (names starting with X) were added after the first run. They are exploratory.
  Later NDVI did not beat the earlier composite (rain-fed Punjab: 16.2% (-4.6% to 31.7%)).

## What failed or could not be done

- The PBS portal returns empty replies for some districts and for 2004-05 to 2008-09 by year. Both routes were merged and the PBS
  book filled the rest. Districts of Gilgit-Baltistan and Azad Jammu and Kashmir have no wheat series on the portal.
- The Crop Reporting Service Punjab website did not answer (HTTP 503), so district tables for 2025-26 were not found.
- Sindh and Khyber Pakhtunkhwa crop reporting sites were not searched, because the PBS portal already covers those provinces.
- The India outside check ("if time allows" in the plan) was not run.

## Figures

- `figures/fig1_anomaly_by_year.png`: rain-fed and irrigated Punjab yield anomalies by year, with El Niño and La Niña winters shaded.
- `figures/fig2_skill.png`: error cut of each model with its 95% interval.
- `figures/fig3_composite.png`: yield anomaly by type of winter, 1983 to 2025, one dot per year.
- `figures/fig4_forecast_vs_actual.png`: forecast against outcome in rain-fed Punjab.
