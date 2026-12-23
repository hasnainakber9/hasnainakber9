"""Results as planned in PLAN.md. python3 analyse.py -> out/*.csv and a printed summary."""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

OUT = Path("out")
RATE = {"radar": "flood_share", "radar, people near new water": "flood_people", "hazard map": "hazard_share", "rain": "rain", "damaged before": "before_rate"}
COUNT = {"radar": "n_radar", "radar, people near new water": "pop_flood", "hazard map": "pop_hazard", "rain": "n_rain", "damaged before": "before", "population": "pop"}
rng = np.random.default_rng(20261222)


def load():
    ev = pd.read_csv("data/events.csv")
    ev = ev[ev.keep].copy()
    ar = pd.read_csv("data/areas.csv", dtype={"area": str})
    sig = pd.concat([pd.read_csv(f, dtype={"area": str}).assign(event=f.stem) for f in sorted(Path("data/sig").glob("*.csv"))])
    d = ar.merge(sig, on=["event", "area"], how="inner").merge(ev[["event", "country", "storm"]], on="event")
    return ev, prepare(d)


def prepare(d):
    d = d[d["pop"] >= 100].copy()
    d["seen"] = d.seen_share.fillna(0) >= 0.5
    d["rate"] = 1000 * d.homes / d["pop"]
    d["flood_share"] = d.flood_share.fillna(0)
    d["density"] = d["pop"] / d["all"]
    d["n_radar"], d["n_rain"] = d.flood_share * d["pop"], d.rain * d["pop"]
    nomap = d.groupby("event").hazard.transform("sum") == 0  # the hazard map leaves out Hawaii
    d.loc[nomap, ["hazard_share", "hazard_people", "pop_hazard"]] = np.nan
    if "before" in d:
        d["before_rate"] = d.before / d["pop"]
    return d


def rho(x, y):
    if x.isna().all():
        return np.nan
    return spearmanr(x, y, nan_policy="omit").statistic if x.nunique() > 2 else 0.0


def found(d, score, top=0.2):
    """Share of all damaged homes in the first fifth of areas on a list; ties are shared out evenly."""
    if d[score].isna().all():
        return np.nan
    k = top * len(d)
    s = d.groupby(score).homes.agg(["sum", "size"]).sort_index(ascending=False)
    before = s["size"].cumsum() - s["size"]
    return float((s["sum"] * ((k - before) / s["size"]).clip(0, 1)).sum() / d.homes.sum())


def one_event(d):
    r = {f"rho {k}": rho(d[c], d.rate) for k, c in RATE.items() if c in d}
    r |= {f"found {k}": found(d, c) for k, c in COUNT.items() if c in d}
    r["found best possible"] = found(d, "homes")
    i = rng.integers(0, len(d), (1000, len(d)))
    a, y = d.flood_share.to_numpy(), d.rate.to_numpy()
    b = np.array([spearmanr(a[j], y[j]).statistic for j in i])
    r["rho low"], r["rho high"] = np.nanpercentile(b, [2.5, 97.5])
    return r


def boot(t, cols, n=4000):
    """Mean over floods, resampling storms."""
    g = [x[cols].to_numpy(float) for _, x in t.groupby("storm")]
    s, m = np.array([np.nansum(x, 0) for x in g]), np.array([(~np.isnan(x)).sum(0) for x in g])
    i = rng.integers(0, len(g), (n, len(g)))
    b = s[i].sum(1) / m[i].sum(1)
    return pd.DataFrame({"mean": np.nanmean(t[cols].to_numpy(float), 0), "low": np.percentile(b, 2.5, 0), "high": np.percentile(b, 97.5, 0)}, index=cols)


def conditions(d, ev):
    """What is known about a flood on the day the map is made."""
    return dict(new_water=d.flood.sum() / d.land.sum(), built=d.built.sum() / d["all"].sum(), tree=d.tree.sum() / d["all"].sum(), flat=d.flat.sum() / d["all"].sum(), area_km2=d["all"].median(), first_pass=d.first_pass.median(), passes=d.passes.median(), days=ev.days, tropical=int(ev.type in ("Hurricane", "Tropical Storm")))


def main():
    OUT.mkdir(exist_ok=True)
    ev, d = load()
    rows = []
    for e in ev.itertuples():
        x = d[d.event == e.event]
        if x.empty:
            continue
        s = x[x.seen]
        seen = len(s) >= 30 and len(s) >= 0.7 * len(x) and s.homes.sum() > 0
        r = dict(event=e.event, country=e.country, state=e.state, type=e.type, title=e.title, begin=e.begin, days=e.days, storm=e.storm, areas=len(x), seen_areas=len(s), homes=int(s.homes.sum()), seen=seen)
        rows.append(r | (one_event(s) | conditions(s, e) if seen else {}))
    t = pd.DataFrame(rows)
    t["good"] = (t["rho radar"] >= 0.5) & (t["rho low"] > 0.3)
    t.to_csv(OUT / "events.csv", index=False)
    print(f"floods {len(t)}, seen {t.seen.sum()}, by country {t.groupby('country').seen.agg(['size', 'sum']).to_dict('index')}; missed: {t[~t.seen].event.tolist()}")
    u = t[t.seen]
    parts = []
    for name, g in [("all", u), *u.groupby("country")]:
        c = [c for c in g if c.startswith(("rho ", "found ")) and c not in ("rho low", "rho high")]
        g = g.copy()
        for k in COUNT:
            if k != "population":
                g[f"gain {k}"] = g[f"found {k}"] - g["found population"]
        c += [c for c in g if c.startswith("gain ")]
        b = boot(g, c).assign(where=name, floods=len(g))
        parts.append(b)
        print("\n", name, len(g), "floods;", f"good guide in {g.good.sum()}", "\n", b[["mean", "low", "high"]].round(3).to_string())
    pd.concat(parts).rename_axis("measure").to_csv(OUT / "summary.csv")


if __name__ == "__main__":
    main()
