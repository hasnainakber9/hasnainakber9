# Plan, written before any yield number was compared with any climate number

23 December 2026, 05:28 UTC. At this point no wheat table had been downloaded and no model had been fitted.
The only thing checked was that the Earth Engine datasets named below exist and how far they run.

## Question

Do El Niño winters, winter rain and heat during grain fill (February and March, when the grain forms) tell us
anything about district wheat yields in Pakistan? Is the signal stronger in rain-fed (barani) districts than in
irrigated ones? What does that imply for the harvest of April to May 2027?

"Year" below always means the harvest year. Wheat sown in October to December 2026 is harvest year 2027.

## Data

**Wheat.** Official district area, production and yield. Sources are tried in this order: AMIS Punjab, Punjab Crop
Reporting Service, Pakistan Bureau of Statistics, Sindh and Khyber Pakhtunkhwa crop reporting services, open
compilations (Zenodo, Dataverse, HDX, FAO, IFPRI). The source address of every table is recorded.
- A district enters the test only if it has at least 15 harvest years of data from 2001 on.
- District-years with under 1,000 hectares of wheat are dropped.
- Districts that split are added back into their parent, so each unit has the same borders in every year.
- **Fallback, fixed now.** If district wheat data for Pakistan cannot be found for at least 15 years, the test runs
  on India's districts (the panel used in the 4 December starter script) and Pakistan gets provincial series
  only. The page will say so.

**Rain.** CHIRPS version 3 pentads (5-day totals, `UCSB-CHC/CHIRPS/V3/PENTAD`), because version 2 ends after
December 2026. Windows: October to December, November to February, November to March. Version 2 is a check.

**Heat.** ERA5-Land daily maximum air temperature at 2 m (`ECMWF/ERA5_LAND/DAILY_AGGR`). Mean daily maximum in
February and in March, and the number of March days at 30 °C or hotter.

**Greenness.** MODIS Terra NDVI, 1 km, 16-day composites (`MODIS/061/MOD13A2`). The feature is the composite that
starts on 2 February (it covers 2 to 17 February), because the next one ends on 5 March and is not ready on
1 March. Terra stopped on 1 December 2026. The 2027 value will come from Aqua (`MYD13A2`, composite of 10 to 25
February), scored against Aqua's own past years. A check repeats the March test with Aqua only (2003 on).

**Where.** District borders: geoBoundaries 6.0 (ADM2). All climate values are averaged over cropland pixels only
(GFSAD1000, `USGS/GFSAD1000_V1`, classes 1 to 5).

**ENSO.** NOAA CPC Oceanic Niño Index (ONI): Sep–Nov, Nov–Jan and Dec–Feb. The relative index (RONI) is a check.
ONI is the main index because the three digest proposals used it.

**Irrigated or rain-fed flag.** First choice: official irrigated and un-irrigated wheat area by district, if the
tables give it. A district is rain-fed if half or more of its wheat area is un-irrigated. Second choice: GFSAD1000,
rain-fed if under half of the cropland pixels are irrigated classes. The file says which one was used.

## Outcome

Yield anomaly: the percentage gap between a district's yield and its own straight-line trend. For every test year
the trend is fitted without that year.

## Baseline to beat

"The district is on its own trend", that is, an anomaly of zero.

## Models

All are ordinary least squares, pooled over districts, fitted separately for rain-fed and irrigated districts.
Rain, NDVI and temperature are turned into standard scores within each district (value minus the district mean,
divided by the district standard deviation), using training years only. ONI stays in °C.

Forecast date 1, **late December** (known by then: Sep–Nov ONI, October to December rain):
- D1: ONI only.
- D2: October to December rain only.
- **D3: ONI + October to December rain. This is the main December model.**

Forecast date 2, **1 March** (adds November to February rain, mid-February NDVI, February heat; the ENSO term is
the Nov–Jan ONI, the latest one published before 1 March):
- M1: NDVI only.
- M2: rain + NDVI + February maximum temperature.
- **M3: ONI + rain + NDVI + February maximum temperature. This is the main March model.**

December rain is not yet in the archive today (it ends on 30 November). So D2 and D3 are also tested with October
to November rain, and today's outlook uses that version.

## Test

- Leave one year out: drop a harvest year everywhere, refit trends, standard scores and the model, predict that
  year, repeat for every year. Main period: harvest years 2001 to the last year with data. If yields go back
  further, the December models are also tested from 1982.
