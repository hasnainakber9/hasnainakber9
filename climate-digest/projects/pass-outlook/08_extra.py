"""Step 8. Checks added AFTER the plan (exploratory; they do not change the verdict).

  1. A fifth forecast date, 1 May, for the main model (M1) and for snow water.
  2. How much of the date is set by spring weather: M1 on 1 April plus the April-May mean temperature,
     which is only known afterwards. This is a ceiling, not a forecast.
  3. Trend of the snow-free date, 2001-2026, in days per decade.
  4. Dates in El Nino winters (Sep-Nov ONI >= 0.5, and >= 1.5) against the other winters.
  5. ENSO alone on 23 December, with its bootstrap interval.
Output: out/extra_checks.csv
"""
import os
import numpy as np, pandas as pd
from scipy import stats
import lib
from lib import ROADS, POOLED, O

lib.FDATES["1 May"] = (5, 1, "JFM", 0)
P = lib.build_predictors()
e = pd.read_csv(os.path.join(lib.D, "era5land_daily.csv"), parse_dates=["date"])
tam = e[e.date.dt.month.isin([4, 5])].groupby(["road", "winter"]).t2m_c.mean()
y_all = lib.targets("D1")
en = pd.read_csv(os.path.join(lib.D, "enso.csv")); son = en[en.season == "SON"].assign(winter=lambda d: d.year + 1).set_index("winter").oni
rows, pool = [], {}
for road in ROADS:
    y = y_all.loc[road]
    for fd, cols, tag in (("1 May", ["sf"], "M1 on 1 May"), ("1 May", ["swe"], "snow water on 1 May"),
                          ("1 Apr", ["sf", "t_aprmay"], "M1 on 1 Apr + Apr-May temperature (hindsight)"),
                          ("23 Dec", ["oni"], "ONI alone on 23 Dec"), ("23 Dec", ["roni"], "RONI alone on 23 Dec")):
        p = P[(P.road == road) & (P.fdate == fd) & (P.winter <= 2026)].set_index("winter")
        p["t_aprmay"] = tam.loc[road].reindex(p.index); d = p.join(y.rename("y")).dropna(subset=["y"] + cols)
        yy = d.y.values; pr = lib.loo_ols(d[cols].values, yy); cl = lib.loo_clim(yy)
        em, ec = np.abs(pr - yy), np.abs(cl - yy); g, lo, hi = lib.boot_gain(em, ec)
        rows.append(dict(check=tag, road=road, n=len(yy), mae_model=round(em.mean(), 1), mae_average=round(ec.mean(), 1),
                         gain=round(g, 3), gain_p5=round(lo, 3), gain_p95=round(hi, 3)))
        pool.setdefault(tag, {})[road] = (pd.Series(em, d.index), pd.Series(ec, d.index))
    yrs = y.index.values.astype(float); sl = stats.linregress(yrs, y.values)
    rows.append(dict(check="trend, days per decade", road=road, n=len(y), value=round(10 * sl.slope, 1), p_value=round(sl.pvalue, 3)))
    for label, thr in (("El Nino winters (Sep-Nov ONI >= 0.5)", 0.5), ("strong El Nino winters (Sep-Nov ONI >= 1.5)", 1.5)):
        o = son.reindex(y.index); grp = y[o >= thr]; rest = y[o < thr]
        rows.append(dict(check=label + ": mean date minus other winters, days", road=road, n=len(grp),
                         value=round(grp.mean() - rest.mean(), 1), years=" ".join(map(str, grp.index)),
                         later_than_median=int((grp > y.median()).sum())))
for tag, d in pool.items():
    EM = pd.concat({r: d[r][0] for r in POOLED}, axis=1); EC = pd.concat({r: d[r][1] for r in POOLED}, axis=1)
    g, lo, hi = lib.boot_gain(EM.values, EC.values)
    rows.append(dict(check=tag, road="pooled (4 roads)", n=len(EM), mae_model=round(np.nanmean(EM.values), 1), mae_average=round(np.nanmean(EC.values), 1),
                     gain=round(g, 3), gain_p5=round(lo, 3), gain_p95=round(hi, 3)))
X = pd.DataFrame(rows).sort_values(["check", "road"])
X.to_csv(os.path.join(O, "extra_checks.csv"), index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60)
print(X.to_string(index=False))
