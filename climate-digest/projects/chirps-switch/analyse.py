"""Compare CHIRPS v2 and v3 by Pakistani district. Reads data/district_season_rain.csv.gz, writes data/by_district.csv."""
import os, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
d = pd.read_csv(os.path.join(HERE, "data/district_season_rain.csv.gz"))
w = d.pivot_table(index=["season", "id", "district", "year"], columns="version", values="mm").reset_index()
FRAC = 0.2
rows = []
for (season, i, name), g in w.groupby(["season", "id", "district"]):
    h = g[g.year <= 2025]; k = round(FRAC * len(h))                     # 9 of 45 monsoons, 9 of 44 winters
    base = h[(h.year >= 1991) & (h.year <= 2020)]
    dry2, dry3 = set(h.nsmallest(k, "v2").year), set(h.nsmallest(k, "v3").year)
    cut2, cut3 = h.v2.nsmallest(k).max(), h.v3.nsmallest(k).max()       # trigger: at or below the k-th driest season
    ratio = base.v2.mean() / base.v3.mean()
    flagged = set(h[h.v3 <= cut2].year)                                 # new rain, old trigger
    fixed = set(h[h.v3 * ratio <= cut2].year)                           # new rain scaled to the old mean
    now = g[g.year == 2026]
    rows.append(dict(season=season, id=i, district=name, k=k, v2_mean=base.v2.mean(), v3_mean=base.v3.mean(),
        diff_pct=100 * (base.v3.mean() / base.v2.mean() - 1), r=h.v2.corr(h.v3),
        cv2=h.v2.std() / h.v2.mean(), cv3=h.v3.std() / h.v3.mean(), same_dry=len(dry2 & dry3) / k,
        flagged=len(flagged), caught=len(flagged & dry3) / k, fixed=len(fixed), caught_fixed=len(fixed & dry3) / k,
        dry2026_v2=float(now.v2.iloc[0]) <= cut2, dry2026_v3=float(now.v3.iloc[0]) <= cut3,
        rank2026_v2=int((h.v2 < now.v2.iloc[0]).sum() + 1), rank2026_v3=int((h.v3 < now.v3.iloc[0]).sum() + 1)))
r = pd.DataFrame(rows); r.round(3).to_csv(os.path.join(HERE, "data/by_district.csv"), index=False)
if __name__ == "__main__":
    pd.set_option("display.width", 200)
    for s, g in r.groupby("season"):
        q = lambda c: g[c].quantile([.1, .5, .9]).round(2).tolist()
        print(f"\n== {s}: {len(g)} districts, {g.k.iloc[0]} dry seasons each")
        print("v3 minus v2 mean, % (10/50/90th pct):", q("diff_pct"), "| over +10%:", (g.diff_pct > 10).sum(), "| under -10%:", (g.diff_pct < -10).sum())
        print("correlation:", q("r"), "| cv v2:", q("cv2"), "| cv v3:", q("cv3"))
        print("same dry seasons in both, share:", q("same_dry"), "mean", round(g.same_dry.mean(), 3), "| districts under half:", (g.same_dry < .5).sum())
        print("old trigger + new rain: dry seasons flagged of", g.k.iloc[0], ":", q("flagged"), "mean", round(g.flagged.mean(), 2), "| caught", round(g.caught.mean(), 3), "| districts with 0-4 flagged:", (g.flagged <= 4).sum(), "| with 14+:", (g.flagged >= 14).sum())
        print("after scaling by the mean: flagged", round(g.fixed.mean(), 2), "caught", round(g.caught_fixed.mean(), 3))
        print("2026 in the driest fifth: v2", g.dry2026_v2.sum(), "v3", g.dry2026_v3.sum(), "both", (g.dry2026_v2 & g.dry2026_v3).sum())
        print(g.sort_values("diff_pct")[["district", "v2_mean", "v3_mean", "diff_pct", "r", "same_dry", "flagged"]].round(2).iloc[[0, 1, 2, 3, -5, -4, -3, -2, -1]].to_string(index=False))
