"""What did our looser water index see, 8 days at a time, June to August 2026? Same districts, Earth Engine. python3 steps.py  -> data/index_by_step_2026.csv. About 15 seconds.
Cells hidden by cloud are left out (State QA: cloud 0 = clear). MNDWI above 0 is the rule in Askari et al. 2026 as we read it."""
import csv, os, sys, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
import ee_auth; ee = ee_auth.init()
D = ["Sheikhpura", "Gujranwala", "Sialkot", "Narowal", "Qambar Shahdadkot", "Jacobabad"]
fc = ee.FeatureCollection("WM/geoLab/geoBoundaries/600/ADM2").filter(ee.Filter.eq("shapeGroup", "PAK")).filter(ee.Filter.inList("shapeName", D))
crop = ee.ImageCollection("MODIS/061/MCD12Q1").filterDate("2016-01-01", "2016-12-31").first().select("LC_Type1").eq(12)
def wet_july(y):                                                     # the count behind our old mask: was the cell wet in July of year y (2010 to 2025)?
    return ee.ImageCollection("MODIS/061/MOD09A1").filterDate(f"{y}-07-01", f"{y}-08-01").map(lambda i: i.normalizedDifference(["sur_refl_b04", "sur_refl_b06"]).gt(0)).max().unmask(0)
rare = ee.ImageCollection([wet_july(y) for y in range(2010, 2026)]).sum().lte(3)            # wet in at most a fifth of the other years: what the old rule keeps
def step(i):
    q = i.select("StateQA"); clear = q.bitwiseAnd(3).eq(0).And(q.rightShift(2).bitwiseAnd(1).eq(0)); wet = i.normalizedDifference(["sur_refl_b04", "sur_refl_b06"]).gt(0)
    im = ee.Image.cat([clear.And(crop).rename("clear"), wet.And(clear).And(crop).rename("wet"), wet.And(clear).And(crop).And(rare).rename("kept")]).unmask(0).updateMask(crop)
    return im.reduceRegions(fc, ee.Reducer.mean(), 500).map(lambda f: ee.Feature(None, {"d": f.get("shapeName"), "day": i.date().format("YYYY-MM-dd"), "clear": f.get("clear"), "wet": f.get("wet"), "kept": f.get("kept")}))
if __name__ == "__main__":
  r = ee.ImageCollection("MODIS/061/MOD09A1").filterDate("2026-06-01", "2026-08-20").map(step).flatten().getInfo()["features"]
  rows = sorted([(p["d"], p["day"], round(p["clear"], 3), round(p["wet"] / p["clear"], 3) if p["clear"] > .02 else "", round(p["kept"] / p["clear"], 3) if p["clear"] > .02 else "") for p in (f["properties"] for f in r)])
  with open(HERE + "/data/index_by_step_2026.csv", "w", newline="") as f: o = csv.writer(f); o.writerow(["district", "from", "clear_share", "wet_share_of_clear", "wet_share_after_removing_usual_water"]); o.writerows(rows)
  days = sorted({x[1] for x in rows}); print("from       " + " ".join(f"{d[:9]:>13}" for d in D))
  for y in days: print(y, " ".join(f"{next((f'{x[3]} {x[4]}' for x in rows if x[0] == d and x[1] == y), '-'):>13}" for d in D))
