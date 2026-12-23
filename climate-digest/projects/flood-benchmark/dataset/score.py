"""Score a list of predictions.

python3 score.py predictions.csv [--on storms|USA|BRA|abroad]

predictions.csv has three columns: flood, area, score. A higher score means more damage per 1,000 people. Any scale will do, because only the order counts.
Two numbers come out, each an average over floods with a 95% interval from resampling storms:
  agreement  Spearman rank correlation between the scores and damaged homes per 1,000 people
  found      share of all damaged homes in the first fifth of areas, when areas are ordered by score x people
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent


def tables():
    k = {"area": str}
    return pd.read_csv(HERE / "floods.csv"), pd.read_csv(HERE / "areas.csv.gz", dtype=k), pd.read_csv(HERE / "areas_abroad.csv", dtype=k)


def spearman(x, y):
    x, y = pd.Series(x).rank().to_numpy(), pd.Series(y).rank().to_numpy()
    return 0.0 if x.std() == 0 or y.std() == 0 else float(np.corrcoef(x, y)[0, 1])


def found(score, homes, top=0.2):
    g = pd.DataFrame({"s": score, "h": homes}).groupby("s").h.agg(["sum", "size"]).sort_index(ascending=False)
    before = g["size"].cumsum() - g["size"]  # ties are shared out evenly
    return float((g["sum"] * ((top * len(homes) - before) / g["size"]).clip(0, 1)).sum() / np.sum(homes))


def scored(on="storms"):
    """The rows that count: floods with enough images, areas that the radar saw."""
    f, a, x = tables()
    if on == "abroad":
        return x[x.radar_seen >= 0.5].assign(storm=lambda t: t.flood)
    a = a.merge(f[["flood", "storm", "fold", "scored"]], on="flood")
    a = a[(a.scored == 1) & (a.radar_seen >= 0.5)]
    return a if on == "storms" else a[a.country == on]


def evaluate(p, on="storms", n=4000):
    d = scored(on).merge(p[["flood", "area", "score"]].astype({"area": str}), on=["flood", "area"], how="left")
    if d.score.isna().any():
        raise SystemExit(f"{int(d.score.isna().sum())} of {len(d)} areas have no score")
    lift = d.groupby("flood").score.transform("min")
    d["count"] = (d.score - lift + 1e-9) * d.people
    r = pd.DataFrame([dict(flood=k, storm=g.storm.iloc[0], agreement=spearman(g.score, g.damage_per_1000), found=found(g["count"], g.homes_damaged)) for k, g in d.groupby("flood")])
    s = r.groupby("storm")[["agreement", "found"]].sum()
    m = r.groupby("storm").size().to_numpy()[:, None]
    i = np.random.default_rng(0).integers(0, len(s), (n, len(s)))
    b = s.to_numpy()[i].sum(1) / m[i].sum(1)
    return r, pd.DataFrame({"mean": r[["agreement", "found"]].mean(), "low": np.percentile(b, 2.5, 0), "high": np.percentile(b, 97.5, 0)})


if __name__ == "__main__":
    q = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    q.add_argument("predictions")
    q.add_argument("--on", default="storms", choices=["storms", "USA", "BRA", "abroad"])
    o = q.parse_args()
    r, t = evaluate(pd.read_csv(o.predictions, dtype={"area": str}), o.on)
    print(len(r), "floods")
    print(t.round(3).to_string())
