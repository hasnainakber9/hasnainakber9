"""Figure: December 1987 in CHIRPS v3, in v2 and at the gauges, and the area of false rain by year. Writes figures/false_storms.png"""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
import numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt; from matplotlib.colors import LinearSegmentedColormap, BoundaryNorm
import ee_auth; ee = ee_auth.init()
X0, X1, Y0, Y1, R = 60.5, 78, 23.3, 37.3, .05
def grid(col):
    im = ee.ImageCollection(col).filterDate("1987-12-01", "1988-01-01").sum().unmask(-9)
    a = ee.data.computePixels({"expression": im, "fileFormat": "NUMPY_NDARRAY", "grid": {"dimensions": {"width": round((X1 - X0) / R), "height": round((Y1 - Y0) / R)},
        "affineTransform": {"scaleX": R, "shearX": 0, "translateX": X0, "shearY": 0, "scaleY": -R, "translateY": Y1}, "crsCode": "EPSG:4326"}})
    a = a[a.dtype.names[0]].astype(float); a[a < 0] = np.nan; return a
v3, v2 = grid("UCSB-CHC/CHIRPS/V3/PENTAD"), grid("UCSB-CHG/CHIRPS/PENTAD")
g = pd.read_csv(os.path.join(HERE, "data/gauge_check.csv")); g = g[g.month.astype(str).isin(["1987.12"])]
out = json.load(open(os.path.join(HERE, "../risk-brief/data/pakistan_outline.geojson")))
geoms = [f["geometry"] for f in out["features"]] if "features" in out else [out.get("geometry", out)]
rings = [np.array(r) for ge in geoms for poly in (ge["coordinates"] if ge["type"] == "MultiPolygon" else [ge["coordinates"]]) for r in poly[:1]]
INK, SOFT, GRID = "#1b1f24", "#5b6470", "#e3e6ea"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT})
bounds = [0, 5, 10, 25, 50, 100, 150, 250]; cmap = LinearSegmentedColormap.from_list("b", ["#f4f7fb", "#cfe0f3", "#8fb8e3", "#4a86c8", "#1f5796", "#0a2f5c"], N=len(bounds)); norm = BoundaryNorm(bounds, cmap.N, extend="max")
fig = plt.figure(figsize=(10, 8.1), facecolor="white"); gs = fig.add_gridspec(2, 2, height_ratios=[1.55, 1], hspace=.24, wspace=.05, left=.065, right=.985, top=.865, bottom=.075)
for k, (a, t) in enumerate(((v3, "CHIRPS version 3"), (v2, "CHIRPS version 2"))):
    ax = fig.add_subplot(gs[0, k]); m = ax.imshow(a, extent=[X0, X1, Y0, Y1], cmap=cmap, norm=norm, interpolation="nearest", aspect=1 / np.cos(np.radians(30)))
    for r in rings: ax.plot(r[:, 0], r[:, 1], color=INK, lw=.8)
    ax.scatter(g.lon, g.lat, c=g.gauge, cmap=cmap, norm=norm, s=46, edgecolors="white", linewidths=1.6, zorder=4); ax.scatter(g.lon, g.lat, facecolors="none", s=62, edgecolors=INK, linewidths=.7, zorder=5)
    c = "v3" if k == 0 else "v2"; ax.set_title(f"{t}: {g[c].mean():.0f} mm on average at the gauges", fontsize=10, loc="left", pad=5)
    ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1); ax.set_xticks([]); ax.set_yticks([]); [s.set_color(GRID) for s in ax.spines.values()]
cb = fig.colorbar(m, ax=fig.axes[:2], orientation="horizontal", fraction=.035, pad=.025, aspect=55, ticks=bounds); cb.outline.set_visible(False); cb.ax.tick_params(length=0, labelsize=8); cb.set_label("Rain in December 1987, mm", fontsize=8.5)
f = pd.read_csv(os.path.join(HERE, "data/false_storms.csv")); y = f.groupby("year").v3_only_km2.sum() / 1000
ax = fig.add_subplot(gs[1, :]); ax.bar(y.index, y.values, width=.72, color="#1f5796"); ax.axvline(1998.5, color=SOFT, lw=1, ls=(0, (4, 3)))
ax.text(1998.9, y.max() * .93, "mid-1998: a satellite takes up position over\nthe Indian Ocean and the gap closes", fontsize=8.5, color=SOFT, va="top")
for yy in (1987, 1991): ax.text(yy, y[yy] + 6, f"{y[yy]:,.0f}", ha="center", fontsize=8.5)
ax.set_title("Version 3 rain that neither version 2 nor ERA5-Land shows, Pakistan, thousand km² added up over the months of each year", fontsize=10, loc="left", pad=6)
ax.set_axisbelow(True); ax.yaxis.grid(True, color=GRID, lw=.8); [ax.spines[s].set_visible(False) for s in ("top", "right", "left")]; ax.spines["bottom"].set_color(GRID); ax.tick_params(length=0); ax.set_xlim(1980.3, 2025.7); ax.set_ylim(0, y.max() * 1.1)
fig.text(.065, .955, "CHIRPS version 3 puts storms over Pakistan before 1998 that did not happen", fontsize=14, weight="bold")
fig.text(.065, .922, f"December 1987: {len(g)} rain gauges (circles, same colours) recorded {g.gauge.mean():.0f} mm on average", fontsize=10, color=SOFT)
fig.savefig(os.path.join(HERE, "figures/false_storms.png"), dpi=170); print(y.round(0).to_dict(), g[["gauge", "v3", "v2"]].mean().round(1).to_dict())
