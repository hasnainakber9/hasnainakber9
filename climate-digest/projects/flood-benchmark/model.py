"""One model for all floods, tested on storms and countries it has not seen. Run after analyse.py."""
import numpy as np
import pandas as pd
from analyse import COUNT, OUT, RATE, boot, found, load, rho
from sklearn.ensemble import HistGradientBoostingRegressor
from trust import iom

X = ["flood_share", "flood_people", "hazard_share", "hazard_people", "rain", "hand_m", "flat_share", "tree_share", "built_share", "density", "before_rate"]


def ranks(d, cols):
    return d.groupby("event")[cols].rank(pct=True)


def fit(train, cols):
    return HistGradientBoostingRegressor(random_state=0).fit(ranks(train, cols), train.groupby("event").rate.rank(pct=True))


def score(d, pred, name):
    """Model against every single list, flood by flood."""
    d = d.assign(p=pred)
    d["p_n"] = d.p.clip(lower=0.001) * d["pop"]
    rows = []
    for ev, g in d.groupby("event"):
        r = dict(event=ev, storm=g.storm.iloc[0], country=g.country.iloc[0], **{"rho model": rho(g.p, g.rate), "found model": found(g, "p_n")})
        r |= {f"rho {k}": rho(g[c], g.rate) for k, c in RATE.items() if c in g and g[c].notna().any()}
        r |= {f"found {k}": found(g, c) for k, c in COUNT.items() if c in g and g[c].notna().any()}
        rows.append(r)
    t = pd.DataFrame(rows)
    for m in ("rho", "found"):
        single = [c for c in t if c.startswith(m) and c != f"{m} model"]
        best = t[single].mean().idxmax()
        t[f"{m} gain over best ({best[len(m) + 1:]})"] = t[f"{m} model"] - t[best]
    cols = [c for c in t if c.startswith(("rho", "found"))]
    b = boot(t, cols).assign(test=name, floods=len(t))
    print("\n", name, len(t), "floods\n", b[["mean", "low", "high"]].round(3).to_string())
    return b, t


def main():
    ev, d = load()
    ok = set(pd.read_csv(OUT / "events.csv").query("seen").event)
    d = d[d.event.isin(ok) & d.seen].reset_index(drop=True)
    out = []
    p = np.zeros(len(d))
    for s in d.storm.unique():
        te = (d.storm == s).to_numpy()
        p[te] = fit(d[~te], X).predict(ranks(d[te], X))
    b, t = score(d, p, "storms not seen")
    out.append(b)
    t.to_csv(OUT / "model_events.csv", index=False)
    for c in ("USA", "BRA"):
        g = t[t.country == c]
        out.append(boot(g, [k for k in g if k.startswith(("rho", "found"))]).assign(test=f"storms not seen, {c}", floods=len(g)))
        print(c, g[["rho model", "found model"]].mean().round(3).to_dict())
    for a, z in (("USA", "BRA"), ("BRA", "USA")):
        te = d[d.country == z]
        out.append(score(te, fit(d[d.country == a], X).predict(ranks(te, X)), f"trained on {a}, tested on {z}")[0])
    _, o = iom()
    o = o[o.seen].assign(storm=lambda x: x.event)
    cols = [c for c in X if c != "before_rate"]
    b, t2 = score(o, fit(d, cols).predict(ranks(o, cols)), "trained on both, tested on Pakistan and Sudan")
    out.append(b)
    print(t2.round(2).T.to_string())
    pd.concat(out).rename_axis("measure").to_csv(OUT / "model.csv")


if __name__ == "__main__":
    main()
