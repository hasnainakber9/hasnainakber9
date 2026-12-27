# Climate risk screen for sites in Pakistan

You give it a CSV of sites (name, latitude, longitude). It gives back one report per site and a summary table of
physical climate hazards, each with a class (low, moderate, high, very high), its source and one sentence on what
it cannot tell you. It is a first screening for a sustainability report or a project proposal. It is not an
engineering flood study and not assurance. There is no combined score.

Status on 23 December 2026: working, tested on 12 public places and checked against 21 known wet and dry places
and 11 weather stations. Not yet used for a client. Read "Before you sell this" below first.

## Run

```bash
python3 screen.py sample/sites.csv --out out/     # Earth Engine queries, results.json, summary.csv, HTML reports
node print_pdf.js out/                            # prints every report to out/pdf/ with Chromium (Playwright)
python3 report.py out/                            # rebuild the HTML from results.json, no network
python3 -m pytest tests                           # 78 unit tests, no network
python3 checks/validate.py                        # the four checks, writes checks/RESULTS.md (a few minutes)
python3 checks/flash_floods.py                    # what the flood maps miss, writes checks/FLASH_FLOODS.md (15 seconds)
python3 thresholds.py                             # rewrite thresholds.md from thresholds.py
```

It needs Python 3 with `earthengine-api`, `numpy`, `scipy` and `shapely`, Node with Playwright for the PDFs, and
the Earth Engine key that `tools/ee_auth.py` reads (`EE_SERVICE_ACCOUNT_KEY`, `EE_PROJECT`). No key is stored here.

Options: `--client "Name"` prints a name on the cover. `--no-future`, `--no-coast` and `--no-water-stress` skip a
section. `--fresh` ignores the cache in `.cache/`. `--with-gfd` adds the Global Flood Database, which is for
non-commercial use only.

Time: a first run of the 12 sample sites took 261 seconds. The climate projections took 195 of them. A second run
on the same sites reads the cache and takes about 1 second. Printing the 13 PDFs takes under a minute.

## Files

| File | What it does |
|---|---|
| `screen.py` | Reads and checks the CSV, runs the queries, sets the classes, writes `results.json` and `summary.csv` |
| `hazards.py` | The Earth Engine queries, one function per indicator, and every fixed setting (years, distances) |
| `thresholds.py`, `thresholds.md` | The class rules in one table. The `.md` is written from the `.py` |
| `report.py` | One HTML report per site and a portfolio summary. Inline SVG charts, no scripts, no network |
| `print_pdf.js` | Prints the HTML reports to PDF |
| `tests/` | Class cut points, the CSV reader (bad coordinates, sites outside Pakistan), the report builder |
| `checks/` | `validate.py` with `RESULTS.md`, `flash_floods.py` with `FLASH_FLOODS.md` and its list of places |
| `sample/` | The demonstration: 12 public places, HTML and PDF reports, `summary.csv`, `results.json` |
| `page/index.html` | One-file landing page |
| `OFFER.md` | Who needs this, prices to test, a pilot, a statement of work, two outreach messages |
| `data/pakistan_outline.geojson` | Simplified outline used only to reject points outside Pakistan |

## What the screen reports

The full rules are in `thresholds.md`. In short:

1. **River flood, modelled.** Depth of the 1-in-10, 1-in-100 and 1-in-500 year flood at the site and the deepest
   within 500 m (JRC flood hazard maps v2.1, 90 m).
2. **Flood water seen by satellite, 2000-2022.** Years in which water covered normally dry land near the site.
   Landsat yearly water history for 2000-2021, Sentinel-1 radar for August-September 2022 (the atlas method), and
   JRC surface-water occurrence.
3. **Extreme heat.** Days a year at 35, 40 and 45 °C or hotter from ERA5-Land: mean of 1991-2020, mean of
   2016-2025 and trend. A second source (CHIRTS-daily) and a height check catch sites where ERA5-Land reads too cool.
4. **Heavy rain.** The wettest day of each year from CHIRPS version 3: mean, the 1-in-10 year value and trend.
5. **Failed rains.** Rain years (July to June) under 75% of the 1999-2025 mean, counted over
   the last ten rain years.
6. **Water stress.** WRI Aqueduct 4.0 baseline water stress of the sub-basin.
7. **Future climate.** Change by the 2040s (2036-2055 against 1995-2014) in days at 40 °C or hotter and in the
   wettest day of the year, for SSP2-4.5 and SSP5-8.5: median and range over ten NEX-GDDP-CMIP6 models.
8. **Coast.** Distance to the sea and ground height for sites within 20 km of the sea, with a note on sea-level
   rise and no local sea-level number.

**Flash floods are not rated, and the report now says so (added on 27 December 2026).** The flood maps show water near 92% of
mountain streams that drain 500 km² or more, but near only 13% of smaller ones. Nine of twelve places that were hit in 2022
and 2025, such as the villages in Buner, get "low" on both flood ratings. So every hilly site with a low river flood rating now carries
a note: low does not mean safe there. I also tested whether height above the river or a nearby stream could give a rating. It
could not. See [`checks/FLASH_FLOODS.md`](checks/FLASH_FLOODS.md).

