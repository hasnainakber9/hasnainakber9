"""Fixed thresholds and the rules that turn raw readings into a class per indicator.

This file is the single source of the class rules. `python3 thresholds.py` rewrites thresholds.md from it, and a
unit test fails if the two drift apart. No Earth Engine code here, so it runs offline.

There is no combined score on purpose: the indicators measure different things and do not add up.
"""
import math

import numpy as np

CLASSES = ("low", "moderate", "high", "very high")
RANK = {c: i for i, c in enumerate(CLASSES)}
NO_DATA = "no data"

# ---------------------------------------------------------------- the numbers
FLOOD_DEPTH_M = 0.5          # modelled depth that counts as deep water (about knee height)
FLOOD_WET_M = 0.1            # smallest depth the JRC maps show
MAPS_START_KM2 = 500        # the flood maps show almost no river that drains less than this (measured: checks/FLASH_FLOODS.md)
HILLY_M = 150               # ground that differs by this much within 5 km counts as hilly: the flash flood note appears
FLOOD_YEAR_SHARE_2KM = 0.02  # a flood year: water on 2% or more of normally dry land within 2 km ...
FLOOD_YEAR_SHARE_500M = 0.05  # ... or on 5% or more within 500 m
FLOOD_WIDE_SHARE = 0.25      # one flood year counts as "high" when water covered 25% or more within 2 km
HEAT_VERY_HIGH_D40 = 60      # days a year at 40 C or hotter
HEAT_HIGH_D40 = 20
HEAT_HIGH_D35 = 90           # days a year at 35 C or hotter (the atlas's "extreme heat")
HEAT_MOD_D35 = 30            # (the atlas's "hot days")
HEAT_CHECK_RATIO = 2.0       # second source reads at least twice as many days at 35 C ...
HEAT_CHECK_DAYS = 30         # ... and at least 30 days more: use the second source for the class
HEIGHT_GAP_M = 300           # grid cell and site differ by more than this: use the height-adjusted count
RAIN_MM = (40, 70, 100)      # 1-in-10 year wettest day: moderate, high, very high from
DRY_YEARS = (2, 3, 4)        # failed rain years in the last ten: moderate, high, very high from
FUTURE_HEAT_DAYS = (5, 15, 30)   # more days a year at 40 C by the 2040s: moderate, high, very high from
FUTURE_RAIN_PCT = (5, 10, 20)    # % rise in the wettest day by the 2040s: moderate, high, very high from
COAST_KM = 20                # a site counts as coastal within 20 km of the sea
COAST_ELEV_M = (20, 10, 5)   # below 20 m moderate, below 10 m high, below 5 m very high

