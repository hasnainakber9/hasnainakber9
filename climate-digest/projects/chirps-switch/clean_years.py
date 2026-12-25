"""The comparison again on the years after the satellite gap closed (monsoons 1999-2025, winters 1998/99-2024/25).
This cut was chosen AFTER seeing the false storms, so it is reported next to the 1981-2025 result, not instead of it."""
import os, json, numpy as np, pandas as pd
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__)); w = pd.read_csv(os.path.join(HERE, "data/panel.csv.gz")); out = {}
NORTH = ["Gilgit", "Diamer", "Astore", "Skardu", "Shigar", "Kharmang", "Ghanche", "Hunza", "Nagar", "Ghizer", "Chitral"]
rho = lambda a, b: stats.spearmanr(a, b)[0]
for start in (1981, 1999):
    for s in ("monsoon", "winter"):
        rows = []
        for (i, name), g in w[(w.season == s) & (w.year >= start)].groupby(["id", "district"]):
            h = g[g.year <= 2025]; k = round(.2 * len(h)); c2, c3 = h.v2.nsmallest(k).max(), h.v3.nsmallest(k).max(); n = g[g.year == 2026].iloc[0]
            d2, d3 = set(h[h.v2 <= c2].year), set(h[h.v3 <= c3].year); f = set(h[h.v3 <= c2].year)
            rows.append(dict(district=name, k=k, diff=100 * (h.v3.mean() / h.v2.mean() - 1), r=h.v2.corr(h.v3), same=len(d2 & d3) / k, flagged=len(f), caught=len(f & d3) / k,
                             e2=rho(h.v2, h.era5l), e3=rho(h.v3, h.era5l), dry2=n.v2 <= c2, dry3=n.v3 <= c3))
        r = pd.DataFrame(rows); q = r.set_index("district"); k = int(r.k.iloc[0]); nat = w[(w.season == s) & (w.year >= start) & (w.year <= 2025)].groupby("year")[["v2", "v3", "era5l"]].mean()
        o = dict(seasons=int(len(nat)), dry_seasons_each=k, median_diff_pct=r["diff"].median(), wetter_by_10=int((r["diff"] > 10).sum()), drier_by_10=int((r["diff"] < -10).sum()), median_r=r.r.median(),
                 same_dry_share=r.same.mean(), old_trigger_flags_mean=r.flagged.mean(), districts_flagged_half_more=int((r.flagged >= 1.5 * k).sum()), districts_flagged_half_or_less=int((r.flagged <= .5 * k).sum()), caught=r.caught.mean(),
                 era5_rank_r_v2=r.e2.median(), era5_rank_r_v3=r.e3.median(), v3_closer_to_era5=int((r.e3 > r.e2).sum()), north_v2=q.loc[NORTH].e2.median(), north_v3=q.loc[NORTH].e3.median(),
                 dry_2026_v2=int(r.dry2.sum()), dry_2026_v3=int(r.dry3.sum()), dry_2026_both=int((r.dry2 & r.dry3).sum()),
                 trend_pct_per_decade={c: round(1000 * stats.linregress(nat.index, nat[c]).slope / nat[c].mean(), 1) for c in nat}, trend_p={c: round(stats.linregress(nat.index, nat[c]).pvalue, 2) for c in nat})
        o = {a: (round(float(b), 3) if isinstance(b, (float, np.floating)) else b) for a, b in o.items()}; out[f"{s}_{start}"] = o; print(f"\n{s} from {start}:", json.dumps(o))
        r.round(3).to_csv(os.path.join(HERE, f"data/districts_{s}_{start}.csv"), index=False)
json.dump(out, open(os.path.join(HERE, "data/results.json"), "w"), indent=1)
f = pd.read_csv(os.path.join(HERE, "data/false_storms.csv")); f["gap"] = f.year * 100 + f.month <= 199806
print("\nmonths with 5,000+ km2 of v3-only rain: up to June 1998", int(((f.v3_only_km2 >= 5000) & f.gap).sum()), "of", int(f.gap.sum()), "| since", int(((f.v3_only_km2 >= 5000) & ~f.gap).sum()), "of", int((~f.gap).sum()))
