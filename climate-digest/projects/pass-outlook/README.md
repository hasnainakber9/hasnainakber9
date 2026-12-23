# Pass outlook: when will the high roads open in 2027?

An outlook, with honest uncertainty, for the date the snow clears on five seasonal roads in Gilgit-Baltistan and Chitral:
Babusar Top, the Deosai plains road, Shandur Pass, Burzil Pass and, as context, Khunjerab Pass.
It builds on the 26-winter satellite snow record of [`../mountain-watch/`](../mountain-watch/).

**Page for tour operators and transporters:** `page/index.html` (one file, works offline).
**Numbers and verdict:** `results.md`. **Plan written before any result:** `PLAN.md`. **Who might pay:** `MONEY.md`.

## Result in brief (23 December 2026)
- **No forecast passes the pre-set test.** Against the plain average date, a fit on snowfall so far gains −2% on 23 December, −5% on 1 February, +6% on 1 March and +9% on 1 April (four roads, 26 years). The bar was 15%.
- **So the 2027 outlook is the usual window:** Babusar 15 May to 23 June, Deosai 25 May to 22 June, Shandur 14 April to 14 May, Burzil 13 June to 17 July. The models lean later. That lean is untested.
- **The satellite date tracks real openings at Babusar:** 8 reported years, on average 2 days before the satellite date, correlation 0.91. Too few reports elsewhere.
- Authorities decide when a road opens. This is not safety advice.

## Run
```bash
pip install earthengine-api pandas numpy scipy matplotlib shapely pyproj requests
python3 01_roads.py            # data/roads.csv, roads.geojson   (OpenStreetMap + Copernicus height model)
python3 02_extract.py          # data/*.csv   daily MODIS and ERA5-Land series, ENSO indices (Earth Engine, about 10 minutes)
python3 03_dates.py            # out/snow_free_dates.csv, definition_sensitivity.csv, fig1
python3 data/make_reported_openings.py && python3 04_ground_truth.py    # reported openings against satellite dates, fig2
python3 05_hindcast.py         # out/hindcast_skill.csv (the test), fig3.  Add D2 or D3 to repeat with another definition
python3 08_extra.py            # out/extra_checks.csv (exploratory)
python3 06_outlook.py          # out/outlook_2027.csv and page/index.html
```
Earth Engine needs `EE_PROJECT` and `EE_SERVICE_ACCOUNT_KEY` in the environment (see `../../tools/ee_auth.py`). No key is stored here.

**On 1 February, 1 March and 1 April 2027** run only `python3 06_outlook.py`.
It pulls this winter's data, applies the rule from `PLAN.md` for that date and rebuilds the page. Each run is logged in `out/outlook_log.csv`.
In June 2027, add the real opening dates to `data/make_reported_openings.py` and rerun steps 3 to 6 with 2027 in the record.

## Files
| File | What |
|---|---|
| `01_roads.py` to `08_extra.py`, `lib.py` | Scripts, in running order. `lib.py` holds the predictors and the models. |
| `data/roads.csv`, `roads.geojson` | Road tops, heights, the strips watched. |
| `data/snow_daily_strips.csv` | Daily clear and snow pixel counts on each strip, Terra and Aqua, 15 Feb to 15 Oct, 2001 to 2026 (1.7 MB). |
| `data/snow_daily_circles.csv` | Daily Aqua counts within 25 km of each top, 1 Oct to 15 Apr, winters 2003 to 2027 (1.0 MB). |
| `data/era5land_daily.csv` | Daily ERA5-Land snowfall, snow water and temperature within 10 km of each stretch (2.0 MB). |
| `data/enso.csv` | ONI and RONI. |
| `data/reported_openings.csv` | Reported opening dates with link, one quoted sentence and how each was checked. |
| `out/` | Dates, test results, predictions, outlook. |
| `fig/` | Three figures. |
| `page/template.html`, `07_page.py` | The page is built from the template and `out/`. |

## Definitions
- **Highest stretch:** the parts of the road within 300 m in height of its top. **Strip:** 500 m either side.
- **Snow-free date (D1):** first day of a run of 3 clear satellite views in which less than 25% of the strip is mostly snow (NDSI 40 or more). A view is clear when 60% of the strip is seen. D2 and D3 are an earlier and a later version.
- **Usual window:** 10th to 90th percentile of the 26 dates.

## Sources
- Snow: NASA MODIS `MOD10A1` and `MYD10A1` version 6.1 (Hall and Riggs, NSIDC), through Google Earth Engine.
- Weather: ERA5-Land daily aggregates (Copernicus Climate Change Service, ECMWF), through Earth Engine. Anomalies only.
- ENSO: ONI and RONI, NOAA Climate Prediction Center. https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt and https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt
- Road lines and pass positions: © OpenStreetMap contributors, ODbL, read on 23 December 2026 from the OpenStreetMap map service. Pass nodes: Babusar 2433473451, Shandur 747006521, Burzil 2777215036, Khunjerab 13681846537.
- Heights: Copernicus GLO-30 height model, through Earth Engine.
- Reported openings: Dawn, APP, Pakistan Today, The Nation, Radio Pakistan, Such TV, INCPak, Chitral Today and others. Links in `data/reported_openings.csv`.

## Limits
See the end of `results.md`. In short: 26 years, a 500 m satellite view of slopes and not of the road, a biased weather model, and openings that depend on people as much as on snow.
