# Thresholds

This file is written by `python3 thresholds.py`. Do not edit it by hand: change `thresholds.py` and run it again.

Each indicator gets one of four classes: low, moderate, high or very high. The cut points are fixed. They are the
same for every site and every client. They are our choices for a first screening in Pakistan, not an official
standard, and they rank sites against each other. There is no combined score: the indicators measure different
things and do not add up.

## Class rules

| Indicator | What is measured | Low | Moderate | High | Very high |
|---|---|---|---|---|---|
| River flood (modelled) | Deepest modelled water within 500 m of the site in the 1-in-10, 1-in-100 and 1-in-500 year river flood | No water in any of the three floods | Water (0.1 m or more) in the 1-in-100 or the 1-in-500 year flood | 0.5 m or more in the 1-in-100 year flood, or any water in the 1-in-10 year flood | 0.5 m or more in the 1-in-10 year flood |
| Flood water seen by satellite | Number of years from 2000 to 2022 in which satellites saw water on normally dry land near the site (2% or more of the land within 2 km, or 5% or more within 500 m) | No such year | One year | Two years, or one year with water on 25% or more of the land within 2 km | Three or more years, or water on the site's own pixel in any year |
| Extreme heat | Mean days a year with a maximum air temperature of 40 °C or more, and of 35 °C or more, in 2016-2025 | Fewer than 30 days at 35 °C | 30 or more days at 35 °C | 20 or more days at 40 °C, or 90 or more days at 35 °C | 60 or more days at 40 °C |
| Heavy rain | The wettest day of the year that is reached or passed in about 1 year in 10 (90th percentile of the 27 yearly values, 1999-2025) | Under 40 mm | 40 mm to under 70 mm | 70 mm to under 100 mm | 100 mm or more |
| Failed rains | Number of the last ten rain years (July to June, 2016/17 to 2025/26) that brought under 75% of the 1999-2025 mean rain | 0 or 1 year | 2 years | 3 years | 4 or more years |
| Water stress | WRI Aqueduct baseline water stress of the site's sub-basin: water withdrawn as a share of the renewable supply | Low or low to medium (under 20%) | Medium to high (20% to 40%) | High (40% to 80%) | Extremely high (over 80%), or arid and low water use (WRI gives both its top score) |
| Hotter days by the 2040s | Change in days a year at 40 °C or more, 2036-2055 against 1995-2014: the median of ten climate models, for a middle (SSP2-4.5) and a high (SSP5-8.5) emissions pathway, each classed on its own | Under 5 more days | 5 to under 15 more days | 15 to under 30 more days | 30 or more days |
| Heavier wettest day by the 2040s | Change in the typical wettest day of the year (the median of 20 yearly values), 2036-2055 against 1995-2014, in percent: the median of ten climate models, for SSP2-4.5 and SSP5-8.5, each classed on its own | Under 5% more (or less rain) | 5% to under 10% more | 10% to under 20% more | 20% more or above |
| Low-lying coast | For sites within 20 km of the sea: height of the ground surface above sea level | 20 m or higher, or more than 20 km from the sea | 10 m to under 20 m | 5 m to under 10 m | Under 5 m |

## Sources and limits

