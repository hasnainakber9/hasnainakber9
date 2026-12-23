"""Everything the page shows, in one JSON file. Run from the project folder after analyse.py, trust.py, official.py, model.py and checks.py.

python3 page/build_data.py ZCTA.parquet MUNICIPALITIES.parquet SDN_ADMIN2.geojson
"""
import json
import sys

import geopandas as gpd
import numpy as np
import pandas as pd

sys.path.insert(0, ".")
from analyse import found, load, prepare, rho  # noqa: E402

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


def frame(values):
    x0, y0, x1, y1 = gpd.GeoSeries(values, crs=4326).total_bounds
    c = np.cos(np.radians((y0 + y1) / 2))
    k = W / max((x1 - x0) * c, (y1 - y0) / 1.15)
    return x0, y1, c, k, round((x1 - x0) * c * k), round((y1 - y0) * k)


def rows(x, values):
    x0, y1, c, k, w, h = frame(values)
    s = gpd.GeoSeries(values).simplify(TOL / k)
    return dict(w=w, h=h, areas=[[n, int(m), int(round(p)), None if not z >= 0.5 else round(100 * f, 1), None if o != o else round(100 * o, 1), path(q, x0, y1, k, c)]
                                 for n, m, p, z, f, o, q in zip(x["name"], x.homes, x["pop"], x.seen_share, x.flood_share, x.gfm_share, s)])


floods = []
for e in t.sort_values("homes", ascending=False).itertuples():
    x = d[d.event == e.event]
    row = t[t.event == e.event].iloc[0]
    floods.append(dict(id=e.event, title=e.title, state=e.state, country=e.country, type=e.type, begin=str(e.begin)[:10], days=int(e.days), homes=int(x.homes.sum()), seen=bool(e.seen), blind=r2(row.blind),
                       rho={n: r2(row.get(f"rho {m}")) for n, m in dict(radar="radar", official="official map", rain="rain", hazard="hazard map", before="damaged before", model="model").items()},
                       **rows(x, geo[e.country].reindex(x.area).values)))

# the floods in Pakistan and Sudan
P = "../flood-first-look/data/"
g = gpd.read_file(P + "councils.geojson").rename(columns={"uid": "area", "council": "name"})
z = gpd.read_file(sys.argv[3])[["adm2_srcid", "geometry"]].rename(columns={"adm2_srcid": "area"}).merge(pd.read_csv(P + "localities_sdn.csv")[["pcode", "locality"]].rename(columns={"pcode": "area", "locality": "name"}), on="area")
shp = pd.concat([g[["area", "name", "geometry"]], z]).drop_duplicates("area").set_index("area")
i = pd.read_csv("data/iom_areas.csv", dtype={"area": str}).merge(pd.read_csv("data/iom_sig.csv", dtype={"area": str}), on=["event", "area"])
i = prepare(i.merge(pd.concat([pd.read_csv(f"data/gfm/{e}.csv", dtype={"area": str}).assign(event=e) for e in i.event.unique()]), on=["event", "area"], how="left"))
sd = pd.read_csv("out/sindh_districts.csv", dtype={"area": str}).assign(event="SINDH2022", days=92)
i = pd.concat([i, sd])
sg = gpd.read_file("data/sindh_districts.geojson").rename(columns={"area_id": "area"})
sg["name"] = sg["area"].str.title().replace({"Shahdad Kot": "Qambar Shahdadkot", "Tando Allah Yar": "Tando Allahyar", "Thar Parkar": "Tharparkar", "Umer Kot": "Umerkot"})
shp = pd.concat([shp, sg.set_index("area")[["name", "geometry"]]])
NAMES = {"SINDH2022": ("Sindh, monsoon floods", "Sindh", "2022-07-01", "River flood"), "PK2025": ("Punjab, monsoon floods", "Punjab", "2025-08-25", "River flood"), "PK2024": ("Khyber Pakhtunkhwa and Balochistan, monsoon floods", "KP and Balochistan", "2024-07-01", "Flash flood"), "SD2020": ("Sudan, record Nile flood", "Sudan", "2020-07-15", "River flood")}
for e, x in i.groupby("event"):
    n = NAMES[e]
    x = x.assign(name=shp.name.reindex(x.area).values)
    floods.append(dict(id=e, title=n[0], state=n[1], country="SDN" if e == "SD2020" else "PAK", type=n[3], begin=n[2], days=int(x.days.iloc[0]), homes=int(x.homes.sum()), seen=True, blind=r2(np.average(x.blind_share[x.blind_share.notna()], weights=x["pop"][x.blind_share.notna()])), early=True,
                       rho=dict(radar=r2(rho(x.flood_share, x.rate)), official=r2(rho(x.gfm_share, x.rate)), rain=r2(rho(x.rain, x.rate)), hazard=r2(rho(x.hazard_share, x.rate)), before=None, model=None), **rows(x, shp.geometry.reindex(x.area).values)))
    print(e, "median council or locality left out by the mask:", round(x.blind_share.median(), 3), "found in the first fifth, official map:", round(found(x.assign(n=x.gfm_share.fillna(0) * x["pop"]), "n"), 3))
q = d[d.event.isin(t[t.seen].event) & d.seen & d.blind_share.notna()]
u = i[i.event == "PK2025"]
early = dict(pk_wet=float(u.gfm_flood.sum() / u.gfm_seen.sum()), homes_blind=float(q[q.blind_share > 0.5].homes.sum() / q.homes.sum()), pk_blind=float(np.average(u.blind_share[u.blind_share.notna()], weights=u["pop"][u.blind_share.notna()])), pk_found=found(u.assign(n=u.gfm_share.fillna(0) * u["pop"]), "n"))
json.dump(early, open("page/early.json", "w"))
summary = pd.concat([pd.read_csv("out/summary.csv"), pd.read_csv("out/official.csv"), pd.read_csv("out/model.csv").rename(columns={"test": "where"})])
json.dump(dict(floods=floods, summary=summary.round(3).replace({np.nan: None}).to_dict("records")), open("page/data.json", "w"), separators=(",", ":"), ensure_ascii=False)
print(len(floods), "floods", sum(len(f["areas"]) for f in floods), "areas")
