"""Step 3. Snow-free date by road and year, under three definitions and three satellite choices.

Input : data/snow_daily_strips.csv (from 02_extract.py strips)
Output: out/snow_free_dates.csv        one row per road, year, definition and satellite choice
        out/definition_sensitivity.csv how far the date moves between definitions and between satellites
        fig/fig1_snow_free_dates.png

Definitions (fixed in PLAN.md before any result):
  clear view = a day with at least 60% of the strip seen without cloud
  D1 main : pixel is snow if NDSI >= 40; first day of the first run of 3 clear views with snow share < 25%
  D2 early: as D1 with snow share < 50%
  D3 late : pixel is snow if NDSI >= 10; snow share < 10%
Search window 1 March to 30 September.
Satellites: "merged" = Terra if its view is clear, else Aqua (2001-2002 Terra only); "terra"; "aqua".
"""
import os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
DEFS = {"D1": ("s40", 0.25), "D2": ("s40", 0.50), "D3": ("s10", 0.10)}
MIN_CLEAR, RUN = 0.60, 3
ROAD_ORDER = ["babusar", "deosai", "shandur", "burzil", "khunjerab"]


def load_daily(path=None):
    d = pd.read_csv(path or os.path.join(HERE, "data", "snow_daily_strips.csv"), parse_dates=["date"])
    full = d.groupby(["road", "sat"]).valid.transform("max")          # all land pixels of the strip seen at once
    d["clear"] = d.valid / full
    d["sh40"] = d.s40 / d.valid
    d["sh10"] = d.s10 / d.valid
    d["year"] = d.date.dt.year
    return d


def views(d, road, year, source):
    """Clear views of one road and year for a satellite choice, in date order."""
    g = d[(d.road == road) & (d.year == year) & (d.clear >= MIN_CLEAR)]
    if source in ("terra", "aqua"):
        return g[g.sat == source].sort_values("date")
    t = g[g.sat == "terra"].set_index("date"); a = g[g.sat == "aqua"].set_index("date")
    return pd.concat([t, a[~a.index.isin(t.index)]]).sort_index().reset_index()


def find_date(v, col, thr, year, min_run=RUN):
    """First day of the first run of `min_run` clear views below `thr`, starting 1 March - 30 September."""
    if len(v) == 0:
        return None, None, "no clear views"
    dates = v.date.values; below = (v[col].values < thr)
    lo, hi = np.datetime64(f"{year}-03-01"), np.datetime64(f"{year}-09-30")
    for i in range(len(v) - min_run + 1):
        if dates[i] < lo:
            continue
        if dates[i] > hi:
            break
        if below[i:i + min_run].all():
            if i == 0 or dates[i - 1] < lo and below[i - 1]:
                return pd.Timestamp(dates[i]), None, "already clear at start of window"
            gap = int((dates[i] - dates[i - 1]) / np.timedelta64(1, "D"))
            return pd.Timestamp(dates[i]), gap, "gap over 10 days" if gap > 10 else ""
    return None, None, "not snow-free"


def all_dates(d):
    rows = []
    for road in ROAD_ORDER:
        for year in sorted(d.year.unique()):
            for source in ("merged", "terra", "aqua"):
                if source == "aqua" and year < 2003:
                    continue
                v = views(d, road, year, source)
                nv = int(((v.date >= f"{year}-03-01") & (v.date <= f"{year}-09-30")).sum()) if len(v) else 0
                for name, (col, thr) in DEFS.items():
                    dt, gap, flag = find_date(v, "sh40" if col == "s40" else "sh10", thr, year)
                    rows.append(dict(road=road, year=year, definition=name, source=source,
                                     date=dt.strftime("%Y-%m-%d") if dt is not None else "", doy=dt.dayofyear if dt is not None else np.nan,
                                     gap_days=gap, flag=flag, clear_views_mar_sep=nv))
    return pd.DataFrame(rows)


