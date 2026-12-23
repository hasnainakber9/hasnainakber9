"""Pack the atlas for the page. python3 page/build_data.py WORK -> page/data.json"""
import base64
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pycountry
from PIL import Image

WORK = Path(sys.argv[1])
d = pd.read_csv("out/districts.csv").merge(pd.read_csv(WORK / "centres.csv"), on="id", how="left")
assert len(d) == len(pd.read_csv("out/districts.csv"))
SHORT = {"COD": "DR Congo", "COG": "Congo", "IRN": "Iran", "VEN": "Venezuela", "BOL": "Bolivia", "TZA": "Tanzania", "LAO": "Laos", "PRK": "North Korea", "KOR": "South Korea", "SYR": "Syria", "MDA": "Moldova", "RUS": "Russia", "VNM": "Vietnam", "TWN": "Taiwan", "PSE": "Palestine", "TUR": "Türkiye", "CIV": "Côte d'Ivoire", "BRN": "Brunei", "XKX": "Kosovo", "GBR": "United Kingdom", "USA": "United States", "CZE": "Czechia", "FSM": "Micronesia", "CPV": "Cabo Verde", "SWZ": "Eswatini"}


def cname(c):
    x = pycountry.countries.get(alpha_3=str(c))
    return SHORT.get(c) or (x.name if x else "Disputed area")


codes = sorted(d.country.astype(str).unique(), key=cname)
ci = {c: i for i, c in enumerate(codes)}
z = np.load(WORK / "grid.npz")
co, near = z["coarse"], z["near"]
people = co[0] > 50
with np.errstate(divide="ignore", invalid="ignore"):
    v = np.where(people, co[1] / co[0], co[3] / co[2])
val = np.where(np.isfinite(v) & (near > 0), np.round(100 * v), 255).clip(0, 255).astype("uint8")
lut = np.concatenate([[-1], d.country.astype(str).map(ci).to_numpy()])
cg = lut[near]
edge = np.zeros_like(people)
edge[:, :-1] |= (cg[:, 1:] != cg[:, :-1]) & (cg[:, 1:] >= 0) & (cg[:, :-1] >= 0)
edge[:-1] |= (cg[1:] != cg[:-1]) & (cg[1:] >= 0) & (cg[:-1] >= 0)


def png(a):
    f = io.BytesIO()
    Image.fromarray(a).save(f, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(f.getvalue()).decode()


map_ = png(np.dstack([val, people.astype("uint8") * 1 + edge.astype("uint8") * 2 + (near > 0).astype("uint8") * 4, np.zeros_like(val)]).astype("uint8"))
ids = png(np.dstack([near >> 16, (near >> 8) & 255, near & 255]).astype("uint8"))
p = lambda s: [None if x != x else int(round(100 * x)) for x in s]  # noqa: E731
c = pd.read_csv("out/countries.csv")
c["i"] = c.country.astype(str).map(ci)
c = c.sort_values("i")
data = dict(map=map_, ids=ids, countries=[cname(x) for x in codes], cshare=p(c.hidden_where_people_live), cflood=p(c.hidden_in_flood_zone), cpop=[int(x / 1e3) for x in c["pop"]], cfp=[int(x / 1e3) for x in c.flood],
            name=d.name.fillna("").tolist(), c=d.country.astype(str).map(ci).tolist(), s=p(d.hidden_where_people_live), f=p(d.hidden_in_flood_zone), p=[int(round(x / 1e3)) for x in d["pop"]], x=d.x.round(1).tolist(), y=d.y.round(1).tolist(), w=d.w.round(1).tolist(), world=json.load(open("out/world.json")))
json.dump(data, open("page/data.json", "w"), separators=(",", ":"), ensure_ascii=False)
print(len(d), "districts,", len(codes), "countries; map", len(map_) // 1000, "kB, ids", len(ids) // 1000, "kB")
