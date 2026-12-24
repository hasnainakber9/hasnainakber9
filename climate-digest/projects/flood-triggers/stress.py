"""Ways the main result could be fooling us. Written after the main result was seen, so these are checks, not new tests."""
import numpy as np, pandas as pd
import analyse as A
d, _ = A.run("houses_damaged"); m = d[d.province.isin(A.MAIN)].copy()
def line(name, x, **k):
    r = {t: A.score(x, t, **k) for t in A.TRIG}; print(f"{name:52s} n={len(x):3d} chance {r['water'][2]:.2f} | " + " | ".join(f"{t} right {r[t][0]:.2f} covered {r[t][1]:.2f}" for t in A.TRIG)); return dict(check=name, n=len(x), chance=r["water"][2], **{f"{t}_right": r[t][0] for t in A.TRIG}, **{f"{t}_covered": r[t][1] for t in A.TRIG})
R = [line("as planned", m)]
R.append(line("without 2010 and 2022", m[~m.year.isin([2010, 2022])]))
R.append(line("without 2010, 2011, 2022 and 2025", m[~m.year.isin([2010, 2011, 2022, 2025])]))
R.append(line("without weak rows (2008, 2009, 2012 Bal., 2015 KP)", m[~((m.year < 2010) | ((m.year == 2012) & (m.province == "Balochistan")) | ((m.year == 2015) & (m.province == "Khyber Pakhtunkhwa")))]))
for s in (1 / 3, 0.2, 0.15): A.SHARE = s; R.append(line(f"line set to pay 1 year in {1 / s:.1f}", m))
A.SHARE = .25
for p in A.MAIN: R.append(line(p + " only", m[m.province == p]))
g = d[~d.province.isin(A.MAIN)]; R.append(line("Gilgit-Baltistan and Azad Kashmir", g))
# damage on a log scale: does the trigger order the small years too?
m["loglos"] = np.log1p(m.loss); print("\nrank agreement by province:"); print(m.groupby("province").apply(lambda q: pd.Series({t: q[t].corr(q.loss_rate, method="spearman") for t in A.TRIG}), include_groups=False).round(2).to_string())
s = m[~m.year.isin([2010, 2022])]; print("without 2010 and 2022:"); print(s.groupby("province").apply(lambda q: pd.Series({t: q[t].corr(q.loss_rate, method="spearman") for t in A.TRIG}), include_groups=False).round(2).to_string())
pd.DataFrame(R).round(3).to_csv("out/stress.csv", index=False)
print("\npayout years (water) against worst years")
for p, q in m.groupby("province"):
    k = A.n_pay(len(q)); print(f"  {p:20s} paid {sorted(q.nlargest(k, 'water').year)}  worst {sorted(q.nlargest(k, 'loss_rate').year)}  rain {sorted(q.nlargest(k, 'rain').year)}  runoff {sorted(q.nlargest(k, 'runoff').year)}")
print(m[["province", "year", "loss", "water", "rain", "runoff"]].sort_values(["province", "year"]).round(1).to_string(index=False))
