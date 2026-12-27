"""After the first result: when, exactly, does NASA's map mark the rice districts, and did it mark them in July of 2021 to 2025? python3 history.py <cache folder>. About 30 seconds.
Writes out/punjab_rice.json, out/punjab_rice_july.csv, out/daily_2026.csv (flood and clear share per day, both sensors) and out/july_by_year.csv (worst day and whole month, MODIS)."""
import csv, datetime as dt, json, os
import numpy as np
from check import HERE, W, crop, dist, g, km2, names
D = {"Sheikhupura": "Sheikhpura", "Gujranwala": "Gujranwala", "Sialkot": "Sialkot", "Narowal": "Narowal", "Qambar Shahdadkot": "Qambar Shahdadkot", "Jacobabad": "Jacobabad"}
cells = {k: np.flatnonzero((crop & (dist == names.index(v) + 1)).ravel()) for k, v in D.items()}; area = {k: km2.ravel()[i] for k, i in cells.items()}
def day(s, d): f = f"{W}/days/{s}_{d}.npz"; return np.load(f)["c"].ravel() if os.path.exists(f) else None
if __name__ == "__main__":
    with open(HERE + "/out/daily_2026.csv", "w", newline="") as f:
        o = csv.writer(f); o.writerow(["day", "sensor", "district", "cropland_km2", "clear_share", "flood_km2", "recurring_km2"])
        for n in range(92):
            d = dt.date(2026, 6, 1) + dt.timedelta(n)
            for s in ("modis", "viirs"):
                c = day(s, d)
                for k, i in cells.items(): v, a = c[i], area[k]; o.writerow([d, s, k, round(float(a.sum())), round(float(a[v != 255].sum() / a.sum()), 3), round(float(a[v == 3].sum()), 1), round(float(a[v == 2].sum()), 1)])
    with open(HERE + "/out/july_by_year.csv", "w", newline="") as f:
        o = csv.writer(f); o.writerow(["district", "year", "cropland_km2", "days_mostly_clear", "worst_day", "marked_km2_worst_day", "marked_km2_1_to_19_july", "marked_km2_whole_july"])
        for k, i in cells.items():
            for y in range(2021, 2027):
                a = area[k]; m = np.zeros(len(i), bool); e = m.copy(); best = (0, ""); clear = 0
                for n in range(1, 32):
                    c = day("modis", f"{y}-07-{n:02d}")
                    if c is None: continue
                    v = c[i]; w = (v == 3) | (v == 2); m |= w; e |= w & (n < 20); best = max(best, (float(a[w].sum()), f"{y}-07-{n:02d}")); clear += (v != 255).mean() > .5
                o.writerow([k, y, round(float(a.sum())), clear, best[1], round(best[0], 1), round(float(a[e].sum()), 1), round(float(a[m].sum()), 1)])
    four = ["Sheikhupura", "Gujranwala", "Sialkot", "Narowal"]; i = np.concatenate([cells[k] for k in four]); a = np.concatenate([area[k] for k in four]); usual = (g["w7"].ravel()[i] & 31); seen = {}
    with open(HERE + "/out/punjab_rice_july.csv", "w", newline="") as f:                      # the four rice districts of Punjab together, every day of six Julys
        o = csv.writer(f); o.writerow(["day", "clear_share", "marked_km2"])
        for y in range(2021, 2027):
            m = np.zeros(len(i), bool)
            for n in range(1, 32):
                c = day("modis", f"{y}-07-{n:02d}")
                if c is None: continue
                v = c[i]; w = (v == 3) | (v == 2); m |= w; o.writerow([f"{y}-07-{n:02d}", round(float(a[v != 255].sum() / a.sum()), 3), round(float(a[w].sum()), 1)])
            seen[y] = m
    late = np.zeros(len(i), bool); lab = {2: 0., 3: 0.}
    for n in range(26, 32): v = day("modis", f"2026-07-{n}")[i]; late |= (v == 3) | (v == 2)
    fl = sum((day("modis", f"2026-07-{n}")[i] == 3).astype(int) for n in range(26, 32)) > 0
    r = {"cropland_km2": round(float(a.sum())), "flood_26_to_31_july_2026_km2": round(float(a[late].sum())), "of_it_labelled_flood": round(float(a[late & fl].sum() / a[late].sum()), 3), "of_it_on_fields_wet_in_july_in_more_than_a_fifth_of_years": round(float(a[late & (usual > 3)].sum() / a[late].sum()), 3), "cropland_wet_in_july_in_more_than_a_fifth_of_years": round(float(a[usual > 3].sum() / a.sum()), 3), "whole_july_km2": {y: round(float(a[m].sum())) for y, m in seen.items()}}
    json.dump(r, open(HERE + "/out/punjab_rice.json", "w"), indent=1); print(json.dumps(r, indent=1))
