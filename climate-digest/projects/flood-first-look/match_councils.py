"""Link IOM village reports to union council boundaries by name, within the same district.

python3 match_councils.py round7.xlsx Union_Council.shp round6.xlsx
Writes data/councils.geojson (boundaries + summed village reports) and out/matching.csv (every match, for checking).
Village-level IOM records are not stored in the repository.
"""
import re
import sys

import geopandas as gpd
import pandas as pd
from rapidfuzz import fuzz

R7, SHP, R6 = sys.argv[1:4]
DISTRICT = {"LEIAH": "LAYYAH", "D G KHAN": "DERA GHAZI KHAN", "D I KHAN": "DERA ISMAIL KHAN", "MALAKAND PROTECTED AREA": "MALAKAND",
            "LASBELA": "LASBELLA", "SHERANI": "SHEERANI", "SOHBATPUR": "SOHBAT PUR", "SHAHEED SIKANDARABAD": "KALAT", "SURAB": "KALAT"}


# read by eye: same district and tehsil, only one candidate
ALIAS = {"Karimdad": "Karimdad Qureshi", "Shadu Khan": "Basti Shadoo Khan", "Shah Sadiq": "Shah Sadiq Nahang"}


def key(s):
    s = re.sub(r"[^A-Z0-9 ]", " ", str(s).upper().replace("&", " "))
    s = re.sub(r"\b(UC|NO|UNION COUNCIL|SHAREEF|SHARIF|NC|VC)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def sound(s):
    """Even out common spellings of the same Punjabi, Balochi and Pashto names."""
    s = key(s).replace(" ", "")
    for a, b in (("PH", "F"), ("CK", "K"), ("Q", "K"), ("EE", "I"), ("OO", "U"), ("OU", "U"), ("AA", "A"), ("Y", "I"), ("W", "V"), ("KH", "K"),
                 ("DH", "D"), ("TH", "T"), ("BH", "B"), ("GH", "G"), ("SH", "S"), ("CH", "C"), ("Z", "S")):
        s = s.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", re.sub(r"[AEIOUH]", "", s[1:]) and s[0] + re.sub(r"[AEIOUH]", "", s[1:]) or s)


def score(a, b):
    ka, kb = key(a), key(b)
    if re.findall(r"\d+", ka) != re.findall(r"\d+", kb) and re.search(r"\d", ka + kb):
        return 0.0
    return 0.6 * fuzz.ratio(ka.replace(" ", ""), kb.replace(" ", "")) + 0.4 * fuzz.ratio(sound(a), sound(b))


def villages(path, rnd):
    if rnd == 7:
        d = pd.read_excel(path)
    else:
        d = pd.read_excel(path, sheet_name="Data")
    c = list(d.columns)
    find = lambda t: next(x for x in c if str(x).startswith(t))  # noqa: E731
    out = pd.DataFrame({
        "district": d["District"], "tehsil": d["Tehsil"], "council": d[find("Union Council")], "date": pd.to_datetime(d["Date of current survey"], errors="coerce"),
        "people": pd.to_numeric(d[find("C.1 What is the")], errors="coerce"), "houses": pd.to_numeric(d[find("F.1")], errors="coerce"),
        "partly": pd.to_numeric(d[find("F.2")], errors="coerce"), "destroyed": pd.to_numeric(d[find("F.3")], errors="coerce"),
    })
    if rnd == 7:  # people of the village displaced inside it, plus people who left it
        out["displaced"] = pd.to_numeric(d[find("C.3")], errors="coerce").fillna(0) + pd.to_numeric(d["Individuals.1"], errors="coerce").fillna(0) + pd.to_numeric(d["Individuals.2"], errors="coerce").fillna(0)
    else:
        out["displaced"] = pd.to_numeric(d[find("C.5 What is the estimated")], errors="coerce")
    out = out.dropna(subset=["district", "council", "houses"])
    out["round"] = rnd
    return out


v = pd.concat([villages(R7, 7), villages(R6, 6)], ignore_index=True)
bad = v.partly.fillna(0) + v.destroyed.fillna(0) > v.houses
print(f"{len(v)} villages; {bad.sum()} report more damaged than existing houses (capped)")
v["damaged"] = (v.partly.fillna(0) + v.destroyed.fillna(0)).clip(upper=v.houses)
v["any_damage"] = v.damaged > 0
g = gpd.read_file(SHP)[["PROVINCE", "DISTRICT", "TEHSIL", "UC", "geometry"]].dropna(subset=["UC", "geometry"])
g["geometry"] = g.geometry.make_valid()
g = g.dissolve(by=["PROVINCE", "DISTRICT", "TEHSIL", "UC"], dropna=False).reset_index()  # one council can be several shapes
g["dk"] = g.DISTRICT.map(key)
rows = []
for (rnd, dist, teh, uc), q in v.groupby(["round", "district", "tehsil", "council"]):
    dk = DISTRICT.get(key(dist), key(dist))
    cand = g[g.dk == dk]
    if cand.empty:
        best = max(g.dk.unique(), key=lambda k: fuzz.ratio(k, dk))
        cand = g[g.dk == best] if fuzz.ratio(best, dk) >= 85 else cand
    if cand.empty:
        rows.append((rnd, dist, teh, uc, len(q), None, None, 0.0, 0.0, -1))
        continue
    s = cand.apply(lambda r: score(ALIAS.get(uc, uc), r.UC) + (4 if fuzz.ratio(key(r.TEHSIL), key(teh)) >= 80 else 0), axis=1).sort_values(ascending=False)
    top = cand.loc[s.index[0]]
    rows.append((rnd, dist, teh, uc, len(q), top.UC, top.TEHSIL, round(s.iloc[0], 1), round(s.iloc[0] - (s.iloc[1] if len(s) > 1 else 0), 1), s.index[0]))
m = pd.DataFrame(rows, columns=["round", "district", "tehsil", "council", "villages", "boundary_council", "boundary_tehsil", "score", "margin", "idx"])
m["accepted"] = (m.score >= 82) & (m.margin >= 4)
m.drop(columns="idx").to_csv("out/matching.csv", index=False)
print(m.groupby("round").agg(councils=("council", "size"), matched=("accepted", "sum"), villages=("villages", "sum")), m[m.accepted].groupby("round").villages.sum())
a = m[m.accepted].merge(v, on=["round", "district", "tehsil", "council"])
s = a.groupby(["round", "idx"]).agg(district=("district", "first"), tehsil=("tehsil", "first"), council=("council", "first"), villages=("people", "size"),
                                    people=("people", "sum"), houses=("houses", "sum"), damaged=("damaged", "sum"), destroyed=("destroyed", "sum"),
                                    displaced=("displaced", "sum"), villages_hit=("any_damage", "sum"), first_visit=("date", "min")).reset_index()
s["first_visit"] = s.first_visit.dt.strftime("%Y-%m-%d")
out = gpd.GeoDataFrame(s.merge(g[["geometry"]], left_on="idx", right_index=True), geometry="geometry", crs=4326)
out["geometry"] = out.geometry.make_valid().simplify(0.0005)
out["uid"] = out["round"].astype(str) + "_" + out.idx.astype(str)
out.drop(columns="idx").to_file("data/councils.geojson", driver="GeoJSON")
print(out.groupby("round")[["villages", "houses", "damaged", "displaced"]].sum())