# ---------------------------------------------------------------- one table: what each indicator is and how it is classed
TABLE = [
    dict(key="flood_model", name="River flood (modelled)",
         measure="Deepest modelled water within 500 m of the site in the 1-in-10, 1-in-100 and 1-in-500 year river flood",
         low="No water in any of the three floods",
         moderate="Water (0.1 m or more) in the 1-in-100 or the 1-in-500 year flood",
         high="0.5 m or more in the 1-in-100 year flood, or any water in the 1-in-10 year flood",
         very_high="0.5 m or more in the 1-in-10 year flood",
         source="JRC Global River Flood Hazard Maps v2.1 (Copernicus Emergency Management Service)",
         years="Model release of 2024; return periods of 10, 100 and 500 years", grid="3 arc-seconds, about 90 m",
         limit="It models large rivers only. It leaves out hill torrents, rain ponding, blocked drains, canal and "
               "embankment breaches and the sea, and it is not a substitute for a surveyed flood study. In the mountains "
               "the maps start at rivers that drain about 500 km²: smaller rivers show no flood at all."),
    dict(key="flood_seen", name="Flood water seen by satellite",
         measure="Number of years from 2000 to 2022 in which satellites saw water on normally dry land near the site "
                 "(2% or more of the land within 2 km, or 5% or more within 500 m)",
         low="No such year", moderate="One year",
         high="Two years, or one year with water on 25% or more of the land within 2 km",
         very_high="Three or more years, or water on the site's own pixel in any year",
         source="JRC Global Surface Water v1.4 yearly history (Landsat) for 2000-2021; Sentinel-1 radar for the flood "
                "of August-September 2022 (method of projects/atlas/flood22.py)",
         years="2000-2022 (no reading for 2023 onwards)", grid="30 m (Landsat), 100 m (radar)",
         limit="Satellites miss floods that drain within days, floods under cloud and water between buildings or "
               "under crops, so a clean record does not prove that a site stays dry."),
    dict(key="heat", name="Extreme heat",
         measure="Mean days a year with a maximum air temperature of 40 °C or more, and of 35 °C or more, in 2016-2025",
         low="Fewer than 30 days at 35 °C", moderate="30 or more days at 35 °C",
         high="20 or more days at 40 °C, or 90 or more days at 35 °C", very_high="60 or more days at 40 °C",
         source="ERA5-Land daily maximum temperature at 2 m (ECMWF, Copernicus Climate Change Service); "
                "second source CHIRTS-daily (Climate Hazards Center) for 2007-2016",
         years="1991-2025; mean of 1991-2020 and of 2016-2025; trend over 1991-2025", grid="0.1 degrees, about 9 to 11 km (CHIRTS: about 5.5 km)",
         limit="It is shade air temperature averaged over a grid cell: no humidity, no night heat and no heat held by "
               "buildings. On the coast and in mountain valleys the cell reads cooler than the site."),
    dict(key="rain", name="Heavy rain",
         measure="The wettest day of the year that is reached or passed in about 1 year in 10 (90th percentile of the "
                 "27 yearly values, 1999-2025)",
         low="Under 40 mm", moderate="40 mm to under 70 mm", high="70 mm to under 100 mm", very_high="100 mm or more",
         source="CHIRPS version 3 daily rainfall, ERA5-based daily split (Climate Hazards Center, UC Santa Barbara)",
         years="1999-2025; mean of the whole period and of 2016-2025; trend over 1999-2025", grid="0.05 degrees, about 5.5 km",
         limit="A grid-cell average built from satellites and rain gauges reads far below the rain a single gauge "
               "records in a cloudburst, so use it to rank sites, never to size a drain."),
    dict(key="drought", name="Failed rains",
         measure="Number of the last ten rain years (July to June, 2016/17 to 2025/26) that brought under 75% of the "
                 "1999-2025 mean rain",
         low="0 or 1 year", moderate="2 years", high="3 years", very_high="4 or more years",
         source="CHIRPS version 3 pentad rainfall (definition from projects/atlas/layers2.py, moved to version 3 and "
                "one year later)",
         years="Baseline 1999-2025; last ten rain years 2016/17-2025/26", grid="0.05 degrees, about 5.5 km",
         limit="It counts rain that fell at the site. It says nothing about river, canal or groundwater supply, and "
               "in very dry places a shortfall of a few millimetres already counts as a failed year. When the rating would "
               "move two steps with a 70% or an 80% line, the report says that it is not firm."),
    dict(key="water_stress", name="Water stress",
         measure="WRI Aqueduct baseline water stress of the site's sub-basin: water withdrawn as a share of the "
                 "renewable supply",
         low="Low or low to medium (under 20%)", moderate="Medium to high (20% to 40%)", high="High (40% to 80%)",
         very_high="Extremely high (over 80%), or arid and low water use (WRI gives both its top score)",
         source="WRI Aqueduct 4.0, baseline annual (World Resources Institute, 2023)",
         years="Baseline built from 1979-2019", grid="Sub-basin (HydroBASINS level 6), often thousands of square km",
         limit="One modelled value for a whole sub-basin: it knows nothing about the site's own canal share, wells, "
               "water quality or tanker supply."),
    dict(key="future_heat", name="Hotter days by the 2040s",
         measure="Change in days a year at 40 °C or more, 2036-2055 against 1995-2014: the median of ten climate "
                 "models, for a middle (SSP2-4.5) and a high (SSP5-8.5) emissions pathway, each classed on its own",
         low="Under 5 more days", moderate="5 to under 15 more days", high="15 to under 30 more days",
         very_high="30 or more days",
         source="NASA NEX-GDDP-CMIP6 (downscaled, bias-adjusted CMIP6 daily projections)",
         years="1995-2014 (historical run) and 2036-2055", grid="0.25 degrees, about 25 km",
         limit="It gives the change the models project, not a forecast for one year, and the models disagree: read "
               "the range. Counts of 40 °C days in the models' own baseline differ from ERA5-Land's."),
    dict(key="future_rain", name="Heavier wettest day by the 2040s",
         measure="Change in the typical wettest day of the year (the median of 20 yearly values), 2036-2055 against "
                 "1995-2014, in percent: the median of ten climate models, for SSP2-4.5 and SSP5-8.5, each classed on its own",
         low="Under 5% more (or less rain)", moderate="5% to under 10% more", high="10% to under 20% more",
         very_high="20% more or above",
         source="NASA NEX-GDDP-CMIP6 (downscaled, bias-adjusted CMIP6 daily projections)",
         years="1995-2014 (historical run) and 2036-2055", grid="0.25 degrees, about 25 km",
         limit="Climate models do not agree on monsoon rain and cannot see single storms at 25 km. Where little "
               "rain falls, a few millimetres make a large percentage."),
    dict(key="coast", name="Low-lying coast",
         measure="For sites within 20 km of the sea: height of the ground surface above sea level",
         low="20 m or higher, or more than 20 km from the sea", moderate="10 m to under 20 m", high="5 m to under 10 m",
         very_high="Under 5 m",
         source="Copernicus DEM GLO-30 (height and ocean mask)", years="Radar survey of 2011-2015, 2024 release",
         grid="30 m; distance to the sea measured on a 90 m grid",
         limit="Heights come from a satellite surface model that includes roofs and trees and can be off by metres. "
               "No tides, storm surge, cyclones or sinking ground are modelled."),
]
BY_KEY = {t["key"]: t for t in TABLE}


