"""Is it a flood, or a rice paddy filled for planting? A test for Pakistan's rice districts, 2010-2023.

A flood map that calls every wet satellite pixel "flood" also counts paddies, which farmers fill on purpose each July.
This script uses the rule in Askari et al. 2026 (Scientific Reports, 10.1038/s41598-026-64609-2) as I read it: an 8-day MODIS
step is flooded when MNDWI > 0, with wetland, snow and open water masked. Then it asks how often the same cell is wet in the
same month of other years. Water that comes back in half of all years or more is not a flood. Runs in about 20 seconds.
"""
import os, sys, concurrent.futures as cf
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
import ee_auth; ee = ee_auth.init()

YEARS = list(range(2010, 2024))
DISTRICTS = {"Gujranwala": "rice", "Sheikhpura": "rice", "Qambar Shahdadkot": "rice", "Jhal Magsi": "rice",      # the paper's top rice districts
             "Rahim Yar Khan": "cotton", "Sanghar": "cotton"}
fc = ee.FeatureCollection("WM/geoLab/geoBoundaries/600/ADM2").filter(ee.Filter.eq("shapeGroup", "PAK")).filter(ee.Filter.inList("shapeName", list(DISTRICTS)))
lc = ee.ImageCollection("MODIS/061/MCD12Q1").filterDate("2016-01-01", "2016-12-31").first().select("LC_Type1")   # mid-period land cover
crop = lc.eq(12)                                                                    # cropland, so wetland (11), snow (15) and water (17) are out

def wet(y, m, limit=0.0):                                                           # 1 when any 8-day step of the month has MNDWI above the limit
    a = ee.Date.fromYMD(y, m, 1)
    c = ee.ImageCollection("MODIS/061/MOD09A1").filterDate(a, a.advance(1, "month"))
    return c.map(lambda i: i.normalizedDifference(["sur_refl_b04", "sur_refl_b06"]).gt(limit)).max().unmask(0)

def month(m, limit=0.0):
    maps = {y: wet(y, m, limit) for y in YEARS}
    n = ee.ImageCollection(list(maps.values())).sum()                               # in how many of the 14 years is the cell wet in this month
    km2 = ee.Image.pixelArea().divide(1e6)
    bands = [n.multiply(km2).rename("all"), n.updateMask(n.gte(7)).unmask(0).multiply(km2).rename("usual"), km2.rename("crop")]
    bands += [maps[y].multiply(km2).rename(f"y{y}") for y in YEARS]
    r = ee.Image.cat(bands).updateMask(crop).reduceRegions(fc, ee.Reducer.sum(), 500).map(lambda f: f.setGeometry(None)).getInfo()["features"]
    return [{"district": f["properties"]["shapeName"], "month": m, **{k: f["properties"].get(k) for k in ["all", "usual", "crop"] + [f"y{y}" for y in YEARS]}} for f in r]

if __name__ == "__main__":
    with cf.ThreadPoolExecutor(5) as ex: d = pd.DataFrame([q for p in ex.map(month, range(6, 11)) for q in p])
    d["main_crop"] = d.district.map(DISTRICTS); d.round(1).to_csv(os.path.join(HERE, "data/wet_cropland.csv"), index=False)
    pd.set_option("display.width", 200)
    t = d.assign(pct=100 * d["all"] / len(YEARS) / d.crop).pivot(index="district", columns="month", values="pct").round(1)
    print("Cropland wet at least once in the month, mean of 14 years, %"); print(t.to_string())
    g = d.groupby("district")[["all", "usual"]].sum(); g["usual_pct"] = 100 * g.usual / g["all"]
    j = d[d.month == 7].set_index("district"); g["july_share_pct"] = 100 * j["all"] / g["all"]
    g["july_min_pct"] = [100 * j.loc[k, [f"y{y}" for y in YEARS]].astype(float).min() / j.loc[k, "crop"] for k in g.index]
    print("\nJune to October together: share of the wet signal that returns in the same month in 7+ of 14 years"); print(g[["usual_pct", "july_share_pct", "july_min_pct"]].round(1).to_string())
    for k in ("Gujranwala", "Sheikhpura", "Qambar Shahdadkot"):
        q = d[d.district == k].set_index("month"); print("\n" + k + ", % of cropland wet by year"); print((100 * q[[f"y{y}" for y in YEARS]].astype(float).div(q.crop, axis=0)).round(0).astype(int).to_string())
    print("\nStricter limits, as the paper also tries: share of the wet signal that returns in 7+ of 14 years")   # does the answer depend on the 0?
    for limit in (0.1, 0.2):
        with cf.ThreadPoolExecutor(5) as ex: q = pd.DataFrame([r for p in ex.map(lambda m: month(m, limit), range(6, 11)) for r in p])
        h = q.groupby("district")[["all", "usual", "crop"]].sum()
        print("MNDWI >", limit, {k: f"{100 * v.usual / v['all']:.0f}% (wet {100 * v['all'] / len(YEARS) / v.crop:.1f}% of cropland-months)" for k, v in h.iterrows()})
