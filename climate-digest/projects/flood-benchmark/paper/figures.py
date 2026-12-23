"""Figures for the paper. python3 paper/figures.py ZCTA.parquet MUNICIPALITIES.parquet   (run from the project folder)"""
import sys

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, ".")
from analyse import load, prepare, rho  # noqa: E402

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#8a979c", "xtick.color": "#4a5d68", "ytick.color": "#4a5d68", "axes.labelcolor": "#13242e"})
INK, GREY, WATER, HURT = "#13242e", "#7d8d94", "#0a5f94", "#c40f6c"
S = pd.concat([pd.read_csv("out/summary.csv"), pd.read_csv("out/official.csv"), pd.read_csv("out/model.csv").rename(columns={"test": "where"})])
row = lambda w, m: S[(S["where"] == w) & (S.measure == m)].iloc[0]  # noqa: E731
e = pd.read_csv("out/events.csv").query("seen").merge(pd.read_csv("out/official_events.csv")[["event", "rho official map", "blind"]], on="event", how="left").merge(pd.read_csv("out/model_events.csv")[["event", "rho model"]], on="event", how="left")
gfm = lambda x: pd.concat([pd.read_csv(f"data/gfm/{v}.csv", dtype={"area": str}).assign(event=v) for v in x])  # noqa: E731
i = pd.read_csv("data/iom_areas.csv", dtype={"area": str}).merge(pd.read_csv("data/iom_sig.csv", dtype={"area": str}), on=["event", "area"])
i = prepare(i.merge(gfm(i.event.unique()), on=["event", "area"], how="left"))
i = pd.concat([i, pd.read_csv("out/sindh_districts.csv", dtype={"area": str}).assign(event="SINDH2022")])
early = {k: dict(radar=rho(x.flood_share, x.rate), official=rho(x.gfm_share, x.rate), hazard=rho(x.hazard_share, x.rate), rain=rho(x.rain, x.rate), blind=np.average(x.blind_share[x.blind_share.notna()], weights=x["pop"][x.blind_share.notna()])) for k, x in i.groupby("event")}


def strip():
    rows = [("Official Copernicus map", "rho official map", "all", "official"), ("Simple radar rule", "rho radar", "all", "radar"), ("Flood-hazard map", "rho hazard map", "all", "hazard"), ("Rain", "rho rain", "all", "rain"), ("Homes damaged earlier", "rho damaged before", "all", None), ("Trained model", "rho model", "storms not seen", None)]
    fig, ax = plt.subplots(figsize=(6.7, 3.5))
    rng = np.random.default_rng(1)
    ax.axvline(0, color=GREY, lw=0.9)
    for y, (n, c, w, k) in enumerate(rows):
        v = e[c].dropna()
        ax.scatter(v, y + rng.uniform(-0.23, 0.23, len(v)), s=13, color=GREY, alpha=0.45, lw=0)
        r = row(w, c)
        ax.plot([r.low, r.high], [y, y], color=INK, lw=2.6, solid_capstyle="round", zorder=4)
        ax.scatter([r["mean"]], [y], s=42, color=INK, zorder=5)
        ax.text(r["mean"], y - 0.31, f"{r['mean']:.2f}", ha="center", va="bottom", weight="bold", fontsize=8.5, zorder=6, bbox=dict(fc="white", ec="none", pad=0.6, alpha=0.85))
        if k:
            ax.scatter([d[k] for d in early.values()], [y] * len(early), marker="D", s=34, color=WATER, edgecolor="white", lw=0.8, zorder=5)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(-0.75, 1)
    ax.set_xlabel("Agreement with damaged homes per 1,000 people (Spearman)")
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    fig.savefig("paper/fig1.png", dpi=220)


