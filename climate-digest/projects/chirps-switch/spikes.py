"""Where and when does v3 put rain that v2 and ERA5-Land do not see? Pentad check for the largest gaps."""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
import ee_auth; ee = ee_auth.init()
import concurrent.futures as cf
PAK = ee.FeatureCollection("WM/geoLab/geoBoundaries/600/ADM2").filter(ee.Filter.eq("shapeGroup", "PAK"))
CASES = [("Ghotki", "1991-11-01", "1992-04-01"), ("Tando Allahyar", "1991-11-01", "1992-04-01"), ("Ghotki", "1987-11-01", "1988-04-01"),
         ("Kashmore", "1982-06-01", "1982-10-01"), ("Kashmore", "1994-06-01", "1994-10-01")]
def run(c):
    name, a, b = c; geom = PAK.filter(ee.Filter.eq("shapeName", name)).geometry()
    v3 = ee.ImageCollection("UCSB-CHC/CHIRPS/V3/PENTAD").filterDate(a, b); v2 = ee.ImageCollection("UCSB-CHG/CHIRPS/PENTAD").filterDate(a, b)
    def one(im):
        d = im.date(); m = lambda i, s: ee.Image(i).reduceRegion(ee.Reducer.mean(), geom, s).values().get(0)
        e = ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR").filterDate(d, d.advance(5, "day")).select("total_precipitation_sum").sum().multiply(1000)
        return ee.Feature(None, {"date": d.format("YYYY-MM-dd"), "v3": m(im, 5566), "v2": m(v2.filterDate(d, d.advance(1, "day")).first(), 5566), "era5l": m(e, 11132)})
    rows = [f["properties"] for f in v3.map(one).getInfo()["features"]]
    rows.sort(key=lambda r: -(r["v3"] - r["v2"])); top = rows[0]
    im = v3.filterDate(top["date"], ee.Date(top["date"]).advance(1, "day")).first()
    mx = im.addBands(ee.Image.pixelLonLat()).reduceRegion(ee.Reducer.max(3), geom.buffer(150000), 5566).getInfo()
    return name, a[:4], [(r["date"], round(r["v2"], 1), round(r["v3"], 1), round(r["era5l"], 1)) for r in rows[:4]], {k: round(v, 2) for k, v in mx.items()}
with cf.ThreadPoolExecutor(5) as ex:
    for r in ex.map(run, CASES): print(*r[:2], "(date, v2, v3, ERA5-Land):", r[2], "\n    peak cell (mm, lon, lat):", r[3])
