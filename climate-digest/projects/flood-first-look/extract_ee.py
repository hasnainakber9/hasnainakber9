"""Flood signals per union council from Earth Engine. Needs EE_PROJECT and EE_SERVICE_ACCOUNT_KEY in the environment.

python3 extract_ee.py 7   # Punjab 2025 -> data/signals_7.csv
python3 extract_ee.py 6   # Balochistan and Khyber Pakhtunkhwa 2024 -> data/signals_6.csv
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import pandas as pd

sys.path.insert(0, str(Path(__file__).parents[2] / "tools"))
from ee_auth import init  # noqa: E402

import ee  # noqa: E402

EVENTS = {7: dict(base=("2025-06-01", "2025-08-16"), flood=("2025-08-25", "2025-09-21")), 6: dict(base=("2024-04-01", "2024-06-21"), flood=("2024-07-01", "2024-09-01"))}
SCALE = 30


def flooded(region, base, flood, until=None, drop=3, vh_max=-20, vv_max=-15):
    """1 where any image in the flood window shows new open water, against the same flight path before the flood."""
    s1 = ee.ImageCollection("COPERNICUS/S1_GRD").filterBounds(region).filter(ee.Filter.eq("instrumentMode", "IW")).filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH")).select(["VV", "VH"])
    before, during = s1.filterDate(*base), s1.filterDate(flood[0], until or flood[1])
    orbits = during.aggregate_array("relativeOrbitNumber_start").distinct()

    def one(orbit):
        f = ee.Filter.eq("relativeOrbitNumber_start", orbit)
        ref = before.filter(f).median().focal_median(50, "circle", "meters")

        def test(img):
            x = img.focal_median(50, "circle", "meters")
            d = ref.subtract(x)
            vh = d.select("VH").gte(drop).And(x.select("VH").lt(vh_max))
            vv = d.select("VV").gte(drop).And(x.select("VV").lt(vv_max))
            return vh.Or(vv).rename("flood").toByte().copyProperties(img, ["system:time_start"])

        return ee.Algorithms.If(before.filter(f).size().gt(1), during.filter(f).map(test).max(), ee.Image(0).rename("flood").toByte().updateMask(0))

    none = ee.Image(0).rename("flood").toByte().updateMask(0)  # so that a place without any pass counts as unseen
    img = ee.ImageCollection(orbits.map(one)).merge(ee.ImageCollection([none])).max()
    water = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("occurrence").unmask(0).gt(25)
    slope = ee.Terrain.slope(ee.ImageCollection("COPERNICUS/DEM/GLO30").select("DEM").filterBounds(region).mosaic().setDefaultProjection("EPSG:4326", None, 30))
    return img.updateMask(water.Not()).updateMask(slope.lt(5)), img.mask()


def stack(region, ev, until=None):
    f, seen = flooded(region, ev["base"], ev["flood"], until)
    land = f.mask().rename("land")
    f0 = f.unmask(0).rename("flood")
    near = f0.focal_max(60, "circle", "meters")
    bld = ee.ImageCollection("GOOGLE/Research/open-buildings-temporal/v1").filterBounds(region).filterDate("2023-01-01", "2024-01-01").select("building_fractional_count").mosaic().unmask(0)
    # fractional counts are per 0.5 m-based 4 m pixel; use their local mean as a density, only ratios are taken later
    pop = ee.ImageCollection("WorldPop/GP/100m/pop_age_sex_cons_unadj").filter(ee.Filter.eq("country", "PAK")).first().select("population").unmask(0)
    haz = ee.ImageCollection("JRC/CEMS_GLOFAS/FloodHazard/v2_1").filterBounds(region).mosaic().select("RP100_depth").unmask(0).gt(0)
    hand = ee.Image("MERIT/Hydro/v1_0_1").select("hnd")
    big = ee.Image("MERIT/Hydro/v1_0_1").select("upa").gt(50000)
    dist = big.unmask(0).fastDistanceTransform(1024).sqrt().multiply(ee.Image.pixelArea().sqrt()).divide(1000)
    return ee.Image.cat([
        f0.updateMask(land).rename("flood_share"), land.unmask(0).rename("land_share"), seen.unmask(0).rename("seen_share"),
        bld.rename("bld"), bld.multiply(near).rename("bld_flood"), pop.rename("pop"), pop.multiply(near).rename("pop_flood"),
        haz.rename("hazard_share"), hand.rename("hand_m"), dist.rename("river_km"),
    ])


def run(rnd):
    g = gpd.read_file("data/councils.geojson")
    g = g[g["round"] == rnd].reset_index(drop=True)
    ev = EVENTS[rnd]

    def one(i):
        r = g.iloc[i]
        geom = ee.Geometry(json.loads(gpd.GeoSeries([r.geometry.simplify(0.001)]).to_json())["features"][0]["geometry"])
        for k in range(5):
            try:
                out = stack(geom, ev).reduceRegion(ee.Reducer.mean(), geom, SCALE, maxPixels=1e9, tileScale=8).getInfo()
                return {"uid": r.uid, **out}
            except Exception as e:  # noqa: BLE001
                err = str(e)[:160]
                time.sleep(4 * (k + 1))
        print("failed", r.council, err)
        return {"uid": r.uid}

    with ThreadPoolExecutor(8) as ex:
        rows = list(ex.map(one, range(len(g))))
    d = pd.DataFrame(rows)
    d["flood_buildings"], d["flood_people"] = d.bld_flood / d.bld, d.pop_flood / d["pop"]
    d.to_csv(f"data/signals_{rnd}.csv", index=False)
    print(rnd, len(d), "councils;", d.flood_share.notna().sum(), "with a flood signal")
    print(d[["seen_share", "hazard_share", "hand_m", "river_km"]].describe().round(3).to_string())


if __name__ == "__main__":
    init()
    run(int(sys.argv[1]))
