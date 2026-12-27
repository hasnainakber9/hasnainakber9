"""Does NASA's "recurring flood" class recognise the water that comes back every year on Pakistan's fields? Follows PLAN.md. About 1 minute.
python3 check.py <cache folder>   (holds days/ from fetch_nasa.py and grid.npz from usual_water.py). Writes out/results.json, out/districts.csv, out/classes.npz"""
import calendar, csv, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); W = sys.argv[1]; os.makedirs(HERE + "/out", exist_ok=True)
g = np.load(W + "/grid.npz"); names = json.load(open(HERE + "/data/districts.json")); dist = g["district"]; crop = (g["crop"] == 1) & (dist > 0)        # Pakistan only: the map window also holds a part of India
lat = 34.0 - 0.0025 * (np.arange(4200) + 0.5); km2 = np.repeat(((0.0025 * 111.32) ** 2 * np.cos(np.radians(lat)))[:, None], 3600, 1).astype(np.float32)
MONTHS, NAME = range(6, 11), {6: "June", 7: "July", 8: "August", 9: "September", 10: "October"}

def month(sensor, m):
    """0 never clear, 1 clear but never marked, 2 normal water, 3 recurring, 4 flood; and the number of clear days"""
    flood = np.zeros(crop.shape, bool); rec = flood.copy(); water = flood.copy(); clear = np.zeros(crop.shape, np.uint8)
    for d in range(1, calendar.monthrange(2026, m)[1] + 1):
        f = f"{W}/days/{sensor}_2026-{m:02d}-{d:02d}.npz"
        if not os.path.exists(f): continue
        c = np.load(f)["c"]; flood |= c == 3; rec |= c == 2; water |= c == 1; clear += c != 255
    out = np.where(clear > 0, 1, 0).astype(np.uint8); out[water] = 2; out[rec] = 3; out[flood] = 4; return out, clear

def shares(cls, where):
    a = {k: float(km2[where & (cls == v)].sum()) for k, v in {"never clear": 0, "not marked": 1, "normal water": 2, "recurring": 3, "flood": 4}.items()}
    marked = a["recurring"] + a["flood"]; a["area km2"] = sum(a.values()); a["marked share"] = marked / a["area km2"] if a["area km2"] else None; a["recurring share of marked"] = a["recurring"] / marked if marked else None
    return {k: round(v, 4 if "share" in k else 1) if v is not None else None for k, v in a.items()}

if __name__ == "__main__":
    res, keep = {}, {}; per = {}
    for s in ("modis", "viirs"):
        for m in MONTHS:
            cls, clear = month(s, m); w = g[f"w{m}"]; years, now = w & 31, w >= 32; keep[f"{s}{m}"] = cls
            usual, rare = crop & (years >= 6), crop & (years <= 3)                       # 6 of 16 = more than a third; 3 of 16 = less than a fifth
            res[f"{s} {NAME[m]}"] = {"usual": shares(cls, usual), "usual and wet in 2026": shares(cls, usual & now), "very usual (12+ of 16)": shares(cls, crop & (years >= 12)), "in between": shares(cls, crop & (years > 3) & (years < 6)), "rare": shares(cls, rare), "rare and wet in 2026": shares(cls, rare & now), "clear days, median on cropland": float(np.median(clear[crop]))}
            for k, sel in {"usual_km2": usual, "usual_marked": usual & (cls >= 3), "usual_recurring": usual & (cls == 3), "marked": crop & (cls >= 3), "recurring": crop & (cls == 3)}.items():
                per[s, m, k] = np.bincount(dist[sel], km2[sel], len(names) + 1)
    for s in ("modis", "viirs"):                                                       # all five months together
        for k in ("usual", "rare"):
            a = {q: sum(res[f"{s} {NAME[m]}"][k][q] for m in MONTHS) for q in ("recurring", "flood", "area km2")}; res[f"{s} all months"] = res.get(f"{s} all months", {}) | {k: {q: round(v) for q, v in a.items()} | {"marked share": round((a["recurring"] + a["flood"]) / a["area km2"], 4), "recurring share of marked": round(a["recurring"] / (a["recurring"] + a["flood"]), 4)}}
    json.dump(res, open(HERE + "/out/results.json", "w"), indent=1); np.savez_compressed(W + "/classes.npz", **keep); land = np.bincount(dist[crop], km2[crop], len(names) + 1)
    with open(HERE + "/out/districts.csv", "w", newline="") as f:
        o = csv.writer(f); keys = ["usual_km2", "usual_marked", "usual_recurring", "marked", "recurring"]; o.writerow(["district", "sensor", "month", "cropland_km2"] + keys)
        for i, n in enumerate(names, 1):
            for s in ("modis", "viirs"):
                for m in MONTHS:
                    if land[i] >= 100: o.writerow([n, s, NAME[m], round(float(land[i]))] + [round(float(per[s, m, k][i]), 1) for k in keys])
    for k, v in res.items(): print(f"{k:16} usual {v['usual']['area km2']:7.0f} km2, marked {v['usual']['marked share']:.2f}, of that recurring {v['usual']['recurring share of marked']} | rare: marked {v['rare']['marked share']:.3f}, recurring {v['rare']['recurring share of marked']} | clear days {v.get('clear days, median on cropland')}")
