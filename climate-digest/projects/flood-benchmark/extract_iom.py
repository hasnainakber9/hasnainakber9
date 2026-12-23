"""The same signals at 100 m for the three floods tested before (Punjab 2025, KP and Balochistan 2024, Sudan 2020), as test floods for the model.

python3 extract_iom.py SDN_ADMIN2.geojson -> data/iom_areas.csv, data/iom_sig.csv
"""
import sys

import geopandas as gpd
import pandas as pd
from extract import iso, rain_and_passes, tiles
from signals import init, run, shares

P = "../flood-first-look/data/"
init()
g = gpd.read_file(P + "councils.geojson")
s = pd.read_csv(P + "localities_sdn.csv")
geo = gpd.read_file(sys.argv[1])[["adm2_srcid", "geometry"]].rename(columns={"adm2_srcid": "pcode"}).merge(s, on="pcode")
SETS = {
    "PK2025": (g[g["round"] == 7].assign(homes=lambda x: x.damaged), "uid", "PAK", ("2025-06-01", "2025-08-16"), ("2025-08-25", "2025-09-21")),
    "PK2024": (g[g["round"] == 6].assign(homes=lambda x: x.damaged), "uid", "PAK", ("2024-04-01", "2024-06-21"), ("2024-07-01", "2024-09-01")),
    "SD2020": (geo.assign(homes=geo.destroyed + geo.partly), "pcode", "SDN", ("2020-04-01", "2020-06-16"), ("2020-07-15", "2020-10-16")),
}
A, S = [], []
for ev, (x, key, country, base, flood) in SETS.items():
    x = x.rename(columns={key: "area_id"}).reset_index(drop=True)
    x["area_id"] = x.area_id.astype(str)
    jobs = [(r.area_id, t.__geo_interface__) for r in x.itertuples() for t in tiles(r.geometry.simplify(0.001).buffer(0))]
    q = shares(run(jobs, base, flood, country, workers=24))
    r = rain_and_passes(x, pd.Timestamp(flood[0]), pd.Timestamp(flood[1]) - pd.Timedelta(days=13))
    S.append(q.merge(r, on="uid", how="left").rename(columns={"uid": "area"}).assign(event=ev))
    A.append(x.rename(columns={"area_id": "area"})[["area", "homes"] + (["houses"] if "houses" in x else [])].assign(event=ev, country=country, days=(pd.Timestamp(flood[1]) - pd.Timestamp(flood[0])).days))
    print(ev, len(x), "areas", len(jobs), "tiles", iso(pd.Timestamp(flood[0])), "seen", round((S[-1].seen_share >= 0.5).mean(), 2), "failed", int(q.get("failed", pd.Series([0])).fillna(0).sum()), flush=True)
pd.concat(A).to_csv("data/iom_areas.csv", index=False)
pd.concat(S).to_csv("data/iom_sig.csv", index=False)
