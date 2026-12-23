"""When to trust the radar map: conditions known on the day, tested on the US floods, then one simple rule tried elsewhere. Run after analyse.py."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from analyse import OUT, conditions, one_event, prepare
from scipy.stats import spearmanr
from sklearn.tree import DecisionTreeRegressor, export_text
from statsmodels.stats.multitest import multipletests

COND = {"new_water": "share of land under new water (log)", "built": "built-up share", "tree": "tree share", "flat": "flat share", "area_km2": "median size of the areas (log)", "first_pass": "days to the first image", "days": "length of the flood", "tropical": "tropical storm"}


def x_of(t):
    x = t[list(COND)].astype(float).copy()
    x["new_water"], x["area_km2"] = np.log10(x.new_water.clip(lower=1e-6)), np.log10(x.area_km2)
    return x


def iom():
    a = pd.read_csv("data/iom_areas.csv", dtype={"area": str})
    d = prepare(a.merge(pd.read_csv("data/iom_sig.csv", dtype={"area": str}), on=["event", "area"]))
    rows = []
    for ev, g in d.groupby("event"):
        g = g[g.seen]
        meta = type("E", (), {"days": int(g.days.iloc[0]), "type": "Flood"})
        rows.append(dict(event=ev, country=g.country.iloc[0], storm=ev, areas=len(g), seen=True) | one_event(g) | conditions(g, meta))
    return pd.DataFrame(rows), d


def main():
    t = pd.read_csv(OUT / "events.csv")
    t = t[t.seen]
    rows = []
    for where, g in (("all", t), ("USA", t[t.country == "USA"])):
        x = x_of(g)
        z = (x - x.mean()) / x.std()
        for c in COND:
            m = sm.OLS(g["rho radar"], sm.add_constant(z[[c]])).fit(cov_type="cluster", cov_kwds={"groups": g.storm.astype("category").cat.codes})
            rows.append(dict(where=where, condition=COND[c], effect_per_sd=m.params[c], low=m.conf_int().loc[c, 0], high=m.conf_int().loc[c, 1], p=m.pvalues[c], spearman=spearmanr(x[c], g["rho radar"]).statistic))
    r = pd.DataFrame(rows)
    r["p_holm"] = r.groupby("where").p.transform(lambda p: multipletests(p, method="holm")[1])
    r.to_csv(OUT / "trust.csv", index=False)
    print(r.round(3).to_string())
    other, _ = iom()
    other.to_csv(OUT / "iom_events.csv", index=False)
    print(other[["event", "areas", *[c for c in other if c.startswith(("rho", "found"))]]].round(2).T.to_string())
    us, rest = t[t.country == "USA"], pd.concat([t[t.country == "BRA"], other])
    tree = DecisionTreeRegressor(max_leaf_nodes=3, min_samples_leaf=10, random_state=0).fit(x_of(us), us["rho radar"])
    print(export_text(tree, feature_names=list(COND)))
    rest = rest.assign(predicted=tree.predict(x_of(rest)))
    print(rest.groupby(rest.predicted.round(2))["rho radar"].agg(["size", "mean", "min", "max"]).round(2))
    print("rule on other countries: agreement of predicted and seen", round(spearmanr(rest.predicted, rest["rho radar"]).statistic, 2))
    rest[["event", "country", "rho radar", "predicted"]].to_csv(OUT / "rule_test.csv", index=False)


if __name__ == "__main__":
    main()
