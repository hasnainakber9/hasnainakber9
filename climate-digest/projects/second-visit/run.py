"""The test of PLAN.md. python3 run.py -> out/floods.csv, out/result.json"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import minimize
from sklearn.ensemble import HistGradientBoostingRegressor

sys.path.insert(0, "../flood-benchmark/dataset")
SAT = ["radar_flooded", "radar_people_near_water", "copernicus_flooded", "copernicus_hidden"]
REST = ["rain_3_days_mm", "flood_zone", "flood_zone_people", "height_above_river_m", "flat", "trees", "built", "density", "before"]


def load():
    f = pd.read_csv("../flood-benchmark/dataset/floods.csv"); f = f[f.scored == 1]
    a = pd.read_csv("../flood-benchmark/dataset/areas.csv.gz", dtype={"area": str}).merge(f[["flood", "fold", "storm"]], on="flood").merge(pd.read_csv("data/points.csv", dtype={"area": str}), on="area")
    a["density"], a["before"] = a.people / a.area_km2, a.homes_damaged_before / a.people
    a["z"] = np.log1p(a.homes_damaged / a.people * 1000)
    return a.reset_index(drop=True)


ranks = lambda d, c: d.groupby("flood")[c].rank(pct=True)  # noqa: E731


def fit(train, test, cols): return HistGradientBoostingRegressor(random_state=0).fit(ranks(train, cols), train.z).predict(ranks(test, cols))


def km(p, q):
    a, b = np.radians(p), np.radians(q); d = np.sin((a[:, None, 1] - b[None, :, 1]) / 2) ** 2 + np.cos(a[:, None, 1]) * np.cos(b[None, :, 1]) * np.sin((a[:, None, 0] - b[None, :, 0]) / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(d.clip(0, 1)))


def settings(parts):
    """shift of the whole flood, neighbour effect, its reach in km, own noise: the most likely values on other storms"""
    D = [(km(p, p), r) for p, r in parts]

    def nll(t):
        c0, c1, L, s = np.exp(t); v = 0
        for d, r in D:
            try: c = cho_factor(c0 + c1 * np.exp(-d / L) + s * np.eye(len(r)))
            except Exception: return 1e9  # noqa: BLE001
            v += r @ cho_solve(c, r) / 2 + np.log(np.diag(c[0])).sum()
        return v
    return np.exp(minimize(nll, np.log([.5, .5, 30, .5]), method="Nelder-Mead", options={"maxiter": 160, "xatol": .02, "fatol": .5}).x)


def learn(K, s, mu, z, seen):
    """model after the visits in `seen`"""
    if not seen: return mu, np.diag(K).copy(), K
    i = np.array(seen); c = cho_factor(K[np.ix_(i, i)] + s * np.eye(len(i))); w = cho_solve(c, K[i])
    P = K - K[:, i] @ w
    return mu + w.T @ (z[i] - mu[i]), np.diag(P).clip(0), P


homes = lambda mu, v, s, n: np.clip(np.exp(mu + (v + s) / 2) - 1, 0, None) * n / 1000  # noqa: E731


SHUFFLE = "--shuffle" in sys.argv  # check: the places of a flood swap positions, so neighbours mean nothing


def play(x):
    """x: people, homes, z, model, model without satellites, points, settings of both"""
    n, h, z, m, m2, p, t, t2, flat = x["n"], x["h"], x["z"], x["m"], x["m2"], x["p"], x["t"], x["t2"], x["map"]
    if SHUFFLE: p = np.random.default_rng(0).permutation(p)
    N = len(n); total = int(np.ceil(.2 * N)); first = min(total, max(3, int(np.ceil(.05 * N)))); d = km(p, p)

    def rounds(mu, t, sizes, explore=False):
        K = t[0] + t[1] * np.exp(-d / t[2]); seen = []
        for k, q in enumerate(sizes):
            a, v, P = learn(K, t[3], mu, z, seen); e = homes(a, v, t[3], n)
            if explore and k == 0:
                for _ in range(q):  # each next place is the one that lowers the uncertainty about homes the most
                    _, v, P = learn(K, t[3], mu, z, seen); g = (e**2) @ (P**2) / (v + t[3]); g[seen] = -1; seen.append(int(g.argmax()))
                continue
            e[seen] = -1; e = e + n * 1e-9; seen += list(np.argsort(-e, kind="stable")[:q])
        return h[seen].sum() / h.sum()
    tens = np.diff(np.unique(np.r_[0, np.round(np.linspace(0, total, 11)).astype(int)]))
    top = lambda s: h[np.argsort(-s, kind="stable")[:total]].sum() / h.sum()  # noqa: E731
    return {"people": top(n), "map": top(flat * n + n * 1e-9), "one list": rounds(m, t, [total]), "two rounds": rounds(m, t, [first, total - first]), "two rounds, first to learn": rounds(m, t, [first, total - first], True),
            "ten rounds": rounds(m, t, tens), "one list, no satellites": rounds(m2, t2, [total]), "two rounds, no satellites": rounds(m2, t2, [first, total - first]), "perfect": top(h.astype(float))}


def fold(k):
    a = load(); te = a[a.fold == k].copy(); tr = a[a.fold != k].copy(); rng = np.random.default_rng(0); par = {}
    for name, cols in (("m", SAT + REST), ("m2", REST)):
        te[name] = fit(tr, te, cols); parts = []
        for j in sorted(tr.fold.unique()):
            v = tr[tr.fold == j]; r = v.z - fit(tr[tr.fold != j], v, cols)
            for _, g in v.groupby("flood"):
                i = rng.permutation(len(g))[:150]; parts.append((g[["lon", "lat"]].to_numpy()[i], r.loc[g.index].to_numpy()[i]))
        par[name] = settings(parts)
    rows = []
    for f, g in te.groupby("flood"):
        x = {"n": g.people.to_numpy(float), "h": g.homes_damaged.to_numpy(float), "z": g.z.to_numpy(), "m": g.m.to_numpy(), "m2": g.m2.to_numpy(), "p": g[["lon", "lat"]].to_numpy(), "t": par["m"], "t2": par["m2"], "map": g.copernicus_flooded.fillna(0).to_numpy()}
        rows.append({"flood": f, "storm": g.storm.iloc[0], "country": g.country.iloc[0], "areas": len(g), "hidden": g.copernicus_hidden.mean()} | play(x))
    return rows, {n: v.round(3).tolist() for n, v in par.items()}


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(fold, range(1, 6) if set(load().fold) == {1, 2, 3, 4, 5} else sorted(load().fold.unique())))
    d = pd.DataFrame([r for x, _ in R for r in x]); O = Path("out/shuffled" if SHUFFLE else "out"); O.mkdir(exist_ok=True, parents=True); d.round(4).to_csv(O / "floods.csv", index=False)
    P = list(d.columns[5:]); rng = np.random.default_rng(1)

    def ci(x, col):
        g = col.groupby(x.storm).agg(["sum", "size"]).to_numpy(); k = rng.integers(0, len(g), (4000, len(g))); s = g[k].sum(1); v = s[:, 0] / s[:, 1]
        return {"mean": round(100 * col.mean(), 1), "low": round(100 * np.quantile(v, .025), 1), "high": round(100 * np.quantile(v, .975), 1)}
    pairs = [("two rounds", "one list"), ("two rounds, first to learn", "two rounds"), ("two rounds", "two rounds, no satellites"), ("ten rounds", "one list"), ("two rounds, first to learn", "one list"), ("one list", "people"), ("two rounds", "people"), ("one list", "one list, no satellites")]
    res = {"floods": len(d), "storms": int(d.storm.nunique()), "settings": [p for _, p in R], "found": {p: ci(d, d[p]) for p in P}, "difference": {f"{a} - {b}": ci(d, d[a] - d[b]) for a, b in pairs},
           "splits, two rounds - one list": {k: {"floods": int(s.sum())} | ci(d[s], (d["two rounds"] - d["one list"])[s]) for k, s in {"USA": d.country == "USA", "Brazil": d.country == "BRA", "100 areas or more": d.areas >= 100, "fewer than 100": d.areas < 100, "half or more hidden": d.hidden >= .5, "less than half hidden": d.hidden < .5}.items()}}
    json.dump(res, open(O / "result.json", "w"), indent=1); print(json.dumps(res, indent=1))
