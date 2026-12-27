"""NASA's daily flood maps for the plains of Pakistan, from the open map service GIBS / Worldview Snapshots: June to October 2026 (both layers), and July 2021 to 2025 (MODIS).
No account. python3 fetch_nasa.py <cache folder>. Two layers: MODIS (Terra + Aqua) and VIIRS, 2-day window. About 13 minutes, 4 requests at a time.
Each picture is stored as a small file of class codes: 0 no water, 1 normal water, 2 recurring flood, 3 flood, 255 not enough data."""
import concurrent.futures as cf, datetime as dt, io, os, sys, time, urllib.request
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
WEST, SOUTH, EAST, NORTH, STEP = 66.5, 23.5, 75.5, 34.0, 0.0025          # 0.0025 degrees = about 250 m, 3,600 x 4,200 cells
COLOURS = {(50, 210, 245): 1, (255, 255, 0): 2, (250, 30, 36): 3, (175, 175, 175): 255}
LAYERS = {"modis": "MODIS_Combined_Flood_2-Day", "viirs": "VIIRS_Combined_Flood_2-Day"}
W, H = round((EAST - WEST) / STEP), round((NORTH - SOUTH) / STEP)

def one(job):
    sensor, day, out = job; f = f"{out}/{sensor}_{day}.npz"
    if os.path.exists(f): return None
    u = f"https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&LAYERS={LAYERS[sensor]}&CRS=EPSG:4326&TIME={day}&BBOX={SOUTH},{WEST},{NORTH},{EAST}&FORMAT=image/png&WIDTH={W}&HEIGHT={H}"
    for k in range(4):
        try:
            a = np.array(Image.open(io.BytesIO(urllib.request.urlopen(u, timeout=120).read())).convert("RGBA")); break
        except Exception as e: err = str(e)[:90]; time.sleep(3 * (k + 1))
    else: return f"{sensor} {day}: {err}"
    c = np.zeros(a.shape[:2], np.uint8)
    for rgb, v in COLOURS.items(): c[(a[..., :3] == rgb).all(-1) & (a[..., 3] > 0)] = v
    other = int(((a[..., 3] > 0) & (c == 0)).sum()); np.savez_compressed(f, c=c); return f"{sensor} {day}: {other} cells in an unknown colour" if other else None

if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); jobs = [(s, str(dt.date(2026, 6, 1) + dt.timedelta(i)), out) for i in range(153) for s in LAYERS]; t = time.time()
    jobs += [("modis", f"{y}-07-{d:02d}", out) for y in range(2021, 2026) for d in range(1, 32)]          # added after the first result, see README
    with cf.ThreadPoolExecutor(4) as ex: bad = [r for r in ex.map(one, jobs) if r]
    print(len(os.listdir(out)), "maps,", round(time.time() - t), "s", bad[:8])
