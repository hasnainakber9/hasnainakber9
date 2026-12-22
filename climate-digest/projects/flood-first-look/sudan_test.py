"""Score the Sudan test (PLAN.md, third event). python3 sudan_test.py [signals file] [output name]"""
import sys

import analyse as a
import numpy as np
import pandas as pd

SIG = sys.argv[1] if len(sys.argv) > 1 else "data/signals_sdn.csv"
OUT = sys.argv[2] if len(sys.argv) > 2 else "out/lists_sdn.csv"
NILE = ["Khartoum", "River Nile", "Northern", "Aj Jazirah", "White Nile", "Blue Nile", "Sennar"]
g = pd.read_csv("data/localities_sdn.csv").merge(pd.read_csv(SIG), on="pcode")
g = g[(g["pop"] > 0) & g.flood_share.notna()].reset_index(drop=True)  # no flight path in both periods: left out
g["damaged"] = g.destroyed + g.partly
g["damage"] = 1000 * g.damaged / g["pop"]
g["population"], g["low_ground"], g["near_river"] = g["pop"], -g.hand_m, -g.river_km
nile = g.state.isin(NILE).to_numpy()
states = [i.to_numpy() for i in g.groupby("state").groups.values()]
rng = np.random.default_rng(3)
rows = []
for c, name in (("flood_share", "Radar: flooded land (primary)"), ("flood_people", "Radar: people near water"), ("population", "Population"), ("hazard_share", "Flood-hazard map"),
                ("low_ground", "Low ground"), ("near_river", "Close to a large river")):
    x, y = g[c].to_numpy(), g.damage.to_numpy()
    b = [a.rho(x[j], y[j]) for j in (np.concatenate([states[i] for i in rng.integers(0, len(states), len(states))]) for _ in range(4000))]
    lo, hi = np.percentile(b, [2.5, 97.5])
    w = [(a.rho(q[c], q.damage), len(q)) for _, q in g.groupby("state") if len(q) >= 7 and q.damage.nunique() > 1 and q[c].nunique() > 1]
    rows.append({"list": name, "spearman": a.rho(x, y), "lo": lo, "hi": hi, "within_states": np.average([r for r, _ in w], weights=[n for _, n in w]), "top20_damaged": a.capture(g, x),
                 "nile_states": a.rho(x[nile], y[nile]), "other_states": a.rho(x[~nile], y[~nile])})
t = pd.DataFrame(rows).round(3)
t.to_csv(OUT, index=False)
print(len(g), "localities,", int(g.damaged.sum()), "houses;", int((g.damaged > 0).sum()), "localities hit;", nile.sum(), "in Nile states; best possible", round(a.capture(g, g.damaged), 2))
print(t.round(2).to_string(index=False))
