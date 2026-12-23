"""Amendment 2 of PLAN.md: driving, late reports, wrong counts. python3 drive.py SDN_ADMIN2.geojson -> out/drive_floods.csv, out/drive.json"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.linalg import cho_factor, cho_solve

from run import km, load
from simple import MEAN, SHIFT, START, abroad, settings

VISIT = 3.0


def expected(n, z, d, known):
    """expected damaged homes from the reports in `known` (index -> log rate)"""
    if not known: return n.astype(float)
    i = np.array(list(known)); r = np.array([known[j] for j in known]) - MEAN; j = np.random.default_rng(0).permutation(len(i))[:150]; t = settings(d[np.ix_(i[j], i[j])], r[j])
    c = cho_factor(SHIFT + t[0] * np.exp(-d[np.ix_(i, i)] / t[1]) + t[2] * np.eye(len(i))); K = SHIFT + t[0] * np.exp(-d[i] / t[1]); w = cho_solve(c, K)
    return np.clip(np.exp(MEAN + w.T @ r + ((SHIFT + t[0] - (K * w).sum(0)).clip(0) + t[2]) / 2) - 1, 0, None) * n / 1000 + n * 1e-9


def tour(n, h, z, d, hours, start, step, learn=False, late=False, wrong=None):
    at, left, seen, known, wait, e = start, hours, [], {}, {}, n.astype(float); free = np.ones(len(n), bool)
    while True:
        cost = VISIT + d[at] * 1.3 / SPEED; ok = free & (cost <= left)
        if not ok.any(): break
        i = int(np.argmax(np.where(ok, e / cost, -1))); left -= cost[i]; free[i] = False; seen.append(i); at = i
        wait[i] = z[i] if wrong is None else np.log1p(np.expm1(z[i]) * wrong[i])
        if learn and len(seen) % step == 0:
            if late: known, wait = known | wait, {}; known_now = {k: v for k, v in known.items() if k not in seen[-step:]}
            else: known, wait = known | wait, {}; known_now = known
            e = expected(n, z, d, known_now)
    return h[seen].sum() / h.sum(), len(seen)


def play(a):
    global SPEED
    name, n, h, p = a; N = len(n); d = km(p, p); z = np.log1p(h / n * 1000); step = max(1, round(.02 * N)); mid = (p * n[:, None]).sum(0) / n.sum(); start = int(km(mid[None], p)[0].argmin()); out = {"flood": name, "areas": N}
    wrong = np.exp(np.random.default_rng(3).normal(0, .5, N))
    for SPEED in (35, 15):
        left, at, hours = set(np.argsort(-n, kind="stable")[: int(np.ceil(.2 * N))]), start, 0.0; big = list(left)
        while left: j = min(left, key=lambda q: d[at, q]); hours += VISIT + d[at, j] * 1.3 / SPEED; left.remove(j); at = j
        r = {"largest first": (h[big].sum() / h.sum(), len(big)), "people per hour": tour(n, h, z, d, hours, start, step), "damage per hour": tour(n, h, z, d, hours, start, step, True), "late": tour(n, h, z, d, hours, start, step, True, True), "wrong": tour(n, h, z, d, hours, start, step, True, False, wrong), "late and wrong": tour(n, h, z, d, hours, start, step, True, True, wrong)}
        out |= {f"{k} {SPEED}": v[0] for k, v in r.items()} | {f"visits, {k} {SPEED}": v[1] / N for k, v in r.items()} | {f"driving share {SPEED}": 1 - VISIT * len(big) / hours}
    return out


if __name__ == "__main__":
    a = load(); x = abroad(sys.argv[1]); jobs = [(f, g.people.to_numpy(float), g.homes_damaged.to_numpy(float), g[["lon", "lat"]].to_numpy()) for y in (a, x[x.flood == "PK2025"]) for f, g in y.groupby("flood")]
    with ProcessPoolExecutor(3) as ex: d = pd.DataFrame(ex.map(play, jobs, chunksize=4))
    d = d.merge(a.groupby("flood").agg(storm=("storm", "first")).reset_index(), on="flood", how="left"); d.round(4).to_csv("out/drive_floods.csv", index=False); s, rng = d[d.storm.notna()], np.random.default_rng(1)

    def ci(c):
        g = c.groupby(s.storm).agg(["sum", "size"]).to_numpy(); q = g[rng.integers(0, len(g), (4000, len(g)))].sum(1); w = q[:, 0] / q[:, 1]; return [round(100 * v, 1) for v in (c.mean(), np.quantile(w, .025), np.quantile(w, .975))]
    P = ["largest first", "people per hour", "damage per hour", "late", "wrong", "late and wrong"]; res = {}
    for v in (35, 15): res[f"{v} km an hour"] = {"found": {p: ci(s[f"{p} {v}"]) for p in P}, "minus people per hour": {p: ci(s[f"{p} {v}"] - s[f"people per hour {v}"]) for p in P if p != "people per hour"}, "minus largest first (added after the numbers, because it is the stronger plain plan)": {p: ci(s[f"{p} {v}"] - s[f"largest first {v}"]) for p in P[2:]}, "places visited, %": {p: round(100 * s[f"visits, {p} {v}"].mean(), 1) for p in P}, "share of time on the road, plain plan": round(s[f"driving share {v}"].mean(), 2), "Punjab 2025": {p: round(100 * d[d.flood == "PK2025"][f"{p} {v}"].iloc[0], 1) for p in P}}
    json.dump(res, open("out/drive.json", "w"), indent=1); print(json.dumps(res))
