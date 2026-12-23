"""Places in the daily report of Desastres Anunciados -> districts with UN codes.

python3 match_paraguay.py REPORT.html -> test/paraguay_reported.csv   (counts per district only; the report itself stays with its author)
"""
import re
import sys
import unicodedata

import pandas as pd
from bs4 import BeautifulSoup

plain = lambda s: re.sub(r"[^a-z0-9 ]", " ", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())  # noqa: E731
T = BeautifulSoup(open(sys.argv[1]), "html.parser").find_all("table")


def table(t):
    r = [[c.get_text(" ", strip=True) for c in x.find_all(["th", "td"])] for x in t.find_all("tr")]
    d = pd.DataFrame(r[1:], columns=r[0])
    d["Departamento"] = d.Departamento.replace("", None).ffill()
    return d


D = pd.read_csv("data/districts.csv")
D = D[D.iso_3 == "PRY"].copy()
D["dep"], D["key"] = D.adm1_name.map(plain), D.adm2_name.map(plain).str.strip()
D["key"] = D.key.str.replace(r"\s+", " ", regex=True)
# short names used in the news, and new municipalities that the UN boundaries still show inside the old one
ALIAS = {"mayor jose dejesus martinez": ["mayor martinez"], "gral jose eduvigis diaz": ["general diaz", "gral diaz"], "san juan bautista de neembucu": ["san juan"], "san juan bautista de las misiones": ["san juan bautista"], "villa hayes": ["remansito", "pozo colorado", "nueva asuncion"],
         "san pedro del ycuamandyyu": ["san pedro de ycuamandyyu", "puerto jejui"], "san estanislao": ["santani"], "villa del rosario": ["puerto rosario"], "guazu cua": ["guazucua"], "villa curuguaty": ["curuguaty"], "carmelo peralta": ["isla margarita"], "puerto casado": ["casado"],
         "fuerte olimpo": ["olimpo"], "bella vista": ["bella vista norte"], "san lazaro": ["vallemi"], "tte 1 manuel irala fernandez": ["irala fernandez"], "teniente esteban martinez": ["esteban martinez"], "jose falcon": ["falcon"], "general jose maria bruguez": ["bruguez"],
         "general elizardo aquino": ["general aquino"], "general francisco isidoro resquin": ["resquin"], "pedro juan caballero": ["cerro cora"], "mbuyapey": ["maria antonia"], "concepcion": ["isla chaco i"]}
assert set(ALIAS) <= set(D.key), set(ALIAS) - set(D.key)
D["names"] = [sorted({k, *ALIAS.get(k, [])}, key=len, reverse=True) for k in D.key]


def districts(dep, place):
    """Every district named in the place, inside its department. The part before a bracket counts before the part inside."""
    dep = plain(dep).strip()
    if dep == "asuncion":
        return ["PY0000"]
    q = D[D.dep.str.strip() == dep]
    for part in (place.split("(")[0], place):
        t = f" {re.sub(r' +', ' ', plain(part))} "
        found = []
        for n, c in sorted(((n, c) for c, ns in zip(q.adm2_pcode, q.names) for n in ns), key=lambda x: -len(x[0])):
            if f" {n} " in t:  # the longest name first, and each word once: San Juan Bautista before San Juan
                t = t.replace(f" {n} ", " | ")
                found.append(c)
        if found:
            return sorted(set(found))
    return []


def number(s):
    m = re.search(r"\d[\d.]*", s)
    return int(m.group().replace(".", "")) if m else 0


a, b = table(T[1]), table(T[2])
a, b = a[a.Departamento != "Todo el país"].copy(), b.copy()
old = a["Qué mide"].str.contains(r"\d-(?:oct|nov)|octubre|noviembre", regex=True)
a = a[~old]
for t in (a, b):
    t["code"] = [districts(x, y) for x, y in zip(t.Departamento, t.Lugar)]
    none = t[t.code.str.len() == 0]
    print(len(t), "rows,", len(none), "without a district:", "; ".join(sorted(set(none.Departamento + ": " + none.Lugar)))[:1800])
a = a[a.code.str.len() == 1].explode("code")  # a figure for two districts together cannot be split
b = b.explode("code")
a["families"] = a.Familias.map(number)
o = D[["adm2_pcode", "adm1_name", "adm2_name"]].set_index("adm2_pcode")
o["places_reported"] = b.dropna(subset=["code"]).groupby("code").size()
o["figures_reported"] = a.dropna(subset=["code"]).groupby("code").size()
o["families_largest_figure"] = a.dropna(subset=["code"]).groupby("code").families.max()
o = o.fillna(0).astype({"places_reported": int, "figures_reported": int, "families_largest_figure": int})
o["reported"] = (o.places_reported + o.figures_reported > 0).astype(int)
o.reset_index().to_csv("test/paraguay_reported.csv", index=False)
print(o.reported.sum(), "of", len(o), "districts with reported effects")
print(o[o.reported == 1].sort_values("families_largest_figure", ascending=False).head(70).to_string())
