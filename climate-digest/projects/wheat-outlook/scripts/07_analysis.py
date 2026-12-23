"""Step 7. The test in PLAN.md: leave-one-year-out forecasts against each unit's own trend, plus the composite and one regression table.

Outputs (all in out/): skill.csv, loyo_predictions.csv, aggregate_check.csv, composite.csv, composite_years.csv,
regression.csv, sample.csv, summary.json; figures/fig1 to fig4.
Run: python3 scripts/07_analysis.py      (about 2 minutes, no network)
"""
import json, os, sys
import numpy as np, pandas as pd
import statsmodels.api as sm
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c

os.makedirs(c.OUT, exist_ok=True); os.makedirs(c.FIG, exist_ok=True)
rng = np.random.default_rng(c.SEED); S = {}                      # S collects every number quoted in results.md and on the page
NEED = ["rain_ond", "rain_on", "rain_nf", "rain_nm", "rain2_nf", "ndvi_t033", "ndvi_t049", "tmax_feb", "tmax_mar", "hot30_mar", "oni_son", "oni_ndj", "oni_djf", "roni_son", "roni_ndj"]
GROUPS = {"rain-fed": lambda p: p.rainfed == 1, "irrigated": lambda p: p.rainfed == 0, "all": lambda p: p.rainfed >= 0}
panel = c.load_panel()

# ---------------------------------------------------------------------------------------------------------------------
# A. Main test: harvest years 2001-2025, (1) all provinces, (2) Punjab with Islamabad
rows, preds, agg_rows = [], {}, []
for setname, provs in (("Pakistan (4 provinces)", None), ("Punjab", ["Punjab"])):
    d = c.sample(panel, 2001, 2025, provs, NEED)
    pr = c.loyo(d); pr["set"] = setname; preds[setname] = pr
    S[f"sample::{setname}"] = {"units": int(d.unit_id.nunique()), "unit_years": int(len(d)), "years": [int(d.harvest_year.min()), int(d.harvest_year.max())],
                              "rainfed_units": int(d[d.rainfed == 1].unit_id.nunique()), "irrigated_units": int(d[d.rainfed == 0].unit_id.nunique()),
                              "by_province": {k: int(v) for k, v in d.groupby("province").unit_id.nunique().items()}}
    for gname, gf in GROUPS.items():
        for m in c.MODELS:
            if m not in pr.columns: continue
            s = c.skill(pr, m, gf(pr), rng=np.random.default_rng(c.SEED)); s.update({"set": setname, "group": gname, "model": m, "verdict_rule": c.verdict(s)})
            rows.append(s)
    # aggregate check: area-weighted mean anomaly by province and year, and for the whole set
    for by in ("province", None):
        for m in list(c.MAIN.values()) + ["M2 rain + NDVI + Feb heat", "M1 NDVI", "D1 ONI"]:
            a = c.aggregate(pr, m, by)
            for k, g in a.groupby(by or "set"):
                if len(g) < 15: continue
                e_m = g.anom - g[m]; idx = np.random.default_rng(c.SEED).integers(0, len(g), size=(c.NBOOT, len(g)))
                bs = 1 - np.sqrt((e_m.values[idx] ** 2).sum(1) / (g.anom.values[idx] ** 2).sum(1))
                agg_rows.append({"set": setname, "area": k if by else "whole set", "model": m, "years": len(g), "rmse_baseline_pct": float(np.sqrt((g.anom ** 2).mean())),
                                 "rmse_model_pct": float(np.sqrt((e_m ** 2).mean())), "skill": float(1 - np.sqrt((e_m ** 2).sum() / (g.anom ** 2).sum())),
                                 "lo95": float(np.percentile(bs, 2.5)), "hi95": float(np.percentile(bs, 97.5)), "corr": float(np.corrcoef(g.anom, g[m])[0, 1])})
