# Frost watch: would an apricot frost alert work in Gilgit-Baltistan and Chitral?

**Decision (23 Dec 2026): do not launch a forecast-only alert.** Tested on eight springs of archived forecasts, it would
miss many frosts and most of its alarms would be false. Adding one thermometer per village helps more than a better
global model, and is the design worth piloting.

## What was tested
- **Forecasts:** NOAA GFS, 00:00 UTC run (morning in Pakistan), springs (Feb–Apr) 2018–2025. ECMWF IFS for spring 2025 only.
- **Truth:** night minimum temperature at weather stations, from NOAA's Integrated Surface Database. Only **Chitral** and
  **Drosh** have all eight springs. Gilgit, Skardu and Bunji have one (2025). Astore and Gupis have too few nights to use.
- **Fair test:** every correction is fitted without the year it is scored on. Frost means 0 °C or colder at the station.

## Results
1. **The raw forecast is unusable in valleys.** It is about 9 °C too cold at Chitral and Drosh, 16 °C at Skardu and 19 °C at
   Gilgit and Bunji, because one grid box (about 25 km) averages the valley floor with the mountains.
2. **After correction it beats the seasonal average, but only a little.** Average error for tonight is 1.6 °C at Chitral
   against 2.1 °C for "normal for the date".
3. **As a frost alert it is weak.** At Chitral, warning when the chance of frost is 20% or more would have caught 27 of 44
   frost nights, with 48 false alarms out of 75. Skill over the seasonal average: 0.12 (95% interval −0.09 to 0.23), so not
   clearly better than nothing.
4. **A local thermometer helps most, for the next night.** Adding last night's reading (warning at 30%):

| Tonight's alert | Forecast only | Forecast + thermometer |
|---|---|---|
| Chitral: caught / false alarms (42 frosts) | 18 / 29 | 19 / 25 |
| Chitral: skill (95% interval) | 0.13 (−0.06 to 0.23) | **0.22 (0.04 to 0.32)** |
| Drosh: caught / false alarms (18 frosts) | 8 / 39 | **11 / 18** |
| Drosh: skill (95% interval) | 0.01 (−0.60 to 0.29) | **0.41 (0.26 to 0.64)** |

   Two and three nights ahead the gain is smaller and mostly within the noise.
5. **The European model is no better here.** In spring 2025 its night-to-night match with the stations was the same or lower
   at all five stations (for example 0.72 against 0.82 at Skardu).

## Limits
- Frost at a station is not damage in an orchard. Cold air pools in low fields, and bud tolerance changes with bloom stage.
- Most of the frost nights are in February, before bloom. Frosts in March are few (6 at Chitral, 6 at Drosh in eight springs), so
  skill during bloom itself could not be measured.
- Chitral and Drosh are milder than the main apricot valleys of Gilgit-Baltistan. There is no long open station record for those.
- Readings are three-hourly, so the true minimum may be slightly lower than recorded.

## What a pilot would need
One logging thermometer at orchard height in each of about 10–20 villages for one spring, bloom dates noted by growers, and
damage recorded after each cold night. That gives the missing data: local corrections, and what temperature actually hurts
the crop. The code here can then be re-run to decide whether alerts are good enough to send.

## Run
```bash
python3 get_stations.py    # NOAA station data (AWS open data, no key)
python3 get_forecasts.py   # needs EE_SERVICE_ACCOUNT_KEY and EE_PROJECT
python3 validate.py && python3 improve.py
```
