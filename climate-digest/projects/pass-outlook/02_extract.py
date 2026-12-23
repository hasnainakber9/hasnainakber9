"""Step 2. Pull the daily series from Earth Engine and the ENSO indices from NOAA.

  python3 02_extract.py strips     # data/snow_daily_strips.csv  Terra + Aqua daily snow in each road strip, 15 Feb - 15 Oct, 2001-2026
  python3 02_extract.py circles    # data/snow_daily_circles.csv Aqua daily snow within 25 km of each top, 1 Oct - 15 Apr, winters 2003-2027
  python3 02_extract.py era5       # data/era5land_daily.csv     ERA5-Land snowfall, snow water, 2 m temperature within 10 km of each stretch
  python3 02_extract.py enso       # data/enso.csv               ONI and RONI (NOAA CPC)
  python3 02_extract.py update     # only the current winter of circles + era5, then enso (used by 06_outlook.py)

MODIS (MOD10A1 / MYD10A1 v6.1, 500 m): for each day and area, the pixel-weighted sums of
  valid = pixels with an NDSI snow value (0-100; cloud, night, water and fill are masked),
  s10   = pixels with NDSI_Snow_Cover >= 10 (any snow seen),
  s40   = pixels with NDSI_Snow_Cover >= 40 (mostly snow).
ERA5-Land (ECMWF/ERA5_LAND/DAILY_AGGR, about 9 km): area means of snowfall_sum (m of water per day),
snow_depth_water_equivalent (m) and temperature_2m (K).
"""
import io, json, os, sys, time, warnings
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, requests
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
D = os.path.join(HERE, "data")
_ee = None


def EE():
    global _ee
    if _ee is None:
        import ee_auth
        _ee = ee_auth.init()
    return _ee


def regions(kind):
    ee = EE()
    gj = json.load(open(os.path.join(D, "roads.geojson")))
    return ee.FeatureCollection([ee.Feature(ee.Geometry(f["geometry"]), {"road": f["properties"]["road"]})
                                 for f in gj["features"] if f["properties"]["kind"] == kind])


def retry(fn, n=7):
    for k in range(n):
        try:
            return fn()
        except Exception as e:                                   # EE quota / time-outs: wait and try again
            if k == n - 1:
                raise
            time.sleep(8 * (k + 1))


def modis_daily(coll, fc, start, end):
    """Daily pixel-weighted sums of valid / s10 / s40 for each region between start and end (end exclusive)."""
    ee = EE()
    ic = ee.ImageCollection(coll).filterDate(start, end).select("NDSI_Snow_Cover")

    def per(img):
        v = img.lte(100).unmask(0)
        b = ee.Image.cat([v.rename("valid"), img.gte(10).And(img.lte(100)).unmask(0).rename("s10"),
                          img.gte(40).And(img.lte(100)).unmask(0).rename("s40")])
        r = b.reduceRegions(fc, ee.Reducer.sum(), 463.3127165279165)
        return r.map(lambda f: ee.Feature(None, {"road": f.get("road"), "date": img.date().format("YYYY-MM-dd"),
                                                 "valid": f.get("valid"), "s10": f.get("s10"), "s40": f.get("s40")}))
    out = retry(lambda: ic.map(per).flatten().getInfo())
    return [f["properties"] for f in out["features"]]


def pull_strips(years=range(2001, 2027)):
    fc = regions("strip")
    jobs = [("terra", "MODIS/061/MOD10A1", y) for y in years] + [("aqua", "MODIS/061/MYD10A1", y) for y in years if y >= 2003]

    def one(j):
        sat, coll, y = j
        rows = modis_daily(coll, fc, f"{y}-02-15", f"{y}-10-16")
        print("strips", sat, y, len(rows), flush=True)
        return [dict(r, sat=sat) for r in rows]
    with ThreadPoolExecutor(6) as ex:
        rows = [r for chunk in ex.map(one, jobs) for r in chunk]
    df = pd.DataFrame(rows).sort_values(["road", "sat", "date"])
    df = df[df.valid > 0]                                          # days with no clear pixel carry no information
    df[["valid", "s10", "s40"]] = df[["valid", "s10", "s40"]].round(2)
    df[["date", "road", "sat", "valid", "s10", "s40"]].to_csv(os.path.join(D, "snow_daily_strips.csv"), index=False)


