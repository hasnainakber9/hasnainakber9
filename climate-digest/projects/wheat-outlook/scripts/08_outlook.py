"""Step 8. What can be said today about the 2027 harvest, following the rule in PLAN.md.

The December verdict decides the form of the outlook:
  "useful"      -> expected anomaly per district with an 80% interval.
  "not useful"  -> "no reliable signal yet": trend yield, the range that held 80% of past anomalies, what has been
                   observed so far (ENSO, October-November rain), and what the 1 March update can and cannot add.
The number the failed December model would give is written to the CSV in a column marked "not reliable", so that
anyone can see why it is not used.

Outputs: out/outlook_2027.csv, out/outlook_2027_provinces.csv, out/outlook_2027_summary.json
Run: python3 scripts/08_outlook.py
"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c

S = json.load(open(os.path.join(c.OUT, "summary.json"))); O = {}
panel = c.load_panel(); E = pd.read_csv(os.path.join(c.DATA, "enso_by_harvest_year.csv")).set_index("harvest_year")
P = pd.read_csv(os.path.join(c.OUT, "loyo_predictions.csv")); P = P[P.set == "Pakistan (4 provinces)"]
TARGET, LAST = 2027, int(panel[panel.yield_t_ha.notna()].harvest_year.max())
dec_verdicts = {g: S[f"skill::Pakistan (4 provinces)::{g}::{c.MAIN['December']}"]["verdict_rule"] for g in ("rain-fed", "irrigated", "all")}
dec_verdicts_punjab = {g: S[f"skill::Punjab::{g}::{c.MAIN['December']}"]["verdict_rule"] for g in ("rain-fed", "irrigated", "all")}
O["december_verdict"] = {"Pakistan (4 provinces)": dec_verdicts, "Punjab": dec_verdicts_punjab}
useful_now = dec_verdicts["all"] == "useful"
O["status"] = "outlook issued" if useful_now else "no reliable signal yet"

# ---- ENSO so far, placed in the record since 1950 ----------------------------------------------------------------------
for k in ("oni_son", "roni_son"):
    s = E[k].dropna(); cur = float(s.loc[TARGET]); past = s[s.index < TARGET]
    O[k] = {"value": cur, "rank_from_top": int((past > cur).sum()) + 1, "years_in_record": int(len(s)), "record_start": int(s.index.min()) - 1,
            "largest_before": float(past.max()), "largest_before_harvest_year": int(past.idxmax()),
            "largest_in_test_2001_2025": float(past[(past.index >= 2001) & (past.index <= 2025)].max())}

# ---- per unit: trend, past range, rain so far ----------------------------------------------------------------------------
d = c.sample(panel, 2001, LAST)                                            # every unit with 15+ years of yield
rows = []
for u, g in d.groupby("unit_id"):
    b = np.polyfit(g.harvest_year, g.yield_t_ha, 1); trend27 = float(np.polyval(b, TARGET))
    a = P[P.unit_id == u].anom.dropna()                                     # leave-one-year-out anomalies of this unit
    pu = panel[panel.unit_id == u].set_index("harvest_year")
    r = {"province": g.province.iloc[0], "unit_id": int(u), "district": g.unit.iloc[0], "rainfed": int(g.rainfed.iloc[0]), "rainfed_share": float(g.rainfed_share_used.iloc[0]),
         "years_of_data": int(len(g)), "last_yield_year": int(g.harvest_year.max()), "last_yield_t_ha": float(g.yield_t_ha.iloc[-1]),
         "trend_yield_2027_t_ha": trend27, "trend_change_t_ha_per_year": float(b[0]),
         "area_mean_2021_2025_000ha": float(g[g.harvest_year >= 2021].area_000ha.mean()),
         "past_anomaly_p10_pct": float(np.percentile(a, 10)) if len(a) >= 15 else np.nan, "past_anomaly_p90_pct": float(np.percentile(a, 90)) if len(a) >= 15 else np.nan,
         "past_anomaly_sd_pct": float(a.std()) if len(a) >= 15 else np.nan}
    for v, lab in (("rain_on", "chirps3"), ("rain2_on", "chirps2")):         # October-November rain so far, against harvest years 1982-2026
        h = pu[v].loc[1982:2026].dropna(); cur = pu[v].get(TARGET, np.nan)
        r[f"rain_oct_nov_2026_mm_{lab}"] = float(cur); r[f"rain_oct_nov_normal_mm_{lab}"] = float(h.mean())
        r[f"rain_oct_nov_pct_of_normal_{lab}"] = float(100 * cur / h.mean()) if h.mean() > 0 else np.nan
        r[f"rain_oct_nov_z_{lab}"] = float((cur - h.mean()) / h.std()) if h.std() > 0 else np.nan
        r[f"rain_oct_nov_rank_wettest_{lab}"] = int((h > cur).sum()) + 1
    rows.append(r)
T = pd.DataFrame(rows)
T["trend_production_2027_000t"] = T.trend_yield_2027_t_ha * T.area_mean_2021_2025_000ha      # only a weight; not a forecast

# ---- what the failed December model would say (kept for transparency, marked not reliable) ----------------------------
dd = c.sample(panel, 2001, LAST, None, ["rain_on", "oni_son", "roni_son"])
f = c.fold(dd, -1, ["rain_on"])                                             # no year left out: fit on all years
for idx, xs in (("oni", ["oni_son", "rain_on_z"]), ("roni", ["roni_son", "rain_on_z"])):
    for gflag in (0, 1):
        a = f[f.rainfed == gflag]; coef = c.ols(a[xs].values, a.anom.values)
        O[f"d3b_coef::{idx}::{'rain-fed' if gflag else 'irrigated'}"] = {"intercept": round(float(coef[0]), 2), "per_degC": round(float(coef[1]), 2), "per_sd_rain": round(float(coef[2]), 2), "n": int(len(a))}
        m = T.rainfed == gflag
        z = []
        for u in T[m].unit_id:
            h = dd[dd.unit_id == u].rain_on; cur = panel[(panel.unit_id == u) & (panel.harvest_year == TARGET)].rain_on.iloc[0]
            z.append((cur - h.mean()) / h.std(ddof=1) if len(h) and h.std(ddof=1) > 0 else np.nan)
        T.loc[m, f"not_reliable_d3b_{idx}_pct"] = coef[0] + coef[1] * float(E.loc[TARGET, f"{idx}_son"]) + coef[2] * np.array(z)
T["status"] = O["status"]
if useful_now:                                                              # not reached today; kept so the same script serves a later update
    err = (P.anom - P[c.MAIN["December"]]).groupby(P.rainfed)
    T["expected_anomaly_pct"] = T.not_reliable_d3b_oni_pct
    T["interval80_low_pct"] = T.expected_anomaly_pct + T.rainfed.map(err.quantile(.10)); T["interval80_high_pct"] = T.expected_anomaly_pct + T.rainfed.map(err.quantile(.90))
cols = ["province", "unit_id", "district", "rainfed", "rainfed_share", "status", "years_of_data", "last_yield_year", "last_yield_t_ha", "trend_yield_2027_t_ha", "trend_change_t_ha_per_year",
        "past_anomaly_p10_pct", "past_anomaly_p90_pct", "past_anomaly_sd_pct", "area_mean_2021_2025_000ha", "trend_production_2027_000t"] + \
       [k for k in T.columns if k.startswith("rain_oct_nov")] + [k for k in T.columns if k.startswith("not_reliable") or k.startswith("expected") or k.startswith("interval80")]
T = T.sort_values(["province", "district"]); T[cols].round(3).to_csv(os.path.join(c.OUT, "outlook_2027.csv"), index=False)

# ---- groups and provinces: how wide is the range today, and how wide would it be on 1 March? ----------------------------
def rng80(x): x = pd.Series(x).dropna(); return [round(float(np.percentile(x, 10)), 1), round(float(np.percentile(x, 90)), 1)]
prow = []
for setname, pr in (("Pakistan (4 provinces)", P), ("Punjab", pd.read_csv(os.path.join(c.OUT, "loyo_predictions.csv")).query("set == 'Punjab'"))):
    for gname, m in (("rain-fed", pr.rainfed == 1), ("irrigated", pr.rainfed == 0)):
        g = pr[m]; base = rng80(g.anom); row = {"set": setname, "group": gname, "district_years": int(len(g)), "trend_only_p10": base[0], "trend_only_p90": base[1]}
        for lab, mod in (("december_main", c.MAIN["December"]), ("march_main", c.MAIN["March"]), ("march_ndvi_only", "M1 NDVI")):
            e = rng80(g.anom - g[mod]); row[f"{lab}_err_p10"], row[f"{lab}_err_p90"] = e
            row[f"{lab}_skill"] = S[f"skill::{setname}::{gname}::{mod}"]["skill"]; row[f"{lab}_lo95"] = S[f"skill::{setname}::{gname}::{mod}"]["lo95"]; row[f"{lab}_hi95"] = S[f"skill::{setname}::{gname}::{mod}"]["hi95"]
        prow.append(row)
G = pd.DataFrame(prow); G.to_csv(os.path.join(c.OUT, "outlook_2027_range_now_vs_march.csv"), index=False)
O["range_now_vs_march"] = prow

P2 = P.copy(); P2["w"] = P2.area_000ha * P2.trend; arows = []
for k, g in list(P2.groupby("province")) + [("Pakistan (4 provinces)", P2)]:
    yy = g.groupby("harvest_year").apply(lambda t: np.average(t.anom, weights=t.w), include_groups=False)
    t = T if k == "Pakistan (4 provinces)" else T[T.province == k]
    arows.append({"area": k, "units": int(t.unit_id.nunique()), "rainfed_units": int(t.rainfed.sum()), "area_mean_2021_2025_000ha": round(float(t.area_mean_2021_2025_000ha.sum()), 0),
                  "trend_yield_2027_t_ha_weighted": round(float(t.trend_production_2027_000t.sum() / t.area_mean_2021_2025_000ha.sum()), 2),
                  "past_anomaly_p10_pct": round(float(np.percentile(yy, 10)), 1), "past_anomaly_p90_pct": round(float(np.percentile(yy, 90)), 1), "past_anomaly_rmse_pct": round(float(np.sqrt((yy ** 2).mean())), 1),
                  "one_percent_of_trend_production_000t": round(float(t.trend_production_2027_000t.sum() / 100), 0),
                  "share_of_trend_production_rainfed": round(float(t[t.rainfed == 1].trend_production_2027_000t.sum() / t.trend_production_2027_000t.sum()), 3),
                  "rain_oct_nov_pct_of_normal_chirps3_cropweighted": round(float(np.average(t.rain_oct_nov_pct_of_normal_chirps3.fillna(100), weights=t.area_mean_2021_2025_000ha)), 0),
                  "rain_oct_nov_pct_of_normal_chirps2_cropweighted": round(float(np.average(t.rain_oct_nov_pct_of_normal_chirps2.fillna(100), weights=t.area_mean_2021_2025_000ha)), 0)})
A = pd.DataFrame(arows); A.to_csv(os.path.join(c.OUT, "outlook_2027_provinces.csv"), index=False); O["provinces"] = arows

# ---- rain so far in the rain-fed Punjab units, and the failed model's number there -----------------------------------------
rf = T[(T.province == "Punjab") & (T.rainfed == 1)]
O["rainfed_punjab"] = {"districts": rf.district.tolist(),
                       "rain_oct_nov_2026_mm_chirps3": round(float(rf.rain_oct_nov_2026_mm_chirps3.mean()), 0), "rain_oct_nov_normal_mm_chirps3": round(float(rf.rain_oct_nov_normal_mm_chirps3.mean()), 0),
                       "rain_oct_nov_2026_mm_chirps2": round(float(rf.rain_oct_nov_2026_mm_chirps2.mean()), 0), "rain_oct_nov_normal_mm_chirps2": round(float(rf.rain_oct_nov_normal_mm_chirps2.mean()), 0),
                       "not_reliable_d3b_oni_pct": round(float(rf.not_reliable_d3b_oni_pct.mean()), 0), "not_reliable_d3b_roni_pct": round(float(rf.not_reliable_d3b_roni_pct.mean()), 0),
                       "past_p10": round(float(rf.past_anomaly_p10_pct.mean()), 0), "past_p90": round(float(rf.past_anomaly_p90_pct.mean()), 0)}
ir = T[(T.province == "Punjab") & (T.rainfed == 0)]
O["irrigated_punjab"] = {"n": int(len(ir)), "not_reliable_d3b_oni_pct": round(float(np.average(ir.not_reliable_d3b_oni_pct, weights=ir.trend_production_2027_000t)), 1),
                         "past_p10_median": round(float(ir.past_anomaly_p10_pct.median()), 0), "past_p90_median": round(float(ir.past_anomaly_p90_pct.median()), 0),
                         "rain_oct_nov_pct_of_normal_chirps3_median": round(float(ir.rain_oct_nov_pct_of_normal_chirps3.median()), 0)}
O["last_yield_year"] = LAST; O["units_in_table"] = int(len(T)); O["target_harvest_year"] = TARGET
C3 = pd.read_csv(os.path.join(c.DATA, "climate_by_district.csv")); O["rain_archive_note"] = "CHIRPS in Earth Engine ended on 30 November 2026 when this was run"
json.dump(O, open(os.path.join(c.OUT, "outlook_2027_summary.json"), "w"), indent=1)
print(json.dumps({k: O[k] for k in ("status", "december_verdict", "oni_son", "roni_son", "rainfed_punjab", "irrigated_punjab")}, indent=1))
print(A.to_string(index=False)); print(G.round(2).to_string(index=False))
print({k: v for k, v in O.items() if k.startswith("d3b_coef")})
