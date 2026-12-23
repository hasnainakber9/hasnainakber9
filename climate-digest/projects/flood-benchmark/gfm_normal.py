"""The official map in the same days of the one and two years before each flood. Amendment 3 in PLAN.md.

python3 gfm_normal.py ZCTA.parquet MUNICIPALITIES.parquet SDN_ADMIN2.geojson PART   -> data/gfm_before/<event>_<years back>.csv   (PART 0, 1 or 2)
"""
import sys
import types
from pathlib import Path

import geopandas as gpd
import gfm
import pandas as pd

gfm.OUT = Path("data/gfm_before")
gfm.OUT.mkdir(parents=True, exist_ok=True)
items = gfm.items
gfm.items = lambda *a: [i | {"mask": None} for i in items(*a)]  # the mask is known already
D = pd.Timedelta(days=1)
events, gfm.areas = pd.read_csv("data/events.csv"), pd.read_csv("data/areas.csv", dtype={"area": str})
geo = {c: gpd.read_parquet(f).rename(columns={"area": "area_id"}) for c, f in (("USA", sys.argv[1]), ("BRA", sys.argv[2]))}
work = [(e.event, e.title, e.begin, e.end, geo[e.country]) for e in events[events.keep].sort_values("areas").itertuples()]
P = "../flood-first-look/data/"
g = gpd.read_file(P + "councils.geojson").rename(columns={"uid": "area_id"})
s = gpd.read_file(sys.argv[3])[["adm2_srcid", "geometry"]].rename(columns={"adm2_srcid": "area_id"})
s = s[s.area_id.isin(pd.read_csv(P + "localities_sdn.csv").pcode)]
q = gpd.read_file("data/sindh_districts.geojson")
q = q.rename(columns={next(c for c in ("area", "district", "name") if c in q.columns): "area_id"})
for ev, x, a, b in (("PK2025", g[g["round"] == 7], "2025-08-25", "2025-09-21"), ("PK2024", g[g["round"] == 6], "2024-07-01", "2024-09-01"), ("SD2020", s, "2020-07-15", "2020-10-16"), ("SINDH2022", q, "2022-07-01", "2022-10-01")):
    x = x[["area_id", "geometry"]].assign(area_id=lambda t: t.area_id.astype(str)).to_crs(4326)
    gfm.areas = pd.concat([gfm.areas, pd.DataFrame({"event": ev, "area": x.area_id})])
    work.insert(0, (ev, ev, a, str((pd.Timestamp(b) - 13 * D).date()), x))  # gfm.one adds 13 days
back = lambda d, k: str((pd.Timestamp(d) - pd.DateOffset(years=k)).date())  # noqa: E731
for i, (ev, title, a, b, x) in enumerate(work):
    if i % 3 != int(sys.argv[4]):
        continue
    for k in (1, 2):
        name = f"{ev}_{k}"
        if pd.Timestamp(back(a, k)) < pd.Timestamp("2015-01-01"):
            continue
        gfm.areas = pd.concat([gfm.areas, gfm.areas[gfm.areas.event == ev].assign(event=name)])
        try:
            gfm.one(types.SimpleNamespace(event=name, title=title, begin=back(a, k), end=back(b, k)), x)
        except Exception as err:  # noqa: BLE001
            print("failed", name, repr(err)[:200], flush=True)