def pull_circles(winters=None, fn="snow_daily_circles.csv"):
    ee = EE()
    fc = regions("circle25")
    last = pd.Timestamp(retry(lambda: ee.Date(ee.ImageCollection("MODIS/061/MYD10A1").filterDate("2026-09-01", "2100-01-01")
                                              .aggregate_max("system:time_start")).format("YYYY-MM-dd").getInfo()))
    wy_now = last.year + (1 if last.month >= 10 else 0)
    winters = list(winters or range(2003, wy_now + 1))

    def one(wy):
        rows = modis_daily("MODIS/061/MYD10A1", fc, f"{wy-1}-10-01", f"{wy}-04-16")
        print("circles", wy, len(rows), flush=True)
        return [dict(r, winter=wy) for r in rows]
    with ThreadPoolExecutor(6) as ex:
        rows = [r for chunk in ex.map(one, winters) for r in chunk]
    df = pd.DataFrame(rows)
    df[["valid", "s10", "s40"]] = df[["valid", "s10", "s40"]].round(1)
    df = df[["date", "winter", "road", "valid", "s10", "s40"]]
    path = os.path.join(D, fn)
    if os.path.exists(path) and len(winters) < 5:                 # update mode: replace only these winters
        old = pd.read_csv(path)
        df = pd.concat([old[~old.winter.isin(winters)], df])
    df.sort_values(["road", "date"]).to_csv(path, index=False)
    return last


def pull_era5(winters=None, fn="era5land_daily.csv"):
    ee = EE()
    fc = regions("near10")
    ic0 = ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR").select(["snowfall_sum", "snow_depth_water_equivalent", "temperature_2m"])
    last = pd.Timestamp(retry(lambda: ee.Date(ic0.filterDate("2026-09-01", "2100-01-01").aggregate_max("system:time_start")).format("YYYY-MM-dd").getInfo()))
    wy_now = last.year + (1 if last.month >= 10 else 0)
    winters = list(winters or range(2001, wy_now + 1))

    def one(wy):                                                    # 1 Oct of the year before to 30 Sep
        def per(img):
            r = img.reduceRegions(fc, ee.Reducer.mean(), 11132)
            return r.map(lambda f: ee.Feature(None, {"road": f.get("road"), "date": img.date().format("YYYY-MM-dd"),
                                                     "sf": f.get("snowfall_sum"), "swe": f.get("snow_depth_water_equivalent"),
                                                     "t2m": f.get("temperature_2m")}))
        rows = []
        for a, b in ((f"{wy-1}-10-01", f"{wy}-02-01"), (f"{wy}-02-01", f"{wy}-06-01"), (f"{wy}-06-01", f"{wy}-10-01")):
            out = retry(lambda: ic0.filterDate(a, b).map(per).flatten().getInfo())
            rows += [dict(f["properties"], winter=wy) for f in out["features"]]
        print("era5", wy, len(rows), flush=True)
        return rows
    with ThreadPoolExecutor(6) as ex:
        rows = [r for chunk in ex.map(one, winters) for r in chunk]
    df = pd.DataFrame(rows)
    df["sf_mm"] = (df.sf * 1000).round(3); df["swe_mm"] = (df.swe * 1000).round(1); df["t2m_c"] = (df.t2m - 273.15).round(2)
    df = df[["date", "winter", "road", "sf_mm", "swe_mm", "t2m_c"]]
    path = os.path.join(D, fn)
    if os.path.exists(path) and len(winters) < 5:
        old = pd.read_csv(path)
        df = pd.concat([old[~old.winter.isin(winters)], df])
    df.sort_values(["road", "date"]).to_csv(path, index=False)
    return last


def pull_enso():
    get = lambda u: requests.get(u, timeout=90).text
    oni = pd.read_csv(io.StringIO(get("https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt")), sep=r"\s+")
    oni.columns = ["season", "year", "total", "oni"]
    roni = pd.read_csv(io.StringIO(get("https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt")), sep=r"\s+")
    roni.columns = ["season", "year", "roni"]
    e = oni[["season", "year", "oni"]].merge(roni, on=["season", "year"], how="left")
    e = e[e.year >= 1999]
    e.to_csv(os.path.join(D, "enso.csv"), index=False)
    print("enso: latest", e.iloc[-1].to_dict(), flush=True)


if __name__ == "__main__":
    for w in (sys.argv[1:] or ["strips", "circles", "era5", "enso"]):
        if w == "update":
            now = pd.Timestamp.now("UTC").tz_localize(None)
            wy = now.year + (1 if now.month >= 10 else 0)
            print("latest Aqua day:", pull_circles([wy]).date(), "| latest ERA5-Land day:", pull_era5([wy]).date())
            pull_enso()
        else:
            {"strips": pull_strips, "circles": pull_circles, "era5": pull_era5, "enso": pull_enso}[w]()
