"""Impact records -> places. Offline, with GeoNames. python3 geocode.py -> places_raw.pkl, records.pkl"""
import collections, glob, json, os, re, unicodedata, pickle, sys
import pandas as pd

GEN = r"\b(city|municipality|municipio|municipality of|metropolitan|district|districts|regency|county|canton|commune|department|province|provincia|state|governorate|town|village|subdistrict|sub district|tehsil|taluka|taluk|upazila|division|prefecture|oblast|raion|rajon|township|barangay|borough|arrondissement|region|area|parish|kabupaten|kecamatan|kota|desa|kelurahan|vdc|rural municipality|block|local government area|lga|ward|sector|zone|cercle|wilaya|muang|amphoe|tambon|changwat|krai|okrug|urban|rural|cdo|of|de|del|la|el|the|do|da|dos)\b"


def norm(s):
    s = unicodedata.normalize("NFKD", s.replace("ı", "i").replace("ø", "o").replace("ł", "l").replace("đ", "d").replace("Đ", "D").replace("ß", "ss")).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\(.*?\)", " ", s); s = re.sub(r"[^a-z0-9 ]", " ", s); return re.sub(r"\s+", " ", s).strip()


def short(s):
    return re.sub(r"\s+", " ", re.sub(GEN, " ", norm(s))).strip()


iso = {}
for l in open("gn/countryInfo.txt", encoding="utf8"):
    if not l.startswith("#"):
        c = l.split("\t"); iso[norm(c[4])] = c[0]
rows = []
for f in glob.glob("ev/*.json"):
    d = json.load(open(f)); m = {norm(x["countryname"]): x["iso2"] for x in d["countries"] or []}
    for x in d["sendai"] or []:
        t = (x.get("description") or "").strip()
        g = re.match(r"^(.*?)\s*\[(.*?)\]\s*(.*?)\s+in\s+(.+)$", t, re.S)
        cn = norm(x.get("country") or "")
        cc = m.get(cn) or iso.get(cn)
        place = g.group(4).strip() if g else ""
        rows.append(dict(event=d["eventid"], cc=cc, country=x.get("country"), kind=x["sendainame"], what=g.group(3) if g else t[:60], unit=g.group(2) if g else "", value=x.get("sendaivalue"), place=place, region=x.get("region"), onset=x["onset_date"], expires=x["expires_date"], added=x["dateinsert"]))
R = pd.DataFrame(rows)
print(len(R), "records,", R.event.nunique(), "events; no place", (R.place == "").sum(), "no country", R.cc.isna().sum())
U = R[(R.place != "") & R.cc.notna()][["cc", "place"]].drop_duplicates()
print(len(U), "different places in words")
A1 = collections.defaultdict(set); A2 = collections.defaultdict(set)
for l in open("gn/admin1CodesASCII.txt", encoding="utf8"):
    c = l.rstrip("\n").split("\t"); A1[c[0]] |= {short(c[1]), norm(c[1]), short(c[2])}
for l in open("gn/admin2Codes.txt", encoding="utf8"):
    c = l.rstrip("\n").split("\t"); A2[c[0]] |= {short(c[1]), norm(c[1]), short(c[2])}
out = []
for cc, g in U.groupby("cc"):
    f = f"gn/cc/{cc}.tsv"
    if not os.path.exists(f): continue
    want = set()
    split = {}
    for p in g.place:
        q = [x.strip() for x in p.split(",") if x.strip()]
        if q and iso.get(norm(q[-1])) == cc or (q and norm(q[-1]) in ("usa", "uk", "uae", "brasil", "espana", "republic of the union of myanmar", "myanmar", "turkiye", "drc", "cote d ivoire")): q = q[:-1]
        split[p] = q
        for x in q: want |= {norm(x), short(x)}
    want.discard("")
    ix = collections.defaultdict(list)
    for line in open(f, encoding="utf8"):
        c = line.rstrip("\n").split("\t")
        ns = {norm(c[1]), short(c[1]), norm(c[2])}
        if c[3]:
            for a in c[3].split(","):
                if a.isascii() or any(ord(ch) < 0x250 for ch in a[:3]): ns.add(norm(a)); ns.add(short(a)) if c[6] == "A" else None
        if c[6] == "A" and c[7] == "ADM1": A1[f"{cc}.{c[8]}"] |= ns
        if c[6] == "A" and c[7] == "ADM2": A2[f"{cc}.{c[8]}.{c[9]}"] |= ns
        hit = ns & want
        if hit:
            e = (c[0], c[1], float(c[4]), float(c[5]), c[6], c[7], c[8], c[9], int(c[10] or 0))
            for h in hit: ix[h].append(e)
    for p, q in split.items():
        best = None
        for level, x in enumerate(q[:3]):
            if level and level >= len(q) - 1: break
            cand = {e[0]: e for e in ix.get(norm(x), []) + ix.get(short(x), [])}.values()
            rest = {n for y in q[level + 1:] for n in (norm(y), short(y))} - {""}
            sc = []
            for e in cand:
                if e[5] in ("ADM1", "PCLI", "ADM1H", "PPLH", "ADM2H", "ADM3H", "ADM4H", "PPLQ", "PPLW", "TERR", "ZN", "PRSH"): continue
                adm = A1.get(f"{cc}.{e[6]}", set()) | A2.get(f"{cc}.{e[6]}.{e[7]}", set())
                sc.append((len(rest & adm) > 0, e[4] == "P", e[8], e))
            if not sc: continue
            sc.sort(key=lambda z: z[:3], reverse=True)
            adm_ok, isP, pop, e = sc[0]
            same = [z for z in sc if z[0] == adm_ok and z[1] == isP]
            far = [z for z in same[1:] if abs(z[3][2] - e[2]) + abs(z[3][3] - e[3]) > 0.3]
            conf = "a" if adm_ok and (not far or pop > 5 * max(1, far[0][2])) else "a2" if adm_ok else "b" if (not far or pop > 5 * max(1, far[0][2])) and not (rest and pop < 15000) else "c"
            best = (p, cc, level, conf, len(far), *e); break
        out.append(best or (p, cc, -1, "none", 0, None, None, None, None, None, None, None, None, None))
G = pd.DataFrame(out, columns=["place", "cc", "level", "conf", "rivals", "gid", "gname", "lat", "lon", "cls", "code", "a1", "a2", "pop"])
R.to_pickle("records.pkl"); G.to_pickle("places_raw.pkl")
print(G.groupby(["level", "conf", "cls"], dropna=False).size().to_string())
