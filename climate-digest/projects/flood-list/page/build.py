"""One page from one run. python3 page/build.py test/PRY_2026-12-08_2026-12-22 page/paraguay.json page/paraguay.html"""
import base64
import io
import json
import sys

import numpy as np
import pandas as pd
from PIL import Image

stem, words, out = sys.argv[1:4]
z = np.load(stem + ".npz")
t = pd.read_csv(stem + ".csv")
m = json.load(open(stem + ".json"))
D = pd.read_csv("data/districts.csv")
ids, grid = z["ids"], z["grid"]
D = D.reset_index().rename(columns={"index": "row"}).set_index("adm2_pcode")
t["row"] = D.row.reindex(t.adm2_pcode).values + 1
lut = np.zeros(ids.max() + 1, int)
lut[t.row.astype(int)] = np.arange(1, len(t) + 1)
i = lut[ids]
edge = np.zeros(i.shape, bool)
edge[:, 1:] |= i[:, 1:] != i[:, :-1]
edge[1:] |= i[1:] != i[:-1]
b = io.BytesIO()
Image.fromarray(np.dstack([i >> 8, i & 255, np.where(grid == 255, 127, np.minimum(grid, 100)) + 128 * edge]).astype("uint8")).save(b, "PNG", optimize=True)
cap = lambda s: " ".join(w if w in ("DE", "DEL", "LA", "LAS", "LOS", "Y") and k and False else (w.capitalize() if w not in ("DE", "DEL", "LA", "LAS", "LOS", "Y") or not k else w.lower()) for k, w in enumerate(str(s).split()))  # noqa: E731
name = lambda s: cap(s) if str(s).isupper() else s  # noqa: E731
f = lambda s, k: [None if x != x else round(float(x), k) for x in s]  # noqa: E731
data = dict(img="data:image/png;base64," + base64.b64encode(b.getvalue()).decode(), w=i.shape[1], h=i.shape[0], box=m["box"], n=[name(x) for x in t.adm2_name], d=[name(x) for x in t.adm1_name], p=[int(x) for x in t.people], fp=[int(x) for x in t.people_flood_prone], s=f(100 * t.flooded_share, 1), hid=f(100 * t.hidden_where_people_live, 0), rain=f(t.rain_3_days_mm, 0), l=t.list.tolist())
W = json.load(open(words))
W["fill"] = {**W.get("fill", {}), "maps": str(m["maps"]), "n1": str(int((t.list == 1).sum())), "n2": str(int((t.list == 2).sum()))}
html = open("page/template.html").read().replace("{{TITLE}}", W["en"]["tab"]).replace("{{DESC}}", W["en"]["desc"]).replace("{{WORDS}}", json.dumps(W, ensure_ascii=False).replace("</", "<\\/")).replace("{{DATA}}", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
open(out, "w").write(html)
print(out, f"{len(html) / 1e6:.2f} MB", i.shape)
