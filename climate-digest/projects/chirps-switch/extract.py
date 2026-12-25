"""CHIRPS v2 stops after December 2026. What changes in Pakistan's district rainfall history if you switch to v3?

Set before any result was seen (25 Dec 2026):
- Seasons: monsoon = June to September of year y; winter = November (y-1) to March of year y.
- Areas: the 126 districts of geoBoundaries ADM2 for Pakistan, area mean, 0.05 degree grid.
- Dry season = among the driest fifth of all seasons in that version (monsoon: 9 of the 45 in 1981-2025).
- Tests: (1) mean difference v3 / v2 in 1991-2020; (2) correlation between versions after removing nothing;
  (3) share of v2's dry seasons that are also dry in v3; (4) the splice error: feed v3 into v2's 1991-2020 normals
  and count how many dry seasons a trigger set on v2 still catches; (5) an outside check, wheat yields in
  rain-fed districts, to see which version's winter rain explains them better.
"""
import sys, os, json, concurrent.futures as cf
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../tools"))
import ee_auth
ee = ee_auth.init()
V = {"v2": "UCSB-CHG/CHIRPS/PENTAD", "v3": "UCSB-CHC/CHIRPS/V3/PENTAD"}
PAK = ee.FeatureCollection("WM/geoLab/geoBoundaries/600/ADM2").filter(ee.Filter.eq("shapeGroup", "PAK"))
WIN = {"monsoon": lambda y: (f"{y}-06-01", f"{y}-10-01"), "winter": lambda y: (f"{y-1}-11-01", f"{y}-04-01")}

def pull(ver, season, years):
    ic = ee.ImageCollection(V[ver]).select("precipitation")
    img = ee.Image.cat([ic.filterDate(*WIN[season](y)).sum().rename(f"y{y}") for y in years])
    fc = img.reduceRegions(PAK, ee.Reducer.mean(), 5566).map(lambda f: f.setGeometry(None))
    rows = []
    for f in fc.getInfo()["features"]:
        p = f["properties"]
        for y in years:
            rows.append((p["shapeName"], p["shapeID"], season, ver, y, p.get(f"y{y}")))
    return rows

if __name__ == "__main__":
    jobs = []
    for ver in V:
        for season, first in (("monsoon", 1981), ("winter", 1982)):
            ys = list(range(first, 2027))
            jobs += [(ver, season, ys[i:i + 12]) for i in range(0, len(ys), 12)]
    with cf.ThreadPoolExecutor(8) as ex:
        rows = [r for part in ex.map(lambda a: pull(*a), jobs) for r in part]
    df = pd.DataFrame(rows, columns=["district", "id", "season", "version", "year", "mm"])
    df.to_csv(os.path.join(HERE, "data/district_season_rain.csv.gz"), index=False, float_format="%.2f")
    print(df.groupby(["season", "version"]).mm.agg(["count", "mean", "min", "max"]).round(1), df.district.nunique(), df.mm.isna().sum())
