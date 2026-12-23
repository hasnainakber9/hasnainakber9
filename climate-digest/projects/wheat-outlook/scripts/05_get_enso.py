"""Step 5. ENSO indices from NOAA Climate Prediction Center, arranged by harvest year.

ONI  = Oceanic Nino Index: 3-month mean sea surface temperature anomaly in the Nino-3.4 box of the Pacific, deg C.
RONI = relative ONI: the same with the tropical-mean warming removed.
Sources: https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt and https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt
For harvest year y: son = Sep-Nov of y-1, ond = Oct-Dec of y-1, ndj = Nov(y-1)-Jan(y), djf = Dec(y-1)-Feb(y).
Output: data/enso_by_harvest_year.csv, data/raw/oni.ascii.txt, data/raw/RONI.ascii.txt (copies as downloaded)
Run: python3 scripts/05_get_enso.py
"""
import io, os, requests, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "data"); RAW = os.path.join(DATA, "raw"); os.makedirs(RAW, exist_ok=True)
out = None
for name, url in (("oni", "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"), ("roni", "https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt")):
    txt = requests.get(url, timeout=60).text; open(os.path.join(RAW, os.path.basename(url)), "w").write(txt)
    t = pd.read_csv(io.StringIO(txt), sep=r"\s+"); t = t.rename(columns={t.columns[0]: "seas", t.columns[1]: "yr", t.columns[-1]: "anom"})
    print(name, "latest:", t.seas.iloc[-1], int(t.yr.iloc[-1]), t.anom.iloc[-1])
    parts = []
    for seas, shift in (("SON", 1), ("OND", 1), ("NDJ", 1), ("DJF", 0)):      # CPC labels NDJ by the year of November, DJF by the year of January
        s = t[t.seas == seas].assign(harvest_year=lambda d: d.yr + shift).set_index("harvest_year").anom.rename(f"{name}_{seas.lower()}"); parts.append(s)
    block = pd.concat(parts, axis=1); out = block if out is None else out.join(block, how="outer")
out = out.sort_index().reset_index(); out.to_csv(os.path.join(DATA, "enso_by_harvest_year.csv"), index=False)
print(out.tail(4).to_string(index=False))
