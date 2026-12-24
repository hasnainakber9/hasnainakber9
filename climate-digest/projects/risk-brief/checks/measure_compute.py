"""How much Earth Engine compute does one screen use? Runs every query one by one with Earth Engine's profiler and adds up the compute time.

python3 checks/measure_compute.py sample/sites.csv 2      -> checks/compute.json     (number of sites; projections are the slow part)
"""
import csv
import io
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import hazards  # noqa: E402

n = int(sys.argv[2]) if len(sys.argv) > 2 else 2
rows = list(csv.DictReader(open(sys.argv[1])))[:n]
sites = [dict(id=f"s{i}", name=r["name"], lat=float(r["latitude"]), lon=float(r["longitude"])) for i, r in enumerate(rows)]
ee = hazards.ee_init()
hazards._parallel = lambda jobs: ({k: f() for k, f in jobs.items()} if isinstance(jobs, dict) else [f() for f in jobs])     # one after the other, so the profiler sees every query
USED = {}


def seconds(text):
    """Sum of the EECU-seconds column of the profiler's table."""
    return sum(float(m[1]) for m in re.finditer(r"^\s*(\d+\.\d+)\s", text, re.M))


for name in (sys.argv[3].split(",") if len(sys.argv) > 3 else ["flood_model", "water_observed", "heat", "heat_check", "rain", "water_stress", "coast", "future"]):
    buf = io.StringIO(); t = time.time()
    try:
        with ee.profilePrinting(destination=buf): getattr(hazards, name)(sites)
        USED[name] = round(seconds(buf.getvalue()), 1)
    except Exception as e:
        USED[name] = f"failed: {type(e).__name__}: {str(e)[:120]}"
    print(name, USED[name], "EECU-seconds", round(time.time() - t), "s", flush=True)
    if name == "flood_model": print(buf.getvalue()[:500])
    tot = sum(v for v in USED.values() if isinstance(v, float))
    json.dump(dict(sites=len(sites), eecu_seconds=USED, total_eecu_hours=round(tot / 3600, 3), usd_at_0_40_per_hour=round(tot / 3600 * 0.40, 3)), open(os.path.join(HERE, "compute.json"), "w"), indent=1)
print(open(os.path.join(HERE, "compute.json")).read())
