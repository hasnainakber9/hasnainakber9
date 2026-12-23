"""Build the small district files that the tool ships with. python3 make_districts.py WORK   (after ../radar-blind/by_codes.py)"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import from_origin

WORK = Path(sys.argv[1])
rows = pd.read_pickle(WORK / "pcode_rows.pkl")
rows["adm2_src"] = rows.adm2_src.fillna(rows.iso_3 + "-" + (rows.index + 1).astype(str))
ids = np.load(WORK / "pcode_ids.npy", mmap_mode="r")
n = len(rows)
assert n < 65535 and ids[::7, ::7].max() <= n
Path("data").mkdir(exist_ok=True)
with rasterio.open("data/districts.tif", "w", driver="GTiff", width=36000, height=14000, count=1, dtype="uint16", crs="EPSG:4326", transform=from_origin(-180, 80, 0.01, 0.01), compress="deflate", predictor=2, zlevel=9, tiled=True, blockxsize=512, blockysize=512, sparse_ok=True) as d:
    for r in range(0, 14000, 512):
        d.write(np.asarray(ids[r:r + 512]).astype("uint16"), 1, window=((r, min(r + 512, 14000)), (0, 36000)))
s = {k: np.zeros(n + 1) for k in ("w", "x", "y")}
b = {"x0": np.full(n + 1, 999.0), "x1": np.full(n + 1, -999.0), "y0": np.full(n + 1, 999.0), "y1": np.full(n + 1, -999.0)}
for f in sorted((WORK / "pop").glob("*.npy")):
    lon, lat = map(int, f.stem.split("_"))
    r, c = (80 - lat - 5) * 100, (lon + 180) * 100
    if not 0 <= r < 14000:
        continue
    i = np.asarray(ids[r:r + 500, c:c + 500])
    if not i.any():
        continue
    p = np.load(f)[0] + 1e-6  # places without people still get a centre
    Y, X = np.meshgrid(lat + 5 - (np.arange(500) + 0.5) * 0.01, lon + (np.arange(500) + 0.5) * 0.01, indexing="ij")
    for k, v in (("w", p), ("x", p * X), ("y", p * Y)):
        s[k] += np.bincount(i.ravel(), v.ravel(), n + 1)
    for k, g, V in (("x0", np.minimum, X), ("x1", np.maximum, X), ("y0", np.minimum, Y), ("y1", np.maximum, Y)):
        g.at(b[k], i.ravel(), V.ravel())
o = rows.rename(columns={"adm2_src": "adm2_pcode", "adm1_src": "adm1_pcode"})[["iso_3", "adm0_name", "adm1_pcode", "adm1_name", "adm2_pcode", "adm2_name"]].copy()
with np.errstate(divide="ignore", invalid="ignore"):
    o["lon"], o["lat"] = (s["x"] / s["w"])[1:].round(3), (s["y"] / s["w"])[1:].round(3)
for k, v in b.items():
    o[k] = np.where(np.abs(v[1:]) > 900, np.nan, v[1:]).round(2)
t = "../radar-blind/out/districts_pcode.csv"
if Path(t).exists():
    h = pd.read_csv(t).set_index("adm2_pcode")
    for k in ("people", "people_flood_prone", "hidden_where_people_live", "hidden_in_flood_zone"):
        o[k] = h[k].reindex(o.adm2_pcode).values
o["adm2_name"] = o.adm2_name.fillna(o.adm1_name)
o.to_csv("data/districts.csv", index=False)
print(n, "districts", o.lon.isna().sum(), "without a cell", Path("data/districts.tif").stat().st_size // 1000, "kB")