# ---------------------------------------------------------------- small statistics
def _clean(values):
    return [float(v) for v in values if v is not None and not (isinstance(v, float) and math.isnan(v))]


def mean(values):
    v = _clean(values)
    return float(np.mean(v)) if v else None


def one_in_ten(values):
    """The value reached or passed in about 1 year in 10: the 90th percentile of yearly values (Weibull positions).
    Needs 20 or more years."""
    v = _clean(values)
    if len(v) < 20:
        return None
    return float(np.percentile(v, 90, method="weibull"))


def trend(years, values):
    """Theil-Sen slope per decade and the Mann-Kendall p-value (via Kendall's tau). The word is 'rising' or
    'falling' only when p < 0.05; otherwise 'no clear trend'."""
    from scipy import stats
    pairs = [(y, float(v)) for y, v in zip(years, values) if v is not None]
    if len(pairs) < 10:
        return {"per_decade": None, "p": None, "word": NO_DATA}
    x = np.array([p[0] for p in pairs], float)
    y = np.array([p[1] for p in pairs], float)
    if np.all(y == y[0]):
        return {"per_decade": 0.0, "p": None, "word": "no trend (same value every year)"}
    slope = float(stats.theilslopes(y, x)[0]) * 10
    p = float(stats.kendalltau(x, y).pvalue)
    word = "no clear trend" if (p >= 0.05 or slope == 0) else ("rising" if slope > 0 else "falling")
    return {"per_decade": slope, "p": p, "word": word}


def _step(value, cuts):
    """Class from three rising cut points: below the first is low."""
    if value is None:
        return NO_DATA
    return CLASSES[sum(value >= c for c in cuts)]


def higher(a, b):
    if a == NO_DATA:
        return b
    if b == NO_DATA:
        return a
    return a if RANK[a] >= RANK[b] else b


# ---------------------------------------------------------------- class rules
def class_flood_model(d10, d100, d500):
    """Arguments: deepest modelled water within 500 m (metres) for the three floods."""
    if d10 is None or d100 is None or d500 is None:
        return NO_DATA
    if d10 >= FLOOD_DEPTH_M:
        return "very high"
    if d100 >= FLOOD_DEPTH_M or d10 >= FLOOD_WET_M:
        return "high"
    if d100 >= FLOOD_WET_M or d500 >= FLOOD_WET_M:
        return "moderate"
    return "low"


def is_flood_year(share_500m, share_2km):
    return (share_2km or 0) >= FLOOD_YEAR_SHARE_2KM or (share_500m or 0) >= FLOOD_YEAR_SHARE_500M


def class_flood_seen(n_years, site_pixel_wet, widest_share_2km):
    if n_years is None:
        return NO_DATA
    if n_years >= 3 or site_pixel_wet:
        return "very high"
    if n_years == 2 or (n_years == 1 and (widest_share_2km or 0) >= FLOOD_WIDE_SHARE):
        return "high"
    if n_years == 1:
        return "moderate"
    return "low"


def class_heat(d35, d40):
    """Arguments: mean days a year at 35 C or more and at 40 C or more."""
    if d35 is None or d40 is None:
        return NO_DATA
    if d40 >= HEAT_VERY_HIGH_D40:
        return "very high"
    if d40 >= HEAT_HIGH_D40 or d35 >= HEAT_HIGH_D35:
        return "high"
    if d35 >= HEAT_MOD_D35:
        return "moderate"
    return "low"


def second_source_disagrees(era_d35, chirts_d35):
    """True when the second source reads at least twice as many days at 35 C as ERA5-Land for the same ten years
    and at least 30 days more: a sign that the ERA5-Land cell is mostly sea or higher ground."""
    if era_d35 is None or chirts_d35 is None:
        return False
    return chirts_d35 >= HEAT_CHECK_RATIO * era_d35 and chirts_d35 - era_d35 >= HEAT_CHECK_DAYS


def class_rain(one_in_ten_mm):
    return _step(one_in_ten_mm, RAIN_MM)


