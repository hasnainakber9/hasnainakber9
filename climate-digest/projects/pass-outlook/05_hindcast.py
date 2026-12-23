"""Step 5. Leave-one-year-out test of every model on every forecast date (rules fixed in PLAN.md).

Input : out/snow_free_dates.csv, data/era5land_daily.csv, data/snow_daily_circles.csv, data/enso.csv
Output: out/predictors.csv            predictor values by road, winter and forecast date (2027 included where known)
        out/hindcast_skill.csv        MAE, gain over the average date, bootstrap interval, verdict for M1
        out/hindcast_predictions.csv  every left-out prediction
        out/era5_meltout.csv          check that ERA5-Land snow water melts out in summer at each road
        fig/fig3_skill_by_forecast_date.png
"""
import os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import lib
from lib import ROADS, POOLED, FDATES, O

DEFN = sys.argv[1] if len(sys.argv) > 1 else "D1"        # the target definition; D1 is the pre-set one
SUFFIX = "" if DEFN == "D1" else f"_{DEFN}"


def main():
    P = lib.build_predictors()
    P.to_csv(os.path.join(O, "predictors.csv"), index=False, float_format="%.3f")
    e = pd.read_csv(os.path.join(lib.D, "era5land_daily.csv"), parse_dates=["date"])
    lib.meltout_table(e).round(1).to_csv(os.path.join(O, "era5_meltout.csv"))
    y_all = lib.targets(DEFN)
    skill, preds = [], []
    pooled = {}                                           # (fdate, model) -> {road: Series of abs error by year}
    for fd in FDATES:
        for road in ROADS:
            p = P[(P.road == road) & (P.fdate == fd) & (P.winter <= 2026)].set_index("winter")
            y = y_all.loc[road].reindex(p.index)
            base = p.join(y.rename("y")).dropna(subset=["y", "sf"])
            modis = base.dropna(subset=["scf_sofar", "scf_30", "oni"])
            runs = {}
            # 26-year sample
            yy = base.y.values
            c26 = lib.loo_clim(yy)
            runs["M0 average date"] = (base.index, yy, c26, c26)
            runs["M1 snowfall so far"] = (base.index, yy, lib.loo_ols(base.sf.values, yy), c26)
            for v in ("swe", "oni", "roni"):
                runs[f"M2 {v}"] = (base.index, yy, lib.loo_ols(base[v].values, yy), c26)
            # 24-year sample (MODIS predictors start with winter 2002-03)
            ym = modis.y.values; c24 = lib.loo_clim(ym)
            runs["M0 average date (2003+)"] = (modis.index, ym, c24, c24)
            runs["M1 snowfall so far (2003+)"] = (modis.index, ym, lib.loo_ols(modis.sf.values, ym), c24)
            for v in ("scf_sofar", "scf_30"):
                runs[f"M2 {v}"] = (modis.index, ym, lib.loo_ols(modis[v].values, ym), c24)
            X3 = modis[["sf", "scf_30", "oni"]].values
            runs["M3 snowfall + cover + ONI"] = (modis.index, ym, lib.loo_ols(X3, ym), c24)
            runs["M4 analogs (5 winters)"] = (modis.index, ym, lib.loo_analog(X3, ym), c24)
            pk, chosen = lib.loo_pick({v: modis[v].values for v in ("sf", "swe", "scf_sofar", "scf_30", "oni", "roni")}, ym)
            runs["M5 pick-the-best"] = (modis.index, ym, pk, c24)
            for model, (idx, obs, pr, cl) in runs.items():
                em, ec = np.abs(pr - obs), np.abs(cl - obs)
                g, lo, hi = lib.boot_gain(em, ec)
                var = model.split(" ", 1)[1] if model.startswith("M2") else ("sf" if model.startswith("M1") else None)
                src = base if len(idx) == len(base) else modis
                r = np.corrcoef(src[var].values, obs)[0, 1] if var in src.columns else np.nan
                skill.append(dict(fdate=fd, road=road, model=model, n=len(obs), mae_model=em.mean(), mae_average=ec.mean(),
                                  gain=g, gain_p5=lo, gain_p95=hi, r=r,
                                  picked=pd.Series(chosen).value_counts().to_dict() if model.startswith("M5") else ""))
                pooled.setdefault((fd, model), {})[road] = (pd.Series(em, idx), pd.Series(ec, idx))
                for yr, o_, p_, c_ in zip(idx, obs, pr, cl):
                    preds.append(dict(fdate=fd, road=road, model=model, year=yr, observed_doy=o_, predicted_doy=round(p_, 1), average_doy=round(c_, 1)))
        for model in list({m for (f, m) in pooled if f == fd}):
            d = pooled[(fd, model)]
            EM = pd.concat({r: d[r][0] for r in POOLED}, axis=1); EC = pd.concat({r: d[r][1] for r in POOLED}, axis=1)
            g, lo, hi = lib.boot_gain(EM.values, EC.values)
            skill.append(dict(fdate=fd, road="pooled (4 roads)", model=model, n=len(EM), mae_model=np.nanmean(EM.values),
                              mae_average=np.nanmean(EC.values), gain=g, gain_p5=lo, gain_p95=hi, r=np.nan, picked=""))
    S = pd.DataFrame(skill)
    S["verdict"] = [lib.verdict(g, lo) if m == "M1 snowfall so far" else "" for g, lo, m in zip(S.gain, S.gain_p5, S.model)]
    order = {k: i for i, k in enumerate(FDATES)}
    S = S.sort_values(["model", "road", "fdate"], key=lambda s: s.map(order) if s.name == "fdate" else s)
    S.round(3).to_csv(os.path.join(O, f"hindcast_skill{SUFFIX}.csv"), index=False)
    pd.DataFrame(preds).to_csv(os.path.join(O, f"hindcast_predictions{SUFFIX}.csv"), index=False)

    pd.set_option("display.width", 250)
    m1 = S[S.model == "M1 snowfall so far"]
    print(f"Target {DEFN}. M1 (pre-set main model): MAE days, gain over the average date [5th, 95th], verdict")
    for _, r in m1.sort_values(["road", "fdate"], key=lambda s: s.map(order) if s.name == "fdate" else s).iterrows():
        print(f"  {r.road:18s} {r.fdate:7s} n={r.n} MAE {r.mae_model:5.1f} vs {r.mae_average:5.1f}  gain {100*r.gain:+5.0f}% [{100*r.gain_p5:+.0f}, {100*r.gain_p95:+.0f}]  r={r.r:+.2f}  {r.verdict}")
    print("\nPooled, all models (gain %):")
    pv = S[S.road == "pooled (4 roads)"].pivot(index="model", columns="fdate", values="gain")[list(FDATES)]
    print((100 * pv).round(0).to_string())

    if DEFN != "D1":
        return
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    x = np.arange(4)
    ax = axes[0]
    pm = S[S.road == "pooled (4 roads)"].set_index(["model", "fdate"])
    series = [("M0 average date", "#888888", "Average date (M0)"), ("M1 snowfall so far", "#1f4e79", "Snowfall so far (M1, pre-set)"),
              ("M2 swe", "#3a8a6e", "Snow water now"), ("M3 snowfall + cover + ONI", "#b5651d", "Three predictors (M3)"),
              ("M4 analogs (5 winters)", "#8e5aa8", "Analog winters (M4)")]
    for model, col, lab in series:
        ax.plot(x, [pm.loc[(model, f), "mae_model"] for f in FDATES], marker="o", color=col, lw=2, label=lab)
    ax.set_xticks(x); ax.set_xticklabels(list(FDATES)); ax.set_ylabel("Mean absolute error, days"); ax.grid(axis="y", lw=.3)
    ax.set_title("Four roads pooled: error of the left-out forecasts", loc="left", fontsize=10); ax.legend(fontsize=8)
    ax = axes[1]
    cols = {"babusar": "#1f4e79", "deosai": "#3a8a6e", "shandur": "#b5651d", "burzil": "#8e5aa8", "pooled (4 roads)": "#000000"}
    for i, (road, col) in enumerate(cols.items()):
        q = m1[m1.road == road].set_index("fdate").loc[list(FDATES)]
        ax.errorbar(x + (i - 2) * 0.11, 100 * q.gain, yerr=[100 * (q.gain - q.gain_p5), 100 * (q.gain_p95 - q.gain)], fmt="o", color=col,
                    capsize=2, lw=1.2 if road != "pooled (4 roads)" else 2.2, label=road)
    ax.axhline(0, color="#444", lw=.8); ax.axhline(15, color="#444", lw=.8, ls="--")
    ax.text(3.45, 16, "15% bar", fontsize=7, ha="right")
    ax.set_xticks(x); ax.set_xticklabels(list(FDATES)); ax.set_ylabel("Gain over the average date, %"); ax.grid(axis="y", lw=.3)
    ax.set_title("M1 gain with 5th-95th bootstrap interval", loc="left", fontsize=10); ax.legend(fontsize=7, ncol=2)
    fig.tight_layout(); fig.savefig(os.path.join(lib.HERE, "fig", "fig3_skill_by_forecast_date.png"), dpi=130); plt.close(fig)


if __name__ == "__main__":
    main()