def scatter():
    fig, ax = plt.subplots(figsize=(5.2, 3.3))
    ax.axhline(0, color=GREY, lw=0.9)
    x = e.dropna(subset=["blind", "rho official map"])
    ax.scatter(100 * x.blind, x["rho official map"], s=20, color=GREY, alpha=0.6, lw=0)
    for k, d in early.items():
        ax.scatter([100 * d["blind"]], [d["official"]], marker="D", s=44, color=WATER, edgecolor="white", lw=0.8, zorder=5)
        ax.annotate({"PK2025": "Punjab 2025", "PK2024": "KP and Balochistan 2024", "SD2020": "Sudan 2020", "SINDH2022": "Sindh 2022"}[k], (100 * d["blind"], d["official"]), xytext=(6, 7), textcoords="offset points", weight="bold", fontsize=8.5, ha="left" if d["blind"] < 0.55 else "center")
    ax.set_xlabel("Ground hidden from radar where the average person lives (%)")
    ax.set_ylabel("Agreement, Copernicus map")
    ax.set_xlim(0, 100)
    fig.tight_layout()
    fig.savefig("paper/fig2.png", dpi=220)


def maps():
    ev, d = load()
    pick = [("US4332", "Texas, Hurricane Harvey, 2017"), ("US4757", "Michigan, August 2023"), ("US4796", "Iowa, June 2024"), ("PK2025", "Punjab, Pakistan, 2025")]
    geo = gpd.read_parquet(sys.argv[1]).set_index("area").geometry
    pk = gpd.read_file("../flood-first-look/data/councils.geojson").set_index("uid").geometry
    blue, pink = (LinearSegmentedColormap.from_list("m", ["#f1f3f0", c]) for c in (WATER, HURT))
    fig, axs = plt.subplots(2, 4, figsize=(6.9, 4.1))
    for j, (k, name) in enumerate(pick):
        x = i[i.event == k] if k == "PK2025" else d[d.event == k].merge(gfm([k]), on=["event", "area"], how="left")
        x = x[x.seen]
        g = gpd.GeoDataFrame(x, geometry=(pk if k == "PK2025" else geo).reindex(x.area).values, crs=4326)
        a = 1 / np.cos(np.radians(g.total_bounds[[1, 3]].mean()))
        for r, (c, m) in enumerate((("gfm_share", blue), ("rate", pink))):
            v = g[c].fillna(0)
            g.plot(ax=axs[r, j], color=m((v / max(v.quantile(0.95), 1e-9)).clip(0, 1)), linewidth=0.05, edgecolor="#9aa6aa", aspect=None)
            axs[r, j].set_aspect(a, adjustable="datalim")
            axs[r, j].axis("off")
        axs[0, j].set_title(name.replace(", ", "\n", 1), fontsize=8.5, weight="bold")
        axs[1, j].text(0.5, -0.06, f"agreement {rho(x.gfm_share, x.rate):.2f}".replace("-", "−"), transform=axs[1, j].transAxes, ha="center", fontsize=8.5)
    fig.text(0.008, 0.69, "Copernicus:\nland under water", rotation=90, va="center", ha="left", fontsize=8.5, color=WATER, weight="bold")
    fig.text(0.008, 0.27, "Damaged homes\nper 1,000 people", rotation=90, va="center", ha="left", fontsize=8.5, color=HURT, weight="bold")
    fig.subplots_adjust(left=0.07, right=0.995, top=0.87, bottom=0.05, wspace=0.06, hspace=0.04)
    fig.savefig("paper/fig3.png", dpi=260)


def bars():
    rows = [("Copernicus map × people", "found official map", "all", WATER), ("Simple radar rule × people", "found radar", "all", WATER), ("People in the flood-hazard zone", "found hazard map", "all", GREY), ("Population", "found population", "all", GREY), ("Rain × people", "found rain", "all", GREY), ("Homes damaged earlier", "found damaged before", "all", GREY), ("Trained model × people", "found model", "storms not seen", GREY), ("Best possible list", "found best possible", "all", "#c9d1d3")]
    fig, ax = plt.subplots(figsize=(6.2, 2.9))
    for y, (n, c, w, col) in enumerate(rows):
        r = row(w, c)
        ax.barh(y, 100 * r["mean"], color=col, height=0.62)
        ax.plot([100 * r.low, 100 * r.high], [y, y], color=INK, lw=1.4)
        ax.text(100 * r.high + 1.2, y, f"{100 * r['mean']:.0f}%", va="center", fontsize=8.5)
    ax.axvline(20, color=INK, lw=0.9, ls=(0, (3, 3)))
    ax.text(20.6, -0.75, "chance", fontsize=8, color="#4a5d68")
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Damaged homes found in the first fifth of areas (%)")
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    fig.savefig("paper/fig4.png", dpi=220)


strip()
scatter()
bars()
maps()
