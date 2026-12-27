"""Monthly rain per district, 1981 to now, from CHIRPS version 2, CHIRPS version 3 and ERA5-Land.

    python3 extract.py KEN ETH SOM      # some countries
    python3 extract.py                  # every country in countries.csv

Writes one raw file per country to raw/ISO_LEVEL.npz (not in git; about 6 minutes for all of them).
Areas are geoBoundaries districts (level 2), or provinces (level 1) where a country has more than 200 districts:
see countries.csv. Values are area means in mm a month.
"""
import concurrent.futures as cf
import csv
import datetime as dt
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../tools"))
import ee_auth  # noqa: E402

ee = ee_auth.init()
RAW = os.environ.get("TRIGGER_RAW", os.path.join(HERE, "raw"))
FIRST = 1981
SETS = {  # collection, band, factor to mm, scale in metres
    "v2": ("UCSB-CHG/CHIRPS/PENTAD", "precipitation", 1, 5566),
    "v3": ("UCSB-CHC/CHIRPS/V3/PENTAD", "precipitation", 1, 5566),
    "e5": ("ECMWF/ERA5_LAND/MONTHLY_AGGR", "total_precipitation_sum", 1000, 11132),
}
LEVEL = {r["iso3"]: r["level"] for r in csv.DictReader(open(os.path.join(HERE, "countries.csv"), encoding="utf-8"))}


def areas(iso):
    return ee.FeatureCollection(f"WM/geoLab/geoBoundaries/600/ADM{LEVEL.get(iso, 2)}").filter(ee.Filter.eq("shapeGroup", iso))


def last_full_month():
    """The last month that both CHIRPS versions cover with all six pentads."""
    ends = []
    for v in ("v2", "v3"):
        t = ee.ImageCollection(SETS[v][0]).filterDate("2026-01-01", "2028-01-01").aggregate_max("system:time_start").getInfo()
        d = dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc)
        ends.append((d.year, d.month) if d.day >= 26 else ((d.year, d.month - 1) if d.month > 1 else (d.year - 1, 12)))
    return min(ends)


def months(last):
    return [(y, m) for y in range(FIRST, last[0] + 1) for m in range(1, 13) if (y, m) <= last]


def pull(iso, name, part):
    coll, band, k, scale = SETS[name]
    ic = ee.ImageCollection(coll).select([band])
    bands = []
    for y, m in part:
        a = ee.Date.fromYMD(y, m, 1)
        bands.append(ic.filterDate(a, a.advance(1, "month")).sum().multiply(k).rename(f"p{y}{m:02d}"))
    img = ee.Image.cat(bands)
    if name == "e5":  # coast and small islands: fill the sea cells from their neighbours
        img = img.unmask(img.focalMean(1, "square", "pixels"))
    fc = areas(iso)
    for attempt in range(5):
        try:
            fs = img.reduceRegions(fc, ee.Reducer.mean(), scale).map(lambda f: f.setGeometry(None)).getInfo()["features"]
            break
        except Exception as e:  # noqa: BLE001  busy server: wait and try again
            if attempt == 4:
                raise
            time.sleep(3 * 2 ** attempt)
            print("retry", iso, name, part[0], str(e)[:80], flush=True)
    key = "mean" if len(part) == 1 else None
    return iso, name, part, {f["properties"]["shapeID"]: (f["properties"]["shapeName"], [f["properties"].get(key or f"p{y}{m:02d}") for y, m in part]) for f in fs}


def run(isos, workers=12):
    os.makedirs(RAW, exist_ok=True)
    last = last_full_month()
    ms = months(last)
    print("last full month in both versions:", last, "| months:", len(ms), flush=True)
    parts = [ms[i:i + 48] for i in range(0, len(ms), 48)]
    todo = [i for i in isos if not os.path.exists(os.path.join(RAW, f"{i}_{LEVEL.get(i, 2)}.npz"))]
    jobs = [(iso, s, p) for iso in todo for s in SETS for p in parts]
    got = {i: [] for i in todo}
    left = {i: len(SETS) * len(parts) for i in todo}
    t0 = time.time()
    with cf.ThreadPoolExecutor(workers) as ex:
        for f in cf.as_completed([ex.submit(pull, *j) for j in jobs]):
            iso, s, part, rows = f.result()
            got[iso].append((s, part, rows))
            left[iso] -= 1
            if left[iso] == 0:
                ids = sorted({k for _, _, r in got[iso] for k in r})
                pos = {k: n for n, k in enumerate(ids)}
                mpos = {m: n for n, m in enumerate(ms)}
                arr = {k: np.full((len(ids), len(ms)), np.nan, "float32") for k in SETS}
                names = [""] * len(ids)
                for s_, p_, r_ in got[iso]:
                    cols = [mpos[m] for m in p_]
                    for k, (nm, vals) in r_.items():
                        arr[s_][pos[k], cols] = [np.nan if v is None else v for v in vals]
                        names[pos[k]] = nm
                np.savez_compressed(os.path.join(RAW, f"{iso}_{LEVEL.get(iso, 2)}.npz"), ids=np.array(ids), names=np.array(names), months=np.array(ms, "int16"), **arr)
                got[iso] = None
                bad = {k: int(np.isnan(v).any(axis=1).sum()) for k, v in arr.items()}
                print(f"{iso} {len(ids)} areas, {time.time() - t0:.0f} s, districts with gaps {bad}", flush=True)


if __name__ == "__main__":
    want = sys.argv[1:] or [r["iso3"] for r in csv.DictReader(open(os.path.join(HERE, "countries.csv"), encoding="utf-8"))]
    run(want)
