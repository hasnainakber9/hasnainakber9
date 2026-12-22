"""Heat, greenness and neighbourhood wealth in Pakistan's large cities: Earth Engine extraction.

Unit of analysis: the cells of Meta's Relative Wealth Index (RWI), which are Bing-map tiles at zoom 14
(about 2.4 km at the equator, about 2.1 km wide at 25-34 N). For every RWI cell inside a city box this
script takes, from Earth Engine:

  lst_day, lst_night   MODIS Aqua MYD11A2 land-surface temperature (deg C), mean of April-June 2021-2025
                       (the pre-monsoon hot season), day pass about 13:30 and night pass about 01:30 local time
  lst_day_ms, lst_night_ms   the same for May-September (hot season including the monsoon)
  lst_landsat          Landsat 8/9 Collection 2 surface temperature (deg C), cloud-masked median, April-June 2021-2025
  ndvi                 MODIS Aqua MYD13Q1 NDVI, mean of April-September 2021-2025
  built, tree, crop, bare   share of the cell in each ESA WorldCover 2021 class
  pop                  WorldPop 2020 residents (sum of 100 m cells)
  elev                 SRTM elevation (m)
  dist_water_km        mean distance to the nearest water pixel (JRC Global Surface Water, occurrence >= 50%)

Run:  python3 extract_ee.py        (needs EE_SERVICE_ACCOUNT_KEY and EE_PROJECT)
Output: data/cells.csv
"""
import math
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
import ee_auth  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
Z = 14

# City boxes (west, south, east, north). Wide on purpose: cells are filtered to urban ones in analysis.py.
CITIES = {
    "Karachi": (66.85, 24.75, 67.45, 25.15),
    "Lahore": (74.10, 31.30, 74.50, 31.75),   # east edge kept west of the Indian border
    "Faisalabad": (72.95, 31.30, 73.25, 31.55),
    "Rawalpindi-Islamabad": (72.90, 33.50, 73.25, 33.78),
    "Peshawar": (71.42, 33.92, 71.68, 34.10),
    "Multan": (71.38, 30.10, 71.60, 30.30),
    "Gujranwala": (74.10, 32.08, 74.28, 32.25),
    "Hyderabad": (68.30, 25.32, 68.45, 25.47),
    "Quetta": (66.90, 30.12, 67.10, 30.30),
}


def tile_xy(lat, lon, z=Z):
    n = 2 ** z
    x = int((lon + 180.0) / 360.0 * n)
    y = int((1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n)
    return x, y


def tile_bounds(x, y, z=Z):
    n = 2 ** z
    w = x / n * 360.0 - 180.0
    e = (x + 1) / n * 360.0 - 180.0
    nlat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))
    slat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y + 1) / n))))
    return w, slat, e, nlat


def load_cells():
    d = pd.read_csv(os.path.join(HERE, "data", "ind_pak_rwi.csv"))
    # The India-and-Pakistan file lists some border cells twice (346 rows); average them.
    d = d.groupby(["latitude", "longitude"], as_index=False)[["rwi", "error"]].mean()
    rows = []
    for city, (w, s, e, n) in CITIES.items():
        c = d[(d.longitude >= w) & (d.longitude <= e) & (d.latitude >= s) & (d.latitude <= n)].copy()
        c["city"] = city
        rows.append(c)
    c = pd.concat(rows, ignore_index=True)
    xy = [tile_xy(a, b) for a, b in zip(c.latitude, c.longitude)]
    c["tx"] = [t[0] for t in xy]
    c["ty"] = [t[1] for t in xy]
    c["cell"] = c.tx.astype(str) + "_" + c.ty.astype(str)
    # Check that the published points are tile centres (so the tile polygon is the right footprint).
    b = [tile_bounds(x, y) for x, y in zip(c.tx, c.ty)]
    c["w"], c["s"], c["e"], c["n"] = zip(*b)
    off = (((c.w + c.e) / 2 - c.longitude).abs().max(), ((c.s + c.n) / 2 - c.latitude).abs().max())
    print(f"cells: {len(c)}; largest offset between RWI point and tile centre (deg): lon {off[0]:.5f}, lat {off[1]:.5f}")
    assert c.cell.is_unique
    return c


