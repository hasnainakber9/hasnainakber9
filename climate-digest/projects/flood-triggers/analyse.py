"""The test described in PLAN.md. Reads data/trigger_*.csv and data/losses/losses.csv, writes out/*.csv and prints the verdicts."""
import json
import os

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
D, O = os.path.join(HERE, "data"), os.path.join(HERE, "out")
MAIN = ["Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan"]
TRIG = ["water", "rain", "runoff", "mix"]
SHARE = 0.25                                       # pays in the worst 1 in 4 years
B = 2000


def triggers():
    w, r, q = (pd.read_csv(os.path.join(D, f"trigger_{k}.csv")) for k in ("water", "rain", "runoff"))
    t = w.assign(water=1000 * w.people / w.population)[["province", "year", "water", "population"]]
    t = t.merge(r.assign(rain=1000 * r.people / r.population)[["province", "year", "rain"]], on=["province", "year"]).merge(q.rename(columns={"max10day_mm": "runoff"})[["province", "year", "runoff"]], on=["province", "year"])
    t["runoff"] = t.runoff / t.groupby("province").runoff.transform("median")
    return t


def table(measure):
    L = pd.read_csv(os.path.join(D, "losses", "losses.csv"))
    L = L[(L.field == measure) & (L.source_tier == "official") & pd.to_numeric(L.value, errors="coerce").notna()].assign(loss=lambda d: d.value.astype(float))
    L["province"] = L.province.replace({"FATA": "Khyber Pakhtunkhwa", "Islamabad": "Punjab", "Azad Jammu and Kashmir": "Azad Kashmir"})      # as in the plan: former tribal areas with KP
    main = L.groupby(["province", "year"]).loss.sum().reset_index(); L = main
    d = triggers().merge(L, on=["province", "year"])
    d = d[d.year >= 2008].copy()
    d["loss_rate"] = 1000 * d.loss / d.population
    for k in ("water", "rain", "runoff"): d["r_" + k] = d.groupby("province")[k].rank()
    d["mix"] = d[["r_water", "r_rain", "r_runoff"]].mean(axis=1)
    return d


def n_pay(n): return max(1, int(round(SHARE * n)))


def score(d, k, col="loss_rate"):
    """Right payouts, loss covered against the best possible, and chance level, averaged over provinces."""
    hit, cov, cha = [], [], []
    for _, g in d.groupby("province"):
        n, m = len(g), n_pay(len(g)); L = g[col].values
        pay = np.argsort(-g[k].values, kind="stable")[:m]; worst = np.argsort(-L, kind="stable")[:m]
        best = L[worst].sum()
        if best <= 0: continue
        hit.append(len(set(pay) & set(worst)) / m); cov.append(L[pay].sum() / best); cha.append(m * L.mean() / best)
    return np.mean(hit), np.mean(cov), np.mean(cha)


def without_test_year(d, k):
    """The line is set on the other years only. Returns payouts per province-year."""
    out = []
    for p, g in d.groupby("province"):
        for i in g.index:
            o = g.drop(i); line = np.sort(o[k].values)[-n_pay(len(o))]; lw = np.sort(o.loss_rate.values)[-n_pay(len(o))]
            out.append(dict(province=p, year=g.year[i], pays=bool(g[k][i] >= line), bad=bool(g.loss_rate[i] >= lw), loss=g.loss_rate[i], total=g.loss_rate.sum()))
    return pd.DataFrame(out)


def run(measure):
    d = table(measure); m = d[d.province.isin(MAIN)]; years = np.array(sorted(m.year.unique())); rng = np.random.default_rng(1); rows = []
    draws = [rng.choice(years, len(years)) for _ in range(B)]
    by_year = {y: m[m.year == y] for y in years}
    boots = {k: [] for k in TRIG}
    for dr in draws:
        s = pd.concat([by_year[y] for y in dr])
        for k in TRIG:
            _, c, h = score(s, k); boots[k].append((c, c - h))
    for k in TRIG:
        h, c, ch = score(m, k); b = np.array(boots[k]); lo, hi = np.quantile(b[:, 0], [.05, .95]); lo_gap = np.quantile(b[:, 1], .05)
        rho = m.groupby("province").apply(lambda g: spearmanr(g[k], g.loss_rate)[0], include_groups=False)
        w = without_test_year(m, k); pay, bad = w.pays, w.bad
        v = "useful" if c >= 0.7 and lo_gap > 0 else "not useful" if c < 0.5 or lo_gap <= 0 else "unclear"
        rows.append(dict(measure=measure, trigger=k, right_payouts=h, loss_covered=c, lo90=lo, hi90=hi, chance=ch, gap_over_chance_lo90=lo_gap, rank_agreement=rho.mean(), verdict=v,
                         strict_payouts=int(pay.sum()), strict_needless=int((pay & ~bad).sum()), strict_missed=int((~pay & bad).sum()), strict_bad_years=int(bad.sum()), **{f"rho_{p}": rho.get(p) for p in MAIN}))
    return d, pd.DataFrame(rows)


if __name__ == "__main__":
    os.makedirs(O, exist_ok=True); res = []
    for ms in ("houses_damaged", "affected_people"):
        d, r = run(ms); res.append(r); d.drop(columns=[c for c in d if c.startswith("r_")]).round(4).to_csv(os.path.join(O, f"panel_{ms}.csv"), index=False)
        n = d[d.province.isin(MAIN)].groupby("province").year.agg(["count", "min", "max"]); print(f"\n== {ms}\n{n.to_string()}\n"); print(r.drop(columns=[c for c in r if c.startswith("rho_")]).round(2).to_string(index=False))
    R = pd.concat(res); R.round(4).to_csv(os.path.join(O, "results.csv"), index=False)
    json.dump({"share": SHARE, "bootstrap": B}, open(os.path.join(O, "settings.json"), "w"))
