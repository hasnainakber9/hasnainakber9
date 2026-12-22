"""How early? The same flooded-land share, using only images up to each date. python3 extract_dates.py -> data/by_date_7.csv"""
import json
import time
from concurrent.futures import ThreadPoolExecutor

import geopandas as gpd
import pandas as pd
from extract_ee import EVENTS, SCALE, ee, flooded, init

DATES = ["2025-08-30", "2025-09-03", "2025-09-07", "2025-09-10", "2025-09-15", "2025-09-21"]


def main():
    g = gpd.read_file("data/councils.geojson")
    g = g[g["round"] == 7].reset_index(drop=True)
    ev = EVENTS[7]

    def one(job):
        i, date = job
        geom = ee.Geometry(json.loads(gpd.GeoSeries([g.geometry[i].simplify(0.001)]).to_json())["features"][0]["geometry"])
        for k in range(5):
            try:
                f, seen = flooded(geom, ev["base"], ev["flood"], until=date)
                r = f.rename("flood_share").addBands(seen.unmask(0).rename("seen_share")).reduceRegion(ee.Reducer.mean(), geom, SCALE, maxPixels=1e9, tileScale=4).getInfo()
                return {"uid": g.uid[i], "until": date, **r}
            except Exception as e:  # noqa: BLE001
                err = str(e)[:120]
                time.sleep(4 * (k + 1))
        print("failed", g.council[i], date, err)
        return {"uid": g.uid[i], "until": date}

    with ThreadPoolExecutor(12) as ex:
        rows = list(ex.map(one, [(i, d) for d in DATES for i in range(len(g))]))
    pd.DataFrame(rows).to_csv("data/by_date_7.csv", index=False)
    print(len(rows), "rows")


if __name__ == "__main__":
    init()
    main()
