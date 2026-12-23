"""Do the matched places fall in the areas that GDACS draws? 150 random floods. python3 check_places.py WORK -> out/check_places.csv"""
import json
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
from shapely.geometry import Point, shape
from shapely.ops import unary_union

W = Path(sys.argv[1]); D = pd.read_pickle(W / "rows.pkl"); Path("out").mkdir(exist_ok=True)
ev = np.random.default_rng(1).choice(D.event.unique(), 150, replace=False); rows = []
for e in ev:
    n = json.load(open(W / f"ev/{e}.json"))["episodeid"]
    try:
        q = urllib.request.Request(f"https://www.gdacs.org/gdacsapi/api/polygons/getgeometry?eventtype=FL&eventid={e}&episodeid={n}", headers={"User-Agent": "flood-list"})
        g = json.load(urllib.request.urlopen(q, timeout=90))
        a = unary_union([shape(x["geometry"]).buffer(0) for x in g["features"] if x["properties"].get("Class") in ("Poly_Affected", "Poly_Global")])
    except Exception as x:  # noqa: BLE001
        print(e, str(x)[:80]); continue
    if a.is_empty: continue
    for _, r in D[D.event == e].iterrows():
        k = np.cos(np.radians(r.lat)); d = a.distance(Point(r.lon, r.lat)) * 111 * (1 + k) / 2
        rows.append((e, r.cc, r.place, r.conf, round(d, 1)))
    time.sleep(0.3)
c = pd.DataFrame(rows, columns=["event", "country", "place", "match", "km_from_gdacs_area"]); c.to_csv("out/check_places.csv", index=False)
for n, q in (("all", c), ("name and region", c[c.match == "a"]), ("name only", c[c.match == "b"])): print(n, len(q), "places in", q.event.nunique(), "floods; inside or within 5 km", round((q.km_from_gdacs_area <= 5).mean(), 3), "within 25 km", round((q.km_from_gdacs_area <= 25).mean(), 3))
print(c[c.km_from_gdacs_area > 25].head(20).to_string())
