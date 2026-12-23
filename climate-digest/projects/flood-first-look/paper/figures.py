"""Figures and extra tests for the paper. Run from the project folder: python3 paper/figures.py"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, ".")
import analyse as a  # noqa: E402

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.spines.top": False, "axes.spines.right": False})
g = a.load(7)
g["radar_people"] = g.flood_share * g.population
first = -pd.to_datetime(g.first_visit).astype("int64")

# Figure 1: two maps
geo = gpd.read_file("data/councils.geojson")[["uid", "geometry"]].merge(g, on="uid").to_crs(32642)
fig, ax = plt.subplots(1, 2, figsize=(6.6, 4.3))
for x, col, title, c in ((ax[0], "flood_share", "Share of land under new water (radar)", "#0a5f94"), (ax[1], "damage", "Share of houses reported damaged (villages)", "#a50f5a")):
    m = LinearSegmentedColormap.from_list("m", ["#f4f4ee", c])
    geo.plot(column=col, cmap=m, vmin=0, vmax=0.6, ax=x, edgecolor="#8a979d", linewidth=0.25)
    geo.dissolve("district").boundary.plot(ax=x, color="#33444d", linewidth=0.5)
    x.set_axis_off()
    x.set_title(title, fontsize=8.5)
    s = plt.cm.ScalarMappable(cmap=m, norm=plt.Normalize(0, 60))
    b = fig.colorbar(s, ax=x, orientation="horizontal", fraction=0.035, pad=0.02, ticks=[0, 20, 40, 60])
    b.ax.set_xticklabels(["0%", "20%", "40%", "60%+"])
    b.outline.set_linewidth(0.4)
OFF = {"Bhakkar": (-32, 4), "Leiah": (30, 0), "Dera Ghazi Khan": (-44, -22), "Rajanpur": (-34, 18), "Jhang": (30, -6), "Chiniot": (12, -22), "Muzaffargarh": (34, -22)}
for d, q in geo.dissolve("district").representative_point().items():
    ax[0].annotate({"Leiah": "Layyah"}.get(d, d), (q.x, q.y), xytext=OFF[d], textcoords="offset points", fontsize=7, ha="center")
fig.tight_layout()
fig.savefig("paper/fig1.png", dpi=300)

# Figure 2: damaged houses found as teams work down each list
fr = np.linspace(0.02, 1, 50)
fig, x = plt.subplots(figsize=(5.2, 3.3))
for name, s, st in (("Best possible", g.damaged, dict(color="#8b9aa0", ls=":", lw=1.4)), ("Radar", g.flood_share, dict(color="#0a5f94", lw=2.4)), ("Population", g.population, dict(color="#b5651d", lw=1.4, ls="--")),
                    ("Flood-hazard map", g.hazard_share, dict(color="#5b7f3a", lw=1.4, ls="-.")), ("Order of first visits", first, dict(color="#13242e", lw=1.4, ls=(0, (1, 1))))):
    x.plot(100 * np.r_[0, fr], 100 * np.r_[0, [a.capture(g, s, f) for f in fr]], label=name, **st)
x.axvline(20, color="#aab4b8", lw=0.8)
x.annotate("first 20%", (20, 3), xytext=(3, 0), textcoords="offset points", fontsize=7.5, color="#56666e")
x.set(xlabel="Councils visited, in list order (%)", ylabel="Damaged houses found (%)", xlim=(0, 100), ylim=(0, 100))
x.legend(frameon=False, fontsize=8, loc="lower right")
fig.tight_layout()
fig.savefig("paper/fig2.png", dpi=300)

# Is radar better than the best list known before the flood? Paired resampling of tehsils
rng = np.random.default_rng(1)
k = [i.to_numpy() for i in g.groupby(["district", "tehsil"]).groups.values()]
out = {}
for c in ("near_river", "hazard_share", "population", "low_ground"):
    d, e = [], []
    for _ in range(4000):
        j = np.concatenate([k[i] for i in rng.integers(0, len(k), len(k))])
        q = g.iloc[j]
        d.append(a.rho(q.flood_share, q.damage) - a.rho(q[c], q.damage))
        e.append(a.capture(q, q.flood_share) - a.capture(q, q[c]))
    out[c] = {"rank_gap": round(a.rho(g.flood_share, g.damage) - a.rho(g[c], g.damage), 2), "rank_ci": np.percentile(d, [2.5, 97.5]).round(2).tolist(),
              "top20_gap": round(a.capture(g, g.flood_share) - a.capture(g, g[c]), 2), "top20_ci": np.percentile(e, [2.5, 97.5]).round(2).tolist()}
cap = []
for _ in range(4000):
    q = g.iloc[np.concatenate([k[i] for i in rng.integers(0, len(k), len(k))])]
    cap.append(a.capture(q, q.flood_share))
out["radar_top20_ci"] = np.percentile(cap, [2.5, 97.5]).round(2).tolist()
for v in (5, 10, 20):
    q = g[g.villages >= v]
    out[f"councils_with_{v}+_villages"] = {"n": len(q), "spearman": round(a.rho(q.flood_share, q.damage), 2), "top20": round(a.capture(q, q.flood_share), 2)}
if Path("data/sensitivity_7.csv").exists():
    for n, q in pd.read_csv("data/sensitivity_7.csv").groupby("setting"):
        m = g.merge(q[["uid", "flood_share"]], on="uid", suffixes=("", "_s"))
        s = m.flood_share_s.fillna(0)
        out[f"thresholds: {n}"] = {"spearman": round(a.rho(s, m.damage), 2), "top20": round(a.capture(m, s), 2)}
json.dump(out, open("out/extra_tests_7.json", "w"), indent=1)
print(json.dumps(out, indent=1))