SK = pd.DataFrame(rows)[["set", "group", "model", "n", "years", "rmse_baseline", "rmse_model", "skill", "lo95", "hi95", "share_boot_above_0", "mae_skill", "corr", "verdict_rule"]]
SK.round(4).to_csv(os.path.join(c.OUT, "skill.csv"), index=False)
AG = pd.DataFrame(agg_rows); AG.round(4).to_csv(os.path.join(c.OUT, "aggregate_check.csv"), index=False)
P = pd.concat(preds.values(), ignore_index=True)
keep = ["set", "province", "unit_id", "unit", "rainfed", "harvest_year", "area_000ha", "yield_t_ha", "trend", "anom"] + [m for m in c.MODELS if m in P.columns]
P[keep].round(3).to_csv(os.path.join(c.OUT, "loyo_predictions.csv"), index=False)
for _, r in SK.iterrows():
    S[f"skill::{r['set']}::{r['group']}::{r['model']}"] = {k: (round(float(r[k]), 4) if k not in ("verdict_rule",) else r[k]) for k in ("n", "years", "rmse_baseline", "rmse_model", "skill", "lo95", "hi95", "mae_skill", "corr", "verdict_rule")}
for _, r in AG.iterrows():
    S[f"aggregate::{r['set']}::{r['area']}::{r['model']}"] = {k: round(float(r[k]), 4) for k in ("years", "rmse_baseline_pct", "rmse_model_pct", "skill", "lo95", "hi95", "corr")}
print(SK[SK.model.isin(list(c.MAIN.values()))].round(3).to_string(index=False))

# ---------------------------------------------------------------------------------------------------------------------
# B. Longer record for the December models (plan: "also tested from 1982"). Punjab with 1982 borders, harvest 1983-2025.
LP = c.long_punjab_panel()
dl = c.sample(LP, 1983, 2025, None, ["rain_ond", "rain_on", "rain_nf", "tmax_feb", "oni_son", "oni_ndj", "oni_djf", "roni_son"])
LONG = {k: v for k, v in c.MODELS.items() if k.startswith("D")}
LONG.update({"L2 Nov-Feb rain + Feb heat (no NDVI)": ["rain_nf_z", "tmax_feb_z"], "L3 ONI + Nov-Feb rain + Feb heat (no NDVI)": ["oni_ndj", "rain_nf_z", "tmax_feb_z"]})
prl = c.loyo(dl, LONG, zvars=["rain_ond", "rain_on", "rain_nf", "tmax_feb"]); rows = []
for gname, gf in GROUPS.items():
    for m in LONG:
        s = c.skill(prl, m, gf(prl), rng=np.random.default_rng(c.SEED)); s.update({"set": "Punjab 1983-2025 (1982 borders)", "group": gname, "model": m, "verdict_rule": c.verdict(s)}); rows.append(s)
SKL = pd.DataFrame(rows)[SK.columns]; SKL.round(4).to_csv(os.path.join(c.OUT, "skill_long_record.csv"), index=False)
S["sample::long"] = {"units": int(dl.unit_id.nunique()), "unit_years": int(len(dl)), "years": [int(dl.harvest_year.min()), int(dl.harvest_year.max())],
                     "rainfed_units": sorted(dl[dl.rainfed == 1].unit.unique().tolist())}
for _, r in SKL.iterrows():
    S[f"skill_long::{r['group']}::{r['model']}"] = {k: (round(float(r[k]), 4) if k != "verdict_rule" else r[k]) for k in ("n", "years", "rmse_baseline", "rmse_model", "skill", "lo95", "hi95", "mae_skill", "corr", "verdict_rule")}
prl[["unit_id", "unit", "rainfed", "harvest_year", "area_000ha", "yield_t_ha", "trend", "anom"] + list(LONG)].round(3).to_csv(os.path.join(c.OUT, "loyo_predictions_long_record.csv"), index=False)
print(SKL[SKL.model.isin(["D1 ONI", "D3 ONI + Oct-Dec rain", "L2 Nov-Feb rain + Feb heat (no NDVI)"])].round(3).to_string(index=False))

