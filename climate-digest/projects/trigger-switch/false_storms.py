"""Where in the world does CHIRPS version 3 show heavy rain that nobody else sees, and since when not any more?

Every month 1981 to now, one point every 0.25 degree between 50 N and 50 S. A point counts when version 3 has a month
at least 50 mm above BOTH version 2 and ERA5-Land and more than 4 times BOTH (each taken as at least 5 mm). The same
test the other way round (version 2 against the other two) is the control. Same rule as in ../chirps-switch.
"""
import concurrent.futures as cf
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../tools"))
import ee_auth  # noqa: E402

ee = ee_auth.init()
RAW = os.environ.get("TRIGGER_RAW", os.path.join(HERE, "raw"))
GRID = {"dimensions": {"width": 1440, "height": 400}, "crsCode": "EPSG:4326",
        "affineTransform": {"scaleX": .25, "shearX": 0, "translateX": -180, "shearY": 0, "scaleY": -.25, "translateY": 50}}


def year(y, last=12):
    bands = []
    for m in range(1, last + 1):
        a = ee.Date.fromYMD(y, m, 1)
        b = a.advance(1, "month")
        v3 = ee.ImageCollection("UCSB-CHC/CHIRPS/V3/PENTAD").filterDate(a, b).sum()
        v2 = ee.ImageCollection("UCSB-CHG/CHIRPS/PENTAD").filterDate(a, b).sum()
        e5 = ee.ImageCollection("ECMWF/ERA5_LAND/MONTHLY_AGGR").filterDate(a, b).select(["total_precipitation_sum"]).sum().multiply(1000)
        o = v2.max(e5).max(5)
        bands.append(v3.subtract(o).gt(50).And(v3.gt(o.multiply(4))).rename(f"a{m:02d}"))
        o = v3.max(e5).max(5)
        bands.append(v2.subtract(o).gt(50).And(v2.gt(o.multiply(4))).rename(f"b{m:02d}"))
    r = ee.data.computePixels({"expression": ee.Image.cat(bands).unmask(0).toByte(), "fileFormat": "NUMPY_NDARRAY", "grid": GRID})
    a = np.zeros((12, 400, 1440), bool)
    c = np.zeros((12, 400, 1440), bool)
    for m in range(1, last + 1):
        a[m - 1], c[m - 1] = r[f"a{m:02d}"] > 0, r[f"b{m:02d}"] > 0
    return y, a, c


if __name__ == "__main__":
    ys = list(range(1981, 2027))
    with cf.ThreadPoolExecutor(8) as ex:
        res = sorted(ex.map(lambda y: year(y, 11 if y == 2026 else 12), ys), key=lambda t: t[0])
    v3 = np.concatenate([r[1] for r in res])
    v2 = np.concatenate([r[2] for r in res])
    adm0 = ee.FeatureCollection("WM/geoLab/geoBoundaries/600/ADM0")
    codes = sorted(set(adm0.aggregate_array("shapeGroup").getInfo()))
    num = ee.Dictionary({c: i + 1 for i, c in enumerate(codes)})
    img = ee.Image(0).toInt16().paint(adm0.map(lambda f: f.set("n", num.get(f.get("shapeGroup")))), "n")
    land = ee.data.computePixels({"expression": img.rename("n"), "fileFormat": "NUMPY_NDARRAY", "grid": GRID})["n"]
    np.savez_compressed(os.path.join(RAW, "_storms.npz"), v3=np.packbits(v3), v2=np.packbits(v2), shape=np.array(v3.shape), land=land, codes=np.array(codes))
    print("months", v3.shape[0], "| v3-only points", int(v3.sum()), "| v2-only points", int(v2.sum()))
