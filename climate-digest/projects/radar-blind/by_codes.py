"""The same three shares on the UN common operational boundaries, keyed by P-code.

python3 by_codes.py WORK adm2_polygons.parquet   (fieldmaps.io, edge-matched, humanitarian)  -> out/districts_pcode.csv
Run combine.py first: it leaves band_*.npz in WORK.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.parquet as pq
import shapely
from rasterio.features import rasterize
from rasterio.transform import from_origin

WORK = Path(sys.argv[1])
LAT0, LAT1, S, W, BAND, H = -60, 80, 0.01, 36000, 10, 1000
f = pq.ParquetFile(sys.argv[2])
cols = ["adm2_src", "adm2_name", "adm1_src", "adm1_name", "adm0_name", "iso_3", "src_lvl", "src_date"]
done = WORK / "pcode_rows.pkl"  # written when all areas are drawn
ids = np.lib.format.open_memmap(WORK / "pcode_ids.npy", "r+" if done.exists() else "w+", "int32", ((LAT1 - LAT0) * 100, W))
rows = []
for b in [] if done.exists() else f.iter_batches(400, columns=[*cols, "src_grp", "geometry"]):
    b = b.filter(pc.equal(b["src_grp"], "COD"))
    if not b.num_rows:
        continue
    t = b.select(cols).to_pandas()
    for g, (_, r) in zip(shapely.from_wkb(b["geometry"].to_numpy(zero_copy_only=False)), t.iterrows()):
        rows.append(r)
        k = len(rows)
        for p in shapely.get_parts(g):  # part by part keeps the window small, also across the date line
            x0, y0, x1, y1 = p.bounds
            c0, c1 = max(0, int((x0 + 180) / S)), min(W, int((x1 + 180) / S) + 1)
            r0, r1 = max(0, int((LAT1 - y1) / S)), min(ids.shape[0], int((LAT1 - y0) / S) + 1)
            if r1 <= r0 or c1 <= c0:
                continue
            m = rasterize([(p, 1)], (r1 - r0, c1 - c0), transform=from_origin(-180 + c0 * S, LAT1 - r0 * S, S, S), dtype="uint8")
            w = ids[r0:r1, c0:c1]
            w[m > 0] = k
if not done.exists():
    pd.DataFrame(rows).reset_index(drop=True).to_pickle(done)
rows = pd.read_pickle(done)
rows["adm2_src"] = rows.adm2_src.fillna(rows.iso_3 + "-" + (rows.index + 1).astype(str))  # a few areas have no code of their own
assert rows.adm2_src.is_unique
print(len(rows), "areas drawn", flush=True)
n = len(rows)
tot = {k: np.zeros(n + 1) for k in ("pop", "pop_seen", "pop_blind", "flood", "flood_seen", "flood_blind", "km2_seen", "km2_blind")}
for top in range(LAT1, LAT0, -BAND):
    z = np.load(WORK / f"band_{top}.npz")
    seen = z["seen"]
    has = seen > 0
    blind = np.where(has, 1 - z["free"] / np.maximum(seen, 1), 0).astype("float32")
    people = np.zeros((2, H, W), "float32")
    for x in range(-180, 180, 5):
        for k in range(2):
            q = WORK / "pop" / f"{x}_{top - 5 * (k + 1)}.npy"
            if q.exists():
                people[:, k * 500:(k + 1) * 500, (x + 180) * 100:(x + 185) * 100] = np.load(q)
    r = (LAT1 - top) * 100
    i = np.asarray(ids[r:r + H]).ravel()
    km2 = np.repeat(((1.11319**2) * np.cos(np.radians(top - (np.arange(H) + 0.5) * S)))[:, None], W, 1).astype("float32")
    for name, v in (("pop", people[0]), ("pop_seen", people[0] * has), ("pop_blind", people[0] * blind), ("flood", people[1]), ("flood_seen", people[1] * has), ("flood_blind", people[1] * blind), ("km2_seen", km2 * has), ("km2_blind", km2 * blind)):
        tot[name] += np.bincount(i, v.ravel(), n + 1)
    print(top, flush=True)
d = pd.DataFrame({k: v[1:] for k, v in tot.items()})
o = rows.rename(columns={"adm2_src": "adm2_pcode", "adm1_src": "adm1_pcode", "src_lvl": "level_in_source", "src_date": "boundaries_dated"})
o["people"], o["people_flood_prone"] = d["pop"].round().astype(int), d.flood.round().astype(int)
o["hidden_where_people_live"] = (d.pop_blind / d.pop_seen).where(d.pop_seen >= 0.5 * d["pop"]).round(3)
o["hidden_in_flood_zone"] = (d.flood_blind / d.flood_seen).where((d.flood_seen >= 0.5 * d.flood) & (d.flood >= 100)).round(3)
o["hidden_ground"] = (d.km2_blind / d.km2_seen).where(d.km2_seen > 0).round(3)
o["people_covered"] = (d.pop_seen / d["pop"]).where(d["pop"] > 0).round(3)
o.sort_values(["iso_3", "adm2_pcode"]).to_csv("out/districts_pcode.csv", index=False)
print(len(o), "areas,", o.iso_3.nunique(), "countries,", o.hidden_where_people_live.notna().sum(), "with a value")