### Changes from the brief, and why

- **Global Flood Database left out of the default run.** Its licence is non-commercial. The Landsat yearly water
  history replaces it. At the check sites it finds the 2010, 2011, 2012 and 2020 floods (see `checks/RESULTS.md`).
- **Rain starts in 1999, not 1981 (changed on 25 December 2026).** Version 3 shows storms over Pakistan before July 1998
  that rain gauges did not record. The likely cause is a gap in the satellite archives (`../chirps-switch/README.md`). The old sample said that Quetta had a 214 mm day in 1992. That day did not happen.
  Four of the 12 sample sites changed a rating: Gwadar, Skardu and Gilgit for failed rains, Quetta for both rain
  indicators. "Normal" rain is now the mean of 1999-2025 for both.
- **CHIRPS version 3, not version 2.** The provider stops producing version 2 after December 2026. Version 3 is
  also closer to the gauge in the 2022 monsoon: at Padidan in August 2022 the station reported 824 mm, version 3
  gives 373 mm and version 2 gives 109 mm.
- **No height-above-drainage filter in the 2022 radar method.** That layer (MERIT Hydro) allows commercial use
  only if derived data are published under ODbL. The slope filter stays. No dry check site was flagged without it.
- **Median, not mean, for the projected wettest day.** The projections hold a few impossible single-day rain
  values in dry regions (see the note in `checks/RESULTS.md`).
- **A second heat source.** ERA5-Land alone reads 53% too few days at 35 °C at Karachi Airport and 43% too few at
  Quetta. Where CHIRTS-daily and ERA5-Land differ by a factor of two, the class uses the higher one.

## Checks (numbers from `checks/RESULTS.md`)

1. **Flood flags.** 13 of 13 places known to have flooded in 2022 are flagged. 8 of 8 dry places are not. The 2022
   radar alone finds 11 of 13: it misses Nowshera and Charsadda, where the flood passed within days. The river
   model flags both.
2. **Heat ranking.** Of 16 places, Sibi ranks 1 and Jacobabad 3 (105 and 87 days a year at 40 °C or hotter).
   Quetta ranks 11, Skardu 13 and Murree 14.
3. **Heat days against stations** (NOAA Global Summary of the Day, 2016-2024). At 40 °C or hotter: Jacobabad
   station 88 days, ERA5-Land 83 (5% low). Lahore City 27 and 28 (4% high). Sibi 128 and 101 (21% low). Karachi
   Airport 9 and 2. At 45 °C or hotter ERA5-Land is far too low everywhere: Jacobabad 27 days at the station, 7 in
   ERA5-Land.
4. **Unit tests.** 78 pass.
5. **Flash floods** (`checks/FLASH_FLOODS.md`). Not covered. Nine of twelve places that were hit are rated "low" for river
   floods and for flood water seen. The note appears at all nine, and at 219 of 250 random villages of the same districts.

## Sources and licences

"Commercial use" means: may the numbers be used in a paid report. Checked on 23 December 2026 on the pages linked.
For the Earth Engine copies the terms are those shown on the Earth Engine catalogue page of each dataset.