def main():
    ee = ee_auth.init()
    cells = load_cells()

    def hot(col, m0, m1):
        return (ee.ImageCollection(col).filter(ee.Filter.calendarRange(2021, 2025, "year"))
                .filter(ee.Filter.calendarRange(m0, m1, "month")))

    def lst(band, m0, m1):
        return hot("MODIS/061/MYD11A2", m0, m1).select(band).mean().multiply(0.02).subtract(273.15)

    def landsat():
        def prep(img):
            qa = img.select("QA_PIXEL")
            clear = qa.bitwiseAnd(1 << 3).eq(0).And(qa.bitwiseAnd(1 << 4).eq(0)).And(qa.bitwiseAnd(1 << 1).eq(0))
            return img.select("ST_B10").multiply(0.00341802).add(149.0).subtract(273.15).updateMask(clear)
        col = hot("LANDSAT/LC08/C02/T1_L2", 4, 6).merge(hot("LANDSAT/LC09/C02/T1_L2", 4, 6))
        return col.map(prep).median()

    wc = ee.ImageCollection("ESA/WorldCover/v200").first()
    water = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").unmask(0).gte(50)
    dist = water.fastDistanceTransform(1024).sqrt().multiply(ee.Image.pixelArea().sqrt()).divide(1000)
    pop = ee.ImageCollection("WorldPop/GP/100m/pop").filter(ee.Filter.eq("country", "PAK")) \
        .filter(ee.Filter.eq("year", 2020)).mosaic()

    means = ee.Image.cat([
        lst("LST_Day_1km", 4, 6).rename("lst_day"), lst("LST_Night_1km", 4, 6).rename("lst_night"),
        lst("LST_Day_1km", 5, 9).rename("lst_day_ms"), lst("LST_Night_1km", 5, 9).rename("lst_night_ms"),
        hot("MODIS/061/MYD13Q1", 4, 9).select("NDVI").mean().multiply(0.0001).rename("ndvi"),
        ee.Image("USGS/SRTMGL1_003").rename("elev"),
    ])
    fine = ee.Image.cat([
        landsat().rename("lst_landsat"),
        wc.eq(50).rename("built"), wc.eq(10).rename("tree"), wc.eq(40).rename("crop"), wc.eq(60).rename("bare"),
        dist.rename("dist_water_km"),
    ])

    out = []
    step = 150
    for i in range(0, len(cells), step):
        chunk = cells.iloc[i:i + step]
        fc = ee.FeatureCollection([
            ee.Feature(ee.Geometry.Rectangle([r.w, r.s, r.e, r.n], None, False), {"cell": r.cell})
            for r in chunk.itertuples()])
        a = means.reduceRegions(fc, ee.Reducer.mean(), 250, tileScale=4)
        a = fine.reduceRegions(a, ee.Reducer.mean(), 60, tileScale=4)
        a = pop.rename("pop").reduceRegions(a, ee.Reducer.sum().setOutputs(["pop"]), 100, tileScale=4)
        feats = a.getInfo()["features"]
        out += [f["properties"] for f in feats]
        print(f"  {i + len(chunk)}/{len(cells)}", flush=True)

    res = pd.DataFrame(out)
    df = cells.merge(res, on="cell", how="left")
    df["area_km2"] = [
        (math.radians(e - w) * 6371.0088 ** 2 * (math.sin(math.radians(n)) - math.sin(math.radians(s))))
        for w, s, e, n in zip(df.w, df.s, df.e, df.n)]
    df["pop_density"] = df["pop"] / df.area_km2
    cols = ["city", "cell", "latitude", "longitude", "rwi", "error", "area_km2", "pop", "pop_density",
            "lst_day", "lst_night", "lst_day_ms", "lst_night_ms", "lst_landsat", "ndvi",
            "built", "tree", "crop", "bare", "elev", "dist_water_km"]
    df[cols].to_csv(os.path.join(HERE, "data", "cells.csv"), index=False)
    print(df[cols].describe().T[["count", "mean", "min", "max"]])


if __name__ == "__main__":
    main()
