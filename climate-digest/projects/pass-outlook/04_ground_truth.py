"""Step 4. Reported opening dates against the satellite snow-free dates.

Input : data/reported_openings.csv (hand-collected, with links and quotes), out/snow_free_dates.csv
Output: out/ground_truth_comparison.csv  one row per reported road-year: report minus D1, D2, D3 in days
        out/ground_truth_summary.csv     by road: count, mean and spread of the difference, correlation (5 or more years)
        fig/fig2_reported_vs_satellite.png
Rule from PLAN.md: a likely opening window is given only for a road with 8 or more reported years and a correlation of 0.5 or more.
"""
import os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import lib

g = pd.read_csv(os.path.join(lib.D, "reported_openings.csv"))
g = g[g.opening_date.notna() & g.road.isin(["babusar", "deosai", "shandur"])].copy()      # Burzil army clearance and Khunjerab left out
g["year"] = g.year.astype(int); g["rep_doy"] = pd.to_datetime(g.opening_date).dt.dayofyear
t = pd.read_csv(os.path.join(lib.O, "snow_free_dates.csv")); t = t[t.source == "merged"].pivot(index=["road", "year"], columns="definition", values="doy")
c = g.join(t, on=["road", "year"])
for d in ("D1", "D2", "D3"):
    c[f"report_minus_{d}_days"] = c.rep_doy - c[d]
c["D1_date"] = [lib.dm(v, y) for v, y in zip(c.D1, c.year)]
keep = ["road", "year", "opening_date", "date_basis", "opened_for", "D1_date", "report_minus_D1_days", "report_minus_D2_days", "report_minus_D3_days", "publisher", "url", "check"]
c[keep].sort_values(["road", "year"]).to_csv(os.path.join(lib.O, "ground_truth_comparison.csv"), index=False)
rows = []
for road, q in c.groupby("road"):
    r = dict(road=road, n_years=len(q), years=" ".join(map(str, sorted(q.year))))
    for d in ("D1", "D2", "D3"):
        x = q[f"report_minus_{d}_days"]
        r[f"mean_report_minus_{d}"] = round(x.mean(), 1); r[f"median_report_minus_{d}"] = round(x.median(), 1)
        r[f"sd_{d}"] = round(x.std(), 1) if len(q) > 1 else np.nan; r[f"mean_abs_{d}"] = round(x.abs().mean(), 1)
        r[f"corr_{d}"] = round(q.rep_doy.corr(q[d]), 2) if len(q) >= 5 else np.nan
        r[f"rank_corr_{d}"] = round(q.rep_doy.corr(q[d], method="spearman"), 2) if len(q) >= 5 else np.nan
    r["rule_met_8_years_and_corr_0.5"] = bool(len(q) >= 8 and max(r["corr_D1"], r["corr_D2"], r["corr_D3"]) >= 0.5) if len(q) >= 5 else False
    rows.append(r)
S = pd.DataFrame(rows); S.to_csv(os.path.join(lib.O, "ground_truth_summary.csv"), index=False)
pd.set_option("display.width", 250)
print(c[["road", "year", "opening_date", "D1_date", "report_minus_D1_days", "report_minus_D2_days", "report_minus_D3_days", "opened_for"]].sort_values(["road", "year"]).to_string(index=False))
print(S.T.to_string())

b = c[c.road == "babusar"].sort_values("year")
fig, ax = plt.subplots(figsize=(6.2, 5))
lo, hi = min(b.rep_doy.min(), b.D2.min()) - 6, max(b.rep_doy.max(), b.D3.max()) + 6
ax.plot([lo, hi], [lo, hi], color="#999", lw=.8, ls="--")
ax.errorbar(b.D1, b.rep_doy, xerr=[b.D1 - b.D2, b.D3 - b.D1], fmt="o", color="#1f4e79", ecolor="#9db7d5", capsize=2, ms=6)
for _, r in b.iterrows():
    ax.annotate(str(r.year), (r.D1, r.rep_doy), textcoords="offset points", xytext=(6, 5), fontsize=8)
tk = [121, 135, 152, 166, 182, 196]; lab = ["1 May", "15 May", "1 Jun", "15 Jun", "1 Jul", "15 Jul"]
ax.set_xticks(tk); ax.set_xticklabels(lab, fontsize=8); ax.set_yticks(tk); ax.set_yticklabels(lab, fontsize=8)
ax.set_xlim(lo, hi); ax.set_ylim(lo, hi); ax.grid(lw=.3)
ax.set_xlabel("Satellite snow-free date (dot D1, bar from D2 to D3)"); ax.set_ylabel("Reported opening date")
ax.set_title(f"Babusar Top: reported opening against satellite date, {len(b)} years", loc="left", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(lib.HERE, "fig", "fig2_reported_vs_satellite.png"), dpi=130); plt.close(fig)
