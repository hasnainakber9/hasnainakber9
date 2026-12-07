# Pull ERA5-Land monthly snowfall (m w.e.) and SWE per Mountain Watch unit via Earth Engine.
# Run from climate-digest/: python3 projects/mountain-watch/era5land_pull.py projects/mountain-watch/data/era5land_monthly.csv
import sys, json, ee, pandas as pd
sys.path.insert(0, "tools"); import ee_auth; ee_auth.init()
units = json.load(open("projects/mountain-watch/data/units.geojson"))
fc = ee.FeatureCollection(units)
ic = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR").filterDate("2000-10-01", "2026-12-01") \
       .select(["snowfall_sum", "snow_depth_water_equivalent"])
def per(img):
    r = img.reduceRegions(fc, ee.Reducer.mean(), 11132)
    return r.map(lambda f: ee.Feature(None, {"unit": f.get("unit"), "date": img.date().format("YYYY-MM"),
        "sf": f.get("snowfall_sum"), "swe": f.get("snow_depth_water_equivalent")}))
out = ic.map(per).flatten().getInfo()["features"]
df = pd.DataFrame([f["properties"] for f in out])
print(df.head(), len(df)); df.to_csv(sys.argv[1], index=False)
