"""Two possible fixes for the frost alert, tested the same leave-one-year-out way as validate.py.

A. Add last night's observed minimum (a local thermometer) to the correction. Chitral and Drosh, 2018-2025.
B. ECMWF's IFS open forecast instead of GFS. Its Earth Engine archive starts in Nov 2024, so only spring 2025 can be
   compared: same nights, same stations, after removing each model's average error at each station.
Writes out/improve.json, data/ifs_nights.csv
"""
import json, os, sys
import numpy as np, pandas as pd
from scipy.stats import norm
HERE = os.path.dirname(os.path.abspath(__file__)); RNG = np.random.default_rng(2)
m = pd.read_csv(os.path.join(HERE, "data", "matched.csv"), parse_dates=["init", "night"])
res = {"thermometer": []}
def design(d, extra):
    s = (d.doy - 75) / 30
    return np.column_stack([np.ones(len(d)), d.tmin_f, s, s ** 2] + ([d["last"]] if extra else []))
def loyo(g, extra):
    p, q = pd.Series(np.nan, g.index), pd.Series(np.nan, g.index)
    for y in g.year.unique():
        tr, te = g[g.year != y], g[g.year == y]
        b, *_ = np.linalg.lstsq(design(tr, extra), tr.tmin, rcond=None)
        e = tr.tmin - design(tr, extra) @ b
        q[te.index] = design(te, extra) @ b; p[te.index] = norm.cdf(-q[te.index] / e.std(ddof=4 + extra))
    return q, p
for s in ("Chitral", "Drosh"):
    for l in (1, 2, 3):
        g = m[(m.station == s) & (m.lead == l)].dropna(subset=["last", "p_clim"]).copy()
        ev = (g.tmin <= 0).astype(float); r = {"station": s, "lead": l, "nights": len(g), "frost_nights": int(ev.sum())}
        for name, extra in (("forecast", 0), ("forecast_plus_thermometer", 1)):
            q, p = loyo(g, extra); a = p >= 0.3
            d = []
            for _ in range(1000):
                i = np.concatenate([g.index[g.year == y] for y in RNG.choice(g.year.unique(), g.year.nunique())])
                d.append(1 - ((p[i] - ev[i]) ** 2).mean() / ((g.p_clim[i] - ev[i]) ** 2).mean())
            r[name] = {"mae": round((q - g.tmin).abs().mean(), 2), "caught": int((a & (ev == 1)).sum()), "alerts": int(a.sum()),
                       "false_alarms": int((a & (ev == 0)).sum()), "brier_skill_vs_normal": round(1 - ((p - ev) ** 2).mean() / ((g.p_clim - ev) ** 2).mean(), 2),
                       "ci": [round(x, 2) for x in np.nanpercentile(d, [2.5, 97.5])]}
        res["thermometer"].append(r); print(json.dumps(r))
# B
fi = os.path.join(HERE, "data", "ifs_nights.csv")
if not os.path.exists(fi):
    sys.path.insert(0, os.path.join(HERE, "..", "..", "tools")); import ee_auth; ee = ee_auth.init()
    from ast import literal_eval; import re
    ST = literal_eval(re.search(r"ST = (\{.*?\})", open(os.path.join(HERE, "get_forecasts.py")).read(), re.S).group(1))
    fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([v[1], v[0]]), {"station": k}) for k, v in ST.items()])
    c0 = ee.ImageCollection("ECMWF/NRT_FORECAST/IFS/OPER"); x = c0.filterDate("2025-03-10", "2025-03-11").first()
    print(x.propertyNames().getInfo(), [b for b in x.bandNames().getInfo() if "temp" in b][:8], x.id().getInfo())
    H = {21: 1, 24: 1, 27: 1, 45: 2, 48: 2, 51: 2, 69: 3, 72: 3, 75: 3}; rows = []
    for mo in (2, 3, 4):
        a = ee.Date.fromYMD(2025, mo, 1)
        c = c0.filterDate(a, a.advance(1, "month")).filter(ee.Filter.inList("forecast_hours", list(H))).select(["temperature_2m_sfc"])
        def f(im):
            return im.reduceRegions(fc, ee.Reducer.first(), 1000).map(lambda z: ee.Feature(None, {"station": z.get("station"), "t": z.get("first"), "init": im.get("creation_time"), "fh": im.get("forecast_hours")}))
        r = [z["properties"] for z in c.map(f).flatten().toList(20000).getInfo()]; rows += r; print(mo, len(r), flush=True)
    d = pd.DataFrame(rows); d["init"] = pd.to_datetime(d.init, unit="ms"); d = d[d.init.dt.hour == 0]; d["lead"] = d.fh.map(H)
    d = d.groupby(["station", "init", "lead"]).t.agg(["min", "count"]).reset_index(); d = d[d["count"] == 3].rename(columns={"min": "ifs"})
    d.drop(columns="count").to_csv(fi, index=False)
d = pd.read_csv(fi, parse_dates=["init"])
if d.ifs.mean() > 150: d["ifs"] -= 273.15
z = m[m.year == 2025].merge(d, on=["station", "init", "lead"]); out = []
for (s, l), g in z.groupby(["station", "lead"]):
    if len(g) < 30: continue
    e1, e2 = g.tmin_f - g.tmin, g.ifs - g.tmin
    out.append({"station": s, "lead": l, "nights": len(g), "gfs_bias": round(e1.mean(), 1), "ifs_bias": round(e2.mean(), 1), "gfs_error_sd": round(e1.std(), 2), "ifs_error_sd": round(e2.std(), 2),
                "gfs_corr": round(g.tmin_f.corr(g.tmin), 2), "ifs_corr": round(g.ifs.corr(g.tmin), 2)})
print(pd.DataFrame(out).to_string(index=False)); res["ifs_vs_gfs_2025"] = out
json.dump(res, open(os.path.join(HERE, "out", "improve.json"), "w"), indent=1)
