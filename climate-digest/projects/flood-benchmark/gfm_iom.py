"""The official Copernicus flood map for the three earlier floods. python3 gfm_iom.py SDN_ADMIN2.geojson -> data/gfm/{PK2025,PK2024,SD2020}.csv"""
import sys
import types

import geopandas as gpd
import gfm
import pandas as pd

P = "../flood-first-look/data/"
g = gpd.read_file(P + "councils.geojson").rename(columns={"uid": "area_id"})
s = gpd.read_file(sys.argv[1])[["adm2_srcid", "geometry"]].rename(columns={"adm2_srcid": "area_id"})
s = s[s.area_id.isin(pd.read_csv(P + "localities_sdn.csv").pcode)]
D = pd.Timedelta(days=1)
# gfm.one adds 13 days to the end, so the end is set 13 days before the last image used in the earlier tests
for ev, x, a, b in (("PK2025", g[g["round"] == 7], "2025-08-25", "2025-09-21"), ("PK2024", g[g["round"] == 6], "2024-07-01", "2024-09-01"), ("SD2020", s, "2020-07-15", "2020-10-16")):
    x = x[["area_id", "geometry"]].assign(area_id=lambda t: t.area_id.astype(str)).to_crs(4326)
    gfm.areas = pd.DataFrame({"event": ev, "area": x.area_id})
    gfm.one(types.SimpleNamespace(event=ev, title=ev, begin=a, end=str((pd.Timestamp(b) - 13 * D).date())), x)
