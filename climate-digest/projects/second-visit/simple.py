"""Amendment 1 of PLAN.md: only people and positions, no trained model.

python3 simple.py ROUND7.xlsx SDN_ADMIN2.geojson -> out/simple_floods.csv, out/simple.json
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import minimize

from run import km, load

START, MEAN, SHIFT = np.array([.85, 28., .22]), 2.5, 4.  # neighbour effect, reach (km), own noise; average of log(1 + damaged homes per 1,000 people); how far a flood can be from it


def settings(d, r):
    """most likely values at the visited places, pulled towards START"""
    def nll(t):
        a, L, s = np.exp(t)
        try: c = cho_factor(SHIFT + a * np.exp(-d / L) + s * np.eye(len(r)))
        except Exception: return 1e9  # noqa: BLE001
        return r @ cho_solve(c, r) / 2 + np.log(np.diag(c[0])).sum() + ((t - np.log(START)) ** 2).sum() / (2 * .7**2)
    return np.exp(minimize(nll, np.log(START), method="Nelder-Mead", options={"maxiter": 80, "xatol": .03, "fatol": .1}).x)


def order(n, z, d, sizes, explore=False):
    """the places in the order of the visits. z is read only at places already visited"""
    seen, t, rng = [], START, np.random.default_rng(0)
    for k, q in enumerate(sizes):
        if k == 0 and not explore: seen += list(np.argsort(-n, kind="stable")[:q]); continue
        if k == 0:  # a first round to learn: people are the only thing known
            P = SHIFT + t[0] * np.exp(-d / t[1]); w = n.astype(float) ** 2
            for _ in range(q):
                v = np.diag(P).copy(); g = (w @ P**2) / (v + t[2]); g[seen] = -1; i = int(g.argmax()); seen.append(i); c = P[:, i].copy(); P -= np.outer(c, c) / (v[i] + t[2])
            continue
        i = np.array(seen); r = z[i] - MEAN; j = rng.permutation(len(i))[:200]; t = settings(d[np.ix_(i[j], i[j])], r[j])
        c = cho_factor(SHIFT + t[0] * np.exp(-d[np.ix_(i, i)] / t[1]) + t[2] * np.eye(len(i))); K = SHIFT + t[0] * np.exp(-d[i] / t[1])
        w = cho_solve(c, K); mu, v = MEAN + w.T @ r, (SHIFT + t[0] - (K * w).sum(0)).clip(0)
        e = np.clip(np.exp(mu + (v + t[2]) / 2) - 1, 0, None) * n + n * 1e-9; e[seen] = -1; seen += list(np.argsort(-e, kind="stable")[:q])
    return seen


def play(a):
    name, n, h, p, extra = a; N = len(n); total = int(np.ceil(.2 * N)); first = min(total, max(3, int(np.ceil(.05 * N)))); d = km(p, p).astype("float32" if N > 2000 else float); z = np.log1p(h / n * 1000)
    tens = np.diff(np.unique(np.r_[0, np.round(np.linspace(0, total, 11)).astype(int)])); got = lambda s: h[s].sum() / h.sum()  # noqa: E731
    r = {"flood": name, "areas": N, "people": got(np.argsort(-n, kind="stable")[:total]), "two rounds": got(order(n, z, d, [first, total - first])), "ten rounds": got(order(n, z, d, tens)), "two rounds, first to learn": got(order(n, z, d, [first, total - first], True)),
         "ten rounds, first to learn": got(order(n, z, d, tens, True)), "perfect": got(np.argsort(-h, kind="stable")[:total])}
    return r | {k: (got(np.argsort(v, kind="stable")[:total]) if k != "random" else .2) for k, v in extra.items()}


def abroad(sdn):
    x = pd.read_csv("../flood-benchmark/dataset/areas_abroad.csv", dtype={"area": str}); F = "../flood-first-look/data/"
    c = gpd.read_file(F + "councils.geojson")[["uid", "geometry"]].set_axis(["area", "geometry"], axis=1)
    s = gpd.read_file(sdn)[["adm2_srcid", "geometry"]].set_axis(["area", "geometry"], axis=1); q = gpd.read_file("../flood-benchmark/data/sindh_districts.geojson").set_axis(["area", "geometry"], axis=1)
    g = pd.concat([y.to_crs(4326) for y in (c, s, q)]).drop_duplicates("area"); o = gpd.GeoSeries(g.geometry, crs=4326).representative_point(); g["lon"], g["lat"] = o.x, o.y
    y = x.merge(g[["area", "lon", "lat"]], on="area"); print("abroad", len(y), "of", len(x)); return y


def villages(path):
    d = pd.read_excel(path) if path.endswith("xlsx") else pd.read_pickle(path); find = lambda t: next(c for c in d.columns if str(c).startswith(t)); num = lambda t: pd.to_numeric(d[find(t)], errors="coerce")  # noqa: E731
    v = pd.DataFrame({"district": d["District"], "tehsil": d["Tehsil"], "council": d[find("Union Council")], "day": pd.to_datetime(d["Date of current survey"], errors="coerce"), "people": num("C.1 What is the"), "houses": num("F.1"), "damaged": num("F.2").fillna(0) + num("F.3").fillna(0)})
    m = pd.read_csv("../flood-first-look/out/matching.csv"); m = m[(m["round"] == 7) & m.accepted]; K = ["district", "tehsil", "council"]; m["first"] = m.groupby(["district", "boundary_tehsil", "boundary_council"], dropna=False).council.transform("first")
    g = gpd.read_file("../flood-first-look/data/councils.geojson"); g = g[g["round"] == 7]; o = g.geometry.representative_point(); g = pd.DataFrame({"district": g.district, "first": g.council, "lon": o.x, "lat": o.y}).drop_duplicates(["district", "first"])
    v = v.merge(m[K + ["first"]], on=K).merge(g, on=["district", "first"]); a = len(v); v = v[(v.people > 0) & v.houses.notna() & v.day.notna()]; v["damaged"] = v.damaged.clip(upper=v.houses)
    print("villages", len(d), "in a known council", a, "with people, houses and date", len(v), "councils", v["first"].nunique(), "damaged", v.damaged.sum()); return v.reset_index(drop=True)


if __name__ == "__main__":
    a = load(); jobs = [(f, g.people.to_numpy(float), g.homes_damaged.to_numpy(float), g[["lon", "lat"]].to_numpy(), {}) for f, g in a.groupby("flood")]
    jobs += [(f, g.people.to_numpy(float), g.homes_damaged.to_numpy(float), g[["lon", "lat"]].to_numpy(), {}) for f, g in abroad(sys.argv[2]).groupby("flood")]
    v = villages(sys.argv[1]); jobs = [("PUNJAB VILLAGES", v.people.to_numpy(float), v.damaged.to_numpy(float), v[["lon", "lat"]].to_numpy(), {"real order of visits": v.day.to_numpy().astype("int64").astype(float)})] + jobs
    with ProcessPoolExecutor(3) as ex: d = pd.DataFrame(ex.map(play, jobs))
    d = d.merge(a.groupby("flood").agg(storm=("storm", "first"), country=("country", "first")).reset_index(), on="flood", how="left"); d.round(4).to_csv("out/simple_floods.csv", index=False)
    x, rng = d[d.storm.notna()], np.random.default_rng(1)

    def ci(col):
        g = col.groupby(x.storm).agg(["sum", "size"]).to_numpy(); s = g[rng.integers(0, len(g), (4000, len(g)))].sum(1); w = s[:, 0] / s[:, 1]
        return [round(100 * q, 1) for q in (col.mean(), np.quantile(w, .025), np.quantile(w, .975))]
    P = ["people", "two rounds", "two rounds, first to learn", "ten rounds", "ten rounds, first to learn", "perfect"]
    res = {"122 floods": {p: ci(x[p]) for p in P}, "minus people": {p: ci(x[p] - x.people) for p in P[1:]}, "minus people, by country": {c: {p: round(100 * (y[p] - y.people).mean(), 1) for p in P[1:]} for c, y in x.groupby("country")},
           "never seen": {r["flood"]: {k: round(100 * r[k], 1) for k in P + ["real order of visits"] if r[k] == r[k]} | {"places": r["areas"]} for r in d[d.storm.isna()].to_dict("records")}}
    json.dump(res, open("out/simple.json", "w"), indent=1); print(json.dumps(res, indent=1))
