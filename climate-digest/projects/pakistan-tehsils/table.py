"""One row per tehsil. python3 table.py WORK BLIND   (WORK from areas.py and yearly_water.py, BLIND from ../radar-blind)

-> data/tehsils.csv, data/districts.csv, WORK/cells.npz (people, flood-prone people, hidden share, wet share per year on the grid)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

WORK, BLIND = Path(sys.argv[1]), Path(sys.argv[2])
YEARS = range(2017, 2027)
ids, t = np.load(WORK / "tehsil_ids.npy"), pd.read_pickle(WORK / "tehsils.pkl")
h, w = ids.shape
R0, C0 = round((80 - 37.2) * 100), round((60.8 + 180) * 100)
pop = np.zeros((2, h, w), "float32"); seen = np.zeros((h, w), "float32"); free = seen.copy()
for top in (40, 30):
    z, r = np.load(BLIND / f"band_{top}.npz"), (80 - top) * 100
    a, b = max(R0, r), min(R0 + h, r + 1000)
    for k, m in (("seen", seen), ("free", free)):
        m[a - R0:b - R0] = z[k][a - r:b - r, C0:C0 + w]
for lon in range(60, 80, 5):
    for lat in range(20, 40, 5):
        q = np.load(BLIND / "pop" / f"{lon}_{lat}.npy"); r, c = (80 - lat - 5) * 100 - R0, (lon + 180) * 100 - C0
        a, b, d, e = max(r, 0), min(r + 500, h), max(c, 0), min(c + 500, w)
        if a < b and d < e: pop[:, a:b, d:e] = q[:, a - r:b - r, d - c:e - c]
has = seen > 0
hidden = np.where(has, 1 - free / np.maximum(seen, 1), 0)
n = len(t)
S = lambda v, i=ids, n=n: np.bincount(i.ravel(), np.asarray(v, float).ravel(), n + 1)[1:]
wet = {}
for y in YEARS:
    z = np.load(WORK / f"water_{y}.npz"); wet[y] = (z["wet"], z["dry"])
np.savez_compressed(WORK / "cells.npz", pop=pop[0], prone=pop[1], hidden=hidden.astype("float32"), has=has, **{f"w{y}": a for y, (a, b) in wet.items()}, **{f"d{y}": b for y, (a, b) in wet.items()})


def rows(i, n):
    s = lambda v: np.bincount(i.ravel(), np.asarray(v, float).ravel(), n + 1)[1:]
    o = pd.DataFrame({"people": s(pop[0]), "people_flood_prone": s(pop[1])})
    with np.errstate(divide="ignore", invalid="ignore"):
        o["hidden_where_people_live"] = np.where(s(pop[0] * has) > 0.5 * o.people, s(pop[0] * hidden * has) / s(pop[0] * has), np.nan)
        z = s(pop[1] * has)
        o["hidden_near_river"] = np.where((z > 0.5 * o.people_flood_prone) & (o.people_flood_prone >= 100), s(pop[1] * hidden * has) / z, np.nan)
        for y, (a, b) in wet.items():
            o[f"water_{y}"] = s(a) / s(a + b)
    return o


o = rows(ids, n)
t = pd.concat([t.drop(columns="cells"), o], axis=1)
W = [f"water_{y}" for y in YEARS]
t["water_typical"] = t[W].mean(axis=1)
t["monsoons_with_water"] = (t[W] > 0.02).sum(axis=1)
t["worst_year"] = [int(c[-4:]) for c in t[W].idxmax(axis=1)]
# The rule from PLAN.md: how much ground is hidden where people live near the river (all people if hardly anybody does).
t["hidden_used"] = t.hidden_near_river.fillna(t.hidden_where_people_live)
t["advice"] = pd.cut(t.hidden_used, [-1, 0.3, 0.6, 2], right=False, labels=["use the map", "use the map with care", "send people"]).astype(object).fillna("no radar data")
for c in ("people", "people_flood_prone"): t[c] = t[c].round().astype(int)
t.round({c: 3 for c in [*W, "water_typical", "hidden_where_people_live", "hidden_near_river", "hidden_used"]} | {"area_sqkm": 0}).to_csv("data/tehsils.csv", index=False)
print(t.groupby("adm1_name").apply(lambda q: pd.Series({"tehsils": len(q), "people m": q.people.sum() / 1e6, "flood-prone m": q.people_flood_prone.sum() / 1e6, **{a: (q.advice == a).sum() for a in ("use the map", "use the map with care", "send people")}, "typical water": np.average(q.water_typical.fillna(0), weights=q.area_sqkm)}), include_groups=False).round(3).to_string())
print(t[W].multiply(t.area_sqkm, axis=0).sum().div(t.area_sqkm.sum()).round(4).to_string())
