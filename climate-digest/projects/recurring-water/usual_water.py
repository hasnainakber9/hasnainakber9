"""How often was each field wet in the same month of 2010 to 2025? And was it wet in 2026? From Earth Engine, on the same grid as NASA's maps.
python3 usual_water.py <cache folder>. Writes grid.npz: w6..w10 = years wet (0-16), +32 if wet in 2026; crop; district. About 2 minutes."""
import concurrent.futures as cf, json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../tools"))
import ee_auth; ee = ee_auth.init()
WEST, SOUTH, EAST, NORTH, STEP = 66.5, 23.5, 75.5, 34.0, 0.0025; YEARS = range(2010, 2026); TILE = 600
box = ee.Geometry.Rectangle([WEST, SOUTH, EAST, NORTH], "EPSG:4326", False)
fc = ee.FeatureCollection("WM/geoLab/geoBoundaries/600/ADM2").filter(ee.Filter.eq("shapeGroup", "PAK")).sort("shapeID")
crop = ee.ImageCollection("MODIS/061/MCD12Q1").filterDate("2016-01-01", "2016-12-31").first().select("LC_Type1").eq(12)

def wet(y, m):
    a = ee.Date.fromYMD(y, m, 1); c = ee.ImageCollection("MODIS/061/MOD09A1").filterDate(a, a.advance(1, "month"))
    return c.map(lambda i: i.normalizedDifference(["sur_refl_b04", "sur_refl_b06"]).gt(0)).max().unmask(0)

def month(m): return ee.ImageCollection([wet(y, m) for y in YEARS]).sum().add(wet(2026, m).multiply(32)).toUint8()

def pull(name, img, x0, y1):
    grid = {"dimensions": {"width": TILE, "height": TILE}, "affineTransform": {"scaleX": STEP, "shearX": 0, "translateX": x0, "shearY": 0, "scaleY": -STEP, "translateY": y1}, "crsCode": "EPSG:4326"}
    for k in range(5):
        try: a = ee.data.computePixels({"expression": img.rename("v"), "fileFormat": "NUMPY_NDARRAY", "grid": grid}); return name, x0, y1, a["v"]
        except Exception as e: err = e; time.sleep(4 * (k + 1))
    raise err

if __name__ == "__main__":
    out = sys.argv[1]; names = fc.aggregate_array("shapeName").getInfo(); ids = ee.List.sequence(1, len(names)); num = fc.toList(500).zip(ids).map(lambda p: ee.Feature(ee.List(p).get(0)).set("n", ee.List(p).get(1)))
    imgs = {f"w{m}": month(m) for m in range(6, 11)} | {"crop": crop.unmask(0).toUint8(), "district": ee.FeatureCollection(num).reduceToImage(["n"], ee.Reducer.first()).unmask(0).toUint8()}
    print(len(names), "districts; MOD09A1 pictures in July 2026:", ee.ImageCollection("MODIS/061/MOD09A1").filterDate("2026-07-01", "2026-08-01").size().getInfo())
    xs = [WEST + i * TILE * STEP for i in range(6)]; ys = [NORTH - i * TILE * STEP for i in range(7)]; t = time.time()
    jobs = [(k, v, x, y) for k, v in imgs.items() for x in xs for y in ys]; g = {k: np.zeros((4200, 3600), np.uint8) for k in imgs}
    with cf.ThreadPoolExecutor(8) as ex:
        for k, x, y, a in ex.map(lambda j: pull(*j), jobs):
            r, c = round((NORTH - y) / STEP), round((x - WEST) / STEP); g[k][r:r + TILE, c:c + TILE] = a
    print({k: int((v > 0).sum()) for k, v in g.items()}, round(time.time() - t), "s"); np.savez_compressed(out + "/grid.npz", **g); json.dump(names, open(HERE + "/data/districts.json", "w"), ensure_ascii=False)
