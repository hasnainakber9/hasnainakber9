"""Is this flood bigger than usual? The wet area of any place on NASA's daily flood map, compared with the same month of earlier years.

Change BOX, MONTH and YEARS. No account needed. About 1 minute for six years. The maps start in March 2021.
Result for Pakistan: ../projects/recurring-water/README.md
"""
import calendar, io, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

BOX = (73.75, 31.5, 74.95, 32.6)              # west, south, east, north: the rice belt of Punjab
MONTH, YEARS, STEP = 7, range(2021, 2027), 0.0025                        # July; cells of about 250 m
W, H = round((BOX[2] - BOX[0]) / STEP), round((BOX[3] - BOX[1]) / STEP)
CELL = (STEP * 111.32) ** 2 * np.cos(np.radians((BOX[1] + BOX[3]) / 2))  # km2

def wet_area(day):                            # km2 of flood water on that day, and the share of the box not hidden by cloud
    url = ("https://wvs.earthdata.nasa.gov/api/v1/snapshot?REQUEST=GetSnapshot&LAYERS=MODIS_Combined_Flood_2-Day&CRS=EPSG:4326"
           f"&TIME={day}&BBOX={BOX[1]},{BOX[0]},{BOX[3]},{BOX[2]}&FORMAT=image/png&WIDTH={W}&HEIGHT={H}")
    for _ in range(3):
        try: p = np.array(Image.open(io.BytesIO(urllib.request.urlopen(url, timeout=60).read())).convert("RGBA")).astype(int); break
        except Exception: p = None
    if p is None: return day, 0.0, 0.0
    is_color = lambda *c: (p[..., :3] == c).all(-1) & (p[..., 3] > 0)
    return day, (is_color(250, 30, 36) | is_color(255, 255, 0)).sum() * CELL, 1 - is_color(175, 175, 175).mean()   # flood + recurring flood; cloud

days = [f"{y}-{MONTH:02d}-{d:02d}" for y in YEARS for d in range(1, calendar.monthrange(y, MONTH)[1] + 1)]
with ThreadPoolExecutor(6) as pool: rows = [r for r in pool.map(wet_area, days) if r[2] >= 0.3]           # days with a clear view of 30% or more
best = {y: max((r for r in rows if r[0].startswith(str(y))), key=lambda r: r[1], default=("-", 0.0, 0.0)) for y in YEARS}
for y in YEARS: print(y, f"largest wet area {best[y][1]:6.0f} km2 on {best[y][0]} ({best[y][2]:.0%} clear view)" if best[y][2] else "no clear day, left out")
last, usual = best[YEARS[-1]][1], np.median([best[y][1] for y in YEARS[:-1] if best[y][2]])
print(f"{YEARS[-1]}: {last:.0f} km2, {last - usual:+.0f} km2 against the middle of the earlier years ({usual:.0f} km2)")
