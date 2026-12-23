"""Join the radar mask with people, flood zone and districts on a 0.01 degree grid.

python3 combine.py WORK geoBoundariesCGAZ_ADM2.gpkg   (WORK holds tiles/ and pop/)  -> out/districts.csv, out/countries.csv, out/world.json; grid.npz and centres.csv in WORK for the page
"""
import json
import sys
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyproj
from rasterio.features import rasterize
from rasterio.transform import from_origin

WORK, GPKG = Path(sys.argv[1]), sys.argv[2]
Path("out").mkdir(exist_ok=True)
Path("page").mkdir(exist_ok=True)
LAT0, LAT1, S = -60, 80, 0.01  # the study area; Antarctica and the high Arctic are left out
W, BAND = 36000, 10
g = gpd.read_file(GPKG)
g["geometry"] = g.geometry.buffer(0)
b = g.bounds
n = len(g)
tot = {k: np.zeros(n + 1) for k in ("pop", "pop_seen", "pop_blind", "flood", "flood_seen", "flood_blind", "km2_seen", "km2_blind")}
near = np.zeros(((LAT1 - LAT0) * 10, 3600), "int32")  # district at the middle of each 0.1 degree cell
coarse = np.zeros((4, (LAT1 - LAT0) * 10, 3600))  # people seen, people blind, km2 seen, km2 blind on 0.1 degrees

tiles = []
for f in [*sorted((WORK / "tiles").glob("*.npz")), *sorted((WORK / "tiles2").glob("*.npz"))]:  # tiles2: later cycles, for places without an image in the first one
    z = np.load(f)
    if z["seen"].max() == 0:
        continue
    x0, y0, x1, y1 = z["bounds"]
    px = (x1 - x0) / 1875
    crs = pyproj.CRS.from_wkt(str(z["wkt"]))
    c = (np.arange(234) * 8 + 4) * px
    lon, lat = pyproj.Transformer.from_crs(crs, 4326, always_xy=True).transform(*np.meshgrid(x0 + c, y1 - c))
    ok = np.isfinite(lon) & np.isfinite(lat) & (z["seen"] > 0)
    if ok.any():
        tiles.append(dict(free=z["free"], seen=z["seen"], x0=x0, y1=y1, px=px, crs=crs, lon=lon[ok], lat=lat[ok]))
print(len(tiles), "tiles with data", flush=True)

