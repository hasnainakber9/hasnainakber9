"""Radar, rain and map signals for every kept flood. One file per flood, so a run can be stopped and picked up again.

python3 extract.py ZCTA.parquet MUNICIPALITIES.parquet [BR|US]   -> data/sig/<event>.csv
"""
import math
import sys
import time
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import box
from signals import ee, init, run, shares

OUT = Path("data/sig")
OUT.mkdir(parents=True, exist_ok=True)
D = pd.Timedelta(days=1)
iso = lambda t: t.strftime("%Y-%m-%d")  # noqa: E731


def tiles(geom, side=0.5):
    x0, y0, x1, y1 = geom.bounds
    if max(x1 - x0, y1 - y0) <= 0.7:
        return [geom]
    cells = (box(i * side, j * side, (i + 1) * side, (j + 1) * side) for i in range(math.floor(x0 / side), math.ceil(x1 / side)) for j in range(math.floor(y0 / side), math.ceil(y1 / side)))
    return [t for t in (geom.intersection(c) for c in cells) if not t.is_empty and t.area > 1e-6]


def rain_and_passes(g, b, e):
    """Most rain in any 3 days (IMERG, mm), and the radar passes over the middle of each area."""
    days = ee.List.sequence(-3, (e - b).days)
    half = ee.ImageCollection("NASA/GPM_L3/IMERG_V07").select("precipitation")
    start = ee.Date(iso(b))
    wet = ee.ImageCollection(days.map(lambda k: half.filterDate(start.advance(k, "day"), start.advance(ee.Number(k).add(3), "day")).sum().multiply(0.5).toFloat())).max().rename("rain")
    s1 = ee.ImageCollection("COPERNICUS/S1_GRD").filter(ee.Filter.eq("instrumentMode", "IW")).filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH")).filterDate(iso(b), iso(e + 13 * D))
    out, pts = [], g.representative_point()
    for i in range(0, len(g), 200):
        fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point(p.x, p.y), {"uid": u}) for u, p in zip(g.area_id[i:i + 200], pts[i:i + 200])])
        for k in range(6):
            try:
                r = wet.reduceRegions(fc, ee.Reducer.first().setOutputs(["rain"]), 10000).map(lambda f: f.set("times", s1.filterBounds(f.geometry()).aggregate_array("system:time_start"))).getInfo()
                break
            except Exception as x:  # noqa: BLE001
                err = x
                time.sleep(5 * (k + 1))
        else:
            raise err
        for f in r["features"]:
            p = f["properties"]
            t = sorted({pd.Timestamp(v, unit="ms").normalize() for v in p.get("times", [])})
            out.append(dict(uid=p["uid"], rain=p.get("rain"), passes=len(t), first_pass=(t[0] - b).days if t else None))
    return pd.DataFrame(out)


def one(ev, geo):
    f = OUT / f"{ev.event}.csv"
    if f.exists():
        return
    t0 = time.time()
    b, e = pd.Timestamp(ev.begin), pd.Timestamp(ev.end)
    a = areas[areas.event == ev.event].merge(geo, on="area", how="left")
    lost = a.geometry.isna().sum()
    g = gpd.GeoDataFrame(a[a.geometry.notna()], geometry="geometry", crs=4326).rename(columns={"area": "area_id"}).reset_index(drop=True)
    jobs = [(r.area_id, t.__geo_interface__) for r in g.itertuples() for t in tiles(r.geometry)]
    q = run(jobs, (iso(b - 86 * D), iso(b - 10 * D)), (iso(b), iso(e + 13 * D)), "PRI" if ev.state == "PR" else ev.country, workers=WORKERS)
    failed = int(q.failed.fillna(0).sum()) if "failed" in q else 0
    s = shares(q).merge(rain_and_passes(g, b, e), on="uid", how="left").rename(columns={"uid": "area"})
    s["failed_tiles"] = failed
    s.to_csv(f, index=False)
    print(time.strftime("%H:%M"), ev.event, ev.title, len(s), "areas", len(jobs), "tiles", f"{time.time() - t0:.0f}s seen {(s.seen_share >= 0.5).mean():.0%}", "failed", failed, "no boundary", lost, flush=True)


if __name__ == "__main__":
    WORKERS = 24
    init()
    events, areas = pd.read_csv("data/events.csv"), pd.read_csv("data/areas.csv", dtype={"area": str})
    geo = {"USA": gpd.read_parquet(sys.argv[1]), "BRA": gpd.read_parquet(sys.argv[2])}
    want = {"BR": "BRA", "US": "USA"}.get(sys.argv[3]) if len(sys.argv) > 3 else None
    for ev in events[events.keep & (events.country.eq(want) if want else True)].sort_values("areas").itertuples():
        try:
            one(ev, geo[ev.country])
        except Exception as x:  # noqa: BLE001
            print("event failed", ev.event, str(x)[:200], flush=True)
