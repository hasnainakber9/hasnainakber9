"""The test in PLAN_PARAGUAY.md. python3 flood_list.py PRY 2026-12-08 2026-12-22 --out test && python3 test_paraguay.py"""
import json

import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr

s = pd.read_csv("test/PRY_2026-12-08_2026-12-22.csv")
g = pd.read_csv("test/paraguay_reported.csv").set_index("adm2_pcode")
d = s.join(g[["reported", "families_largest_figure", "places_reported"]], on="adm2_pcode")
assert len(d) == len(g) and d.reported.notna().all()
d["families_rate"] = 1000 * d.families_largest_figure / d.people.clip(1)
d["all_flooded"] = d.flooded_share.fillna(0)
LISTS = {"satellite: share of ground flooded": "all_flooded", "rain, most in three days": "rain_3_days_mm", "population": "people", "people on flood-prone land": "people_flood_prone"}
rng = np.random.default_rng(1)


def auc(x, y):
    r = rankdata(x)
    n = y.sum()
    return (r[y == 1].sum() - n * (n + 1) / 2) / (n * (len(y) - n)) if 0 < n < len(y) else np.nan


def row(q, c):
    x, y = q[c].to_numpy(float), q.reported.to_numpy()
    b = [auc(x[i], y[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(2000))]
    top = q.sort_values(c, ascending=False).head(25)
    return dict(auc=auc(x, y), low=np.nanpercentile(b, 2.5), high=np.nanpercentile(b, 97.5), first_25=int(top.reported.sum()), agreement_families=spearmanr(x, q.families_rate).statistic, districts=len(q), reported=int(y.sum()))


out = []
for part, q in {"all districts": d, "satellite sees (under 50% hidden)": d[d.hidden_where_people_live < 0.5], "mostly hidden (50% or more)": d[d.hidden_where_people_live >= 0.5]}.items():
    for name, c in LISTS.items():
        out.append(dict(part=part, list=name, **row(q, c)))
r = pd.DataFrame(out).round(3)
r.to_csv("test/paraguay_result.csv", index=False)
print(r.to_string(index=False))
t = d.sort_values("all_flooded", ascending=False).head(25)
print(t[["adm2_name", "adm1_name", "people", "flooded_share", "hidden_where_people_live", "reported", "families_largest_figure"]].to_string(index=False))
