"""Heat, greenness and neighbourhood wealth in Pakistan's large cities: analysis.

Reads data/cells.csv (from extract_ee.py) and writes results to out/ and figures/.

Design
- Unit: Relative Wealth Index (RWI) cell, about 2.1 x 2.4 km. Urban cells only (WorldPop density >= 1,000 per km2).
- All comparisons are within a city (city fixed effects), weighted by the cell's population.
- Outcome: hot-season (April-June 2021-2025) land-surface temperature at night and by day (MODIS Aqua).
- Uncertainty: spatial block bootstrap. Cells are grouped into 3 x 3 blocks of neighbours (about 6.5 km) and whole
  blocks are resampled within each city, because neighbouring cells are not independent.
- Quintiles: population-weighted RWI quintiles formed inside each city (Q1 = poorest fifth of residents).
"""
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
FIG = os.path.join(HERE, "figures")
os.makedirs(OUT, exist_ok=True)
os.makedirs(FIG, exist_ok=True)
RNG = np.random.default_rng(20261223)
B = 2000
DENS = 1000


def load(dens=DENS):
    d = pd.read_csv(os.path.join(HERE, "data", "cells.csv"))
    d = d.dropna(subset=["rwi", "lst_night", "lst_day", "pop"])
    d = d[d.pop_density >= dens].copy()
    tx = d.cell.str.split("_").str[0].astype(int)
    ty = d.cell.str.split("_").str[1].astype(int)
    d["block"] = d.city + "_" + (tx // 3).astype(str) + "_" + (ty // 3).astype(str)
    d["_city"] = pd.factorize(d.city)[0]
    return d.reset_index(drop=True)


def wmean(x, w):
    return float(np.sum(x * w) / np.sum(w))


class Sample:
    """Arrays for one (re)sample of cells. All statistics below work on these arrays, so the bootstrap is fast."""

    def __init__(self, d, rows=None):
        self.d = d
        self.rows = np.arange(len(d)) if rows is None else rows
        self.city = d["_city"].to_numpy()[self.rows]
        self.pop = d["pop"].to_numpy(float)[self.rows]
        self._q = None

    def col(self, name):
        return self.d[name].to_numpy(float)[self.rows]

    def q(self):
        """Population-weighted RWI quintile inside each city (1 = poorest fifth of residents)."""
        if self._q is None:
            rwi = self.col("rwi")
            q = np.zeros(len(self.rows), int)
            for c in np.unique(self.city):
                m = np.where(self.city == c)[0]
                o = m[np.argsort(rwi[m], kind="stable")]
                cum = (np.cumsum(self.pop[o]) - self.pop[o] / 2) / self.pop[o].sum()
                q[o] = np.minimum((cum * 5).astype(int) + 1, 5)
            self._q = q
        return self._q


def add_quintiles(d):
    d = d.copy()
    d["q"] = Sample(d).q()
    return d


def demean_arr(s, cols):
    """Subtract the population-weighted city mean (city fixed effects)."""
    x = np.column_stack([s.col(c) for c in cols])
    out = np.empty_like(x)
    for c in np.unique(s.city):
        m = s.city == c
        out[m] = x[m] - (x[m] * s.pop[m, None]).sum(0) / s.pop[m].sum()
    return out


def demean(d, cols):
    return demean_arr(Sample(d), cols)


def wls(s, y, xs, weighted=True):
    """Weighted least squares with city fixed effects; returns coefficients for xs."""
    if not isinstance(s, Sample):
        s = Sample(s)
    z = demean_arr(s, [y] + xs) if weighted else demean_arr(_unit(s), [y] + xs)
    w = np.sqrt(s.pop) if weighted else np.ones(len(s.pop))
    beta, *_ = np.linalg.lstsq(z[:, 1:] * w[:, None], z[:, 0] * w, rcond=None)
    return beta


def _unit(s):
    t = Sample(s.d, s.rows)
    t.pop = np.ones(len(s.rows))
    return t


def gap(s, y):
    """Poorest fifth minus richest fifth, averaged over cities with population weights."""
    if not isinstance(s, Sample):
        s = Sample(s)
    v, q = s.col(y), s.q()
    tot, wt = 0.0, 0.0
    for c in np.unique(s.city):
        m = s.city == c
        a, b = m & (q == 1), m & (q == 5)
        if not a.any() or not b.any():
            continue
        p = s.pop[m].sum()
        tot += p * (wmean(v[a], s.pop[a]) - wmean(v[b], s.pop[b]))
        wt += p
    return tot / wt


def hot_share(s, y="lst_night"):
    """Share of the poorest and of the richest fifth who live in the hottest fifth of their city."""
    if not isinstance(s, Sample):
        s = Sample(s)
    v, q = s.col(y), s.q()
    hot = np.zeros(len(v), bool)
    for c in np.unique(s.city):
        m = np.where(s.city == c)[0]
        o = m[np.argsort(v[m], kind="stable")]
        cum = (np.cumsum(s.pop[o]) - s.pop[o] / 2) / s.pop[o].sum()
        hot[o] = cum >= 0.8
    return np.array([wmean(hot[q == k].astype(float), s.pop[q == k]) for k in (1, 5)])


def boot(d, fn, b=B):
    """Spatial block bootstrap inside cities; quintiles are re-formed in every draw."""
    d = d.reset_index(drop=True)
    blocks = {}
    for c, dc in d.groupby("city"):
        blocks[c] = [g.index.to_numpy() for _, g in dc.groupby("block")]
    res = []
    for _ in range(b):
        rows = np.concatenate([np.concatenate([bl[i] for i in RNG.integers(0, len(bl), len(bl))]) for bl in blocks.values()])
        res.append(fn(Sample(d, rows)))
    return np.array(res)


def ci(point, draws):
    lo, hi = np.percentile(draws, [2.5, 97.5], axis=0)
    return [round(float(x), 3) for x in (point, lo, hi)]


def main():
    d = add_quintiles(load())
    res = {"n_cells": int(len(d)), "n_blocks": int(d.block.nunique()), "people_million": round(d["pop"].sum() / 1e6, 2),
           "density_threshold": DENS, "bootstrap_draws": B}

    # 1. City table
    city = d.groupby("city").apply(lambda g: pd.Series({
        "cells": len(g), "people_million": g["pop"].sum() / 1e6,
        "rwi_sd": np.sqrt(np.cov(g.rwi, aweights=g["pop"])),
        "night_lst": wmean(g.lst_night, g["pop"]), "day_lst": wmean(g.lst_day, g["pop"]),
        "night_lst_sd": np.sqrt(np.cov(g.lst_night, aweights=g["pop"])),
        "tree_share": wmean(g.tree, g["pop"]), "ndvi": wmean(g.ndvi, g["pop"]),
    }), include_groups=False).sort_values("people_million", ascending=False)
    city.round(3).to_csv(os.path.join(OUT, "t_city.csv"))

    # 2. Quintile profile (within city, population-weighted, then pooled by quintile)
    dev = demean(d, ["lst_night", "lst_day", "lst_landsat", "ndvi", "tree", "built"])
    for i, c in enumerate(["night_dev", "day_dev", "landsat_dev", "ndvi_dev", "tree_dev", "built_dev"]):
        d[c] = dev[:, i]
    prof = d.groupby("q").apply(lambda g: pd.Series({
        "people_million": g["pop"].sum() / 1e6, "rwi": wmean(g.rwi, g["pop"]),
        "night_lst_vs_city": wmean(g.night_dev, g["pop"]), "day_lst_vs_city": wmean(g.day_dev, g["pop"]),
        "ndvi": wmean(g.ndvi, g["pop"]), "tree_share": wmean(g.tree, g["pop"]),
        "built_share": wmean(g.built, g["pop"]), "pop_density": wmean(g.pop_density, g["pop"]),
    }), include_groups=False)
    prof.round(3).to_csv(os.path.join(OUT, "t_quintile.csv"))

    # 3. Headline gaps, poorest minus richest fifth
    gaps = {}
    for y in ["lst_night", "lst_day", "lst_landsat", "lst_night_ms", "lst_day_ms", "ndvi", "tree", "built", "pop_density"]:
        dd = d.dropna(subset=[y])
        gaps[y] = ci(gap(dd, y), boot(dd, lambda s, y=y: gap(s, y)))
        print("gap", y, gaps[y], flush=True)
    res["gap_poorest_minus_richest"] = gaps

    # 4. Slopes: degrees per one within-city standard deviation of RWI
    sd = float(np.sqrt(np.average(demean(d, ["rwi"])[:, 0] ** 2, weights=d["pop"])))
    res["rwi_within_city_sd"] = round(sd, 3)
    specs = {
        "night_raw": ("lst_night", ["rwi"]),
        "night_geo": ("lst_night", ["rwi", "elev", "dist_water_km"]),
        "night_geo_density": ("lst_night", ["rwi", "elev", "dist_water_km", "pop_density"]),
        "night_geo_density_green": ("lst_night", ["rwi", "elev", "dist_water_km", "pop_density", "ndvi", "built"]),
        "day_raw": ("lst_day", ["rwi"]),
        "day_geo": ("lst_day", ["rwi", "elev", "dist_water_km"]),
        "day_geo_density_green": ("lst_day", ["rwi", "elev", "dist_water_km", "pop_density", "ndvi", "built"]),
        "landsat_day_raw": ("lst_landsat", ["rwi"]),
        "ndvi_raw": ("ndvi", ["rwi"]),
        "tree_raw": ("tree", ["rwi"]),
    }
    slopes = {}
    for k, (y, xs) in specs.items():
        dd = d.dropna(subset=[y] + xs)
        f = lambda s, y=y, xs=xs: wls(s, y, xs)[0] * sd  # noqa: E731
        slopes[k] = ci(f(dd), boot(dd, f, 1000))
        print("slope", k, slopes[k], flush=True)
    res["slope_per_sd_rwi"] = slopes

    # 5. By city
    rows = []
    for c, g in d.groupby("city"):
        if g.block.nunique() < 6:
            continue
        g = g.copy()
        sdc = float(np.sqrt(np.cov(g.rwi, aweights=g["pop"])))
        fn = lambda s: np.array([gap(s, "lst_night"), gap(s, "lst_day"), wls(s, "lst_night", ["rwi"])[0] * sdc,  # noqa: E731
                                 wls(s, "lst_day", ["rwi"])[0] * sdc, gap(s, "ndvi")])
        p, dr = fn(g), boot(g, fn, 1000)
        lo, hi = np.percentile(dr, [2.5, 97.5], axis=0)
        rows.append({"city": c, "cells": len(g), "blocks": g.block.nunique(), "people_million": round(g["pop"].sum() / 1e6, 2),
                     **{f"{n}{s}": round(float(v), 3) for n, vals in zip(
                         ["night_gap", "day_gap", "night_slope", "day_slope", "ndvi_gap"], zip(p, lo, hi))
                        for s, v in zip(["", "_lo", "_hi"], vals)}})
        print(rows[-1], flush=True)
    bc = pd.DataFrame(rows).sort_values("people_million", ascending=False)
    bc.to_csv(os.path.join(OUT, "t_by_city.csv"), index=False)

    # 6. Who lives in the hottest places: share of each wealth fifth living in the hottest fifth of its city (by night LST)
    p, dr = hot_share(d), boot(d, hot_share, 1000)
    res["share_in_hottest_night_fifth"] = {"poorest_fifth": ci(p[0], dr[:, 0]), "richest_fifth": ci(p[1], dr[:, 1])}
    p, dr = hot_share(d, "lst_day"), boot(d, lambda s: hot_share(s, "lst_day"), 1000)
    res["share_in_hottest_day_fifth"] = {"poorest_fifth": ci(p[0], dr[:, 0]), "richest_fifth": ci(p[1], dr[:, 1])}

    # 7. Sensitivity: density threshold, and RWI smoothed over 3 x 3 blocks (less measurement noise)
    sens = {}
    for dens in (500, 2500, 5000):
        s = add_quintiles(load(dens))
        sens[f"density_{dens}"] = {"cells": int(len(s)), "night_gap": ci(gap(s, "lst_night"), boot(s, lambda t: gap(t, "lst_night"), 500)),
                                   "day_gap": ci(gap(s, "lst_day"), boot(s, lambda t: gap(t, "lst_day"), 500))}
    s = d.copy()
    s["rwi"] = s.groupby("block")["rwi"].transform("mean")
    sens["rwi_block_mean"] = {"night_gap": round(gap(s, "lst_night"), 3), "day_gap": round(gap(s, "lst_day"), 3),
                              "night_slope_per_sd": round(float(wls(s, "lst_night", ["rwi"])[0] * sd), 3)}
    sens["unweighted_night_slope_per_sd"] = round(float(wls(Sample(d), "lst_night", ["rwi"], weighted=False)[0] * sd), 3)
    res["sensitivity"] = sens

    # 8. Inside the built-up core only (cells at least half built-up): does wealth still track heat?
    core = add_quintiles(d[d.built >= 0.5].drop(columns=["q"]).reset_index(drop=True))
    sdk = float(np.sqrt(np.average(demean(core, ["rwi"])[:, 0] ** 2, weights=core["pop"])))
    res["core_built_50pct"] = {
        "cells": int(len(core)), "people_million": round(core["pop"].sum() / 1e6, 2), "rwi_within_city_sd": round(sdk, 3),
        "night_gap": ci(gap(core, "lst_night"), boot(core, lambda t: gap(t, "lst_night"), 1000)),
        "day_gap": ci(gap(core, "lst_day"), boot(core, lambda t: gap(t, "lst_day"), 1000)),
        "ndvi_gap": ci(gap(core, "ndvi"), boot(core, lambda t: gap(t, "ndvi"), 1000)),
        "tree_gap": ci(gap(core, "tree"), boot(core, lambda t: gap(t, "tree"), 1000)),
        "density_gap": ci(gap(core, "pop_density"), boot(core, lambda t: gap(t, "pop_density"), 1000)),
        "night_slope_per_sd": ci(wls(core, "lst_night", ["rwi"])[0] * sdk, boot(core, lambda t: wls(t, "lst_night", ["rwi"])[0] * sdk, 1000)),
        "day_slope_per_sd": ci(wls(core, "lst_day", ["rwi"])[0] * sdk, boot(core, lambda t: wls(t, "lst_day", ["rwi"])[0] * sdk, 1000)),
        "night_slope_per_sd_controls": ci(
            wls(core, "lst_night", ["rwi", "elev", "dist_water_km", "pop_density", "ndvi", "built"])[0] * sdk,
            boot(core, lambda t: wls(t, "lst_night", ["rwi", "elev", "dist_water_km", "pop_density", "ndvi", "built"])[0] * sdk, 1000)),
    }
    print("core", json.dumps(res["core_built_50pct"]), flush=True)

    # 9. How much of the surface-temperature pattern inside cities do land cover and density explain, and what does wealth add?
    def r2(s, y, xs):
        z = demean_arr(Sample(s), [y] + xs)
        w = np.sqrt(s["pop"].to_numpy(float))
        beta, *_ = np.linalg.lstsq(z[:, 1:] * w[:, None], z[:, 0] * w, rcond=None)
        e = (z[:, 0] - z[:, 1:] @ beta) * w
        return round(float(1 - (e ** 2).sum() / ((z[:, 0] * w) ** 2).sum()), 3)
    base = ["built", "ndvi", "pop_density", "elev", "dist_water_km"]
    res["within_city_r2"] = {y: {"wealth_only": r2(d, y, ["rwi"]), "land_cover_density_geography": r2(d, y, base),
                                 "plus_wealth": r2(d, y, base + ["rwi"])} for y in ("lst_night", "lst_day")}
    res["corr_rwi_built_within_city"] = round(float(np.corrcoef(*(demean(d, ["rwi", "built"]).T))[0, 1]), 3)
    print("r2", json.dumps(res["within_city_r2"]), res["corr_rwi_built_within_city"], flush=True)
    res["mean_rwi_error"] = round(float(d.error.mean()), 3)

    json.dump(res, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    d.to_csv(os.path.join(OUT, "urban_cells.csv"), index=False)
    print(json.dumps(res, indent=1))
    figures(d, prof, bc)


def figures(d, prof, bc):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, red, blue, grey = "#1d1d1b", "#c2371f", "#24569c", "#8a8578"
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "font.family": "DejaVu Sans"})

    fig, ax = plt.subplots(1, 2, figsize=(9.5, 3.6))
    q = prof.index.to_numpy()
    ax[0].bar(q - 0.2, prof.night_lst_vs_city, 0.4, color=blue, label="Night (about 01:30)")
    ax[0].bar(q + 0.2, prof.day_lst_vs_city, 0.4, color=red, label="Day (about 13:30)")
    ax[0].axhline(0, color=ink, lw=0.8)
    ax[0].set_xticks(q, ["Poorest\nfifth", "2", "3", "4", "Richest\nfifth"])
    ax[0].set_ylabel("Surface temperature vs the city average (°C)")
    ax[0].set_title("Hot-season surface temperature by wealth fifth", loc="left", fontsize=10.5)
    ax[0].legend(frameon=False, fontsize=8.5)
    ax[1].bar(q, prof.ndvi, 0.6, color="#4f7f52")
    ax[1].set_xticks(q, ["Poorest\nfifth", "2", "3", "4", "Richest\nfifth"])
    ax[1].set_ylabel("Greenness (NDVI, April–September)")
    ax[1].set_title("Greenness by wealth fifth", loc="left", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig_quintiles.png"), dpi=200)
    plt.close(fig)

    bc = bc.sort_values("people_million")
    fig, ax = plt.subplots(1, 2, figsize=(9.5, 3.8), sharey=True)
    y = np.arange(len(bc))
    for a, k, col, t in ((ax[0], "night_gap", blue, "Night"), (ax[1], "day_gap", red, "Day")):
        a.errorbar(bc[k], y, xerr=[bc[k] - bc[k + "_lo"], bc[k + "_hi"] - bc[k]], fmt="o", color=col, capsize=3)
        a.axvline(0, color=ink, lw=0.8)
        a.set_title(f"{t}: poorest fifth minus richest fifth (°C)", loc="left", fontsize=10.5)
        a.set_xlabel("Positive = poorer areas are hotter")
    ax[0].set_yticks(y, [f"{c} ({p:.1f}m)" for c, p in zip(bc.city, bc.people_million)])
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig_by_city.png"), dpi=200)
    plt.close(fig)

    for cname in ("Karachi", "Lahore"):
        g = d[d.city == cname]
        if g.empty:
            continue
        fig, ax = plt.subplots(1, 3, figsize=(11.5, 3.8))
        for a, k, cm, t in ((ax[0], "rwi", "BrBG", "Relative Wealth Index"), (ax[1], "lst_night", "inferno", "Night surface temperature (°C)"),
                            (ax[2], "lst_day", "inferno", "Day surface temperature (°C)")):
            sc = a.scatter(g.longitude, g.latitude, c=g[k], cmap=cm, s=26, marker="s")
            a.set_title(t, loc="left", fontsize=10)
            a.set_aspect(1 / np.cos(np.radians(g.latitude.mean())))
            a.set_xticks([]); a.set_yticks([])
            for sp in a.spines.values():
                sp.set_visible(False)
            fig.colorbar(sc, ax=a, shrink=0.75)
        fig.suptitle(f"{cname}: urban cells (1,000+ residents per km²)", x=0.01, ha="left", fontsize=11)
        fig.tight_layout()
        fig.savefig(os.path.join(FIG, f"fig_map_{cname.lower()}.png"), dpi=180)
        plt.close(fig)


if __name__ == "__main__":
    main()