# B2. Check from the plan: the March test with Aqua NDVI only (composite of 10 to 25 February), harvests 2003-2025, Punjab.
da = c.sample(panel, 2003, 2025, ["Punjab"], NEED + ["ndvi_a041"])
AQ = {"A1 Aqua NDVI": ["ndvi_a041_z"], "A3 ONI + rain + Aqua NDVI + Feb heat": ["oni_ndj", "rain_nf_z", "ndvi_a041_z", "tmax_feb_z"], "M1 NDVI": ["ndvi_t033_z"]}
pra = c.loyo(da, AQ)
for gname, gf in GROUPS.items():
    for m in AQ:
        s_ = c.skill(pra, m, gf(pra), rng=np.random.default_rng(c.SEED))
        S[f"skill_aqua::{gname}::{m}"] = {k: round(float(s_[k]), 4) for k in ("n", "years", "rmse_baseline", "rmse_model", "skill", "lo95", "hi95", "corr")}
S["corr_terra_aqua_ndvi"] = round(float(da[["ndvi_t033", "ndvi_a041"]].corr().iloc[0, 1]), 3)
print("Aqua check:", {k: (v["skill"], v["lo95"], v["hi95"]) for k, v in S.items() if k.startswith("skill_aqua::rain-fed")})

# ---------------------------------------------------------------------------------------------------------------------
# C. Composite: mean yield anomaly in El Nino, neutral and La Nina years (Dec-Feb ONI). Each year counts once.
def enso_class(x): return "El Nino" if x >= 0.5 else "La Nina" if x <= -0.5 else "neutral"
comp_rows, year_rows = [], []
for label, pr_, wcol in (("Pakistan (4 provinces) 2001-2025", preds["Pakistan (4 provinces)"], "oni_djf"), ("Punjab 2001-2025", preds["Punjab"], "oni_djf"), ("Punjab 1983-2025 (1982 borders)", prl, "oni_djf")):
    E = pd.read_csv(os.path.join(c.DATA, "enso_by_harvest_year.csv")).set_index("harvest_year")
    for gname, gf in GROUPS.items():
        g = pr_[gf(pr_)].copy(); g["w"] = g.area_000ha * g.trend
        yy = g.groupby("harvest_year").apply(lambda t: pd.Series({"anom_mean_units": t.anom.mean(), "anom_weighted": np.average(t.anom, weights=t.w), "units": len(t)}), include_groups=False).reset_index()
        yy["oni_djf"] = yy.harvest_year.map(E.oni_djf); yy["oni_son"] = yy.harvest_year.map(E.oni_son); yy["roni_djf"] = yy.harvest_year.map(E.roni_djf)
        yy["enso"] = yy.oni_djf.map(enso_class); yy["set"] = label; yy["group"] = gname; year_rows.append(yy)
        for k, t in yy.groupby("enso"):
            b = np.random.default_rng(c.SEED).choice(t.anom_weighted.values, size=(c.NBOOT, len(t))).mean(1)
            comp_rows.append({"set": label, "group": gname, "enso": k, "years": len(t), "mean_anom_weighted_pct": t.anom_weighted.mean(), "lo95": np.percentile(b, 2.5), "hi95": np.percentile(b, 97.5),
                              "mean_anom_units_pct": t.anom_mean_units.mean(), "min_year_pct": t.anom_weighted.min(), "max_year_pct": t.anom_weighted.max(),
                              "share_years_below_trend": float((t.anom_weighted < 0).mean()), "list_of_years": " ".join(str(int(v)) for v in t.harvest_year)})
        r_ = np.corrcoef(yy.oni_djf, yy.anom_weighted)[0, 1]; S[f"corr_oni_djf::{label}::{gname}"] = round(float(r_), 3)
        S[f"corr_oni_son::{label}::{gname}"] = round(float(np.corrcoef(yy.oni_son, yy.anom_weighted)[0, 1]), 3)
