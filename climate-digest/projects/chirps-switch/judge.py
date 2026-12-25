"""Which version agrees better with two outside records: ERA5-Land rain, and wheat yields in rain-fed districts? And do trends survive the switch?"""
import os, numpy as np, pandas as pd
from scipy import stats
HERE = os.path.dirname(os.path.abspath(__file__))
d = pd.read_csv(os.path.join(HERE, "data/district_season_rain.csv.gz"))
w = d.pivot_table(index=["season", "id", "district", "year"], columns="version", values="mm").reset_index()
w = w.merge(pd.read_csv(os.path.join(HERE, "data/era5land.csv.gz")).drop(columns="district"), on=["season", "id", "year"])
NORTH = ["Gilgit", "Diamer", "Astore", "Skardu", "Shigar", "Kharmang", "Ghanche", "Hunza", "Nagar", "Ghizer", "Chitral"]
w["log_gap"] = np.log((w.v3 + 5) / (w.v2 + 5))
w["spike"] = (w.v3 - w.v2 > 50) & (w.v3 > 3 * w.v2) & (w.v3 > 2 * w.era5l)       # v3 storm nobody else sees
print("spike district-seasons:", w[w.spike].groupby(["season", "year"]).size().sort_values(ascending=False).head(10).to_dict())
def rank_r(a, b): return stats.spearmanr(a, b)[0]
for s, g in w[w.year <= 2025].groupby("season"):
    a = g.groupby("district").apply(lambda x: pd.Series({"v2": rank_r(x.v2, x.era5l), "v3": rank_r(x.v3, x.era5l)}), include_groups=False)
    late = g[g.year >= 2001].groupby("district").apply(lambda x: pd.Series({"v2": rank_r(x.v2, x.era5l), "v3": rank_r(x.v3, x.era5l)}), include_groups=False)
    print(f"{s}: rank correlation with ERA5-Land, median district: v2 {a.v2.median():.2f}, v3 {a.v3.median():.2f}; v3 better in {(a.v3 > a.v2).sum()} of {len(a)}",
          f"| 2001-2025 only: v2 {late.v2.median():.2f}, v3 {late.v3.median():.2f}, v3 better in {(late.v3 > late.v2).sum()}",
          f"| Gilgit-Baltistan+Chitral: v2 {a.loc[NORTH].v2.median():.2f}, v3 {a.loc[NORTH].v3.median():.2f}")
    for lab, sel in (("all districts", g), ("GB + Chitral", g[g.district.isin(NORTH)]), ("without spike rows", g[~g.spike])):
        m = sel.groupby("year")[["v2", "v3", "era5l"]].mean(); out = []
        for c in m:
            t = stats.linregress(m.index, m[c]); out.append(f"{c} {100 * 10 * t.slope / m[c].mean():+.1f}%/decade (p={t.pvalue:.2f})")
        print("   trend,", lab, ":", "; ".join(out))
    sg = g.groupby("district").apply(lambda x: pd.Series({c: stats.linregress(x.year, x[c]).slope for c in ("v2", "v3", "era5l")}), include_groups=False)
    print("   districts drying in v3 but wetting in v2:", ((sg.v3 < 0) & (sg.v2 > 0)).sum(), "| the reverse:", ((sg.v3 > 0) & (sg.v2 < 0)).sum())
w.to_csv(os.path.join(HERE, "data/panel.csv.gz"), index=False, float_format="%.3f")
