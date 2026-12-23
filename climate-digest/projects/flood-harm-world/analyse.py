"""The analysis fixed in PLAN.md. python3 analyse.py WORK -> out/result.json and out/places.csv"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

W, OUT = Path(sys.argv[1]), Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).parent / "out")
PX, B = 0.0004, 2000  # km2 per pixel, bootstrap draws
D = pd.read_pickle(W / "rows.pkl")
R = pd.read_csv(W / "read.csv", names=["row", "w", "t", "f5", "d5", "f10", "d10"], parse_dates=["t"])
R["t"] = pd.to_datetime(R.t, utc=True, format="ISO8601"); R = R.sort_values(["row", "w", "t"])
R["p"] = ((R.row != R.row.shift()) | (R.w != R.w.shift()) | ((R.t - R.t.shift()).dt.total_seconds() > 300)).cumsum()  # slices of one pass
P = R.groupby("p").agg(row=("row", "first"), w=("w", "first"), t=("t", "min"), f5=("f5", "sum"), d5=("d5", "sum"), f10=("f10", "sum"), d10=("d10", "sum"))
full = {5: np.pi * 25 / PX, 10: np.pi * 100 / PX}
for r in (5, 10):
    x = P[P[f"f{r}"] + P[f"d{r}"] >= full[r] / 2].groupby(["row", "w"])  # an image counts if it covers half of the circle
    n, m, t0 = x.size(), (x[f"f{r}"].max() * PX).clip(upper=np.pi * r * r), x.t.min()
    for w in ("flood", "control"):
        get = lambda s: s.xs(w, level="w").reindex(D.index) if w in s.index.get_level_values("w") else pd.Series(np.nan, D.index)
        D[f"n_{w}{r}"], D[f"km2_{w}{r}"], D[f"first_{w}{r}"] = get(n).fillna(0).astype(int), get(m), get(t0)
        D[f"show_{w}{r}"] = D[f"km2_{w}{r}"].fillna(0) >= 0.5
D["wait"] = (D.first_flood5.dt.tz_localize(None).dt.normalize() - D.d0).dt.days
D["why"] = np.select([D.show_flood5, D.n_flood5 == 0, D.hidden >= 0.6], ["shown", "no image", "hidden"], "seen, no flood")
C = D[D.c0.notna()]
rng = np.random.default_rng(1)


def boot(x, r=5):
    """share shown in the flood window, in the control window, difference (points), 95% interval by resampling floods"""
    g = pd.DataFrame({"a": x[f"show_flood{r}"].astype(float), "b": x[f"show_control{r}"].astype(float), "e": x.event}).groupby("e").agg(a=("a", "sum"), b=("b", "sum"), n=("a", "size")).to_numpy()
    k = rng.integers(0, len(g), (B, len(g))); s = g[k].sum(1); d = (s[:, 0] - s[:, 1]) / s[:, 2]
    return {"places": len(x), "floods": len(g), "flood": round(100 * x[f"show_flood{r}"].mean(), 1), "control": round(100 * x[f"show_control{r}"].mean(), 1),
            "diff": round(100 * (x[f"show_flood{r}"].mean() - x[f"show_control{r}"].mean()), 1), "lo": round(100 * np.quantile(d, .025), 1), "hi": round(100 * np.quantile(d, .975), 1)}


def paired(x, r=5):
    y = x[(x[f"n_flood{r}"] > 0) & (x[f"n_control{r}"] > 0)]; a, b = y[f"km2_flood{r}"], y[f"km2_control{r}"]
    s = ((a > b) + (a == b) / 2); g = s.groupby(y.event).agg(["sum", "size"]).to_numpy(); k = rng.integers(0, len(g), (B, len(g))); z = g[k].sum(1); d = z[:, 0] / z[:, 1]
    return {"places": len(y), "p": round(s.mean(), 3), "lo": round(np.quantile(d, .025), 3), "hi": round(np.quantile(d, .975), 3), "both zero": round(((a == 0) & (b == 0)).mean(), 3)}


ci = pd.read_json(W / "region.json", typ="series") if (W / "region.json").exists() else {}
C = C.assign(region=C.cc.map(dict(ci)))
cut = lambda s, b, l: pd.cut(s, b, labels=l, right=False)
split = {"kind of harm": {k: C[C[k]] for k in ("deaths", "houses", "displaced")},
         "hidden ground": {k: v for k, v in C.groupby(cut(C.hidden, [0, .3, .6, 1.01], ["under 30%", "30 to 60%", "60% or more"]), observed=True)},
         "size of place": {k: v for k, v in C[C["pop"] > 0].groupby(cut(C["pop"], [1, 1e4, 1e5, 1e9], ["under 10,000", "10,000 to 100,000", "over 100,000"]), observed=True)},
         "people affected or displaced": {"1,000 or more": C[C.people_hit >= 1000], "under 1,000": C[C.people_hit < 1000]},
         "region": {k: v for k, v in C.groupby("region")}, "year": {str(k): v for k, v in C.groupby(C.d0.dt.year)},
         "days to first image": {k: v for k, v in C.groupby(cut(C.wait, [0, 1, 2, 4, 7, 30], ["same day", "1", "2 to 3", "4 to 6", "7 or more"]), observed=True)}}
res = {"rows": len(D), "floods": int(D.event.nunique()), "countries": int(D.cc.nunique()), "main": boot(C), "paired": paired(C), "main 10 km": boot(C, 10), "paired 10 km": paired(C, 10),
       "sure of the place (region matches)": boot(C[C.conf == "a"]), "an image in both windows": boot(C[(C.n_flood5 > 0) & (C.n_control5 > 0)]),
       "why": (100 * D.why.value_counts(normalize=True)).round(1).to_dict(), "why, places": D.why.value_counts().to_dict(),
       "images per window": {"flood": round(C.n_flood5.mean(), 2), "control": round(C.n_control5.mean(), 2)}, "no image share": {"flood": round(100 * (C.n_flood5 == 0).mean(), 1), "control": round(100 * (C.n_control5 == 0).mean(), 1)},
       "splits": {s: {str(k): boot(v) for k, v in g.items() if len(v) >= 30} for s, g in split.items()}}
OUT.mkdir(exist_ok=True); json.dump(res, open(OUT / "result.json", "w"), indent=1)
keep = ["event", "cc", "place", "lat", "lon", "pop", "d0", "d1", "deaths", "houses", "displaced", "affected", "people_hit", "hidden", "n_flood5", "km2_flood5", "km2_flood10", "c0", "n_control5", "km2_control5", "km2_control10", "wait", "why", "conf"]
D[keep].rename(columns=lambda c: c.replace("flood5", "flood").replace("control5", "control").replace("flood10", "flood_10km").replace("control10", "control_10km")).round({"hidden": 3, "km2_flood": 2, "km2_control": 2, "km2_flood_10km": 2, "km2_control_10km": 2, "lat": 4, "lon": 4}).to_csv(OUT / "places.csv", index=False)
print(json.dumps(res, indent=1))
