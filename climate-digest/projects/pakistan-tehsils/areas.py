"""Draw the 578 tehsils on a 0.01 degree grid. python3 areas.py WORK pak_admin4.geojson -> WORK/tehsil_ids.npy, WORK/tehsils.pkl"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from rasterio.features import rasterize
from rasterio.transform import from_origin

WORK = Path(sys.argv[1]); WORK.mkdir(exist_ok=True)
F = json.load(open(sys.argv[2]))["features"]
W, S = [60.8, 23.6, 77.9, 37.2], 0.01
h, w = round((W[3] - W[1]) / S), round((W[2] - W[0]) / S)
ids = rasterize([(x["geometry"], i + 1) for i, x in enumerate(F)], (h, w), transform=from_origin(W[0], W[3], S, S), dtype="int32")
k = ["adm1_name", "adm2_name", "adm3_name", "adm3_pcode", "adm3_srcid", "adm4_name", "adm4_pcode", "adm4_srcid", "area_sqkm"]
t = pd.DataFrame([{c: x["properties"][c] for c in k} for x in F])
t["cells"] = np.bincount(ids.ravel(), minlength=len(F) + 1)[1:]
np.save(WORK / "tehsil_ids.npy", ids); t.to_pickle(WORK / "tehsils.pkl")
print(len(t), "tehsils,", (t.cells == 0).sum(), "without a cell"); print(t.groupby("adm1_name").agg(tehsils=("cells", "size"), districts=("adm3_name", "nunique")))
