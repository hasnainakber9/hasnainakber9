"""python3 build.py -> index.html (one file)"""
import json
import pandas as pd
d = pd.read_csv("../out/places.csv", keep_default_na=False, na_values=[""]); r = json.load(open("../out/result.json")); x = json.load(open("../out/extra.json"))
k = {"shown": 0, "seen, no flood": 1, "hidden": 2, "no image": 3}; none = lambda v, n: None if v != v else round(v, n)  # noqa: E731
P = [[q.cc, q.place, round(q.lat, 2), round(q.lon, 2), k[q.why], q.d0[:10], none(q.km2_flood, 1), none(q.hidden, 2), q.deaths + 2 * q.houses + 4 * q.displaced + 8 * q.affected] for q in d.itertuples()]
t = json.load(open("land.topo.json")); s, o = t["transform"]["scale"], t["transform"]["translate"]; A = []
for a in t["arcs"]:
    X = Y = 0; L = []
    for dx, dy in a: X += dx; Y += dy; L.append((round(X * s[0] + o[0], 1), round(Y * s[1] + o[1], 1)))
    A.append(L)
ring = lambda q: [p for i in q for p in (A[i] if i >= 0 else A[~i][::-1])]  # noqa: E731
land = [ring(q) for g in t["objects"]["land"]["geometries"] for poly in (g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]) for q in poly]; land = [q for q in land if max(p[1] for p in q) > -57]  # no Antarctica
for q in land:  # shapes that cross the date line go on beyond 180 degrees
    s = 0
    for i in range(1, len(q)):
        lo = q[i][0] + s
        if abs(lo - q[i - 1][0]) > 180: s += 360 if lo < q[i - 1][0] else -360; lo = q[i][0] + s
        q[i] = (round(lo, 1), q[i][1])
h = r["splits"]["hidden ground"]; b = x["best case: under 30% hidden and an image"]
bars = [["Under 30% hidden, and an image exists", b["flood"], b["control"]]] + [[n, h[c]["flood"], h[c]["control"]] for n, c in (("Under 30% of the ground hidden", "under 30%"), ("30 to 60% hidden", "30 to 60%"), ("60% or more hidden", "60% or more"))]
w = r["why"]; assert [round(w[q]) for q in k] == [6, 21, 56, 17] and r["rows"] == 7302 and (r["main"]["flood"], r["main"]["control"], r["main"]["diff"], r["main"]["lo"], r["main"]["hi"]) == (6.0, 2.2, 3.8, 3.1, 4.6)  # the numbers in the text
t = open("template.html").read().replace("/*DATA*/", json.dumps({"places": P, "land": land, "bars": bars}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")); open("index.html", "w").write(t); print(len(P), "places", len(t) // 1000, "KB", bars)
