"""Does the result depend on the radar thresholds? python3 extract_sensitivity.py -> data/sensitivity_7.csv"""
import json
import time
from concurrent.futures import ThreadPoolExecutor

import geopandas as gpd
import pandas as pd
from extract_ee import EVENTS, SCALE, ee, flooded, init

SETTINGS = {"stricter (4 dB, -22/-17)": dict(drop=4, vh_max=-22, vv_max=-17), "looser (2 dB, -18/-13)": dict(drop=2, vh_max=-18, vv_max=-13),
            "bigger change only (5 dB)": dict(drop=5), "VV only": dict(vh_max=-99)}


def main():
    g = gpd.read_file("data/councils.geojson")
    g = g[g["round"] == 7].reset_index(drop=True)
    ev = EVENTS[7]

    def one(job):
        i, name = job
        geom = ee.Geometry(json.loads(gpd.GeoSeries([g.geometry[i].simplify(0.001)]).to_json())["features"][0]["geometry"])
        for k in range(5):
            try:
                f, _ = flooded(geom, ev["base"], ev["flood"], **SETTINGS[name])
                return {"uid": g.uid[i], "setting": name, **f.rename("flood_share").reduceRegion(ee.Reducer.mean(), geom, SCALE, maxPixels=1e9, tileScale=4).getInfo()}
            except Exception as e:  # noqa: BLE001
                err = str(e)[:120]
                time.sleep(4 * (k + 1))
        print("failed", g.council[i], name, err)
        return {"uid": g.uid[i], "setting": name}

    with ThreadPoolExecutor(12) as ex:
        rows = list(ex.map(one, [(i, n) for n in SETTINGS for i in range(len(g))]))
    pd.DataFrame(rows).to_csv("data/sensitivity_7.csv", index=False)
    print(len(rows), "rows")


if __name__ == "__main__":
    init()
    main()
