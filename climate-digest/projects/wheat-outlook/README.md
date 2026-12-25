# Rabi 2027 wheat outlook for Pakistan by district

**Question.** Do El Niño winters, winter rain and heat during grain fill tell us anything about district wheat yields in
Pakistan, more in rain-fed (barani) than in irrigated districts? What does that imply for the harvest of April to May 2027?

**Answer so far (23 December 2026).** By the rule fixed in [`PLAN.md`](PLAN.md) before the test: **not useful**, in late December
and on 1 March, for rain-fed and irrigated districts. The 2027 outlook therefore reads "no reliable signal yet". Numbers,
limits and the update calendar are in [`results.md`](results.md). The public page is [`page/index.html`](page/index.html).
Funding ideas are in [`FUNDING.md`](FUNDING.md).

## How to run

```bash
pip install pandas numpy scipy statsmodels matplotlib shapely pdfplumber requests lxml
pip install --ignore-installed httplib2 earthengine-api      # only for step 04

python3 scripts/01_get_wheat.py              # official district wheat tables from the PBS portal (about 5 minutes)
python3 scripts/02_get_irrigation_split.py   # AMIS Punjab pages, PBS book 1981-82 to 2008-09, CRS Punjab 2024-25
python3 scripts/03_get_shapes.py             # district shapes (downloads 19 MB, writes two small files)
python3 scripts/04_extract_climate.py        # Earth Engine: rain, heat, NDVI (needs EE_PROJECT and EE_SERVICE_ACCOUNT_KEY)
python3 scripts/05_get_enso.py               # ONI and RONI from NOAA CPC
python3 scripts/06_build_panel.py            # crosswalk, rain-fed flag, one table: district x harvest year
python3 scripts/07_analysis.py               # the test, composite, regression, figures (about 20 seconds)
python3 scripts/08_outlook.py                # what can be said about 2027
python3 scripts/09_write_results.py          # writes results.md from out/
python3 scripts/10_build_page.py             # writes page/index.html from out/
```

Steps 06 to 10 run from the committed files in `data/` with no network and no Earth Engine.
To refresh one season: `YEARS=2027 python3 scripts/04_extract_climate.py`, then steps 05 to 10.
The random seed is fixed (20261223), so the numbers repeat exactly.

## Files

| Path | What |
|---|---|
| `PLAN.md` | Question, data, models, test and verdict rule, written before any result. Changes are listed at the end. |
| `results.md` | All numbers, the verdict, the 2027 outlook, the update calendar, limits. Written by script 09. |
| `page/index.html` | One self-contained page: map, district table, plain explanation. No outside scripts, fonts or requests. |
| `FUNDING.md` | A second idea for the IGC expression of interest, and who else might fund or pay. |
| `scripts/` | Steps 01 to 10, `common.py` (shared functions), `page_template.html`. |
| `data/raw/` | Tables as downloaded and parsed (small). |
| `data/panel.csv` | District x harvest year, 1982 to 2027: wheat, climate, ENSO, rain-fed flag. |
| `data/wheat_by_district.csv`, `data/climate_by_district.csv` | The same before districts are added to their parents. |
| `data/units.csv`, `out/crosswalk.csv` | The 108 units and which districts belong to each. |
| `out/skill.csv`, `out/skill_long_record.csv` | Leave-one-year-out skill of every model, by group. |
| `out/loyo_predictions*.csv` | Every forecast made without its own year, next to the outcome. |
| `out/composite.csv`, `out/composite_years.csv` | El Niño, neutral and La Niña years. |
| `out/regression.csv`, `out/aggregate_check.csv`, `out/sample.csv` | Regression table, province totals, sample sizes. |
| `out/outlook_2027*.csv`, `out/outlook_2027_summary.json` | The 2027 table by district and province. |
| `out/crosscheck_sources.csv`, `out/sources.csv` | Agreement between sources, and the address of every table. |
| `figures/fig1` to `fig4` | Anomalies by year, skill, composite, forecast against outcome. |

Large files are not committed: the portal's district shapes (19 MB) and two PDFs are downloaded to `~/.cache/wheat_outlook/`.

## Sources

| What | Source |
|---|---|
| District wheat area, production, yield, 1981-82 to 2024-25 | Pakistan Bureau of Statistics portal, https://na.data.gov.pk/crops/home |
| The same for 1981-82 to 2008-09 (fills gaps) | PBS, *Crops Area and Production by Districts*, https://www.pbs.gov.pk/wp-content/uploads/2020/07/area_and_production_by_districts_for_28_years.pdf |
| District wheat 2007-08 to 2013-14, irrigated and un-irrigated | AMIS Punjab, http://www.amis.pk/Agristatistics/DistrictWise/DistrictWiseData.aspx |
| Punjab final estimate 2024-25 | Crop Reporting Service Punjab, posted on the same AMIS page |
| Provincial wheat 1947-48 to 2022-23 | AMIS Punjab, http://www.amis.pk/Agristatistics/Statistics.aspx |
| Rain | CHIRPS version 3 pentads, `UCSB-CHC/CHIRPS/V3/PENTAD` (version 2 as a check) |
| Maximum temperature | ERA5-Land, `ECMWF/ERA5_LAND/DAILY_AGGR` |
| NDVI | MODIS `MODIS/061/MOD13A2` (Terra) and `MYD13A2` (Aqua) |
| Cropland mask | GFSAD1000, `USGS/GFSAD1000_V1` |
| ONI, RONI | NOAA CPC, https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt and RONI.ascii.txt |
| District shapes | PBS portal map layer. Borders are for analysis only and imply no position on disputed territory. |

## Words used

- **Harvest year**: wheat sown in October to December 2026 is harvest year 2027.
- **Yield anomaly**: the gap, in percent, between a district's yield and its own straight-line trend.
- **Leave one year out**: hide a year, fit on the rest, forecast the hidden year, repeat for every year.
- **ONI**: Oceanic Niño Index, the 3-month sea temperature gap in the central Pacific. **RONI** removes the warming of the tropics.
- **NDVI**: a satellite measure of how green the land is.
- **Rain-fed (barani)**: half or more of the district's wheat area has no irrigation.

**Check on 25 December 2026.** Version 3 of CHIRPS shows false storms over Pakistan before July 1998
([test](../chirps-switch/)). Twenty districts are hit in the harvest year 1992. None of them is rain-fed, so the result
above does not change.
