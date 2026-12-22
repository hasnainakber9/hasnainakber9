"""Does the Punjab result survive reading the radar at 100 m instead of 30 m? Run before any new flood was looked at."""
import json, time
import geopandas as gpd, pandas as pd
from signals import init, run, shares
P = "../flood-first-look/"
init()
g = gpd.read_file(P + "data/councils.geojson"); g = g[g["round"] == 7].reset_index(drop=True)
t = time.time()
s = shares(run([(r.uid, r.geometry.simplify(0.001).__geo_interface__) for r in g.itertuples()], ("2025-06-01", "2025-08-16"), ("2025-08-25", "2025-09-21"), "PAK"))
s.to_csv("data/punjab_100m.csv", index=False)
old = pd.read_csv(P + "data/signals_7.csv")
m = g.drop(columns="geometry").merge(s, on="uid").merge(old[["uid", "flood_share"]], on="uid", suffixes=("", "_30m"))
print(len(m), "councils in", round(time.time() - t), "s"); print(m.columns.tolist())
print("100 m vs 30 m:", round(m.flood_share.corr(m.flood_share_30m, method="spearman"), 3))
