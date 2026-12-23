"""python3 build.py -> index.html (one file, works offline)"""
import json
import geopandas as gpd
import pandas as pd
g = gpd.read_file("../../flood-first-look/data/councils.geojson"); g = g[g["round"] == 7].merge(pd.read_csv("../../flood-benchmark/dataset/areas_abroad.csv", dtype={"area": str})[["area", "people"]].rename(columns={"area": "uid", "people": "map_people"}), on="uid"); p = g.geometry.representative_point()
fix = lambda s: s.title() if s.isupper() else s  # noqa: E731
d = [[fix(n), fix(a), round(y, 4), round(x, 4), int(q), int(h)] for n, a, x, y, q, h in zip(g.council, g.district, p.x, p.y, g.map_people, g.damaged) if q > 0]
t = open("template.html").read().replace("/*DATA*/", json.dumps(d, ensure_ascii=False)).replace("/*ENGINE*/", open("engine.js").read()); open("index.html", "w").write(t); print(len(d), "places,", len(t) // 1000, "KB")