CO = pd.DataFrame(comp_rows); CO.round(3).to_csv(os.path.join(c.OUT, "composite.csv"), index=False)
CY = pd.concat(year_rows, ignore_index=True); CY.round(3).to_csv(os.path.join(c.OUT, "composite_years.csv"), index=False)
for _, r in CO.iterrows():
    S[f"composite::{r['set']}::{r['group']}::{r['enso']}"] = {"years": int(r.years), "mean": round(float(r.mean_anom_weighted_pct), 2), "lo95": round(float(r.lo95), 2), "hi95": round(float(r.hi95), 2),
                                                             "min": round(float(r.min_year_pct), 1), "max": round(float(r.max_year_pct), 1), "below_trend": round(float(r.share_years_below_trend), 2), "list": r.list_of_years}
strong = CY[(CY.oni_djf >= 1.5)][["set", "group", "harvest_year", "oni_djf", "roni_djf", "anom_weighted"]]
S["strong_el_nino_years"] = {f"{r['set']}::{r['group']}::{int(r.harvest_year)}": {"oni_djf": float(r.oni_djf), "anom": round(float(r.anom_weighted), 1)} for _, r in strong.iterrows()}
print(CO[CO.set.str.startswith("Punjab")][["set", "group", "enso", "years", "mean_anom_weighted_pct", "lo95", "hi95"]].round(2).to_string(index=False))

# ---------------------------------------------------------------------------------------------------------------------
# D. One regression table on all years (description, not a forecast). Standard errors clustered by year.
reg_rows = []
def reg(df, label):
    df = df.copy()
    for v in ("rain_nm", "tmax_mar", "hot30_mar"):
        df[v + "_z"] = df.groupby("unit_id")[v].transform(lambda s: (s - s.mean()) / s.std() if s.std() > 0 else 0.0)
    df["oni_x_rf"] = df.oni_djf * df.rainfed; df["rain_x_rf"] = df.rain_nm_z * df.rainfed; df["heat_x_rf"] = df.tmax_mar_z * df.rainfed
    specs = {"(1) ENSO only": ["oni_djf", "oni_x_rf", "rainfed"],
             "(2) ENSO + rain + March heat": ["oni_djf", "oni_x_rf", "rain_nm_z", "rain_x_rf", "tmax_mar_z", "heat_x_rf", "rainfed"]}
    for sname, xs in specs.items():
        X = sm.add_constant(df[xs]); f = sm.OLS(df.anom, X).fit(cov_type="cluster", cov_kwds={"groups": df.harvest_year.values, "use_correction": True})
        for x in xs:
            reg_rows.append({"sample": label, "spec": sname, "term": x, "coef_pct": f.params[x], "se_cluster_year": f.bse[x], "p": f.pvalues[x], "n": int(f.nobs), "clusters": int(df.harvest_year.nunique()), "r2": f.rsquared})
for label, pr_ in (("Pakistan (4 provinces) 2001-2025", preds["Pakistan (4 provinces)"]), ("Punjab 2001-2025", preds["Punjab"])): reg(pr_, label)
lr = prl.merge(LP[["unit_id", "harvest_year", "rain_nm", "tmax_mar", "hot30_mar", "oni_djf"]], on=["unit_id", "harvest_year"], how="left") if "rain_nm" not in prl.columns else prl
reg(lr, "Punjab 1983-2025 (1982 borders)")
RG = pd.DataFrame(reg_rows); RG.round(4).to_csv(os.path.join(c.OUT, "regression.csv"), index=False)
for _, r in RG.iterrows(): S[f"reg::{r['sample']}::{r['spec']}::{r['term']}"] = {"coef": round(float(r.coef_pct), 2), "se": round(float(r.se_cluster_year), 2), "p": round(float(r.p), 3), "n": int(r.n), "clusters": int(r.clusters)}
print(RG[RG.term.isin(["oni_djf", "oni_x_rf", "rain_nm_z", "rain_x_rf", "tmax_mar_z", "heat_x_rf"])].round(3).to_string(index=False))

