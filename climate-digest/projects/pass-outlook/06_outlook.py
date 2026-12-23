"""Step 6. The outlook for the coming season, by the rule fixed in PLAN.md. Re-run on 1 Feb, 1 Mar and 1 Apr.

  python3 06_outlook.py                 # uses today's date; refreshes this winter's data first
  python3 06_outlook.py --no-pull       # use the data files as they are
  python3 06_outlook.py --date 2027-02-01

What it does:
  1. pulls this winter's Aqua snow cover, ERA5-Land snowfall and the ENSO indices (02_extract.py update),
  2. takes the latest forecast date that has passed (23 Dec, 1 Feb, 1 Mar, 1 Apr),
  3. reads the verdict for that date from out/hindcast_skill.csv (run 05_hindcast.py once before),
  4. road by road: if the main model (M1) was "useful" for the road and for the four roads pooled, the window is the M1
     forecast with the 10th-90th percentile of its left-out errors; if not, the window is the usual one (10th-90th
     percentile of the past dates, centred on the median) and the lean of M1, M3 and M4 is stated as untested,
  5. writes out/outlook_2027.csv, appends to out/outlook_log.csv and rebuilds page/index.html.
"""
import argparse, os, subprocess, sys
import numpy as np, pandas as pd
import lib
from lib import ROADS, FDATES, O, HERE


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=None); ap.add_argument("--no-pull", action="store_true")
    a = ap.parse_args()
    today = pd.Timestamp(a.date) if a.date else pd.Timestamp.now("UTC").tz_localize(None).normalize()
    winter = today.year + (1 if today.month >= 10 else 0)
    if not a.no_pull:
        subprocess.run([sys.executable, os.path.join(HERE, "02_extract.py"), "update"], check=True)
    passed = [f for f in FDATES if lib.fdate_of(f, winter) <= today]
    if not passed:
        sys.exit("No forecast date has passed yet this winter (the first is 23 December).")
    fd = passed[-1]
    P = lib.build_predictors(); P = P[P.fdate == fd]
    S = pd.read_csv(os.path.join(O, "hindcast_skill.csv")); S = S[S.fdate == fd]
    m1 = S[S.model == "M1 snowfall so far"].set_index("road")
    sens = pd.read_csv(os.path.join(O, "definition_sensitivity.csv")).set_index("road")
    names = pd.read_csv(os.path.join(lib.D, "roads.csv")).set_index("road")
    gpath = os.path.join(O, "ground_truth_summary.csv")
    gts = pd.read_csv(gpath).set_index("road") if os.path.exists(gpath) else pd.DataFrame()
    y_all = lib.targets("D1")
    pooled_v = m1.loc["pooled (4 roads)", "verdict"]
    rows = []
    for road in ROADS:
        p = P[P.road == road].set_index("winter")
        y = y_all.loc[road]
        hist = p.loc[:winter - 1].join(y.rename("y")).dropna(subset=["y", "sf"])
        now = p.loc[winter] if winter in p.index else None
        if now is None or not np.isfinite(now.get("sf", np.nan)):
            sys.exit(f"Predictors for winter {winter} at '{fd}' are not in the data files yet. Run 02_extract.py update a few days later.")
        mean, med, p10, p90 = y.mean(), y.median(), y.quantile(.1), y.quantile(.9)
        b = lib._fit(hist.sf.values.reshape(-1, 1), hist.y.values)
        f1 = b[0] + b[1] * now.sf
        err = hist.y.values - lib.loo_ols(hist.sf.values, hist.y.values)
        mod = hist.dropna(subset=["scf_30", "oni"])
        f3 = f4 = np.nan; analogs = ""
        if np.isfinite(now.get("scf_30", np.nan)) and np.isfinite(now.get("oni", np.nan)):
            X = mod[["sf", "scf_30", "oni"]].values; x = np.array([now.sf, now.scf_30, now.oni])
            f3 = np.r_[1, x] @ lib._fit(X, mod.y.values)
            f4, idx = lib.analog_predict(X, mod.y.values, x)
            analogs = " ".join(str(v) for v in sorted(mod.index[idx]))
        shifts = np.array([f1 - mean, f3 - mean, f4 - mean])
        lean = "later" if (shifts > 0).all() else "earlier" if (shifts < 0).all() else "mixed"
        road_v = m1.loc[road, "verdict"]
        use_model = road_v == "useful" and pooled_v == "useful"
        if use_model:
            centre, lo, hi, basis = f1, f1 + np.percentile(err, 10), f1 + np.percentile(err, 90), "M1 forecast"
        else:
            centre, lo, hi, basis = med, p10, p90, "usual window"
        z = (now.sf - hist.sf.mean()) / hist.sf.std()
        # PLAN.md rule: with 8 or more reported years and a correlation of 0.5 or more, also give a likely opening window
        shift = gts.loc[road, "median_report_minus_D1"] if road in gts.index and bool(gts.loc[road, "rule_met_8_years_and_corr_0.5"]) else np.nan
        rows.append(dict(
            road=road, name=names.loc[road, "name"], run_date=today.strftime("%Y-%m-%d"), forecast_date=fd, season=winter,
            usual_median=lib.dm(med, winter), usual_p10=lib.dm(p10, winter), usual_p90=lib.dm(p90, winter),
            usual_median_doy=round(med, 1), usual_p10_doy=round(p10, 1), usual_p90_doy=round(p90, 1), usual_mean_doy=round(mean, 1),
            estimate=lib.dm(centre, winter), window_from=lib.dm(lo, winter), window_to=lib.dm(hi, winter),
            estimate_doy=round(centre, 1), window_from_doy=round(lo, 1), window_to_doy=round(hi, 1), basis=basis,
            days_vs_usual=round(centre - med, 1), lean=lean,
            opening_shift_days=shift, opening_from=lib.dm(lo + shift, winter) if np.isfinite(shift) else "",
            opening_centre=lib.dm(centre + shift, winter) if np.isfinite(shift) else "", opening_to=lib.dm(hi + shift, winter) if np.isfinite(shift) else "",
            m1_shift_days=round(f1 - mean, 1), m3_shift_days=round(f3 - mean, 1), m4_shift_days=round(f4 - mean, 1), analog_winters=analogs,
            snowfall_so_far_mm=round(now.sf, 1), snowfall_z=round(z, 2),
            snow_cover_so_far_pct=round(now.get("scf_sofar", np.nan), 1), oni=now.get("oni", np.nan), roni=now.get("roni", np.nan),
            m1_verdict_road=road_v, m1_verdict_pooled=pooled_v, m1_gain_road=m1.loc[road, "gain"], m1_gain_pooled=m1.loc["pooled (4 roads)", "gain"],
            m1_mae_days=m1.loc[road, "mae_model"], average_mae_days=m1.loc[road, "mae_average"],
            aqua_only_offset_days=sens.loc[road, "aqua_minus_merged_mean_days"], aqua_only_spread_days=sens.loc[road, "aqua_minus_merged_sd_days"]))
    R = pd.DataFrame(rows)
    R.to_csv(os.path.join(O, f"outlook_{winter}.csv"), index=False)
    log = os.path.join(O, "outlook_log.csv")
    keep = ["run_date", "forecast_date", "road", "estimate", "window_from", "window_to", "basis", "lean", "m1_shift_days", "m3_shift_days", "m4_shift_days"]
    L = pd.concat([pd.read_csv(log), R[keep]]) if os.path.exists(log) else R[keep]
    L.drop_duplicates(["run_date", "forecast_date", "road"], keep="last").to_csv(log, index=False)
    pd.set_option("display.width", 250)
    print(f"Outlook run {today.date()} for forecast date '{fd}', season {winter}. Pooled M1 verdict: {pooled_v}")
    print(R[["name", "usual_p10", "usual_median", "usual_p90", "window_from", "estimate", "window_to", "basis", "lean",
             "m1_shift_days", "m3_shift_days", "m4_shift_days", "analog_winters", "snowfall_z"]].to_string(index=False))
    page = os.path.join(HERE, "07_page.py")
    if os.path.exists(page):
        subprocess.run([sys.executable, page], check=True)


if __name__ == "__main__":
    main()