| Indicator | Source | Years | Grid size | What it cannot tell you |
|---|---|---|---|---|
| River flood (modelled) | JRC Global River Flood Hazard Maps v2.1 (Copernicus Emergency Management Service) | Model release of 2024; return periods of 10, 100 and 500 years | 3 arc-seconds, about 90 m | It models large rivers only. It leaves out hill torrents, rain ponding, blocked drains, canal and embankment breaches and the sea, and it is not a substitute for a surveyed flood study. In the mountains the maps start at rivers that drain about 500 km²: smaller rivers show no flood at all. |
| Flood water seen by satellite | JRC Global Surface Water v1.4 yearly history (Landsat) for 2000-2021; Sentinel-1 radar for the flood of August-September 2022 (method of projects/atlas/flood22.py) | 2000-2022 (no reading for 2023 onwards) | 30 m (Landsat), 100 m (radar) | Satellites miss floods that drain within days, floods under cloud and water between buildings or under crops, so a clean record does not prove that a site stays dry. |
| Extreme heat | ERA5-Land daily maximum temperature at 2 m (ECMWF, Copernicus Climate Change Service); second source CHIRTS-daily (Climate Hazards Center) for 2007-2016 | 1991-2025; mean of 1991-2020 and of 2016-2025; trend over 1991-2025 | 0.1 degrees, about 9 to 11 km (CHIRTS: about 5.5 km) | It is shade air temperature averaged over a grid cell: no humidity, no night heat and no heat held by buildings. On the coast and in mountain valleys the cell reads cooler than the site. |
| Heavy rain | CHIRPS version 3 daily rainfall, ERA5-based daily split (Climate Hazards Center, UC Santa Barbara) | 1999-2025; mean of the whole period and of 2016-2025; trend over 1999-2025 | 0.05 degrees, about 5.5 km | A grid-cell average built from satellites and rain gauges reads far below the rain a single gauge records in a cloudburst, so use it to rank sites, never to size a drain. |
| Failed rains | CHIRPS version 3 pentad rainfall (definition from projects/atlas/layers2.py, moved to version 3 and one year later) | Baseline 1999-2025; last ten rain years 2016/17-2025/26 | 0.05 degrees, about 5.5 km | It counts rain that fell at the site. It says nothing about river, canal or groundwater supply, and in very dry places a shortfall of a few millimetres already counts as a failed year. When the rating would move two steps with a 70% or an 80% line, the report says that it is not firm. |
| Water stress | WRI Aqueduct 4.0, baseline annual (World Resources Institute, 2023) | Baseline built from 1979-2019 | Sub-basin (HydroBASINS level 6), often thousands of square km | One modelled value for a whole sub-basin: it knows nothing about the site's own canal share, wells, water quality or tanker supply. |
| Hotter days by the 2040s | NASA NEX-GDDP-CMIP6 (downscaled, bias-adjusted CMIP6 daily projections) | 1995-2014 (historical run) and 2036-2055 | 0.25 degrees, about 25 km | It gives the change the models project, not a forecast for one year, and the models disagree: read the range. Counts of 40 °C days in the models' own baseline differ from ERA5-Land's. |
| Heavier wettest day by the 2040s | NASA NEX-GDDP-CMIP6 (downscaled, bias-adjusted CMIP6 daily projections) | 1995-2014 (historical run) and 2036-2055 | 0.25 degrees, about 25 km | Climate models do not agree on monsoon rain and cannot see single storms at 25 km. Where little rain falls, a few millimetres make a large percentage. |
| Low-lying coast | Copernicus DEM GLO-30 (height and ocean mask) | Radar survey of 2011-2015, 2024 release | 30 m; distance to the sea measured on a 90 m grid | Heights come from a satellite surface model that includes roofs and trees and can be off by metres. No tides, storm surge, cyclones or sinking ground are modelled. |

## Rules that need a sentence

- **Near the site** means within 500 m. For water seen by satellite the screen also looks within 2 km, because
  radar cannot see water between buildings and most sites sit inside a built-up block.
- **Normally dry land** is land where water returned in under 25% of the years on record (JRC "recurrence"). This
  keeps rivers, canals, ponds and rice fields that flood every year out of the flood count.
- **A flood year** is a year in which water covered 2% or more of the normally dry land
  within 2 km, or 5% or more within 500 m.
- **Modelled depth** of 0.5 m is about knee height. The flood maps show no depth under 0.1 m.
- **Heat, second source.** ERA5-Land reads too cool where its 9 km cell is mostly sea or higher ground. If CHIRTS-daily
  shows at least 2 times as many days at 35 °C as ERA5-Land for the same ten years (2007-2016),
  and at least 30 days more, the class is the higher of the two sources and the report says so.
- **Heat, height.** If the ERA5-Land cell lies more than 300 m above or below the site, the report also
  gives a height-adjusted count (6.5 °C per km, a textbook average). The class uses the higher of the two.
- **1-in-10 year wettest day** is the 90th percentile of the 27 yearly values (1999-2025), with no curve fitted. The record starts
  in 1999 because CHIRPS version 3 shows false storms over Pakistan before July 1998 (../chirps-switch/README.md).
- **Trend** is the Theil-Sen slope (the median of all year-to-year slopes) per decade. The report calls it
  "rising" or "falling" only if the Mann-Kendall test gives under a 5% chance that noise alone produced it.
- **Future climate.** Ten models, one run each: ACCESS-CM2, EC-Earth3, GFDL-ESM4, INM-CM5-0, IPSL-CM6A-LR, MIROC6,
  MPI-ESM1-2-HR, MRI-ESM2-0, NorESM2-MM and UKESM1-0-LL. The class uses the median change. The report also gives
  the lowest and the highest model.
- **Coast.** Sites more than 20 km from the sea are classed low. The 10 m line follows the "low elevation
  coastal zone" of McGranahan, Balk and Anderson (2007, Environment and Urbanization 19(1)).
- **No data.** If a source has no value for a site, the class reads "no data". It is never filled with a guess.
