"""World map for the paper. python3 figure.py WORK -> out/world.png"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

z = np.load(sys.argv[1] + "/grid.npz")
co, near = z["coarse"][:, :, :], z["near"]
b = lambda a: a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2).sum((1, 3))  # noqa: E731  0.2 degree cells for print
seen, hid = b(co[0]), b(co[1])
land = b((near > 0).astype("float32")) > 0
v = np.where(seen > 200, hid / np.maximum(seen, 1), np.nan)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5})
fig, ax = plt.subplots(figsize=(6.9, 2.95))
ax.imshow(np.where(land, 0.0, np.nan), cmap=LinearSegmentedColormap.from_list("l", ["#dfe3e2"] * 2), extent=(-180, 180, -60, 80), interpolation="nearest")
m = ax.imshow(100 * v, cmap=LinearSegmentedColormap.from_list("s", ["#0a5f94", "#e9e6da", "#a8480f"]), vmin=0, vmax=100, extent=(-180, 180, -60, 80), interpolation="nearest")
ax.set_xlim(-128, 180)
ax.set_ylim(-56, 72)
ax.set_aspect(1.15)
ax.axis("off")
c = fig.colorbar(m, cax=ax.inset_axes([0.585, 0.16, 0.16, 0.03]), orientation="horizontal", ticks=[0, 50, 100])
c.ax.set_xticklabels(["0%", "50%", "100%"])
c.ax.set_title("Hidden from radar", fontsize=8.5, loc="left", pad=3)
c.outline.set_visible(False)
fig.subplots_adjust(0, 0, 1, 1)
fig.savefig("out/world.png", dpi=260)
