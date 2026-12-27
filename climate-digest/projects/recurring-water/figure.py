"""The picture for the README. python3 figure.py <cache folder>"""
import csv, os
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, numpy as np
from matplotlib.colors import ListedColormap
from check import HERE, W, crop, g
INK, SOFT, RED, GREY, CROP = "#1b2126", "#5b6770", "#d9541e", "#9aa5a8", "#eef0ea"; plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK, "xtick.color": SOFT, "ytick.color": SOFT})
X0, X1, Y0, Y1 = 73.75, 74.95, 31.5, 32.6; r = slice(round((34 - Y1) / .0025), round((34 - Y0) / .0025)); q = slice(round((X0 - 66.5) / .0025), round((X1 - 66.5) / .0025))
mark = np.zeros(crop.shape, bool)
for d in range(26, 32): c = np.load(f"{W}/days/modis_2026-07-{d}.npz")["c"]; mark |= (c == 3) | (c == 2)
often = (g["w7"] & 31) > 3; fig = plt.figure(figsize=(15, 5.6), facecolor="white"); gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.12], wspace=.2)
for k, (m, t) in enumerate(((mark, "The real flood, 26–31 July 2026,\non NASA's map"), (mark & ~often, "What is left when fields that are\noften wet in July are removed"))):
    a = fig.add_subplot(gs[k]); p = np.zeros(crop.shape, np.uint8); p[crop] = 1; p[crop & m] = 2
    a.imshow(p[r, q], cmap=ListedColormap(["#ffffff", CROP, RED]), vmin=0, vmax=2, extent=(X0, X1, Y0, Y1), aspect=1 / np.cos(np.radians(32)), interpolation="nearest"); a.set_anchor("N"); a.set_xticks([]); a.set_yticks([]); [s.set_visible(False) for s in a.spines.values()]; a.set_title(t, loc="left", fontsize=12.5, weight="bold", pad=10)
    for n, x, y, ha in (("Gujranwala", 74.19, 32.16, "right"), ("Sialkot", 74.53, 32.49, "left"), ("Sheikhupura", 73.98, 31.71, "left"), ("Muridke", 74.26, 31.80, "left"), ("Lahore", 74.34, 31.55, "left")): a.plot(x, y, "s", ms=4.5, color=INK); a.text(x + (.02 if ha == "left" else -.02), y + .012, n, ha=ha, fontsize=10, weight="bold", bbox={"fc": "white", "ec": "none", "alpha": .72, "pad": .8})
b = fig.add_subplot(gs[2]); rows = list(csv.DictReader(open(HERE + "/out/punjab_rice_july.csv")))
for y in range(2021, 2027):
    v = [(int(x["day"][8:]), float(x["marked_km2"])) for x in rows if x["day"].startswith(str(y)) and float(x["clear_share"]) >= .3]; b.plot(*zip(*v), "o", ms=8 if y == 2026 else 6, color=RED if y == 2026 else GREY, mec="white", mew=1, zorder=3 if y == 2026 else 2)
b.annotate("27 July 2026: 877 km²", (27, 876.6), (26.2, 876.6), ha="right", va="center", fontsize=11, weight="bold", color=INK); b.annotate("14 July 2024: 382 km²", (14, 382.5), (13.2, 415), ha="center", va="bottom", fontsize=10, color=INK)
b.plot([], [], "o", color=RED, ms=8, label="2026"); b.plot([], [], "o", color=GREY, ms=6, label="2021 to 2025"); b.legend(loc="upper left", frameon=False, handletextpad=.2, borderaxespad=0, ncols=2, columnspacing=1.2); b.set_ylim(-15, 1040); b.set_xlim(.3, 32); b.set_xticks([1, 8, 15, 22, 29], ["1 July", "8", "15", "22", "29"]); b.set_yticks([0, 200, 400, 600, 800], ["0", "200", "400", "600", "800"]); b.grid(axis="y", color="#e4e8e6", lw=.8); b.set_axisbelow(True); b.tick_params(length=0); [b.spines[s].set_visible(False) for s in ("top", "right", "left")]; b.spines["bottom"].set_color("#c5cbc8")
b.set_title("Marked water in four rice districts, km²,\ndays with at least 30% clear view", loc="left", fontsize=12.5, weight="bold", pad=10)
os.makedirs(HERE + "/figures", exist_ok=True); fig.savefig(HERE + "/figures/rice_flood.png", dpi=150, bbox_inches="tight", pad_inches=.25); print(int(mark[crop].sum()))