# sample table
d_all = c.sample(panel, 2001, 2025, None, NEED)
smp = d_all.groupby(["province", "rainfed"]).agg(units=("unit_id", "nunique"), unit_years=("unit_id", "size"), mean_area_000ha=("area_000ha", "mean"), mean_yield_t_ha=("yield_t_ha", "mean")).reset_index()
pa = d_all[d_all.harvest_year >= 2021].groupby(["province", "rainfed"]).production_000t.sum() / 5; smp["mean_production_000t_2021_2025"] = [pa.get((r.province, r.rainfed), np.nan) for r in smp.itertuples()]
smp.round(2).to_csv(os.path.join(c.OUT, "sample.csv"), index=False); print(smp.round(2).to_string(index=False))
tot = smp.mean_production_000t_2021_2025.sum(); S["share_of_production_rainfed_units"] = round(float(smp[smp.rainfed == 1].mean_production_000t_2021_2025.sum() / tot), 4)
S["panel_mean_production_2021_2025_000t"] = round(float(tot), 0)
pp = pd.read_csv(os.path.join(c.DATA, "raw", "pbs_portal_wheat_provinces.csv")); nat = pp[(pp.province == "Pakistan") & (pp.harvest_year >= 2021)].production_000t.mean()
S["national_mean_production_2021_2025_000t"] = round(float(nat), 0); S["panel_share_of_national_production"] = round(float(tot / nat), 4)

# ---------------------------------------------------------------------------------------------------------------------
# E. Figures (colour-blind-safe pairs; one message per figure)
BLUE, ORANGE, GREY, RED = "#257de0", "#f47230", "#8a8a8a", "#b3261e"      # validated categorical slots 1 and 2
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 130})

# fig1: yearly anomaly, rain-fed vs irrigated Punjab, with ENSO class
fig, ax = plt.subplots(figsize=(9, 4.2)); t = CY[CY.set == "Punjab 2001-2025"]
for y, e in t[t.group == "all"][["harvest_year", "enso"]].itertuples(index=False):
    if e != "neutral": ax.axvspan(y - .5, y + .5, color=(ORANGE if e == "El Nino" else BLUE), alpha=.10, lw=0)
for gname, col in (("rain-fed", ORANGE), ("irrigated", BLUE)):
    g = t[t.group == gname]; ax.plot(g.harvest_year, g.anom_weighted, "-o", color=col, ms=4, lw=1.6, label=f"{gname} districts")
ax.axhline(0, color=GREY, lw=.8); ax.set_ylabel("Yield, % above or below own trend"); ax.set_xlabel("Harvest year")
ax.set_title("Punjab wheat: rain-fed yields swing far more than irrigated yields\n(shading: orange = El Niño winter, blue = La Niña winter, Dec–Feb ONI)", loc="left", fontsize=10)
ax.legend(frameon=False, loc="lower right"); fig.tight_layout(); fig.savefig(os.path.join(c.FIG, "fig1_anomaly_by_year.png")); plt.close(fig)

# fig2: skill of each model with 95% interval
show = ["D1 ONI", "D2 Oct-Dec rain", "D3 ONI + Oct-Dec rain", "M1 NDVI", "M2 rain + NDVI + Feb heat", "M3 ONI + rain + NDVI + Feb heat"]
fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), sharey=True)
for ax, setname in zip(axes, ("Punjab", "Pakistan (4 provinces)")):
    for j, (gname, col) in enumerate((("rain-fed", ORANGE), ("irrigated", BLUE))):
        g = SK[(SK.set == setname) & (SK.group == gname)].set_index("model").loc[show]; yv = np.arange(len(show))[::-1] + (0.17 if j == 0 else -0.17)
        ax.errorbar(100 * g.skill, yv, xerr=[100 * (g.skill - g.lo95), 100 * (g.hi95 - g.skill)], fmt="o", color=col, ms=5, lw=1.4, capsize=2, label=f"{gname} ({int(g.n.iloc[0])} district-years)")
    ax.axvline(0, color=GREY, lw=.8); ax.axvline(10, color=RED, lw=.8, ls="--"); ax.set_yticks(np.arange(len(show))[::-1]); ax.set_yticklabels(show)
    ax.set_xlabel("Error reduction against the trend baseline, %"); ax.set_title(setname, loc="left", fontsize=10); ax.legend(frameon=False, fontsize=8, loc="upper right"); ax.set_xlim(-45, 75)
