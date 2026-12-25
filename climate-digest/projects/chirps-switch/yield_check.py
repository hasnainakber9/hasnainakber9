"""Outside check 2: which version's November-March rain explains rain-fed wheat yields better? Uses ../wheat-outlook/data/panel.csv."""
import os, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
p = pd.read_csv(os.path.join(HERE, "../wheat-outlook/data/panel.csv")); p = p[(p.harvest_year <= 2025) & (p.rainfed == 1)].copy()
key = next(c for c in ("unit_id", "unit", "portal_id", "district") if c in p.columns)
mon = ["nov", "dec", "jan", "feb", "mar"]
p["v3"] = p[[f"rain_{m}" for m in mon]].sum(axis=1, min_count=5); p["v2"] = p[[f"rain2_{m}" for m in mon]].sum(axis=1, min_count=5)
q = p.dropna(subset=["yield_t_ha", "v2", "v3"]).copy(); q = q[q.yield_t_ha > 0]
q = q[q.groupby(key).harvest_year.transform("count") >= 20].sort_values([key, "harvest_year"]); q["y"] = np.log(q.yield_t_ha)
def detrend(s): t = np.arange(len(s)); return s - np.polyval(np.polyfit(t, s, 1), t)
for c in ("v2", "v3"): q[c] = q.groupby(key)[c].rank(pct=True)
for c in ("y", "v2", "v3"): q[c] = q.groupby(key)[c].transform(detrend)
r = pd.DataFrame({k: {c: g.y.corr(g[c]) for c in ("v2", "v3")} for k, g in q.groupby(key)}).T
print(f"{len(r)} rain-fed districts, {q.harvest_year.min()}-{q.harvest_year.max()}, {len(q)} district-years")
print(f"median correlation with detrended log yield: v2 {r.v2.median():.3f}, v3 {r.v3.median():.3f}; v3 better in {(r.v3 > r.v2).sum()} of {len(r)}")
by = {y: g[["y", "v2", "v3"]].values for y, g in q.groupby("harvest_year")}; ys = list(by); rng = np.random.default_rng(1); D = []
for _ in range(2000):
    a = np.vstack([by[y] for y in rng.choice(ys, len(ys))]); D.append(np.corrcoef(a[:, 0], a[:, 2])[0, 1] - np.corrcoef(a[:, 0], a[:, 1])[0, 1])
print(f"pooled: v2 {q.y.corr(q.v2):.3f}, v3 {q.y.corr(q.v3):.3f}; difference v3 - v2 {q.y.corr(q.v3) - q.y.corr(q.v2):+.3f} (95% {np.percentile(D, 2.5):+.3f} to {np.percentile(D, 97.5):+.3f}, years resampled)")
