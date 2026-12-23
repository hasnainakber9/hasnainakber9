"""Shared functions for the analysis and the outlook. Everything here follows PLAN.md."""
import os
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
DATA = os.path.join(ROOT, "data"); OUT = os.path.join(ROOT, "out"); FIG = os.path.join(ROOT, "figures")
SEED = 20261223; NBOOT = 5000
MIN_YEARS = 15          # a unit needs this many harvest years in the test period
MIN_AREA = 1.0          # thousand hectares; smaller unit-years are dropped

# Models. Predictors ending in "_z" are standard scores within the unit (training years only); ENSO stays in deg C.
MODELS = {
    "D1 ONI": ["oni_son"],
    "D2 Oct-Dec rain": ["rain_ond_z"],
    "D3 ONI + Oct-Dec rain": ["oni_son", "rain_ond_z"],
    "D2b Oct-Nov rain": ["rain_on_z"],
    "D3b ONI + Oct-Nov rain": ["oni_son", "rain_on_z"],
    "M1 NDVI": ["ndvi_t033_z"],
    "M2 rain + NDVI + Feb heat": ["rain_nf_z", "ndvi_t033_z", "tmax_feb_z"],
    "M3 ONI + rain + NDVI + Feb heat": ["oni_ndj", "rain_nf_z", "ndvi_t033_z", "tmax_feb_z"],
    # checks, not part of the verdict
    "D1r RONI": ["roni_son"],
    "D3r RONI + Oct-Dec rain": ["roni_son", "rain_ond_z"],
    "M3r RONI + rain + NDVI + Feb heat": ["roni_ndj", "rain_nf_z", "ndvi_t033_z", "tmax_feb_z"],
    "M2v2 rain (CHIRPS v2) + NDVI + Feb heat": ["rain2_nf_z", "ndvi_t033_z", "tmax_feb_z"],
    "M0 Nov-Feb rain": ["rain_nf_z"],
    "M0h Feb heat": ["tmax_feb_z"],
    # added after the first run, exploratory (see PLAN.md, "Changes made after the first run")
    "X1 mid-March: NDVI of 18 Feb to 5 Mar": ["ndvi_t049_z"],
    "X2 mid-March: Nov-Feb rain + later NDVI + Feb heat": ["rain_nf_z", "ndvi_t049_z", "tmax_feb_z"],
    "X3 after the season: Nov-Mar rain + March heat": ["rain_nm_z", "tmax_mar_z"],
    "X4 after the season: Nov-Mar rain + later NDVI + March heat + hot days": ["rain_nm_z", "ndvi_t049_z", "tmax_mar_z", "hot30_mar_z"],
}
MAIN = {"December": "D3 ONI + Oct-Dec rain", "March": "M3 ONI + rain + NDVI + Feb heat"}
ZVARS = ["rain_ond", "rain_on", "rain_nf", "rain_nm", "rain2_ond", "rain2_nf", "ndvi_t033", "ndvi_t049", "ndvi_a041", "tmax_feb", "tmax_mar", "hot30_mar"]


def load_panel(path=None):
    p = pd.read_csv(path or os.path.join(DATA, "panel.csv"))
    p["province"] = p.province.replace({"Islamabad": "Punjab"})          # Islamabad is reported inside Punjab's Rawalpindi division
    return p


def sample(panel, y0, y1, provinces=None, need=()):
    """Unit-years with a yield in [y0, y1], area above the floor, all needed predictors present, units with enough years."""
    d = panel[panel.harvest_year.between(y0, y1) & panel.yield_t_ha.notna() & (panel.area_000ha >= MIN_AREA)].copy()
    if provinces: d = d[d.province.isin(provinces)]
    for c in need: d = d[d[c].notna()]
    n = d.groupby("unit_id").harvest_year.transform("count")
    return d[n >= MIN_YEARS].sort_values(["unit_id", "harvest_year"]).reset_index(drop=True)


