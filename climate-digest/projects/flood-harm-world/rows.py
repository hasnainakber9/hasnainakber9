"""One row for each place in each flood. python3 rows.py WORK BLIND -> WORK/rows.pkl   (BLIND: work folder of ../radar-blind)"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

W, B = Path(sys.argv[1]), Path(sys.argv[2])
R, G = pd.read_pickle(W / "records.pkl"), pd.read_pickle(W / "places_raw.pkl")
ev = pd.read_json(W / "events.json").set_index("eventid")
say = lambda t, d: print(f"{len(d):6d}  {t}")
say("reports", R)
R = R[(R.place != "") & R.cc.notna()]; say("name a place and a country", R)
G = G[(G.level == 0) & (G.cls == "P") & G.conf.isin(["a", "b"])].copy()
# "Zambezia Province" is not the village of Zambezia: whole provinces and districts are left out
first = G.place.str.split(",").str[0]
G = G[~first.str.contains(r"\b(?:province|state|region|governorate|oblast|county|department|departamento|district|regency|kabupaten|division|canton|prefecture|krai|republic|parish|island|islands|valley|river)\b", case=False)]
a1 = set()
for l in open(W / "gn/admin1CodesASCII.txt", encoding="utf8"):
    c = l.rstrip("\n").split("\t"); a1 |= {(c[0][:2], c[1].lower()), (c[0][:2], c[2].lower())}
bad = [(cc, f.strip().lower()) in a1 and code not in ("PPLA", "PPLC") for cc, f, code in zip(G.cc, G.place.str.split(",").str[0], G.code)]
G = G[~np.array(bad)]
R = R.merge(G[["place", "cc", "conf", "gid", "gname", "lat", "lon", "code", "pop"]], on=["place", "cc"]); say("are a town or village found by name", R)
R["d0"], R["d1"] = pd.to_datetime(R.onset.str[:10], errors="coerce"), pd.to_datetime(R.expires.str[:10], errors="coerce")
R["f"], R["t"] = pd.to_datetime(R.event.map(ev.fromdate).str[:10]), pd.to_datetime(R.event.map(ev.todate).str[:10])
R = R[(R.d0 >= R.f - pd.Timedelta(days=10)) & (R.d0 <= R.t + pd.Timedelta(days=5)) & (R.d0 >= "2020-01-01")].copy(); say("have a date that fits the flood", R)
R["d1"] = R.d1.where((R.d1 >= R.d0) & (R.d1 <= R.d0 + pd.Timedelta(days=60)), R.d0)
R["value"] = pd.to_numeric(R.value.astype(str).str.replace(",", ""), errors="coerce")
K = {"death": "deaths", "missing": "deaths", "houses damaged": "houses", "houses destroyed": "houses", "houses": "houses", "displaced": "displaced", "rescued": "displaced", "affected": "affected", "injured": "affected"}
R["k"] = R.kind.map(K).fillna("other")
R = R.sort_values(["event", "gid", "d0"])
new = (R.event != R.event.shift()) | (R.gid != R.gid.shift()) | ((R.d0 - R.d0.shift()).dt.days > 10)
R["row"] = new.cumsum() - 1
q = R.groupby("row")
D = q.agg(event=("event", "first"), cc=("cc", "first"), place=("gname", "first"), gid=("gid", "first"), lat=("lat", "first"), lon=("lon", "first"), pop=("pop", "first"), d0=("d0", "min"), d1=("d1", "max"), reports=("k", "size"), conf=("conf", "first"))
for k in ("deaths", "houses", "displaced", "affected"): D[k] = q.k.agg(lambda s, k=k: (s == k).any())
D["people_hit"] = R[R.k.isin(["displaced", "affected"]) & ~R.unit.str.contains("build", na=False)].groupby("row").value.max()
D = D[D.deaths | D.houses | D.displaced | D.affected].copy(); say("rows: a place in a flood, with people or homes harmed", D)
end = lambda a, b: min(b + pd.Timedelta(days=6), a + pd.Timedelta(days=13))
D["w0"], D["w1"] = D.d0, [end(a, b) for a, b in zip(D.d0, D.d1)]
seen = {g: list(zip(x.d0, x.d1)) for g, x in D.groupby("gid")}
near = lambda g, a, b: any(a <= y + pd.Timedelta(days=30) and b >= x - pd.Timedelta(days=30) for x, y in seen[g])
c0 = []
for g, a, b in zip(D.gid, D.w0, D.w1):
    o = pd.NaT
    for s in (-1, 1):
        x = a + pd.DateOffset(years=s); y = x + (b - a)
        if x >= pd.Timestamp("2019-01-01") and y <= pd.Timestamp("2026-12-20") and not near(g, x, y): o = x; break
    c0.append(o)
D["c0"] = pd.to_datetime(c0); D["c1"] = D.c0 + (D.w1 - D.w0)
hid = np.full((2, len(D)), np.nan); bands = {}
for i, (la, lo) in enumerate(zip(D.lat, D.lon)):  # hidden ground within 5 km, from the mask of the service
    n = int(np.ceil(5 / 111.3 / 0.01)); m = int(np.ceil(n / max(0.1, np.cos(np.radians(la)))))
    top = int(np.floor(la / 10) * 10 + 10); 
    if top not in bands and (B / f"band_{top}.npz").exists(): z = np.load(B / f"band_{top}.npz"); bands[top] = (z["seen"], z["free"])
    if top not in bands: continue
    s, f = bands[top]; r, c = int((top - la) * 100), int((lo + 180) * 100)
    rr, cc = np.meshgrid(np.arange(r - n, r + n + 1), np.arange(c - m, c + m + 1), indexing="ij")
    ok = (((rr - r) * 1.113) ** 2 + ((cc - c) * 1.113 * np.cos(np.radians(la))) ** 2 <= 25) & (rr >= 0) & (rr < 1000) & (cc >= 0) & (cc < 36000)
    a, b = s[rr[ok], cc[ok]].sum(), f[rr[ok], cc[ok]].sum()
    if a > 0: hid[0, i] = 1 - b / a
D["hidden"] = hid[0]
D = D.reset_index(drop=True); D.to_pickle(W / "rows.pkl")
print(D.event.nunique(), "floods,", D.cc.nunique(), "countries; control window for", D.c0.notna().sum(), "; hidden share known for", D.hidden.notna().sum())
print(D[["deaths", "houses", "displaced", "affected"]].sum().to_dict()); print(D.groupby(D.d0.dt.year).size().to_dict()); print(D.hidden.describe().round(3).to_dict()); print(D.cc.value_counts().head(15).to_dict())
