"""Everything the page shows, in one JSON file. Run from the project folder after analyse.py, official.py and model.py.

python3 page/build_data.py ZCTA.parquet MUNICIPALITIES.parquet
"""
import json
import sys

import geopandas as gpd
import numpy as np
import pandas as pd

sys.path.insert(0, ".")
from analyse import load  # noqa: E402

W, TOL = 560, 1.3
r2 = lambda v: None if v is None or pd.isna(v) else round(float(v), 2)  # noqa: E731


def path(geom, x0, y1, k, c):
    out = []
    parts = sorted(getattr(geom, "geoms", [geom]), key=lambda p: -p.area)
    for i, p in enumerate(parts[:6]):
        q = [(round((x - x0) * c * k), round((y1 - y) * k)) for x, y in p.exterior.coords]
        q = [a for j, a in enumerate(q) if j == 0 or a != q[j - 1]]
        if len(q) < 4 and i:
            continue
        s = f"M{q[0][0]} {q[0][1]}l"
        s += "".join(("" if j == 0 or dx < 0 else " ") + f"{dx}" + ("" if dy < 0 else " ") + f"{dy}" for j, (dx, dy) in enumerate((b[0] - a[0], b[1] - a[1]) for a, b in zip(q, q[1:])))
        out.append(s + "z")
    return "".join(out)


ev, d = load()
t = pd.read_csv("out/events.csv").merge(pd.read_csv("out/official_events.csv")[["event", "rho official map", "found official map", "blind", "homes in blind areas"]], on="event", how="left")
t = t.merge(pd.read_csv("out/model_events.csv")[["event", "rho model", "found model"]], on="event", how="left")
gfm = pd.concat([pd.read_csv(f"data/gfm/{e}.csv", dtype={"area": str}).assign(event=e) for e in ev.event])
d = d.merge(gfm[["event", "area", "gfm_share", "blind_share"]], on=["event", "area"], how="left")
geo = {"USA": gpd.read_parquet(sys.argv[1]).set_index("area").geometry, "BRA": gpd.read_parquet(sys.argv[2]).set_index("area").geometry}
floods = []
for e in t.sort_values("homes", ascending=False).itertuples():
    x = d[d.event == e.event]
    g = geo[e.country].reindex(x.area)
    # leave far-away islands and the like out of the frame
    x0, y0, x1, y1 = gpd.GeoSeries(g.values, crs=4326).total_bounds
    c = np.cos(np.radians((y0 + y1) / 2))
    k = W / max((x1 - x0) * c, (y1 - y0) / 1.15)
    s = gpd.GeoSeries(g.values).simplify(TOL / k)
    row = t[t.event == e.event].iloc[0]
    floods.append(dict(
        id=e.event, title=e.title, state=e.state, country=e.country, type=e.type, begin=str(e.begin)[:10], days=int(e.days), homes=int(x.homes.sum()), seen=bool(e.seen),
        w=round((x1 - x0) * c * k), h=round((y1 - y0) * k), blind=r2(row.blind),
        rho={n: r2(row.get(f"rho {m}")) for n, m in dict(radar="radar", official="official map", rain="rain", hazard="hazard map", before="damaged before", model="model").items()},
        found={n: r2(row.get(f"found {m}")) for n, m in dict(radar="radar", official="official map", rain="rain", hazard="hazard map", before="damaged before", model="model", people="population", best="best possible").items()},
        areas=[[n, int(h), int(round(m)), None if not z >= 0.5 else round(100 * f, 1), None if o != o else round(100 * o, 1), path(q, x0, y1, k, c)]
               for n, h, m, z, f, o, q in zip(x["name"], x.homes, x["pop"], x.seen_share, x.flood_share, x.gfm_share, s)],
    ))
summary = pd.concat([pd.read_csv("out/summary.csv"), pd.read_csv("out/official.csv"), pd.read_csv("out/model.csv").rename(columns={"test": "where"})])
json.dump(dict(floods=floods, summary=summary.round(3).replace({np.nan: None}).to_dict("records")), open("page/data.json", "w"), separators=(",", ":"), ensure_ascii=False)
print(len(floods), "floods", sum(len(f["areas"]) for f in floods), "areas")
