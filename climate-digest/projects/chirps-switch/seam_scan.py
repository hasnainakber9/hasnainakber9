"""Scan every month, 1981-2005, for false rain along the western edge of the old Japanese GMS satellite's view (140 E).

Why: in February 1992 and June 1982 CHIRPS v3 shows a thin stripe of heavy rain over Sindh that v2, ERA5-Land and the
gauges do not see. The stripe lies 72 to 74 degrees from 0N 140E. Here the stripe (on land, 23-32 N) is compared with
the ground on both sides (69-71.5 and 74.5-77 degrees) in CHIRPS v3, CHIRPS v2 and ERA5-Land.
Flag: v3 stripe is 15+ mm wetter than its surroundings, AND that excess is 3+ times what v2 and ERA5-Land show.
"""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
import ee_auth; ee = ee_auth.init()
import concurrent.futures as cf, pandas as pd
R = ee.Geometry.Rectangle([60, 23, 80, 32], None, False)
ll = ee.Image.pixelLonLat().multiply(3.141592653589793 / 180)
D = ll.select("latitude").cos().multiply(ll.select("longitude").subtract(140 * 3.141592653589793 / 180).cos()).acos().multiply(180 / 3.141592653589793)
zone = D.gte(72).And(D.lt(74)).multiply(1).add(D.gte(69).And(D.lt(71.5)).Or(D.gte(74.5).And(D.lt(77))).multiply(2)).selfMask().rename("zone")
def year(y):
    def one(m):
        a = ee.Date.fromYMD(y, m, 1); b = a.advance(1, "month")
        v3 = ee.ImageCollection("UCSB-CHC/CHIRPS/V3/PENTAD").filterDate(a, b).sum().rename("v3")
        v2 = ee.ImageCollection("UCSB-CHG/CHIRPS/PENTAD").filterDate(a, b).sum().rename("v2")
        e5 = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR").filterDate(a, b).select("total_precipitation_sum").sum().multiply(1000).rename("e5")
        im = v3.addBands(v2).addBands(e5).updateMask(v3.gte(0))
        g = im.addBands(zone).reduceRegion(ee.Reducer.mean().repeat(3).group(3, "z"), R, 11132, maxPixels=1e9)
        return ee.Feature(None, {"m": m, "g": g.get("groups")})
    out = []
    for f in ee.FeatureCollection([one(m) for m in range(1, 13)]).getInfo()["features"]:
        g = {int(k["z"]): k["mean"] for k in f["properties"]["g"]}
        out.append([y, f["properties"]["m"], *g[1], *g[2]])
    return out
if __name__ == "__main__":
    with cf.ThreadPoolExecutor(8) as ex: rows = [r for p in ex.map(year, range(1981, 2006)) for r in p]
    d = pd.DataFrame(rows, columns=["year", "month", "v3_in", "v2_in", "e5_in", "v3_out", "v2_out", "e5_out"])
    for c in ("v3", "v2", "e5"): d[c + "_excess"] = d[c + "_in"] - d[c + "_out"]
    d["flag"] = (d.v3_excess >= 15) & (d.v3_excess >= 3 * d.v2_excess.clip(lower=1)) & (d.v3_excess >= 3 * d.e5_excess.clip(lower=1))
    d.round(1).to_csv(os.path.join(HERE, "data/seam_scan.csv"), index=False)
    print(d[d.flag].round(1)[["year", "month", "v3_in", "v3_out", "v2_in", "v2_out", "e5_in", "e5_out"]].to_string(index=False))
    print("flagged months:", int(d.flag.sum()), "| after June 1998:", int((d.flag & ((d.year > 1998) | ((d.year == 1998) & (d.month > 6)))).sum()))