fig.suptitle("Leave-one-year-out skill, harvests 2001–2025 (bars: 95% bootstrap interval over years; dashed line: the 10% bar set in the plan)", x=0.01, ha="left", fontsize=9.5)
fig.tight_layout(); fig.savefig(os.path.join(c.FIG, "fig2_skill.png")); plt.close(fig)

# fig3: composite, long record, one dot per year
fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.2), sharey=True); t = CY[CY.set == "Punjab 1983-2025 (1982 borders)"]
for ax, gname in zip(axes, ("rain-fed", "irrigated")):
    g = t[t.group == gname]
    for i, (k, col) in enumerate((("La Nina", BLUE), ("neutral", GREY), ("El Nino", ORANGE))):
        v = g[g.enso == k]; ax.scatter(np.full(len(v), i) + np.random.default_rng(1).uniform(-.12, .12, len(v)), v.anom_weighted, color=col, s=22, alpha=.8)
        ax.hlines(v.anom_weighted.mean(), i - .28, i + .28, color="black", lw=2)
        if gname == "rain-fed":
            for _, r in v[v.oni_djf >= 1.5].iterrows(): ax.annotate(str(int(r.harvest_year)), (i + .14, r.anom_weighted), fontsize=7.5, va="center")
        ax.text(i, ax.get_ylim()[0], "", ha="center")
    ax.axhline(0, color=GREY, lw=.8); ax.set_xticks([0, 1, 2]); ax.set_xticklabels([f"La Niña\n({(g.enso == 'La Nina').sum()} years)", f"neutral\n({(g.enso == 'neutral').sum()} years)", f"El Niño\n({(g.enso == 'El Nino').sum()} years)"])
    ax.set_title(f"{gname} units", loc="left", fontsize=10)
axes[0].set_ylabel("Yield, % above or below own trend")
fig.suptitle("Punjab wheat by type of winter, harvests 1983–2025 (dot = one year; bar = mean; labels, left panel = winters with ONI of +1.5 °C or more)", x=0.01, ha="left", fontsize=9.5)
fig.tight_layout(); fig.savefig(os.path.join(c.FIG, "fig3_composite.png")); plt.close(fig)

# fig4: predicted against actual, main March model and main December model, rain-fed Punjab
fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.3), sharex=True, sharey=True); pr = preds["Punjab"]; g = pr[pr.rainfed == 1]
for ax, (when, m) in zip(axes, c.MAIN.items()):
    ax.scatter(g[m], g.anom, s=16, color=ORANGE, alpha=.75); lim = [-70, 70]; ax.plot(lim, lim, color=GREY, lw=.8); ax.axhline(0, color=GREY, lw=.5); ax.axvline(0, color=GREY, lw=.5)
    s = S[f"skill::Punjab::rain-fed::{m}"]; ax.set_title(f"{when} forecast: {m}\nerror cut {100 * s['skill']:.0f}% (95% interval {100 * s['lo95']:.0f} to {100 * s['hi95']:.0f})", loc="left", fontsize=9)
    ax.set_xlabel("Forecast made without that year, %"); ax.set_xlim(lim); ax.set_ylim(lim)
axes[0].set_ylabel("What happened, % above or below trend")
fig.suptitle("Rain-fed Punjab (Attock, Chakwal, Jhelum, Rawalpindi, Islamabad): forecast against outcome, one dot per district-year", x=0.01, ha="left", fontsize=9.5)
fig.tight_layout(); fig.savefig(os.path.join(c.FIG, "fig4_forecast_vs_actual.png")); plt.close(fig)

json.dump(S, open(os.path.join(c.OUT, "summary.json"), "w"), indent=1)
print("\nVERDICTS (pre-set rule):")
for setname in ("Pakistan (4 provinces)", "Punjab"):
    for when, m in c.MAIN.items():
        for gname in GROUPS:
            s = S[f"skill::{setname}::{gname}::{m}"]; print(f"  {setname:24s} {when:9s} {gname:9s} skill {100 * s['skill']:6.1f}%  [{100 * s['lo95']:6.1f}, {100 * s['hi95']:6.1f}]  -> {s['verdict_rule']}")
