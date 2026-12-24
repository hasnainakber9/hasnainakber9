"""Two practical checks on the water trigger: how early it crosses the line, and whether other satellites see the same (Terra stopped on 1 December 2026).

python3 extract_variants.py timing    -> data/water_timing.csv    Terra, windows ending on four dates
python3 extract_variants.py sensors   -> data/water_sensors.csv   Aqua 2003-2025 and VIIRS (Suomi NPP) 2012-2025, full window
"""
import concurrent.futures as cf
import os
import sys

import pandas as pd

import extract_triggers as T
ee = T.ee
ENDS = {"28 Aug": "08-25", "14 Sep": "09-10", "30 Sep": "09-26", "31 Oct": "11-01"}      # label: last day seen; value: 8-day pictures must start before this day
SENSORS = {"terra": ("MODIS/061/MOD09A1", 2001), "aqua": ("MODIS/061/MYD09A1", 2003), "viirs": ("NASA/VIIRS/002/VNP09H1", 2012)}


def wet(sensor, y, end):
    coll = SENSORS[sensor][0]

    def w(i):
        if sensor == "viirs":
            q = i.select("SurfReflect_State_500m").toInt(); b = i.select(["SurfReflect_I1", "SurfReflect_I2", "SurfReflect_I3"], ["r", "n", "s"]).toFloat()
            if float(SCALE["viirs"]) != 1: b = b.multiply(SCALE["viirs"])
            evi = b.expression("2.5*(n-r)/(n+2.4*r+1)", {"n": b.select("n"), "r": b.select("r")}); wi = b.normalizedDifference(["n", "s"])
        else:
            q = i.select("StateQA"); sw = "sur_refl_b07" if sensor == "aqua" else "sur_refl_b06"
            b = i.select(["sur_refl_b01", "sur_refl_b02", "sur_refl_b03", "sur_refl_b04", sw], ["r", "n", "b", "g", "s"]).multiply(1e-4)
            evi = b.expression("2.5*(n-r)/(n+6*r-7.5*b+1)", {k: b.select(k) for k in "nrb"}); wi = b.normalizedDifference(["g", "s"])
        ok = q.bitwiseAnd(3).neq(1).And(q.bitwiseAnd(4).eq(0)).And(q.rightShift(12).bitwiseAnd(1).eq(0)); nd = b.normalizedDifference(["n", "r"])
        return evi.lt(0.1).And(wi.gt(nd).Or(wi.gt(evi))).updateMask(ok).rename("w").toByte()
    return ee.ImageCollection(coll).filterDate(f"{y}-08-01", f"{y}-{end}").map(w).sum().gte(2).unmask(0).updateMask(T.flat).rename("w")


def series(sensor, label, end):
    years = list(range(SENSORS[sensor][1], 2026)); maps = {y: wet(sensor, y, end) for y in years}; total = ee.ImageCollection(list(maps.values())).sum()

    def one(y):
        u = maps[y].eq(1).And(total.subtract(maps[y]).divide(len(years) - 1).lte(0.2)); r = T.by_province(T.people.updateMask(u).rename("exp").addBands(T.people.rename("pop")), 500)
        return [dict(sensor=sensor, seen_to=label, province=k, year=y, water=1000 * v["exp"] / v["pop"]) for k, v in r.items()]
    with cf.ThreadPoolExecutor(6) as ex: out = [x for r in ex.map(one, years) for x in r]
    print(sensor, label, len(out), flush=True); return out


SCALE = {"viirs": 1}
if __name__ == "__main__":
    f = ee.Image(ee.ImageCollection(SENSORS["viirs"][0]).filterDate("2022-08-01", "2022-08-20").first()).select("SurfReflect_I2")
    m = f.reduceRegion(ee.Reducer.percentile([50]), ee.Geometry.Rectangle([67, 25, 70, 28]), 5000, bestEffort=True).getInfo(); v = list(m.values())[0]; SCALE["viirs"] = 1 if v < 2 else 1e-4; print("VIIRS median near infrared", v, "-> scale", SCALE["viirs"], flush=True)
    rows = [x for a, e in list(ENDS.items())[:3] for x in series("terra", a, e)] if sys.argv[1] == "timing" else [x for s in ("aqua", "viirs") for x in series(s, "31 Oct", ENDS["31 Oct"])]
    pd.DataFrame(rows).to_csv(os.path.join(T.HERE, "data", f"water_{sys.argv[1]}.csv"), index=False); print("done", len(rows))