def fold(d, test_year, zvars):
    """Leave one year out. Trend and standard scores are fitted on the other years of the same unit.
    Returns the whole sample with: trend (t/ha), anom (% gap from trend), *_z columns, and is_test."""
    d = d.copy(); tr = d.harvest_year != test_year
    yr = d.harvest_year.values.astype(float); y = d.yield_t_ha.values; uid = d.unit_id.values
    trend = np.full(len(d), np.nan); Z = {v: np.full(len(d), np.nan) for v in zvars}
    for u in np.unique(uid):
        m = uid == u; mt = m & tr.values
        if mt.sum() < 5: continue
        b = np.polyfit(yr[mt], y[mt], 1); trend[m] = np.polyval(b, yr[m])
        for v in zvars:
            x = d[v].values; mu = np.nanmean(x[mt]); sd = np.nanstd(x[mt], ddof=1)
            Z[v][m] = (x[m] - mu) / sd if sd > 0 else 0.0
    d["trend"] = trend; d["anom"] = 100 * (d.yield_t_ha / d.trend - 1)
    for v in zvars: d[v + "_z"] = Z[v]
    d["is_test"] = ~tr.values
    return d


def ols(X, y):
    X1 = np.c_[np.ones(len(X)), X]; b = np.linalg.lstsq(X1, y, rcond=None)[0]; return b


def loyo(d, models=MODELS, zvars=None, groups=("rainfed",)):
    """Leave-one-year-out predictions for every model. Slopes are fitted separately for rain-fed and irrigated units.
    Returns one row per unit-year with the actual anomaly and one prediction column per model."""
    zvars = zvars or [v for v in ZVARS if v in d.columns and d[v].notna().any()]
    out = []
    for t in sorted(d.harvest_year.unique()):
        f = fold(d, t, zvars); te = f[f.is_test].copy(); tr = f[~f.is_test]
        for name, xs in models.items():
            if any(x not in f.columns for x in xs): continue
            te[name] = np.nan
            for g in (0, 1):
                a = tr[(tr.rainfed == g)].dropna(subset=xs + ["anom"]); b_ = te.rainfed == g
                if len(a) < 20 or not b_.any(): continue
                coef = ols(a[xs].values, a.anom.values)
                te.loc[b_, name] = coef[0] + te.loc[b_, xs].values @ coef[1:]
        out.append(te)
    return pd.concat(out, ignore_index=True)


def skill(pred, name, mask=None, rng=None, nboot=NBOOT):
    """Skill of one model against the zero-anomaly baseline: 1 - RMSE_model / RMSE_baseline, with a bootstrap over years."""
    p = pred if mask is None else pred[mask]; p = p.dropna(subset=[name, "anom"])
    g = p.assign(se_m=(p.anom - p[name]) ** 2, se_b=p.anom ** 2, ae_m=(p.anom - p[name]).abs(), ae_b=p.anom.abs()).groupby("harvest_year")[["se_m", "se_b", "ae_m", "ae_b"]].agg(["sum", "count"])
    sm, sb, n = g[("se_m", "sum")].values, g[("se_b", "sum")].values, g[("se_m", "count")].values
    am, ab = g[("ae_m", "sum")].values, g[("ae_b", "sum")].values
    res = {"n": int(n.sum()), "years": int(len(n)), "rmse_model": float(np.sqrt(sm.sum() / n.sum())), "rmse_baseline": float(np.sqrt(sb.sum() / n.sum())),
           "skill": float(1 - np.sqrt(sm.sum() / sb.sum())), "mae_skill": float(1 - am.sum() / ab.sum()), "corr": float(np.corrcoef(p.anom, p[name])[0, 1])}
    rng = rng or np.random.default_rng(SEED); idx = rng.integers(0, len(n), size=(nboot, len(n)))
    bs = 1 - np.sqrt(sm[idx].sum(1) / sb[idx].sum(1)); res["lo95"], res["hi95"] = [float(x) for x in np.percentile(bs, [2.5, 97.5])]
    res["share_boot_above_0"] = float((bs > 0).mean())
    return res


def verdict(s):
    return "useful" if (s["skill"] >= 0.10 and s["lo95"] > 0) else "not useful"


def aggregate(pred, name, by="province"):
    """Area-weighted mean anomaly by year (weights: area x trend yield, i.e. expected tonnes). Returns actual and predicted."""
    p = pred.dropna(subset=[name, "anom"]).copy(); p["w"] = p.area_000ha * p.trend
    rows = []
    for (k, y), g in p.groupby([by, "harvest_year"]) if by else [(("all", y), g) for y, g in p.groupby("harvest_year")]:
        rows.append({by or "set": k, "harvest_year": y, "anom": float(np.average(g.anom, weights=g.w)), name: float(np.average(g[name], weights=g.w)),
                     "trend_production_000t": float(g.w.sum()), "area_000ha": float(g.area_000ha.sum())})
    return pd.DataFrame(rows)


