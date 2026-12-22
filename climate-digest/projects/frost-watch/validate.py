"""Would a frost alert have worked? Archived GFS forecasts against NOAA station observations, springs 2018-2025.

For each station and lead time:
  raw      the GFS value at the station's grid cell
  fixed    linear correction (observed ~ forecast + season) fitted WITHOUT the year being tested (leave-one-year-out)
  last     persistence: the last night already observed when the forecast is used
  normal   climatology: the average for that date, from the other years
Frost = station night minimum <= 0 C. Frost probability comes from the spread of the correction's errors in the training years.
Stations with one spring of data (2025) cannot be corrected with their own history, so they only get raw scores.
Writes out/skill.csv, out/events.csv, out/results.json
"""
import json, os
import numpy as np, pandas as pd
from scipy.stats import norm
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)
RNG = np.random.default_rng(1)
o = pd.read_csv(os.path.join(HERE, "data", "station_nights.csv"), parse_dates=["night"])
f = pd.read_csv(os.path.join(HERE, "data", "gfs_nights.csv"), parse_dates=["init", "night"])
o = o[(o.n >= 3) & o.night.dt.month.isin([2, 3, 4, 5])]
m = f.merge(o[["station", "night", "tmin"]], on=["station", "night"])
m = m[m.night.dt.month.isin([2, 3, 4])]
m["year"] = m.night.dt.year; m["doy"] = m.night.dt.dayofyear
obs = o.set_index(["station", "night"]).tmin
# Last night observed when the 00 UTC run is used is the night of the init date itself.
m["last"] = [obs.get((s, i.normalize()), np.nan) for s, i in zip(m.station, m.init)]
X = lambda d: np.column_stack([np.ones(len(d)), d.tmin_f, (d.doy - 75) / 30, ((d.doy - 75) / 30) ** 2])
C = lambda d: np.column_stack([np.ones(len(d)), (d.doy - 75) / 30, ((d.doy - 75) / 30) ** 2])
parts = []
for (s, l), g in m.groupby(["station", "lead"]):
    g = g.copy(); g[["fixed", "normal", "p", "p_clim"]] = np.nan
    if g.year.nunique() >= 4:
        for y in g.year.unique():
            tr, te = g[g.year != y], g[g.year == y]
            b, *_ = np.linalg.lstsq(X(tr), tr.tmin, rcond=None); sd = (tr.tmin - X(tr) @ b).std(ddof=4)
            c, *_ = np.linalg.lstsq(C(tr), tr.tmin, rcond=None); sc = (tr.tmin - C(tr) @ c).std(ddof=3)
            g.loc[te.index, "fixed"] = X(te) @ b; g.loc[te.index, "p"] = norm.cdf((0 - X(te) @ b) / sd)
            g.loc[te.index, "normal"] = C(te) @ c; g.loc[te.index, "p_clim"] = norm.cdf((0 - C(te) @ c) / sc)
    parts.append(g)
m = pd.concat(parts)
rows = []
for (s, l), g in m.groupby(["station", "lead"]):
    r = {"station": s, "lead": l, "nights": len(g), "years": g.year.nunique(), "frost_nights": int((g.tmin <= 0).sum()),
         "bias_raw": (g.tmin_f - g.tmin).mean(), "mae_raw": (g.tmin_f - g.tmin).abs().mean(), "corr": g.tmin_f.corr(g.tmin)}
    if g.fixed.notna().any():
        h = g.dropna(subset=["last"])
        r |= {"mae_fixed": (g.fixed - g.tmin).abs().mean(), "mae_normal": (g.normal - g.tmin).abs().mean(), "mae_last": (h["last"] - h.tmin).abs().mean()}
    rows.append(r)
sk = pd.DataFrame(rows).round(2); sk.to_csv(os.path.join(OUT, "skill.csv"), index=False); print(sk.to_string(index=False))

def scores(g, thr):
    ev, al = g.tmin <= 0, g.p >= thr
    return ev.sum(), al.sum(), (ev & al).sum()
ev_rows = []
for s in ("Chitral", "Drosh"):
    for l in (1, 2, 3, 5):
        g = m[(m.station == s) & (m.lead == l)].dropna(subset=["p"])
        bs = ((g.p - (g.tmin <= 0)) ** 2).mean(); bc = ((g.p_clim - (g.tmin <= 0)) ** 2).mean()
        ys = g.year.unique(); dr = []
        for _ in range(2000):
            t = pd.concat([g[g.year == y] for y in RNG.choice(ys, len(ys))])
            dr.append(1 - ((t.p - (t.tmin <= 0)) ** 2).mean() / ((t.p_clim - (t.tmin <= 0)) ** 2).mean())
        lo, hi = np.nanpercentile(dr, [2.5, 97.5])
        for thr in (0.2, 0.3, 0.5):
            e, a, h = scores(g, thr)
            ev_rows.append({"station": s, "lead": l, "alert_if_prob_at_least": thr, "frost_nights": e, "alerts": a, "caught": h, "missed": e - h, "false_alarms": a - h,
                            "caught_pct": round(100 * h / e, 0) if e else None, "false_alarm_pct_of_alerts": round(100 * (a - h) / a, 0) if a else None,
                            "brier_skill": round(1 - bs / bc, 2), "bss_lo": round(lo, 2), "bss_hi": round(hi, 2)})
ev = pd.DataFrame(ev_rows); ev.to_csv(os.path.join(OUT, "events.csv"), index=False); print(ev.to_string(index=False))
for s in ("Chitral", "Drosh"):
    g = m[(m.station == s) & (m.lead == 1)]
    print(s, "frost nights by month", g[g.tmin <= 0].groupby(g.night.dt.month).size().to_dict(), "nights <= -2.2:", int((g.tmin <= -2.2).sum()), "after 10 March:", int(((g.tmin <= 0) & (g.doy >= 69)).sum()))
m.to_csv(os.path.join(HERE, "data", "matched.csv"), index=False)