| Dataset | Used for | Licence as stated | Commercial use | Link |
|---|---|---|---|---|
| JRC Global River Flood Hazard Maps v2.1 | Modelled flood depth | "Available without restriction on use or distribution" (JRC, no limitations) | Yes, with credit | https://developers.google.com/earth-engine/datasets/catalog/JRC_CEMS_GLOFAS_FloodHazard_v2_1 and https://data.jrc.ec.europa.eu/access-rights/no-limitations |
| HydroSHEDS v1, 15 arc-seconds (WWF) | Size of the nearest stream, for the flash flood note | "Free for non-commercial and commercial use", with a citation | Yes, with credit | https://developers.google.com/earth-engine/datasets/catalog/WWF_HydroSHEDS_15ACC |
| JRC Global Surface Water v1.4 (occurrence, yearly history) | Water seen 2000-2021 | Copernicus Programme: "free of charge, without restriction of use"; credit "Source: EC JRC/Google" | Yes, with credit | https://developers.google.com/earth-engine/datasets/catalog/JRC_GSW1_4_YearlyHistory |
| Copernicus Sentinel-1 GRD | Flood of 2022 | Copernicus Sentinel data legal notice: free, full and open; reproduction, distribution and adaptation allowed | Yes, with the notice "Contains modified Copernicus Sentinel data" | https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice |
| SRTM 30 m (NASA JPL) | Slope filter, grid-cell height | "May be used for any purpose without prior permission" | Yes | https://developers.google.com/earth-engine/datasets/catalog/USGS_SRTMGL1_003 |
| ERA5-Land daily (ECMWF, Copernicus C3S) | Heat | Copernicus licence; a credit line and a disclaimer are required | Yes, with the credit line (we read the clauses quoted on the catalogue page, not the full licence text) | https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_LAND_DAILY_AGGR and https://apps.ecmwf.int/datasets/licences/copernicus/ |
| CHIRTS-daily (Climate Hazards Center) | Heat, second source | Public domain | Yes | https://developers.google.com/earth-engine/datasets/catalog/UCSB-CHG_CHIRTS_DAILY |
| CHIRPS version 3, daily and pentad (Climate Hazards Center) | Heavy rain, failed rains | Public domain | Yes | https://developers.google.com/earth-engine/datasets/catalog/UCSB-CHC_CHIRPS_V3_DAILY_RNL |
| WRI Aqueduct 4.0 | Water stress | "Available without restriction on use or distribution"; WRI asks for attribution | Yes, with credit | https://developers.google.com/earth-engine/datasets/catalog/WRI_Aqueduct_Water_Risk_V4_baseline_annual and https://www.wri.org/data/open-data-commitment |
| NASA NEX-GDDP-CMIP6 | Future climate | Blanket CC0-1.0 since September 2022. The images of all ten models used carry the tag CC-BY-4.0. No share-alike terms remain | Yes | https://developers.google.com/earth-engine/datasets/catalog/NASA_GDDP-CMIP6 |
| Copernicus DEM GLO-30 | Coast: height and ocean mask | Free licence; reproduction, distribution and adaptation allowed; a copyright notice is required | Yes, with the notice | https://docs.sentinel-hub.com/api/latest/static/files/data/dem/resources/license/License-COPDEM-30.pdf |
| geoBoundaries, Pakistan ADM1 | Outline for the country check | Public Domain (as stated by the geoBoundaries API) | Yes | https://www.geoboundaries.org/api/current/gbOpen/PAK/ADM1/ |
| Global Flood Database v1 | Optional, `--with-gfd` only | CC BY-NC 4.0 | **No.** Off by default. Never switch it on for paid work | https://developers.google.com/earth-engine/datasets/catalog/GLOBAL_FLOOD_DB_MODIS_EVENTS_V1 |
| MERIT Hydro | Not used | CC BY-NC 4.0, or ODbL 1.0 with derived data published under ODbL | **No** for a paid report kept private. Left out | https://developers.google.com/earth-engine/datasets/catalog/MERIT_Hydro_v1_0_1 |
| NOAA Global Summary of the Day | Checks only, never in a report | Terms restrict commercial reuse of non-US station data (stated from memory; we did not re-read the terms today) | **Treat as no** | https://www.ncei.noaa.gov/data/global-summary-of-the-day/ |
| Meta Relative Wealth Index | Not used | Not checked here | Not used | none |

The credit lines are printed at the end of every report.

## Before you sell this

1. **Earth Engine needs a paid plan for paid work.** The project runs on the free noncommercial tier. Google states
   that noncommercial use is free and commercial use is charged
   (https://developers.google.com/earth-engine/guides, https://earthengine.google.com/noncommercial). The pay-as-you-go
   "Limited" plan has no monthly fee and lists USD 0.40 per compute hour, for the kind of calls this tool makes
   (https://cloud.google.com/earth-engine/pricing, read 24 December 2026). We measured one screen of 2 sites with
   Earth Engine's own profiler: 0.73 compute hours, about USD 0.29, most of it for the 2040s projections
   (`checks/measure_compute.py`, `checks/compute.json`). So count about USD 0.15 a site, or USD 0.05 without projections. The free pilot screens in
   `OFFER.md` are a grey area: ask Google or switch the project first.
2. **Do not use `--with-gfd`** for anything paid.
3. **Put a name and a contact** where the pages say `[[TODO: contact]]`.

## Limits

- It screens. It does not survey. A class tells you where to look harder.
- The river model has no embankments, barrages or drains in it. It can show deep water where satellites saw none
  in 2000-2022 (Sukkur and Sundar in the sample) and little water where rain ponded (Jacobabad in 2022).
- Satellites miss short floods, floods under cloud and water between buildings. There is no flood reading after 2022.
- Heat is air temperature in the shade for a grid cell. No humidity. ERA5-Land counts far too few days at 45 °C or hotter
  (Jacobabad: 7 a year against 27 at the station). In deep valleys (Gilgit, Skardu) all counts are too low even
  after the height adjustment. We found no complete station record there to measure the gap.
- Gridded rain is far below gauge extremes. Use the heavy-rain figure to rank sites, never to size a drain.
- Water stress is one modelled value for a whole sub-basin. Sukkur reads "low" because the Indus runs through the
  basin. That says nothing about a plant's own supply.
- The climate projections give a change, not a forecast. The ten models disagree on rain: at Jacobabad under the
  high pathway five of ten show a rise in the wettest day and five a fall.
- Coast: ground heights can be off by metres and include roofs. No tides, surge, cyclones or sinking ground.
- The list of places "known to have flooded in 2022" in the checks comes from press reports as we recall them. It
  was not checked against an official list.
- The outline for the country check includes Azad Kashmir and Gilgit-Baltistan. It is no statement on any boundary.
- Not done: earthquakes, landslides, glacial lake floods, cyclone wind, air quality, wildfire, and any money value.
