"""The test in PLAN.md: would a list made before the season have found the damage? python3 test_history.py WORK -> data/test.csv"""
import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.stats import spearmanr

Z = np.load(Path(sys.argv[1]) / "cells.npz"); h, w = Z["pop"].shape; T = from_origin(60.8, 37.2, 0.01, 0.01); rng = np.random.default_rng(1)


def areas(features, years):
    i = rasterize([(f["geometry"], k + 1) for k, f in enumerate(features)], (h, w), transform=T, dtype="int32", all_touched=False)
    for k, f in enumerate(features):  # a council smaller than a cell gets every cell that it touches
        if not (i == k + 1).any(): i[rasterize([(f["geometry"], 1)], (h, w), transform=T, dtype="uint8", all_touched=True) > 0] = k + 1
    s = lambda v: np.bincount(i.ravel(), np.asarray(v, float).ravel(), len(features) + 1)[1:]
    d = pd.DataFrame({"pop": s(Z["pop"]), "prone": s(Z["prone"])})
    m = pd.DataFrame({y: s(Z[f"w{y}"]) / s(Z[f"w{y}"] + Z[f"d{y}"]) for y in years})
    d["water in an average past monsoon"], d["past monsoons with water on 2% or more"], d["share of people on flood-prone land"] = m.mean(axis=1), (m > 0.02).sum(axis=1), d.prone / d["pop"]
    return d


def score(d, name):
    out = []
    for c in ("water in an average past monsoon", "past monsoons with water on 2% or more", "share of people on flood-prone land", "water in the season itself (not a forecast)"):
        q = d[[c, "damage"]].dropna(); b = [spearmanr(*q.iloc[rng.integers(0, len(q), len(q))].T.values).statistic for _ in range(2000)]
        out.append(dict(test=name, list=c, agreement=spearmanr(q[c], q.damage).statistic, low=np.nanpercentile(b, 2.5), high=np.nanpercentile(b, 97.5), areas=len(q)))
    return out


F = [f for f in json.load(open("../flood-first-look/data/councils.geojson"))["features"] if f["properties"]["round"] == 7]
d = areas(F, range(2017, 2025)); d["damage"] = [f["properties"]["damaged"] / max(1, f["properties"]["people"]) for f in F]
d["water in the season itself (not a forecast)"] = areas(F, [2025])["water in an average past monsoon"]
r = score(d, "Punjab 2025, councils")
F = json.load(open("../flood-benchmark/data/sindh_districts.geojson"))["features"]
src = open("../flood-benchmark/sindh.py").read(); P = eval(re.search(r"PDMA = (\{.*?\})\n", src, re.S).group(1))
d = areas(F, range(2017, 2022)); d["damage"] = [sum(P[f["properties"]["area_id"]][:2]) for f in F] / d["pop"]
d["water in the season itself (not a forecast)"] = areas(F, [2022])["water in an average past monsoon"]
r += score(d, "Sindh 2022, districts")
r = pd.DataFrame(r).round(3); r.to_csv("data/test.csv", index=False); print(r.to_string(index=False))
