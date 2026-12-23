"""Night minimum air temperature at seven stations in Gilgit-Baltistan and Chitral, from NOAA hourly observations.

Source: NOAA Integrated Surface Database (ISD), public domain, read from NOAA's open-data bucket on AWS.
Night of date D (Pakistan time) = 18:00 UTC on D-1 to 04:00 UTC on D, i.e. 23:00 to 09:00 local.
A night counts only if at least one reading falls between 21:00 and 03:00 UTC (02:00 to 08:00 local),
because that is when the minimum normally occurs.
Output: data/station_nights.csv
"""
import gzip, os
import pandas as pd, requests
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw")
os.makedirs(RAW, exist_ok=True)
ST = {"Gupis": ["415040"], "Chitral": ["415205", "415060"], "Drosh": ["415150"], "Gilgit": ["415160"],
      "Skardu": ["415170"], "Bunji": ["415180"], "Astore": ["415200"]}
rows, meta = [], {}
for name, ids in ST.items():
    for sid in ids:
        for y in range(2015, 2026):
            f = os.path.join(RAW, f"{sid}_{y}.gz")
            if not os.path.exists(f):
                r = requests.get(f"https://noaa-isd-pds.s3.amazonaws.com/data/{y}/{sid}-99999-{y}.gz", timeout=120)
                if r.status_code != 200:
                    continue
                open(f, "wb").write(r.content)
            for line in gzip.open(f, "rt", errors="ignore"):
                # Fixed-width ISD record: date-time 15-27, latitude 28-34, longitude 34-41, elevation 46-51, air temperature 87-93
                v, qc = line[87:92], line[92]
                if v == "+9999" or qc in "2367":      # missing, or flagged suspect/erroneous
                    continue
                rows.append((name, line[15:27], int(v) / 10))
                meta[name] = (int(line[28:34]) / 1000, int(line[34:41]) / 1000, int(line[46:51]))
a = pd.DataFrame(rows, columns=["station", "utc", "t"])
a["utc"] = pd.to_datetime(a.utc, format="%Y%m%d%H%M")
a = a.drop_duplicates(["station", "utc"])
h = a.utc.dt.hour
a["night"] = (a.utc + pd.Timedelta(hours=6)).dt.normalize()
n = a[(h >= 18) | (h <= 4)].copy()
n["key"] = (n.utc.dt.hour >= 21) | (n.utc.dt.hour <= 3)
g = n.groupby(["station", "night"]).agg(tmin=("t", "min"), n=("t", "size"), key=("key", "sum")).reset_index()
g = g[g.key >= 1]
g.to_csv(os.path.join(HERE, "data", "station_nights.csv"), index=False)
pd.DataFrame([(k, *v) for k, v in meta.items()], columns=["station", "lat", "lon", "elev_m"]).to_csv(os.path.join(HERE, "data", "stations.csv"), index=False)
print(open(os.path.join(HERE, "data", "stations.csv")).read())
s = g[g.night.dt.month.isin([2, 3, 4])]
print(s.pivot_table(index="station", columns=s.night.dt.year, values="tmin", aggfunc="size"))
print(s.groupby("station").agg(nights=("tmin", "size"), readings=("n", "median"), frost=("tmin", lambda x: round((x <= 0).mean(), 2)), lowest=("tmin", "min")))