- Error: root mean squared error (RMSE) of the yield anomaly in percentage points, over district-years.
- Skill: 1 minus (model RMSE divided by baseline RMSE). Mean absolute error is reported as a check.
- Interval: 5,000 bootstrap resamples of whole years, 95% percentile interval, seed 20261223.
- Reported for rain-fed districts, irrigated districts, and all districts together.
- Aggregate check: the same test on the area-weighted mean anomaly of all districts in a province.

## Verdict rule, fixed now

For each forecast date and each group:
- **Useful**: the model's leave-one-year-out error is at least 10% below the trend baseline, and the 95% bootstrap
  interval of the skill lies above zero.
- **Not useful**: anything else.

The verdict uses D3 in December and M3 in March. Results for the other models are shown but do not change it.

## Also reported, as description and not as a forecast

- Mean yield anomaly in El Niño, neutral and La Niña years, with the number of years in each. Classes use the
  Dec–Feb ONI: El Niño at +0.5 °C or more, La Niña at −0.5 °C or less. Each year counts once. Winters with an ONI
  of +1.5 °C or more are listed one by one.
- One regression table on all years: anomaly on ONI, ONI × rain-fed, November to March rain, March heat. Standard
  errors are clustered by year (errors are allowed to be related within a year), because there are few ENSO events.

## Outlook for 2027

- If the December verdict is "useful": expected anomaly by district from D3 and an 80% interval from the 10th and
  90th percentiles of the leave-one-year-out errors in the district's group.
- If it is "not useful": the page says "no reliable signal yet". It shows each district's trend yield, the range
  that held 80% of past anomalies, what has been observed so far this season, and what will be known on 1 March.
- Tonnes for provinces and the country are shown only if the verdict for all districts together is "useful".
- This winter's ONI is at or beyond the edge of the past record. Any number from a straight-line model is then an
  extrapolation and will be flagged. The RONI version is shown next to it.

## Known weak points, stated before the result

- About 25 harvest years, and only a handful of El Niño winters. One event can drive a result.
- Official yields are revised and may be smoothed. Reporting quality differs by district.
- Canal and groundwater supply move with rain, so "irrigated" does not mean "unaffected by weather".
- Rain-fed districts are few (mainly the Potohar plateau), so that group's interval will be wide.
- NDVI over dense irrigated wheat saturates (it stops rising when the crop is very green).

## If time allows

The same test on India's rabi wheat districts as an outside check.

## Changes made after the plan (23 December 2026)

The plan above was written at 05:28 UTC. Data download started after that and the first model run finished at about 05:54 UTC.
The write-up was finished later the same day. Nothing above this line was edited.

1. **Wheat source.** The data came from a source that was not on the list: the Pakistan Bureau of Statistics portal
   (https://na.data.gov.pk/crops/home), with all districts for 1981-82 to 2024-25. The fallback to India was not needed.
2. **Borders.** The portal's own district shapes replaced geoBoundaries. geoBoundaries has 126 units for Pakistan and they do not
   match the districts in the yield tables. The portal shapes carry the same district ids as the yields.
3. **Two sets of districts.** The plan did not say whether "all districts" meant Punjab or the country. Both are reported: the
   four provinces together and Punjab (with Islamabad) alone. The verdict is the same in both.
4. **Longer record.** Run for Punjab only, with 1982 borders, harvests 1983 to 2025. The 1981-82 rows are incomplete.
5. **Rain-fed flag.** The first choice in the plan (official un-irrigated wheat area) was available for all provinces and was used.
6. **Composite.** Yearly means are weighted by expected production. A 95% interval from resampling years was added.
7. **Regression.** Uses the December to February ONI, November to March rain and March maximum temperature, as planned. The count
   of hot March days is used only in one exploratory model.
8. **Added after the first run, exploratory:** models with the later NDVI composite (18 February to 5 March) and with full-season
   weather (names starting with X), and single-input models (November to February rain alone, February heat alone).
9. **Outlook.** Because the December verdict is "not useful", no forecast number is shown. The number the failed model would give
   is kept in `out/outlook_2027.csv` in columns named `not_reliable_...`, and "one percent of trend production" is given as a unit.
10. **Aqua check.** Run for Punjab only, harvests 2003 to 2025.
11. **Not done.** The India outside check.
