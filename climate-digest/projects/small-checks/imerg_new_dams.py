"""Do Pakistan's new reservoirs create false rain in IMERG? (checked 25 December 2026, quoted in the issue of that day)

Akosey (doi 10.5281/zenodo.25527068) finds that IMERG shows about 107 mm a year more rain over a reservoir once it fills.
Test: rain in the 0.1 degree cell with the most new water, minus the median of the cells 0.3 to 0.5 degrees away, by year.
Result: Mirani -2 mm a year after filling, Gomal Zam +16. Both are within the normal swings from year to year. So no clear effect here.
Limit: two dams, and each lake fills only about a quarter of its cell. Runs in about 10 seconds on Earth Engine.
"""
import os, sys, concurrent.futures as cf, numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../tools")); import ee_auth; ee = ee_auth.init()
gsw = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("transition"); new = gsw.eq(2).Or(gsw.eq(5)).unmask(0)      # new permanent or new seasonal water
DAMS = {"Mirani (2006-07)": (25.94, 62.69, 2007), "Gomal Zam (2011-13)": (32.10, 69.88, 2012), "Hub (old, 1981)": (25.27, 67.12, None), "Tarbela (old, 1976)": (34.10, 72.70, None)}
YEARS = list(range(2001, 2025))
def cells(lat, lon, n=6):
    a, b = np.floor(lat * 10) / 10, np.floor(lon * 10) / 10
    return ee.FeatureCollection([ee.Feature(ee.Geometry.Rectangle([b + j/10, a + i/10, b + (j+1)/10, a + (i+1)/10], None, False), {"i": i, "j": j}) for i in range(-n, n+1) for j in range(-n, n+1)])
im = ee.ImageCollection("NASA/GPM_L3/IMERG_MONTHLY_V07").select("precipitation"); ch = ee.ImageCollection("UCSB-CHC/CHIRPS/V3/PENTAD")
def yr(y):
    s = lambda ic: ic.filterDate(f"{y}-01-01", f"{y+1}-01-01")
    m = s(im).map(lambda i: i.multiply(ee.Number(24).multiply(i.date().advance(1, "month").difference(i.date(), "day")))).sum()
    return ee.Image.cat([m.rename(f"im{y}"), s(ch).select(0).sum().rename(f"ch{y}")])
stack = ee.Image.cat([yr(y) for y in YEARS])
print("IMERG months:", im.aggregate_min("system:index").getInfo(), im.aggregate_max("system:index").getInfo())
def run(k):
    lat, lon, fill = DAMS[k]; fc = cells(lat, lon)
    w = new.multiply(ee.Image.pixelArea()).divide(1e6).rename("w").reduceRegions(fc, ee.Reducer.sum().setOutputs(["w"]), 90).map(lambda f: f.setGeometry(None)).getInfo()["features"]
    occ = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").gte(50).unmask(0).multiply(ee.Image.pixelArea()).divide(1e6).rename("w").reduceRegions(fc, ee.Reducer.sum().setOutputs(["w"]), 90).map(lambda f: f.setGeometry(None)).getInfo()["features"]
    r = stack.reduceRegions(fc, ee.Reducer.mean(), 5000).map(lambda f: f.setGeometry(None)).getInfo()["features"]
    d = pd.DataFrame([x["properties"] for x in r]).set_index(["i", "j"]); wn = pd.DataFrame([x["properties"] for x in w]).set_index(["i", "j"]).w; wo = pd.DataFrame([x["properties"] for x in occ]).set_index(["i", "j"]).w
    c = (wn if fill else wo).idxmax(); dist = [max(abs(i - c[0]), abs(j - c[1])) for i, j in d.index]
    ring = d[[(3 <= q <= 5) for q in dist]]; out = {}
    for p in ("im", "ch"):
        e = pd.Series({y: d.loc[c, f"{p}{y}"] - ring[f"{p}{y}"].median() for y in YEARS}); out[p] = e
    return k, fill, c, round(float(wn[c]), 1), round(float(wo[c]), 1), out, ring[[f"im{y}" for y in YEARS]].median(axis=1).median()
with cf.ThreadPoolExecutor(4) as ex:
    for k, fill, c, a, o, out, base in ex.map(run, DAMS):
        print(f"\n{k}: cell {c}, new water {a} km2, water half the time {o} km2, ring rain {base:.0f} mm/yr")
        for p, e in out.items():
            if fill: print("  ", p, "excess before", round(e[e.index < fill].mean()), "after", round(e[e.index > fill].mean()), "change", round(e[e.index > fill].mean() - e[e.index < fill].mean()), "| by year", e.round(0).astype(int).tolist())
            else: print("  ", p, "mean excess", round(e.mean()), "| by year", e.round(0).astype(int).tolist())
