"""Compute the three triggers per province and monsoon, 2001 to 2025, with Earth Engine. Definitions: PLAN.md.

python3 extract_triggers.py water|rain|runoff      -> data/trigger_<name>.csv   (each takes a few minutes; finished years are kept)
"""
import concurrent.futures as cf
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import ee_auth  # noqa: E402

ee = ee_auth.init()
YEARS = list(range(2001, 2026))
adm = ee.FeatureCollection("WM/geoLab/geoBoundaries/600/ADM1").filter(ee.Filter.eq("shapeGroup", "PAK"))
NAMES = {"Punjab": ["Punjab", "Islamabad Capital Territory"], "Sindh": ["Sindh"], "Khyber Pakhtunkhwa": ["Khyber Pakhtunkhwa"], "Balochistan": ["Balochistan"], "Gilgit-Baltistan": ["Gilgit-Baltistan"], "Azad Kashmir": ["Azad Kashmir"]}
prov = ee.FeatureCollection([ee.Feature(adm.filter(ee.Filter.inList("shapeName", v)).union(100).geometry().simplify(500), {"p": k}) for k, v in NAMES.items()])
box = ee.Geometry.Rectangle([60.5, 23.5, 78, 37.2])
density = ee.Image("JRC/GHSL/P2023A/GHS_POP/2020").select(0).unmask(0).divide(1e4)          # people per square metre (100 m cells)
people = density.multiply(ee.Image.pixelArea())
dem = ee.Image("USGS/SRTMGL1_003")
flat = ee.Terrain.slope(dem).lt(3).And(dem.lt(2000))


def save(name, rows):
    f = os.path.join(HERE, "data", f"trigger_{name}.csv")
    pd.DataFrame(rows).sort_values(["province", "year"]).to_csv(f, index=False)
    print("wrote", f, len(rows), flush=True)


def by_province(img, scale):
    r = img.reduceRegions(prov, ee.Reducer.sum(), scale, tileScale=4).getInfo()["features"]
    return {x["properties"]["p"]: x["properties"] for x in r}


def wet_year(y):
    """1 where at least two 8-day pictures from 1 August to 31 October show open water (Terra MODIS, 500 m)."""
    def w(i):
        q = i.select("StateQA")
        ok = q.bitwiseAnd(3).neq(1).And(q.bitwiseAnd(4).eq(0)).And(q.rightShift(12).bitwiseAnd(1).eq(0))       # not cloudy, no cloud shadow, no snow
        b = i.select(["sur_refl_b01", "sur_refl_b02", "sur_refl_b03", "sur_refl_b04", "sur_refl_b06"], ["r", "n", "b", "g", "s"]).multiply(1e-4)
        evi = b.expression("2.5*(n-r)/(n+6*r-7.5*b+1)", {k: b.select(k) for k in "nrb"})
        ndvi, mndwi = b.normalizedDifference(["n", "r"]), b.normalizedDifference(["g", "s"])
        return evi.lt(0.1).And(mndwi.gt(ndvi).Or(mndwi.gt(evi))).updateMask(ok).rename("w").toByte()
    return ee.ImageCollection("MODIS/061/MOD09A1").filterDate(f"{y}-08-01", f"{y}-11-01").map(w).sum().gte(2).unmask(0).updateMask(flat).rename("w")


def water():
    maps = {y: wet_year(y) for y in YEARS}
    total = ee.ImageCollection(list(maps.values())).sum()

    def one(y):
        unusual = maps[y].eq(1).And(total.subtract(maps[y]).divide(len(YEARS) - 1).lte(0.2))
        r = by_province(people.updateMask(unusual).rename("exp").addBands(ee.Image.pixelArea().updateMask(unusual).divide(1e6).rename("km2")).addBands(people.rename("pop")), 500)
        print(y, {k: round(v["exp"] / 1e3) for k, v in r.items()}, flush=True)
        return [dict(province=k, year=y, people=v["exp"], km2=v["km2"], population=v["pop"]) for k, v in r.items()]
    with cf.ThreadPoolExecutor(6) as ex: save("water", [x for r in ex.map(one, YEARS) for x in r])


def rain():
    c = ee.ImageCollection("UCSB-CHC/CHIRPS/V3/DAILY_RNL").select(0)

    def mx(y):
        s = ee.Date(f"{y}-07-01")
        return ee.ImageCollection(ee.List.sequence(0, 87).map(lambda d: c.filterDate(s.advance(d, "day"), s.advance(ee.Number(d).add(5), "day")).sum())).max().rename("m").toFloat()
    maps = {y: mx(y) for y in YEARS}
    level = ee.ImageCollection(list(maps.values())).reduce(ee.Reducer.percentile([80]))

    def one(y):
        r = by_province(people.updateMask(maps[y].gt(level)).rename("exp").addBands(people.multiply(maps[y]).rename("pm")).addBands(people.rename("pop")), 2000)
        print(y, {k: round(v["exp"] / v["pop"], 2) for k, v in r.items()}, flush=True)
        return [dict(province=k, year=y, people=v["exp"], mean_max5day_mm=v["pm"] / v["pop"], population=v["pop"]) for k, v in r.items()]
    with cf.ThreadPoolExecutor(5) as ex: save("rain", [x for r in ex.map(one, YEARS) for x in r])


def runoff():
    hb = ee.FeatureCollection("WWF/HydroSHEDS/v1/Basins/hybas_6").filterBounds(ee.Geometry.Rectangle([59, 22, 83, 38]))
    B = {f["properties"]["HYBAS_ID"]: f["properties"] for f in hb.select(["HYBAS_ID", "NEXT_DOWN", "SUB_AREA"], None, False).getInfo()["features"]}
    up = {}
    for k, v in B.items(): up.setdefault(v["NEXT_DOWN"], []).append(k)
    regions = []
    for p in NAMES:
        g = prov.filter(ee.Filter.eq("p", p)).geometry()
        inside = hb.filterBounds(g).map(lambda f: f.set("a", f.geometry().intersection(g, 500).area(500).divide(f.geometry().area(500))))
        ids = set(inside.filter(ee.Filter.gte("a", 0.2)).aggregate_array("HYBAS_ID").getInfo()); todo = list(ids)
        while todo:
            for u in up.get(todo.pop(), []):
                if u not in ids: ids.add(u); todo.append(u)
        km2 = sum(B[i]["SUB_AREA"] for i in ids if i in B); print(p, len(ids), "basins", round(km2), "km2", flush=True)
        regions.append(ee.Feature(hb.filter(ee.Filter.inList("HYBAS_ID", list(ids))).union(500).geometry().simplify(2000), {"p": p, "km2": km2}))
    fc = ee.FeatureCollection(regions)

    def one(y):
        c = ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR").filterDate(f"{y}-07-01", f"{y}-11-01").select("runoff_sum")
        s = c.toBands().reduceRegions(fc, ee.Reducer.mean(), 11132).getInfo()["features"]; out = []
        for f in s:
            q = f["properties"]; v = pd.Series({k: q[k] for k in sorted(q) if k.endswith("runoff_sum")}, dtype=float) * 1000
            t = v.rolling(10).sum(); out.append(dict(province=q["p"], year=y, max10day_mm=t.max(), peak_end=t.idxmax()[:8], basin_km2=q["km2"], days=len(v)))
        print(y, {o["province"]: round(o["max10day_mm"], 1) for o in out}, flush=True)
        return out
    with cf.ThreadPoolExecutor(5) as ex: save("runoff", [x for r in ex.map(one, YEARS) for x in r])


if __name__ == "__main__":
    {"water": water, "rain": rain, "runoff": runoff}[sys.argv[1]]()
