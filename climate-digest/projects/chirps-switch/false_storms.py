"""Every month 1981-2025, whole of Pakistan: how much land has v3 rain that neither v2 nor ERA5-Land shows?
A cell counts when v3 is 50+ mm above BOTH and more than 4 times BOTH (each taken as at least 5 mm)."""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
import ee_auth; ee = ee_auth.init()
import concurrent.futures as cf, pandas as pd
PAK = ee.FeatureCollection("WM/geoLab/geoBoundaries/600/ADM0").filter(ee.Filter.eq("shapeGroup", "PAK")).geometry().simplify(5000)
def year(y):
    def one(m):
        a = ee.Date.fromYMD(y, m, 1); b = a.advance(1, "month")
        v3 = ee.ImageCollection("UCSB-CHC/CHIRPS/V3/PENTAD").filterDate(a, b).sum()
        v2 = ee.ImageCollection("UCSB-CHG/CHIRPS/PENTAD").filterDate(a, b).sum()
        e5 = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR").filterDate(a, b).select(["total_precipitation_sum"]).sum().multiply(1000).unmask(0)
        o = v2.max(e5).max(5); bad = v3.subtract(o).gt(50).And(v3.gt(o.multiply(4)))
        o2 = v3.max(e5).max(5); bad2 = v2.subtract(o2).gt(50).And(v2.gt(o2.multiply(4)))
        km2 = ee.Image.pixelArea().divide(1e6)
        im = bad.multiply(km2).rename("v3").addBands(bad2.multiply(km2).rename("v2"))
        c = ee.Image.pixelLonLat().updateMask(bad).reduceRegion(ee.Reducer.mean(), PAK, 11132, maxPixels=1e9)
        s = im.reduceRegion(ee.Reducer.sum(), PAK, 11132, maxPixels=1e9)
        return ee.Feature(None, {"m": m, "v3": s.get("v3"), "v2": s.get("v2"), "lon": c.get("longitude"), "lat": c.get("latitude")})
    return [(y, f["properties"]["m"], f["properties"].get("v3"), f["properties"].get("v2"), f["properties"].get("lon"), f["properties"].get("lat"))
            for f in ee.FeatureCollection([one(m) for m in range(1, 13)]).getInfo()["features"]]
if __name__ == "__main__":
    with cf.ThreadPoolExecutor(10) as ex: rows = [r for p in ex.map(year, range(1981, 2026)) for r in p]
    d = pd.DataFrame(rows, columns=["year", "month", "v3_only_km2", "v2_only_km2", "lon", "lat"]); d.round(2).to_csv(os.path.join(HERE, "data/false_storms.csv"), index=False)
    t = d[d.v3_only_km2 >= 5000].sort_values("v3_only_km2", ascending=False); print(t.round(1).to_string(index=False))
    pre = d.year * 100 + d.month <= 199806
    print("v3-only rain, km2 x months: up to June 1998", round(d[pre].v3_only_km2.sum()), "| since", round(d[~pre].v3_only_km2.sum()), "|| v2-only: up to June 1998", round(d[pre].v2_only_km2.sum()), "| since", round(d[~pre].v2_only_km2.sum()))
