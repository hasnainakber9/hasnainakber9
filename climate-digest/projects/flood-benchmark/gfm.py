"""The official Copernicus flood map (GFM) per area, for every kept flood. See Amendment 1 in PLAN.md.

python3 gfm.py ZCTA.parquet MUNICIPALITIES.parquet   -> data/gfm/<event>.csv
"""
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_CACHEMAX="256", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="3")
import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import rasterio  # noqa: E402
from rasterio.features import rasterize  # noqa: E402
from rasterio.transform import Affine  # noqa: E402
from shapely.geometry import box  # noqa: E402

OUT = Path("data/gfm")
OUT.mkdir(parents=True, exist_ok=True)
STEP = 4  # every fourth 20 m pixel, from the file's own overview
D = pd.Timedelta(days=1)


def items(bbox, a, b):
    url, body = "https://stac.eodc.eu/api/v1/search", {"collections": ["GFM"], "bbox": bbox, "datetime": f"{a:%Y-%m-%d}T00:00:00Z/{b:%Y-%m-%d}T00:00:00Z", "limit": 250}
    out = []
    while url:
        for k in range(6):
            try:
                r = json.load(urllib.request.urlopen(urllib.request.Request(url, json.dumps(body).encode() if body else None, {"Content-Type": "application/json"}), timeout=120))
                break
            except Exception as x:  # noqa: BLE001
                err = x
                time.sleep(4 * (k + 1))
        else:
            raise err
        for f in r["features"]:
            p, s = f["properties"], f["assets"]
            if "ensemble_flood_extent" in s:
                out.append(dict(id=f["id"], bbox=tuple(p["proj:bbox"]), wkt=p["proj:wkt2"], flood=s["ensemble_flood_extent"]["href"], mask=s.get("exclusion_mask", {}).get("href"), when=f["properties"]["datetime"]))
        nxt = [x for x in r.get("links", []) if x["rel"] == "next"]
        url, body = (nxt[0]["href"], nxt[0].get("body")) if nxt and r["features"] else (None, None)
    return out


def read(url):
    for k in range(5):
        try:
            with rasterio.open("/vsicurl/" + url) as s:
                return s.read(1, out_shape=(s.height // STEP, s.width // STEP))
        except Exception:  # noqa: BLE001
            time.sleep(3 * (k + 1))
    return None


def one(ev, geo):
    f = OUT / f"{ev.event}.csv"
    if f.exists():
        return
    t0 = time.time()
    b, e = pd.Timestamp(ev.begin), pd.Timestamp(ev.end)
    g = geo[geo.area_id.isin(areas[areas.event == ev.event].area)].reset_index(drop=True)
    it = items([float(v) for v in g.total_bounds], b, e + 13 * D)
    n = len(g)
    flood, seen, blind, looked = (np.zeros(n + 1) for _ in range(4))
    used = missed = 0
    for bb, wkt in {(i["bbox"], i["wkt"]) for i in it}:
        p = g.to_crs(wkt)
        hit = p.intersects(box(*bb))
        if not hit.any():
            continue
        size = int((bb[2] - bb[0]) / 20) // STEP
        ids = rasterize(((s, i + 1) for i, s in zip(p.index[hit], p.geometry[hit])), (size, size), transform=Affine(20 * STEP, 0, bb[0], 0, -20 * STEP, bb[3]), fill=0, dtype="int32")
        mine = [i for i in it if i["bbox"] == bb and i["wkt"] == wkt]
        wet, dry = np.zeros(ids.shape, bool), np.zeros(ids.shape, bool)
        with ThreadPoolExecutor(12) as ex:
            for a in ex.map(lambda i: read(i["flood"]), mine):
                if a is None:
                    missed += 1
                    continue
                wet |= a == 1
                dry |= a == 0
                used += 1
            # the mask hardly changes, so masks are read only until every observed pixel has one
            free, any_ = np.zeros(ids.shape, bool), np.zeros(ids.shape, bool)
            need = (wet | dry) & (ids > 0)
            left = sorted((i for i in mine if i["mask"]), key=lambda i: i["when"])
            while left and (need & ~any_).sum() > 0.005 * max(need.sum(), 1):
                now, left = left[:12], left[12:]
                for a in ex.map(lambda i: read(i["mask"]), now):
                    if a is not None:
                        free |= a == 0
                        any_ |= a != 255
        c = lambda m: np.bincount(ids[m], minlength=n + 1)  # noqa: E731
        flood, seen, blind, looked = flood + c(wet), seen + c(wet | dry), blind + c(any_ & ~free), looked + c(any_)
    with np.errstate(divide="ignore", invalid="ignore"):
        d = pd.DataFrame({"area": g.area_id, "gfm_flood": flood[1:], "gfm_seen": seen[1:], "gfm_share": flood[1:] / seen[1:], "blind_share": blind[1:] / looked[1:], "images": used, "missed": missed})
    d.to_csv(f, index=False)
    print(time.strftime("%H:%M"), ev.event, ev.title[:40], n, "areas", used, "maps", f"{time.time() - t0:.0f}s", "missed", missed, "flooded", f"{flood[1:].sum() / max(seen[1:].sum(), 1):.2%}", "blind", f"{np.nanmedian(d.blind_share):.0%}", flush=True)


if __name__ == "__main__":
    events, areas = pd.read_csv("data/events.csv"), pd.read_csv("data/areas.csv", dtype={"area": str})
    geo = {c: gpd.read_parquet(f).rename(columns={"area": "area_id"}) for c, f in (("USA", sys.argv[1]), ("BRA", sys.argv[2]))}
    part = int(sys.argv[3]) if len(sys.argv) > 3 else None  # 0, 1 or 2: a third of the floods, to run three at once
    for i, ev in enumerate(events[events.keep].sort_values("areas").itertuples()):
        if part is not None and i % 3 != part:
            continue
        try:
            one(ev, geo[ev.country])
        except Exception as x:  # noqa: BLE001
            print("event failed", ev.event, repr(x)[:200], flush=True)