# ---- a second set of units for the long record (Punjab, borders as in 1982) -------------------------------------------
PUNJAB_1982 = {52: 51, 53: 51,            # Chakwal (1985) was cut from Attock and Jhelum: the three are one unit
               47: 49, 48: 49,            # Khanewal (1985) and Lodhran (1991) from Multan
               41: 42, 56: 57,            # Narowal (1991) from Sialkot; Pakpattan (1990) from Sahiwal
               39: 37, 40: 38,            # Hafizabad (1993) from Gujranwala; Mandi Bahauddin (1993) from Gujrat
               33: 35, 45: 46}            # Chiniot (2009) from Jhang; Nankana Sahib (2005) from Sheikhupura
PUNJAB_1982_NAMES = {51: "Attock + Jhelum + Chakwal", 49: "Multan + Khanewal + Lodhran", 42: "Sialkot + Narowal", 57: "Sahiwal + Pakpattan",
                     37: "Gujranwala + Hafizabad", 38: "Gujrat + Mandi Bahauddin", 35: "Jhang + Chiniot", 46: "Sheikhupura + Nankana Sahib"}


def long_punjab_panel():
    """Unit x year table for Punjab and Islamabad with 1982 borders, built from the district-level files."""
    W = pd.read_csv(os.path.join(DATA, "wheat_by_district.csv")); W = W[W.province.isin(["Punjab", "Islamabad"])].copy()
    W["unit_id"] = W.portal_id.map(lambda i: PUNJAB_1982.get(i, i))
    names = W.drop_duplicates("portal_id").set_index("portal_id").district.to_dict()
    U = W.groupby(["unit_id", "harvest_year"], as_index=False).agg(area_000ha=("area_000ha", "sum"), production_000t=("production_000t", "sum"), n_districts=("portal_id", "nunique"))
    U["yield_t_ha"] = U.production_000t / U.area_000ha; U["unit"] = U.unit_id.map(lambda u: PUNJAB_1982_NAMES.get(u, names.get(u, str(u)))); U["province"] = "Punjab"
    I = pd.read_csv(os.path.join(DATA, "wheat_area_irrigated_unirrigated_2011_2014.csv")); I["unit_id"] = I.portal_id.map(lambda i: PUNJAB_1982.get(i, i))
    sh = I.groupby("unit_id")[["irrigated", "unirrigated"]].sum(); sh = (sh.unirrigated / (sh.irrigated + sh.unirrigated)).rename("rainfed_share_used")
    U = U.merge(sh, on="unit_id", how="left"); U["rainfed"] = (U.rainfed_share_used >= 0.5).astype(int)
    K = pd.read_csv(os.path.join(DATA, "cropland_classes_by_district.csv")); K["crop_px"] = K[[f"class_{i}" for i in range(1, 6)]].sum(axis=1)
    C = pd.read_csv(os.path.join(DATA, "climate_by_district.csv")).merge(K[["portal_id", "crop_px"]], on="portal_id"); C = C[C.portal_id.isin(W.portal_id.unique())].copy()
    C["unit_id"] = C.portal_id.map(lambda i: PUNJAB_1982.get(i, i)); val = [c for c in C.columns if c not in ("portal_id", "harvest_year", "unit_id", "crop_px")]
    for c in val: C[c + "_w"] = C[c] * C.crop_px
    g = C.groupby(["unit_id", "harvest_year"]); CU = (g[[c + "_w" for c in val]].sum(min_count=1).values / g.crop_px.sum().values[:, None])
    CU = pd.DataFrame(CU, columns=val, index=g.size().index).reset_index()
    for v, pre in (("", "rain_"), ("2", "rain2_")):
        CU[f"rain{v}_on"] = CU[[pre + "oct", pre + "nov"]].sum(axis=1, min_count=2); CU[f"rain{v}_ond"] = CU[[pre + "oct", pre + "nov", pre + "dec"]].sum(axis=1, min_count=3)
        CU[f"rain{v}_nf"] = CU[[pre + "nov", pre + "dec", pre + "jan", pre + "feb"]].sum(axis=1, min_count=4)
        CU[f"rain{v}_nm"] = CU[[pre + "nov", pre + "dec", pre + "jan", pre + "feb", pre + "mar"]].sum(axis=1, min_count=5)
    E = pd.read_csv(os.path.join(DATA, "enso_by_harvest_year.csv"))
    return U.merge(CU, on=["unit_id", "harvest_year"], how="left").merge(E, on="harvest_year", how="left")