def class_drought(n_dry_years):
    return _step(n_dry_years, DRY_YEARS)


def class_water_stress(label):
    if not label:
        return NO_DATA
    t = label.lower()
    if t.startswith("extremely high") or t.startswith("arid"):
        return "very high"
    if t.startswith("high"):
        return "high"
    if t.startswith("medium"):
        return "moderate"
    if t.startswith("low"):
        return "low"
    return NO_DATA


def class_future_heat(median_more_days):
    return _step(median_more_days, FUTURE_HEAT_DAYS)


def class_future_rain(median_pct):
    return _step(median_pct, FUTURE_RAIN_PCT)


def class_coast(sea_km, elev_m):
    """sea_km is None when the sea is more than about 20 km away."""
    if sea_km is None or sea_km > COAST_KM:
        return "low"
    if elev_m is None:
        return NO_DATA
    if elev_m < COAST_ELEV_M[2]:
        return "very high"
    if elev_m < COAST_ELEV_M[1]:
        return "high"
    if elev_m < COAST_ELEV_M[0]:
        return "moderate"
    return "low"


# ---------------------------------------------------------------- thresholds.md
def to_markdown():
    rows = ["| Indicator | What is measured | Low | Moderate | High | Very high |", "|---|---|---|---|---|---|"]
    meta = ["| Indicator | Source | Years | Grid size | What it cannot tell you |", "|---|---|---|---|---|"]
    for t in TABLE:
        rows.append(f"| {t['name']} | {t['measure']} | {t['low']} | {t['moderate']} | {t['high']} | {t['very_high']} |")
        meta.append(f"| {t['name']} | {t['source']} | {t['years']} | {t['grid']} | {t['limit']} |")
    return f"""# Thresholds

This file is written by `python3 thresholds.py`. Do not edit it by hand: change `thresholds.py` and run it again.

Each indicator gets one of four classes: low, moderate, high or very high. The cut points are fixed. They are the
same for every site and every client. They are our choices for a first screening in Pakistan, not an official
standard, and they rank sites against each other. There is no combined score: the indicators measure different
things and do not add up.

## Class rules

{chr(10).join(rows)}

## Sources and limits

{chr(10).join(meta)}

## Rules that need a sentence

- **Near the site** means within 500 m. For water seen by satellite the screen also looks within 2 km, because
  radar cannot see water between buildings and most sites sit inside a built-up block.
- **Normally dry land** is land where water returned in under 25% of the years on record (JRC "recurrence"). This
  keeps rivers, canals, ponds and rice fields that flood every year out of the flood count.
- **A flood year** is a year in which water covered {FLOOD_YEAR_SHARE_2KM:.0%} or more of the normally dry land
  within 2 km, or {FLOOD_YEAR_SHARE_500M:.0%} or more within 500 m.
- **Modelled depth** of {FLOOD_DEPTH_M} m is about knee height. The flood maps show no depth under {FLOOD_WET_M} m.
- **Heat, second source.** ERA5-Land reads too cool where its 9 km cell is mostly sea or higher ground. If CHIRTS-daily
  shows at least {HEAT_CHECK_RATIO:.0f} times as many days at 35 °C as ERA5-Land for the same ten years (2007-2016),
  and at least {HEAT_CHECK_DAYS} days more, the class is the higher of the two sources and the report says so.
- **Heat, height.** If the ERA5-Land cell lies more than {HEIGHT_GAP_M} m above or below the site, the report also
  gives a height-adjusted count (6.5 °C per km, a textbook average). The class uses the higher of the two.
- **1-in-10 year wettest day** is the 90th percentile of the 27 yearly values (1999-2025), with no curve fitted. The record starts
  in 1999 because CHIRPS version 3 shows false storms over Pakistan before July 1998 (../chirps-switch/README.md).
- **Trend** is the Theil-Sen slope (the median of all year-to-year slopes) per decade. The report calls it
  "rising" or "falling" only if the Mann-Kendall test gives under a 5% chance that noise alone produced it.
- **Future climate.** Ten models, one run each: ACCESS-CM2, EC-Earth3, GFDL-ESM4, INM-CM5-0, IPSL-CM6A-LR, MIROC6,
  MPI-ESM1-2-HR, MRI-ESM2-0, NorESM2-MM and UKESM1-0-LL. The class uses the median change. The report also gives
  the lowest and the highest model.
- **Coast.** Sites more than {COAST_KM} km from the sea are classed low. The 10 m line follows the "low elevation
  coastal zone" of McGranahan, Balk and Anderson (2007, Environment and Urbanization 19(1)).
- **No data.** If a source has no value for a site, the class reads "no data". It is never filled with a guess.
"""


if __name__ == "__main__":
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "thresholds.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(to_markdown())
    print("wrote", path)
