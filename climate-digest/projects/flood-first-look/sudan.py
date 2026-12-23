"""Third event: Sudan 2020. python3 sudan.py Sudan_Floods_Affected_Localities_10Nov2020.xlsx sdn_admin2.geojson
Writes data/localities_sdn.csv and data/signals_sdn.csv. See PLAN.md."""
import json
import math
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import geopandas as gpd
import pandas as pd
from extract_ee import ee, flooded, init
from shapely.geometry import box

XLSX, GEO = sys.argv[1:3]
SAME_SEASON = "--same-season" in sys.argv  # exploratory: compare with the rainy season of 2018 instead of the dry season of 2020
BASE, FLOOD, SCALE = ("2018-07-15", "2018-10-16") if SAME_SEASON else ("2020-04-01", "2020-06-16"), ("2020-07-15", "2020-10-16"), 100
d = pd.read_excel(XLSX, skiprows=[1])
d.columns = ["area", "pcode", "state", "locality", "destroyed", "partly", "households", "people", "deaths"]
d = d.groupby("pcode").agg(state=("state", "first"), locality=("locality", "first"), destroyed=("destroyed", "sum"), partly=("partly", "sum"), people=("people", "sum")).reset_index()
g = gpd.read_file(GEO)
code = "adm2_srcid"  # the codes used in 2020; the current file has new ones
g = g[[code, "geometry"]].rename(columns={code: "pcode"}).merge(d, on="pcode")
g["km2"] = g.to_crs(6933).area / 1e6
print(len(d), "localities in the table;", len(g), "with a boundary; median size", round(g.km2.median()), "km2; missing:", sorted(set(d.pcode) - set(g.pcode)))
g.drop(columns="geometry").to_csv("data/localities_sdn.csv", index=False)


def tiles(geom, side=0.5):
    x0, y0, x1, y1 = geom.bounds
    out = []
    for i in range(math.floor(x0 / side), math.ceil(x1 / side)):
        for j in range(math.floor(y0 / side), math.ceil(y1 / side)):
            t = geom.intersection(box(i * side, j * side, (i + 1) * side, (j + 1) * side))
            if not t.is_empty and t.area > 1e-6:
                out.append(t)
    return out


def stack(region):
    f, seen = flooded(region, BASE, FLOOD)
    land = f.mask()
    f0 = f.unmask(0)
    near = f0.focal_max(100, "circle", "meters")
    pop = ee.ImageCollection("WorldPop/GP/100m/pop").filter(ee.Filter.eq("country", "SDN")).filter(ee.Filter.eq("year", 2020)).first().select("population").unmask(0)
    haz = ee.ImageCollection("JRC/CEMS_GLOFAS/FloodHazard/v2_1").filterBounds(region).mosaic().select("RP100_depth").unmask(0).gt(0)
    m = ee.Image("MERIT/Hydro/v1_0_1")
    one = ee.Image(1)
    ha = ee.Image.pixelArea().divide(1e6)
    dist = m.select("upa").gt(50000).unmask(0).fastDistanceTransform(256).sqrt().multiply(ee.Image.pixelArea().sqrt()).divide(1000).min(60)
    return ee.Image.cat([f0.updateMask(land).unmask(0).multiply(ha).rename("flood"), land.unmask(0).multiply(ha).rename("land"), seen.unmask(0).multiply(ha).rename("seen"), one.multiply(ha).rename("all"),
                         pop.rename("pop"), pop.multiply(near).rename("pop_flood"), haz.multiply(ha).rename("hazard"), m.select("hnd").unmask(0).multiply(ha).rename("hand"), dist.multiply(ha).rename("river")])


def one(job):
    pcode, t = job
    geom = ee.Geometry(json.loads(gpd.GeoSeries([t.simplify(0.002)]).to_json())["features"][0]["geometry"])
    for k in range(6):
        try:
            r = stack(geom).reduceRegion(ee.Reducer.sum(), geom, SCALE, maxPixels=1e9, tileScale=8).getInfo()
            return {"pcode": pcode, **r}
        except Exception as e:  # noqa: BLE001
            err = str(e)[:120]
            time.sleep(5 * (k + 1))
    print("failed", pcode, err, flush=True)
    return {"pcode": pcode, "failed": 1}


init()
jobs = [(r.pcode, t) for r in g.itertuples() for t in tiles(r.geometry.buffer(0))]
print(len(jobs), "tiles", flush=True)
with ThreadPoolExecutor(16) as ex:
    rows = []
    for i, r in enumerate(ex.map(one, jobs)):
        rows.append(r)
        if i % 200 == 0:
            print(i, time.strftime("%H:%M"), flush=True)
q = pd.DataFrame(rows)
if "failed" in q:
    print("failed tiles:", int(q.failed.fillna(0).sum()))
s = q.groupby("pcode").sum(numeric_only=True).reset_index()
s["flood_share"], s["flood_people"], s["seen_share"] = s.flood / s.land, s.pop_flood / s["pop"], s.seen / s["all"]
s["hazard_share"], s["hand_m"], s["river_km"] = s.hazard / s["all"], s.hand / s["all"], s.river / s["all"]
s.to_csv("data/signals_sdn_same_season.csv" if SAME_SEASON else "data/signals_sdn.csv", index=False)
print("done", len(s))