for top in range(LAT1, LAT0, -BAND):
    t0 = time.time()
    H = int(BAND / S)
    free, seen = np.zeros((H, W), "uint16"), np.zeros((H, W), "uint16")
    cache = WORK / f"band_{top}.npz"  # the resampled mask, used again by by_codes.py
    if cache.exists():
        free, seen = (np.load(cache)[k].astype("uint16") for k in ("free", "seen"))
    for t in [] if cache.exists() else tiles:
        if t["lat"].max() < top - BAND or t["lat"].min() > top:
            continue
        r0, r1 = max(0, int((top - t["lat"].max()) / S) - 2), min(H, int((top - t["lat"].min()) / S) + 3)
        lon = t["lon"]
        parts = [lon] if lon.max() - lon.min() < 180 else [lon[lon < 0], lon[lon >= 0]]
        for q in parts:
            c0, c1 = max(0, int((q.min() + 180) / S) - 2), min(W, int((q.max() + 180) / S) + 3)
            X, Y = np.meshgrid(-180 + (np.arange(c0, c1) + 0.5) * S, top - (np.arange(r0, r1) + 0.5) * S)
            x, y = pyproj.Transformer.from_crs(4326, t["crs"], always_xy=True).transform(X, Y)
            i, j = np.floor((t["y1"] - y) / t["px"] / 8), np.floor((x - t["x0"]) / t["px"] / 8)
            ok = (i >= 0) & (i < 234) & (j >= 0) & (j < 234)
            i, j = i[ok].astype(int), j[ok].astype(int)
            free[r0:r1, c0:c1][ok] += t["free"][i, j]
            seen[r0:r1, c0:c1][ok] += t["seen"][i, j]
    if not cache.exists():
        np.savez_compressed(cache, free=free, seen=seen)
    people = np.zeros((2, H, W), "float32")
    for x in range(-180, 180, 5):
        for k in range(2):
            f = WORK / "pop" / f"{x}_{top - 5 * (k + 1)}.npy"
            if f.exists():
                people[:, k * 500:(k + 1) * 500, (x + 180) * 100:(x + 185) * 100] = np.load(f)
    has = seen > 0
    blind = np.where(has, 1 - free / np.maximum(seen, 1), 0).astype("float32")
    del free, seen
    k = g.index[(b.maxy > top - BAND) & (b.miny < top)]
    ids = rasterize(((s, i + 1) for i, s in zip(k, g.geometry[k])), (H, W), transform=from_origin(-180, top, S, S), fill=0, dtype="int32") if len(k) else np.zeros((H, W), "int32")
    km2 = np.repeat(((1.11319**2) * np.cos(np.radians(top - (np.arange(H) + 0.5) * S)))[:, None], W, 1).astype("float32")
    for name, v in (("pop", people[0]), ("pop_seen", people[0] * has), ("pop_blind", people[0] * blind), ("flood", people[1]), ("flood_seen", people[1] * has), ("flood_blind", people[1] * blind), ("km2_seen", km2 * has), ("km2_blind", km2 * blind)):
        tot[name] += np.bincount(ids.ravel(), v.ravel(), n + 1)
    r = (LAT1 - top) * 10
    land = ids > 0
    near[r:r + 100] = ids[5::10, 5::10]
    for q, v in enumerate((people[0] * has, people[0] * blind, km2 * has * land, km2 * blind * land)):
        coarse[q, r:r + 100] = v.reshape(100, 10, 3600, 10).sum((1, 3))
    print(top, len(k), "districts", f"{people[0].sum() / 1e6:.0f} million people", f"{time.time() - t0:.0f}s", flush=True)

d = pd.DataFrame({k: v[1:] for k, v in tot.items()})
d.insert(0, "country", g.shapeGroup)
d.insert(0, "name", g.shapeName)
d.insert(0, "id", g.shapeID)


def shares(t):
    t = t.copy()
    t["hidden_where_people_live"] = (t.pop_blind / t.pop_seen).where(t.pop_seen >= 0.5 * t["pop"])
    t["hidden_in_flood_zone"] = (t.flood_blind / t.flood_seen).where((t.flood_seen >= 0.5 * t.flood) & (t.flood >= 100))
    t["hidden_ground"] = (t.km2_blind / t.km2_seen).where(t.km2_seen > 0)
    return t


outside = {k: float(v[0]) for k, v in tot.items()}
shares(d).round(4).to_csv("out/districts.csv", index=False)
c = shares(d.groupby("country")[list(tot)].sum().reset_index())
c.round(4).to_csv("out/countries.csv", index=False)
s = shares(d[list(tot)].sum().to_frame().T).iloc[0]
q = shares(d)
q = q[q.hidden_where_people_live.notna()]
w = dict(people=float(s["pop"]), people_covered=float(s.pop_seen), hidden_where_people_live=float(s.hidden_where_people_live), hidden_in_flood_zone=float(s.hidden_in_flood_zone), hidden_ground=float(s.hidden_ground), flood_zone_people=float(s.flood), people_outside_districts=outside["pop"],
         people_in_districts_mostly_hidden=float(q[q.hidden_where_people_live > 0.5]["pop"].sum() / q["pop"].sum()), districts=len(d), districts_with_value=len(q), tiles=len(tiles))
json.dump(w, open("out/world.json", "w"), indent=1)
np.savez_compressed(WORK / "grid.npz", coarse=coarse.astype("float32"), near=near)
d.assign(x=((b.minx + b.maxx) / 2).round(2), y=((b.miny + b.maxy) / 2).round(2), w=(b.maxx - b.minx).round(2))[["id", "x", "y", "w"]].to_csv(WORK / "centres.csv", index=False)
print(json.dumps(w, indent=1))
