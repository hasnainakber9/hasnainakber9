"""Exploratory: the official Copernicus map on the questions of the Punjab test. Same outcome and measures as ../flood-first-look/analyse.py.
python3 punjab_official.py -> data/gfm/PK2025_until_*.csv, out/punjab_official.csv"""
import types

import geopandas as gpd
import gfm
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

P = "../flood-first-look/data/"
g = gpd.read_file(P + "councils.geojson")
D, rng = pd.Timedelta(days=1), np.random.default_rng(1)


def signal(rnd, name, first, last):
    x = g[g["round"] == rnd].rename(columns={"uid": "area_id"})[["area_id", "geometry"]].to_crs(4326)
    x["area_id"] = x.area_id.astype(str)
    gfm.areas = pd.DataFrame({"event": name, "area": x.area_id})
    gfm.one(types.SimpleNamespace(event=name, title=name, begin=first, end=str((pd.Timestamp(last) + D - 13 * D).date())), x)
    return pd.read_csv(f"data/gfm/{name}.csv", dtype={"area": str}).set_index("area")


rows = []
for rnd, name, first, last in [(7, f"PK2025_until_{d:%m%d}", "2025-08-25", str(d.date())) for d in pd.to_datetime(["2025-08-31", "2025-09-03", "2025-09-06", "2025-09-10", "2025-09-15", "2025-09-20"])] + [(6, "PK2024_until_0831", "2024-07-01", "2024-08-31")]:
    s = signal(rnd, name, first, last)
    d = g[g["round"] == rnd].drop(columns="geometry").copy()
    d["map"] = s.gfm_share.reindex(d.uid.astype(str)).fillna(0).to_numpy()
    d["rate"] = d.damaged / d.houses
    k = 0.2 * len(d)
    t = d.groupby("map").damaged.agg(["sum", "size"]).sort_index(ascending=False)
    found = float((t["sum"] * ((k - (t["size"].cumsum() - t["size"])) / t["size"]).clip(0, 1)).sum() / d.damaged.sum())
    teh = [x for _, x in d.groupby("tehsil")]
    b = [spearmanr(*pd.concat([teh[i] for i in rng.integers(0, len(teh), len(teh))])[["map", "rate"]].to_numpy().T).statistic for _ in range(1000)]
    r = d.groupby("district")[["map", "rate"]].rank(pct=True)
    big = d.groupby("district").district.transform("size") >= 5
    rows.append(dict(event=name, maps=int(s.images.iloc[0]), agreement=spearmanr(d["map"], d.rate).statistic, low=np.nanpercentile(b, 2.5), high=np.nanpercentile(b, 97.5), within_districts=spearmanr(r["map"][big], r.rate[big]).statistic, found_first_fifth=found))
t = pd.DataFrame(rows)
t.to_csv("out/punjab_official.csv", index=False)
print(t.round(2).to_string())
