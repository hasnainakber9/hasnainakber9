"""Flood water on the official Copernicus map in each monsoon, on a 0.01 degree grid of Pakistan.

python3 yearly_water.py WORK 2017 2026     -> WORK/water_YEAR.npz  (wet and dry pixels, images)
"""
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent / "flood-list"))
import flood_list as f  # noqa: E402

WORK, Y0, Y1 = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
W = [60.8, 23.6, 77.9, 37.2]
ids = np.load(WORK / "tehsil_ids.npy")
assert ids.shape == (round((W[3] - W[1]) * 100), round((W[2] - W[0]) * 100))
for y in range(Y1, Y0 - 1, -1):
    out = WORK / f"water_{y}.npz"
    if out.exists():
        continue
    t = time.time()
    it = f.scenes(W, f"{y}-07-01", f"{y}-09-30")
    wet, dry, used = f.water(it, ids, W)
    np.savez_compressed(out, wet=wet.reshape(ids.shape).astype("float32"), dry=dry.reshape(ids.shape).astype("float32"), used=used, listed=len(it), days=len({i[1][:10] for i in it}))
    print(y, len(it), "maps,", used, "read,", round(time.time() - t), "s", flush=True)
