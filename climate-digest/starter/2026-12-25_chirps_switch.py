"""CHIRPS v2 ends this month. Before you move a drought trigger to v3: check for false storms, then reset the trigger.

Change COUNTRY, MONTHS and FIRST_YEAR. Runs in about 30 seconds. Needs Earth Engine access (tools/ee_auth.py).
Result for Pakistan: ../projects/chirps-switch/README.md
"""
import os, sys
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import ee_auth
ee = ee_auth.init()

COUNTRY, MONTHS, FIRST_YEAR = "PAK", (6, 9), 1999      # districts of this country; June to September; first clean year
V2, V3 = "UCSB-CHG/CHIRPS/PENTAD", "UCSB-CHC/CHIRPS/V3/PENTAD"
ERA5 = "ECMWF/ERA5_LAND/MONTHLY_AGGR"
areas = ee.FeatureCollection("WM/geoLab/geoBoundaries/600/ADM2").filter(ee.Filter.eq("shapeGroup", COUNTRY))

def season(ids, y, k=1, band=0):                       # total rain of the season in year y, mm
    a = ee.Date.fromYMD(y, MONTHS[0], 1)
    return ee.ImageCollection(ids).filterDate(a, a.advance(MONTHS[1] - MONTHS[0] + 1, "month")).select([band]).sum().multiply(k)

# Step 1. False storms: v3 rain that is 100+ mm and 4 times above BOTH v2 and ERA5-Land. Count the area, year by year.
def false_km2(y):
    other = season(V2, y).max(season(ERA5, y, 1000, "total_precipitation_sum").unmask(0)).max(10)
    bad = season(V3, y).subtract(other).gt(100).And(season(V3, y).gt(other.multiply(4)))
    s = bad.multiply(ee.Image.pixelArea()).divide(1e6).rename("km2").reduceRegion(ee.Reducer.sum(), areas.geometry().simplify(5000), 11132, maxPixels=1e9)
    return ee.Feature(None, {"year": y, "km2": s.get("km2")})
f = ee.FeatureCollection([false_km2(y) for y in range(1981, 2026)]).getInfo()["features"]
print("false storms, km2:", {x["properties"]["year"]: round(x["properties"]["km2"]) for x in f if x["properties"]["km2"] > 1000})

# Step 2. The trigger: the driest fifth of seasons. Compare the old v2 threshold fed with v3 rain, and a threshold set on v3 itself.
years = list(range(FIRST_YEAR, 2026)); k = round(len(years) / 5)
def table(ids):
    img = ee.Image.cat([season(ids, y).rename(str(y)) for y in years])
    rows = [x["properties"] for x in img.reduceRegions(areas, ee.Reducer.mean(), 5566).map(lambda z: z.setGeometry(None)).getInfo()["features"]]
    return pd.DataFrame(rows).set_index("shapeID")[[str(y) for y in years]].astype(float)
v2, v3 = table(V2), table(V3)
old = v2.apply(lambda r: r.nsmallest(k).max(), axis=1)             # driest-fifth threshold on v2
fires = v3.le(old, axis=0).sum(axis=1)                             # how often it fires once v3 is fed in
print(f"{len(v3)} areas, {len(years)} seasons. A trigger meant to fire {k} times fires {fires.mean():.1f} times on average "
      f"({fires.min()} to {fires.max()}) if you change the data and keep the old threshold.")
v3.apply(lambda r: r.nsmallest(k).max(), axis=1).round(1).rename("new_threshold_mm").to_csv("new_thresholds.csv")
