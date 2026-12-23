"""Radar flood signals and pre-flood lists per area, for one flood. The flood rule is the one fixed for Punjab
(../flood-first-look/extract_ee.py), read at 100 m."""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent / "flood-first-look"))
from extract_ee import ee, flooded, init  # noqa: E402,F401

SCALE = 100


def stack(region, base, flood, country):
    """All bands are amounts per pixel (km2 or people), so tiles can be added up."""
    f, seen = flooded(region, base, flood)
    land = f.mask()
    f0 = f.unmask(0)
    near = f0.focal_max(100, "circle", "meters")
    pop = ee.ImageCollection("WorldPop/GP/100m/pop").filter(ee.Filter.eq("country", country)).filter(ee.Filter.eq("year", 2020)).first().select("population").unmask(0)
    none = ee.ImageCollection([ee.Image(0).rename("RP100_depth").toFloat().updateMask(0)])  # the hazard map leaves out Hawaii
    haz = ee.ImageCollection("JRC/CEMS_GLOFAS/FloodHazard/v2_1").filterBounds(region).select(["RP100_depth"]).merge(none).mosaic().unmask(0).gt(0)
    m = ee.Image("MERIT/Hydro/v1_0_1")
    km2 = ee.Image.pixelArea().divide(1e6)
    cover = ee.ImageCollection("ESA/WorldCover/v200").first()
    slope = ee.Terrain.slope(ee.ImageCollection("COPERNICUS/DEM/GLO30").select("DEM").filterBounds(region).mosaic().setDefaultProjection("EPSG:4326", None, 30))
    return ee.Image.cat([
        f0.updateMask(land).unmask(0).multiply(km2).rename("flood"), land.unmask(0).multiply(km2).rename("land"), seen.unmask(0).multiply(km2).rename("seen"), km2.rename("all"),
        pop.rename("pop"), pop.multiply(near).rename("pop_flood"), haz.multiply(km2).rename("hazard"), pop.multiply(haz).rename("pop_hazard"),
        m.select("hnd").unmask(0).multiply(km2).rename("hand"), cover.eq(10).unmask(0).multiply(km2).rename("tree"), cover.eq(50).unmask(0).multiply(km2).rename("built"),
        slope.lt(5).unmask(0).multiply(km2).rename("flat"),
    ])


def run(areas, base, flood, country, workers=16, say=True):
    """areas: list of (id, ee.Geometry or geojson dict). Returns one row per area with summed bands."""
    def one(a):
        uid, geom = a
        geom = ee.Geometry(geom) if isinstance(geom, dict) else geom
        for k in range(6):
            try:
                r = stack(geom, base, flood, country).reduceRegion(ee.Reducer.sum(), geom, SCALE, maxPixels=1e9, tileScale=4 if k < 3 else 16).getInfo()
                return {"uid": uid, **r}
            except Exception as e:  # noqa: BLE001
                err = str(e)[:140]
                time.sleep(4 * (k + 1))
        if say:
            print("failed", uid, err, flush=True)
        return {"uid": uid, "failed": 1}

    with ThreadPoolExecutor(workers) as ex:
        return pd.DataFrame(ex.map(one, areas))


def shares(d):
    d = d.groupby("uid").sum(numeric_only=True).reset_index()
    d["flood_share"], d["flood_people"], d["seen_share"] = d.flood / d.land, d.pop_flood / d["pop"], d.seen / d["all"]
    for b in ("hazard", "tree", "built", "flat"):
        d[f"{b}_share"] = d[b] / d["all"]
    d["hand_m"], d["hazard_people"] = d.hand / d["all"], d.pop_hazard / d["pop"]
    return d