def fmt(doy):
    return (pd.Timestamp("2027-01-01") + pd.Timedelta(days=round(float(doy)) - 1)).strftime("%-d %b") if np.isfinite(doy) else ""


def main():
    d = load_daily()
    R = all_dates(d)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True); os.makedirs(os.path.join(HERE, "fig"), exist_ok=True)
    R.to_csv(os.path.join(HERE, "out", "snow_free_dates.csv"), index=False)

    W = R.pivot_table(index=["road", "year"], columns=["source", "definition"], values="doy")
    rows = []
    for road in ROAD_ORDER:
        w = W.loc[road]; m = w["merged"]
        r = dict(road=road, n_years=int(m.D1.notna().sum()), D1_mean=fmt(m.D1.mean()), D1_median=fmt(m.D1.median()),
                 D1_sd_days=round(m.D1.std(), 1), D1_earliest=fmt(m.D1.min()), D1_latest=fmt(m.D1.max()),
                 D1_p10=fmt(m.D1.quantile(.1)), D1_p90=fmt(m.D1.quantile(.9)))
        for other in ("D2", "D3"):
            dd = (m[other] - m.D1).dropna()
            r[f"{other}_minus_D1_mean_days"] = round(dd.mean(), 1); r[f"{other}_minus_D1_sd_days"] = round(dd.std(), 1)
            r[f"{other}_D1_rank_corr"] = round(m[[other, "D1"]].dropna().corr(method="spearman").iloc[0, 1], 2)
        for sat in ("aqua", "terra"):
            dd = (w[sat].D1 - m.D1).dropna()
            r[f"{sat}_minus_merged_mean_days"] = round(dd.mean(), 1); r[f"{sat}_minus_merged_sd_days"] = round(dd.std(), 1)
            r[f"{sat}_minus_merged_mae_days"] = round(dd.abs().mean(), 1); r[f"{sat}_merged_corr"] = round(w[sat].D1.corr(m.D1), 2)
            r[f"{sat}_n"] = len(dd)
        q = R[(R.road == road) & (R.source == "merged") & (R.definition == "D1")]
        r["years_gap_over_10d"] = int((q.flag == "gap over 10 days").sum()); r["median_gap_days"] = q.gap_days.median()
        r["years_not_snow_free"] = int((q.flag == "not snow-free").sum())
        rows.append(r)
    S = pd.DataFrame(rows)
    S.to_csv(os.path.join(HERE, "out", "definition_sensitivity.csv"), index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    print(S.T.to_string())

    names = pd.read_csv(os.path.join(HERE, "data", "roads.csv")).set_index("road").name
    fig, axes = plt.subplots(5, 1, figsize=(9, 11), sharex=True)
    for ax, road in zip(axes, ROAD_ORDER):
        m = W.loc[road]["merged"]
        ax.fill_between(m.index, m.D2, m.D3, color="#9db7d5", alpha=.5, lw=0, label="D2 (early) to D3 (late)")
        ax.plot(m.index, m.D1, color="#1f4e79", lw=2, marker="o", ms=4, label="D1 (main)")
        ax.axhline(m.D1.median(), color="#888", lw=.8, ls="--")
        ax.set_title(f"{names[road]}: snow-free date, median {fmt(m.D1.median())}", loc="left", fontsize=10)
        ticks = [91, 121, 152, 182, 213, 244]
        ax.set_yticks(ticks); ax.set_yticklabels(["1 Apr", "1 May", "1 Jun", "1 Jul", "1 Aug", "1 Sep"], fontsize=8)
        lo, hi = np.nanmin(m.values), np.nanmax(m.values); ax.set_ylim(lo - 8, hi + 8); ax.grid(axis="y", lw=.3)
    axes[0].legend(fontsize=8, ncol=2, loc="upper right")
    fig.suptitle("Day the snow clears from the highest stretch of each road, MODIS 2001-2026", fontsize=11, x=.02, ha="left")
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "fig", "fig1_snow_free_dates.png"), dpi=130); plt.close(fig)


if __name__ == "__main__":
    main()
