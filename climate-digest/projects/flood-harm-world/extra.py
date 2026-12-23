"""Extra looks, not in the plan. python3 extra.py WORK -> out/extra.json"""
import json, sys
import numpy as np
import pandas as pd
d = pd.read_csv("out/places.csv", parse_dates=["d0", "c0"]); e = pd.read_json(sys.argv[1] + "/events.json").set_index("eventid"); d["alert"] = d.event.map(e.alertlevel); c = d[d.c0.notna()]
rng, R = np.random.default_rng(1), {}


def two(x, k=.5, r=""):
    a, b = (x["km2_flood" + r].fillna(0) >= k).astype(float), (x["km2_control" + r].fillna(0) >= k).astype(float); g = pd.DataFrame({"d": a - b, "e": x.event}).groupby("e").d.agg(["sum", "size"]).to_numpy(); s = g[rng.integers(0, len(g), (4000, len(g)))].sum(1); w = s[:, 0] / s[:, 1]
    return {"places": len(x), "flood": round(100 * a.mean(), 1), "control": round(100 * b.mean(), 1), "diff": round(100 * (a.mean() - b.mean()), 1), "lo": round(100 * np.quantile(w, .025), 1), "hi": round(100 * np.quantile(w, .975), 1)}


for k in (.1, 1, 2): R[f"bar of {k} km2 instead of 0.5"] = two(c, k)
R["10 km circle, bar of 2 km2 (the same share of ground)"] = two(c, 2, "_10km")
R["orange or red alert"] = two(c[c.alert != "Green"]); R["green alert"] = two(c[c.alert == "Green"])
s = c[(c.hidden < .3) & (c.n_flood > 0)]; R["best case: under 30% hidden and an image"] = two(s); R["best case and 1,000 or more people"] = two(s[s.people_hit >= 1000]); R["best case, first image within 1 day"] = two(s[s.wait <= 1])
R["hidden 80% or more"] = two(c[c.hidden >= .8]); R["Pakistan"] = two(c[c.cc == "PK"]); R["India"] = two(c[c.cc == "IN"]); R["Bangladesh and Myanmar"] = two(c[c.cc.isin(["BD", "MM"])])
sh = d[d.why == "shown"]; R["shown places, also over the bar in the control window, %"] = round(100 * (sh[sh.c0.notna()].km2_control.fillna(0) >= .5).mean(), 1); R["floods with at least one place shown, %"] = round(100 * d.groupby("event").why.apply(lambda q: (q == "shown").any()).mean(), 1)
json.dump(R, open("out/extra.json", "w"), indent=1); [print(k, v) for k, v in R.items()]
