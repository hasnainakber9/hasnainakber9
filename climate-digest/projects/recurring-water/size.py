"""The other way: do not delete the usual fields, compare the wet area of the whole district with the same 8 days of 16 earlier years. python3 size.py -> data/index_by_step_2010_2026.csv, out/size_test.json. About 1 minute."""
import concurrent.futures as cf, csv, json, os
from steps import D, HERE, crop, ee, fc
def year(y):
    def one(i):
        q = i.select("StateQA"); clear = q.bitwiseAnd(3).eq(0).And(q.rightShift(2).bitwiseAnd(1).eq(0)); wet = i.normalizedDifference(["sur_refl_b04", "sur_refl_b06"]).gt(0)
        return ee.Image.cat([clear.rename("clear"), wet.And(clear).rename("wet")]).unmask(0).updateMask(crop).reduceRegions(fc, ee.Reducer.mean(), 500).map(lambda f: ee.Feature(None, {"d": f.get("shapeName"), "day": i.date().format("YYYY-MM-dd"), "clear": f.get("clear"), "wet": f.get("wet")}))
    return [x["properties"] for x in ee.ImageCollection("MODIS/061/MOD09A1").filterDate(f"{y}-06-25", f"{y}-08-15").map(one).flatten().getInfo()["features"]]
if __name__ == "__main__":
    with cf.ThreadPoolExecutor(6) as ex: rows = [p for r in ex.map(year, range(2010, 2027)) for p in r]
    t = {(p["d"], int(p["day"][:4]), p["day"][5:]): (p["clear"], p["wet"] / p["clear"] if p["clear"] >= .1 else None) for p in rows}
    with open(HERE + "/data/index_by_step_2010_2026.csv", "w", newline="") as f: o = csv.writer(f); o.writerow(["district", "year", "from", "clear_share", "wet_share_of_clear"]); [o.writerow([*k, round(v[0], 3), "" if v[1] is None else round(v[1], 3)]) for k, v in sorted(t.items())]
    out = {}
    for d in D:
        for s, name in (("07-04", "planting, 4-11 July"), ("07-12", "planting, 12-19 July"), ("07-20", "flood, 20-27 July"), ("07-28", "after, 28 July-4 August")):
            alt = f"{s[:3]}{int(s[3:]) - 1:02d}"; past = [v[1] for (a, y, q), v in t.items() if a == d and y < 2026 and q in (s, alt) and v[1] is not None]; now = t.get((d, 2026, s), (0, None))
            if now[1] is not None: out[f"{d}: {name}"] = {"2026": round(now[1], 3), "clear 2026": round(now[0], 2), "earlier years with a view": len(past), "usual (median)": round(sorted(past)[len(past) // 2], 3), "highest before": round(max(past), 3), "years at or above 2026": sum(x >= now[1] for x in past)}
    json.dump(out, open(HERE + "/out/size_test.json", "w"), indent=1); [print(f"{k:48}", v) for k, v in out.items()]
