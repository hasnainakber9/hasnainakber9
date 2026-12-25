"""Outside check 3: rain gauges. For the months with the most v3-only rain, compare the gauges in Pakistan (monthly values that
the Climate Hazards Center itself publishes with CHIRPS v3) with v3, v2 and ERA5-Land at the same spots.
Several archives list the same gauge, so values within about 0.2 degrees are merged by their median."""
import sys, os, csv, io; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
import requests, numpy as np, pandas as pd, concurrent.futures as cf
import ee_auth; ee = ee_auth.init()
URL = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/diagnostics/monthly_station_data/{}.csv"
BAD = ["1991.12", "1987.12", "1995.12", "1982.06", "1992.03", "1992.12", "1982.05", "1996.05", "1992.02", "1985.12"]
LATER = ["2005.12", "2013.06", "2017.06"]                                   # the largest flagged months after June 1998
PAK = ee.FeatureCollection("WM/geoLab/geoBoundaries/600/ADM0").filter(ee.Filter.eq("shapeGroup", "PAK"))
def month(tag):
    txt = requests.get(URL.format(tag), timeout=60).text; y, m = map(int, tag.split("."))
    r = pd.read_csv(io.StringIO(txt), on_bad_lines="skip"); r.columns = [c.strip().lower() for c in r.columns]
    for c in ("latitude", "longitude", "value"): r[c] = pd.to_numeric(r[c], errors="coerce")
    r = r[r.latitude.between(23.5, 37.1) & r.longitude.between(60.8, 77.9) & (r.value >= 0)].copy()
    r["k"] = (r.latitude * 5).round().astype(int).astype(str) + "_" + (r.longitude * 5).round().astype(int).astype(str)
    g = r.groupby("k").agg(lat=("latitude", "median"), lon=("longitude", "median"), gauge=("value", "median"), n=("value", "size"), name=("name", "first")).reset_index()
    a = ee.Date.fromYMD(y, m, 1); b = a.advance(1, "month")
    im = ee.Image.cat([ee.ImageCollection("UCSB-CHC/CHIRPS/V3/PENTAD").filterDate(a, b).sum().rename("v3"),
                       ee.ImageCollection("UCSB-CHG/CHIRPS/PENTAD").filterDate(a, b).sum().rename("v2"),
                       ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR").filterDate(a, b).select(["total_precipitation_sum"]).sum().multiply(1000).rename("e5")])
    fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([x.lon, x.lat]), {"i": int(i)}) for i, x in g.iterrows()]).filterBounds(PAK.geometry())
    for f in im.reduceRegions(fc, ee.Reducer.mean(), 5566).getInfo()["features"]:
        p = f["properties"]
        for c in ("v3", "v2", "e5"): g.loc[p["i"], c] = p.get(c)
    g["month"] = tag; return g.dropna(subset=["v3", "v2"])
if __name__ == "__main__":
    with cf.ThreadPoolExecutor(6) as ex: d = pd.concat(list(ex.map(month, BAD + LATER)))
    d["name"] = d["name"].astype(str).str.strip(); d.drop(columns="k").round(1).to_csv(os.path.join(HERE, "data/gauge_check.csv"), index=False)
    t = d.groupby("month").agg(gauges=("gauge", "size"), gauge=("gauge", "mean"), v3=("v3", "mean"), v2=("v2", "mean"), e5=("e5", "mean"))
    t["v3_wrong"] = d.assign(w=(d.v3 > 4 * d.gauge.clip(lower=5)) & (d.v3 - d.gauge > 50)).groupby("month").w.sum(); print(t.round(1).loc[BAD + LATER].to_string())
    b = d[d.month.isin(BAD)]; print("all ten bad months:", len(b), "gauge-months; mean gauge", round(b.gauge.mean(), 1), "v3", round(b.v3.mean(), 1), "v2", round(b.v2.mean(), 1), "| median abs error v3", round((b.v3 - b.gauge).abs().median(), 1), "v2", round((b.v2 - b.gauge).abs().median(), 1))
    w = b.assign(gap=b.v3 - b.gauge).nlargest(8, "gap")[["month", "name", "gauge", "v3", "v2", "e5"]]; print(w.round(0).to_string(index=False))
