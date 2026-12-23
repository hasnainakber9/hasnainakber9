"""python3 build.py -> index.html (one file, works offline)"""
import json
import geopandas as gpd
import pandas as pd
g = gpd.read_file("../../flood-first-look/data/councils.geojson"); g = g[g["round"] == 7].merge(pd.read_csv("../../flood-benchmark/dataset/areas_abroad.csv", dtype={"area": str})[["area", "people"]].rename(columns={"area": "uid", "people": "map_people"}), on="uid"); p = g.geometry.representative_point()
fix = lambda s: s.title() if s.isupper() else s  # noqa: E731
D = {"punjab": [[fix(n), fix(a), round(y, 4), round(x, 4), int(q), int(h)] for n, a, x, y, q, h in zip(g.council, g.district, p.x, p.y, g.map_people, g.damaged) if q > 0]}
a = pd.read_csv("../../flood-benchmark/dataset/areas.csv.gz", dtype={"area": str}).merge(pd.read_csv("../data/points.csv", dtype={"area": str}), on="area")
a = a[a.flood == "US4665"]; D["st-louis"] = [["ZIP " + z, "", y, x, int(q), int(h)] for z, x, y, q, h in zip(a.area, a.lon, a.lat, a.people, a.homes_damaged)]
t = open("template.html").read().replace("/*DATA*/", json.dumps(D, ensure_ascii=False)).replace("/*ENGINE*/", open("engine.js").read()); open("index.html", "w").write(t); print({k: len(v) for k, v in D.items()}, len(t) // 1000, "KB")
