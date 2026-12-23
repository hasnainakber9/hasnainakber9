"""Archived GFS forecasts of night minimum temperature at the stations, from Earth Engine (NOAA/GFS0P25).

Run used: 00:00 UTC (05:00 in Pakistan), which reaches users by late morning. For each run the forecast for the
coming nights is the lowest of the values at 21:00, 00:00 and 03:00 UTC (02:00, 05:00 and 08:00 in Pakistan).
lead 1 = tonight, 2 = tomorrow night, 3, 5 = nights after that.
Springs (1 Feb - 30 Apr) 2018-2025. Output: data/gfs_nights.csv
"""
import os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import ee_auth
ee = ee_auth.init()
# Coordinates and elevations from NOAA's station history file (the values inside some records are wrong for Gupis).
ST = {"Gupis": (36.167, 73.4, 2156), "Chitral": (35.85, 71.833, 1500), "Drosh": (35.567, 71.783, 1465), "Gilgit": (35.919, 74.334, 1457),
      "Skardu": (35.336, 75.536, 2317), "Bunji": (35.667, 74.633, 1470), "Astore": (35.367, 74.9, 2168)}
LEADS = {1: [21, 24, 27], 2: [45, 48, 51], 3: [69, 72, 75], 5: [117, 120, 123]}
fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([v[1], v[0]]), {"station": k}) for k, v in ST.items()])
col = ee.ImageCollection("NOAA/GFS0P25").select(["temperature_2m_above_ground", "total_cloud_cover_entire_atmosphere"], ["t", "cloud"])
hours = sum(LEADS.values(), [])
rows = []
for y in range(2018, 2026):
    for m in (2, 3, 4):
        s = ee.Date.fromYMD(y, m, 1)
        c = (col.filterDate(s, s.advance(1, "month")).filter(ee.Filter.inList("forecast_hours", hours))
             .filter(ee.Filter.calendarRange(0, 0, "hour")))
        def f(im):
            return im.reduceRegions(fc, ee.Reducer.first().forEach(["t", "cloud"]), 1000).map(
                lambda x: ee.Feature(None, {"station": x.get("station"), "t": x.get("t"), "cloud": x.get("cloud"),
                                            "init": im.get("creation_time"), "fh": im.get("forecast_hours")}))
        r = [x["properties"] for x in c.map(f).flatten().toList(20000).getInfo()]
        rows += r
        print(y, m, len(r), flush=True)
d = pd.DataFrame(rows)
d["init"] = pd.to_datetime(d.init, unit="ms")
d = d[d.init.dt.hour == 0]
inv = {h: k for k, hs in LEADS.items() for h in hs}
d["lead"] = d.fh.map(inv)
g = d.groupby(["station", "init", "lead"]).agg(tmin_f=("t", "min"), n=("t", "count"), cloud=("cloud", "mean")).reset_index()
g = g[g.n == 3]
g["night"] = g.init.dt.normalize() + pd.to_timedelta(g.lead, unit="D")
g.drop(columns=["n"]).round(3).to_csv(os.path.join(HERE, "data", "gfs_nights.csv"), index=False)
print(g.groupby(["lead", g.init.dt.year]).size().unstack())
