"""How early does the water trigger know, and do other satellites agree? Checks made after the main result."""
import numpy as np, pandas as pd
import analyse as A
d = A.table("houses_damaged"); d = d[d.province.isin(A.MAIN)]; rows = []
base = d[["province", "year", "loss", "loss_rate", "population"]]
t = pd.read_csv("data/water_timing.csv"); full = d[["province", "year", "water"]].assign(seen_to="31 Oct")
def rec(name, x, k="water"):
    h, c, ch = A.score(x, k); rows.append(dict(check=name, years=x.year.nunique(), n=len(x), right_payouts=h, loss_covered=c, chance=ch)); print(f"{name:46s} n={len(x)} right {h:.2f} covered {c:.2f} chance {ch:.2f}")
print("How early? (Terra, water seen up to the date)")
for e in ("28 Aug", "14 Sep", "30 Sep"): rec("seen to " + e, base.merge(t[t.seen_to == e], on=["province", "year"]))
rec("seen to 31 Oct (the planned trigger)", d)
print("\nOther satellites")
s = pd.read_csv("data/water_sensors.csv")
for q in ("aqua", "viirs"):
    x = base.merge(s[s.sensor == q], on=["province", "year"]); rec(f"{q}", x); y = d.merge(x[["province", "year"]], on=["province", "year"]); rec(f"  Terra, same years as {q}", y)
    a = pd.read_csv("data/trigger_water.csv").assign(terra=lambda z: 1000 * z.people / z.population).merge(s[s.sensor == q], on=["province", "year"]); a = a[a.province.isin(A.MAIN)]
    for p, g in a.groupby("province"):
        n = A.n_pay(len(g)); print(f"    {p:20s} rank agreement with Terra {g.terra.corr(g.water, method='spearman'):.2f}, same payout years {len(set(g.nlargest(n, 'terra').year) & set(g.nlargest(n, 'water').year))} of {n}; ratio to Terra {g.water.sum() / g.terra.sum():.2f}")
pd.DataFrame(rows).round(3).to_csv("out/practical.csv", index=False)
# the money view: a policy that pays a fixed sum in each payout year
print("\nPayouts in the strict test (line set without the year being tested)")
for k in A.TRIG:
    w = A.without_test_year(d, k); g = w.groupby("province").apply(lambda q: pd.Series(dict(paid=q.pays.sum(), needless=(q.pays & ~q.bad).sum(), missed=(~q.pays & q.bad).sum())), include_groups=False); m = w[(~w.pays) & w.bad]; f = w[w.pays & ~w.bad]
    print(f"  {k:7s} paid {int(w.pays.sum())}, needless {int((w.pays & ~w.bad).sum())} {[(r.province[:6], int(r.year)) for r in f.itertuples()]}, missed {len(m)} {[(r.province[:6], int(r.year)) for r in m.itertuples()]}")
