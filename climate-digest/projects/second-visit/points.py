"""Middle point of every area. python3 points.py ZCTA.parquet MUNICIPALITIES.parquet -> data/points.csv"""
import sys
import geopandas as gpd
import pandas as pd
a = pd.read_csv("../flood-benchmark/dataset/areas.csv.gz", dtype={"area": str}).area.unique()
out = []
for f in sys.argv[1:3]:
    g = gpd.read_parquet(f); print(f, list(g.columns)[:8], g.crs)
    k = max((c for c in g.columns if c != "geometry"), key=lambda c: g[c].astype(str).isin(a).sum())
    g = g[g[k].astype(str).isin(a)]; p = g.geometry.to_crs(4326).representative_point()
    out.append(pd.DataFrame({"area": g[k].astype(str).values, "lon": p.x.round(4).values, "lat": p.y.round(4).values}))
o = pd.concat(out).drop_duplicates("area"); o.to_csv("data/points.csv", index=False); print(len(o), "of", len(a))
