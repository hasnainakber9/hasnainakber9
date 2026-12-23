"""Test the flood lists against what villages reported (see PLAN.md). python3 analyse.py"""
import json
import warnings

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
RNG = np.random.default_rng(20261222)
SAT = ["flood_share", "flood_buildings", "flood_people"]
PRE = ["population", "hazard_share", "low_ground", "near_river"]
NAMES = {"flood_share": "Radar: flooded land", "flood_buildings": "Radar: buildings near water", "flood_people": "Radar: people near water",
         "population": "Population", "hazard_share": "Flood-hazard map", "low_ground": "Low ground", "near_river": "Close to a large river", "radar_people": "Radar x population (added later)"}


def load(rnd):
    g = gpd.read_file("data/councils.geojson")
    g = g[g["round"] == rnd]
    g["km2"] = g.to_crs(32642).area / 1e6
    g = g.drop(columns="geometry").merge(pd.read_csv(f"data/signals_{rnd}.csv"), on="uid")
    g["damage"], g["destroyed_share"] = g.damaged / g.houses, g.destroyed / g.houses
    g["displaced_share"] = (g.displaced / g.people).clip(upper=1)
    # WorldPop, known before the flood; IOM's headcount covers only the villages it visited, so it cannot be used here
    g["population"], g["low_ground"], g["near_river"] = g["pop"] * g.km2, -g.hand_m, -g.river_km.clip(upper=60)
    g = g.dropna(subset=["flood_share"]).reset_index(drop=True)
    missing = g[SAT + PRE].isna().sum()
    if missing.any():
        print("filled in:", missing[missing > 0].to_dict())
    for c in ("flood_buildings", "flood_people"):  # no buildings or people in the open layer: use the flooded share of the land
        g[c] = g[c].fillna(g.flood_share)
    g[PRE] = g[PRE].fillna(g[PRE].median())
    return g


def rho(a, b):
    return spearmanr(a, b).statistic


def interval(g, x, y, group="tehsil", n=4000):
    k = [i.to_numpy() for i in g.groupby(["district", group]).groups.values()]
    out = [rho(g[x].to_numpy()[j], g[y].to_numpy()[j]) for j in (np.concatenate([k[i] for i in RNG.integers(0, len(k), len(k))]) for _ in range(n))]
    return np.nanpercentile(out, [2.5, 97.5])


def capture(g, score, frac=0.2, what="damaged"):
    """Share of all damaged houses in the councils at the top of a list; ties share their places."""
    n, s = round(frac * len(g)), np.asarray(score, float)
    order = np.argsort(-s, kind="stable")
    cut = s[order[n - 1]]
    sure, tie = s > cut, s == cut
    w = np.where(sure, 1.0, np.where(tie, (n - sure.sum()) / tie.sum(), 0.0))
    return float((w * g[what]).sum() / g[what].sum())


def left_out(g, cols, model):
    """Predict each district from a model trained on the others; ranks are compared across the whole province."""
    X, y, p = g[cols].to_numpy(), rankdata(g.damage) / len(g), np.zeros(len(g))
    for d in g.district.unique():
        t = (g.district == d).to_numpy()
        p[t] = model().fit(X[~t], y[~t]).predict(X[t])
    return p


def report(rnd):
    g = load(rnd)
    print(f"\n=== Round {rnd}: {len(g)} councils, {int(g.villages.sum())} villages, {int(g.houses.sum())} houses, {int(g.damaged.sum())} damaged; overall {g.damaged.sum() / g.houses.sum():.1%}")
    rows = []
    g["radar_people"] = g.flood_share * g.population
    for c in SAT + PRE + ["radar_people"]:
        lo, hi = interval(g, c, "damage")
        rows.append({"list": NAMES[c], "kind": "after the flood" if c in SAT + ["radar_people"] else "known before", "spearman": rho(g[c], g.damage), "lo": lo, "hi": hi,
                     "within_district": np.average([rho(q[c], q.damage) for _, q in g.groupby("district") if len(q) >= 8 and q[c].nunique() > 1], weights=[len(q) for _, q in g.groupby("district") if len(q) >= 8 and q[c].nunique() > 1]) if (g.groupby("district").size() >= 8).any() else np.nan,
                     "top20_damaged": capture(g, g[c]), "destroyed": rho(g[c], g.destroyed_share), "displaced": rho(g[c], g.displaced_share)})
    if rnd == 7:
        for name, cols in (("Model, all inputs", SAT + PRE), ("Model, known before only", PRE)):
            for kind, m in (("ridge", lambda: make_pipeline(StandardScaler(), RidgeCV(np.logspace(-2, 3, 20)))),
                            ("boosting", lambda: HistGradientBoostingRegressor(max_depth=3, max_iter=150, learning_rate=0.05, min_samples_leaf=8, random_state=0))):
                p = left_out(g, cols, m)
                g[f"p_{kind}"] = p
                lo, hi = interval(g, f"p_{kind}", "damage")
                rows.append({"list": f"{name} ({kind}), tested on unseen districts", "kind": "model", "spearman": rho(p, g.damage), "lo": lo, "hi": hi, "top20_damaged": capture(g, p)})
    t = pd.DataFrame(rows)
    first = -pd.to_datetime(g.first_visit).astype("int64")
    extra = {"best_possible": capture(g, g.damaged), "best_by_rate": capture(g, g.damage), "chance": 0.2, "actual_first_visits": capture(g, first),
             "visit_order_vs_damage": rho(first, g.damage), "councils": len(g), "villages": int(g.villages.sum()), "houses": int(g.houses.sum()), "damaged": int(g.damaged.sum())}
    t.round(3).to_csv(f"out/lists_{rnd}.csv", index=False)
    json.dump({k: round(v, 3) for k, v in extra.items()}, open(f"out/summary_{rnd}.json", "w"), indent=1)
    print(t.round(2).to_string(index=False))
    print({k: round(v, 3) for k, v in extra.items()})
    return g


def early(g):
    """The same list with only the images taken up to each date (added after the main test; exploratory)."""
    b = pd.read_csv("data/by_date_7.csv")
    visits = pd.to_datetime(g.first_visit)
    rows = []
    for d, q in b.groupby("until"):
        m = g.merge(q[["uid", "flood_share", "seen_share"]], on="uid", suffixes=("", "_d"))
        x = m.flood_share_d.fillna(0)
        rows.append({"images_before": d, "councils_seen": float((m.seen_share_d > 0.9).mean()), "spearman": rho(x, m.damage), "top20_damaged": capture(m, x), "top20_radar_x_people": capture(m, x * m.population), "councils_visited_by_then": float((visits < pd.Timestamp(d)).mean())})
    t = pd.DataFrame(rows).round(3)
    t.to_csv("out/how_early_7.csv", index=False)
    print("\nHow early (exploratory):\n" + t.to_string(index=False))


if __name__ == "__main__":
    early(report(7))
    try:
        report(6)
    except FileNotFoundError:
        print("Round 6 signals not extracted yet")
