"""Read the Copernicus flood layer around every place, in the flood window and in the control window.

python3 read_maps.py WORK      -> WORK/items.pkl (what to read), WORK/read.csv (one line per place, window and image). Starts again where it stopped.
"""
import collections
import csv
import os
import pickle
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent / "flood-list"))
import flood_list as f  # noqa: E402  (sets up GDAL)
import pyproj  # noqa: E402
import rasterio  # noqa: E402
from rasterio.windows import Window  # noqa: E402

W = Path(sys.argv[1])
D = pd.read_pickle(W / "rows.pkl")
URL = "https://stac.eodc.eu/api/v1/search"
jobs = [(i, "flood", a, b, lo, la) for i, a, b, lo, la in zip(D.index, D.w0, D.w1, D.lon, D.lat)] + [(i, "control", a, b, lo, la) for i, a, b, lo, la in zip(D.index, D.c0, D.c1, D.lon, D.lat) if pd.notna(a)]


def find(j):
    i, w, a, b, lo, la = j
    body = {"collections": ["GFM"], "intersects": {"type": "Point", "coordinates": [lo, la]}, "datetime": f"{a:%Y-%m-%d}T00:00:00Z/{b:%Y-%m-%d}T23:59:59Z", "limit": 200}
    try:
        r = f.get(URL, body)
    except Exception as x:  # noqa: BLE001
        return j[:2], None, str(x)
    return j[:2], [(x["assets"]["ensemble_flood_extent"]["href"], x["properties"]["datetime"], tuple(x["properties"]["proj:bbox"]), x["properties"]["proj:wkt2"]) for x in r["features"] if "ensemble_flood_extent" in x["assets"]], None


t = time.time()
if not (W / "items.pkl").exists():
    out, bad = {}, []
    with ThreadPoolExecutor(12) as ex:
        for n, (k, r, e) in enumerate(ex.map(find, jobs)):
            if r is None: bad.append((k, e))
            else: out[k] = r
            if n % 1000 == 0: print("listed", n, round(time.time() - t), "s", flush=True)
    pickle.dump((out, bad), open(W / "items.pkl", "wb")); print("not listed:", len(bad), bad[:3], flush=True)
out, bad = pickle.load(open(W / "items.pkl", "rb"))
todo, meta = collections.defaultdict(list), {}
for k, r in out.items():
    for u, d, bb, wkt in r: todo[u].append(k); meta[u] = (d, bb, wkt)
done = set()
if (W / "read.csv").exists(): done = {l.split(",", 1)[0] for l in open(W / "read_files.txt")} if (W / "read_files.txt").exists() else set()
todo = {u: v for u, v in todo.items() if u.rsplit("/", 1)[1] not in done}
print(len(out), "windows,", sum(map(len, todo.values())), "place-images in", len(todo), "files to read", flush=True)
tf, lock = {}, threading.Lock()
yy, xx = np.mgrid[-500:500, -500:500]; rad = (yy + .5) ** 2 + (xx + .5) ** 2
IN5, IN10 = rad <= 250**2, rad <= 500**2


def xy(wkt, lo, la):
    with lock:
        if wkt not in tf: tf[wkt] = pyproj.Transformer.from_crs(4326, pyproj.CRS.from_wkt(wkt), always_xy=True)
        return tf[wkt].transform(lo, la)


def read(u):
    d, bb, wkt = meta[u]; res = []
    for k in range(4):
        try:
            res = []
            with rasterio.open("/vsicurl/" + u) as s:
                for i, w in todo[u]:
                    X, Y = xy(wkt, D.lon[i], D.lat[i]); c, r = int((X - bb[0]) / 20), int((bb[3] - Y) / 20)
                    if not (0 <= c < 15000 and 0 <= r < 15000): continue
                    c0, r0 = max(0, c - 500), max(0, r - 500); c1, r1 = min(15000, c + 500), min(15000, r + 500)
                    a = s.read(1, window=Window(c0, r0, c1 - c0, r1 - r0)); sl = (slice(r0 - r + 500, r1 - r + 500), slice(c0 - c + 500, c1 - c + 500))
                    v = [int((a == q)[m[sl]].sum()) for m in (IN5, IN10) for q in (1, 0)]
                    if sum(v): res.append((i, w, d, *v))
            return u, res, None
        except Exception as x:  # noqa: BLE001
            e = str(x)[:100]; time.sleep(2 * (k + 1))
    return u, [], e


t, n = time.time(), 0
with open(W / "read.csv", "a", newline="") as g, open(W / "read_files.txt", "a") as h, ThreadPoolExecutor(int(os.environ.get("THREADS", 40))) as ex:
    c = csv.writer(g)
    for u, r, e in ex.map(read, sorted(todo)):
        if e: print("failed", u.rsplit("/", 1)[1], e, flush=True); continue
        c.writerows(r); h.write(u.rsplit("/", 1)[1] + ",\n"); n += 1
        if n % 50 == 0: g.flush(); h.flush()
        if n % 2000 == 0: print("read", n, "files", round(time.time() - t), "s", flush=True)
print("all read", n, round(time.time() - t), "s")
