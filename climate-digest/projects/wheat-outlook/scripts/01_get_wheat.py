"""Step 1. Download official district wheat tables.

Source A (main): Pakistan Bureau of Statistics, "National Accounts (Agriculture Statistics)" portal,
  https://na.data.gov.pk/crops/home . The page loads its numbers from small JSON requests. This script makes the
  same requests for wheat (crop id 4): the list of provinces, divisions and districts, then each district's
  yearly history (level 14) and each province's (level 12).
  Units on the portal: area in thousand hectares, production in thousand tonnes, yield in tonnes per hectare.
  The portal has two routes to the same numbers and each one sometimes returns an empty reply:
  "one district, all years" (GetYearly) fails for a few districts, and "all districts, one year" (GetMap) fails
  for 2004-05 and 2005-06. The script uses both, merges them and prints what is still missing.
Source B (provincial series 1947-48 to 2022-23, used as a cross-check):
  http://www.amis.pk/Agristatistics/Data/HTML%20Final/Wheat/Area.html and .../Production.html

Output: data/raw/pbs_portal_wheat_districts.csv, data/raw/pbs_portal_wheat_provinces.csv,
        data/raw/pbs_portal_district_list.csv, data/raw/amis_wheat_provinces.csv, data/raw/sources_portal.csv
Run: python3 scripts/01_get_wheat.py        (about 3 minutes; 0.3 s pause between requests)
"""
import io, os, time, requests, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(HERE, "..", "data", "raw"); os.makedirs(RAW, exist_ok=True)
B = "https://na.data.gov.pk/Crops"; UA = {"User-Agent": "Mozilla/5.0 (research script; district wheat panel)"}
s = requests.Session(); s.headers.update(UA)

def get_json(method, url, tries=3, **kw):
    for attempt in range(tries):
        try:
            r = s.request(method, url, timeout=90, **kw); r.raise_for_status(); return r.json()
        except Exception:                                        # the portal sometimes returns an empty reply; wait and retry
            time.sleep(2 * (attempt + 1))
    return {"data": None, "failed": True}

def sel(item, parent): return get_json("GET", f"{B}/GetSelectList/?item={item}&parent={parent}")["data"]

crops = {d["name"]: d["id"] for d in get_json("GET", f"{B}/GetCrops")["data"]}; assert crops["Wheat"] == 4, crops
units = []
for pv in sel("pv", 0):
    for dv in sel("dv", pv["id"]):
        for ds in sel("ds", dv["id"]):
            units.append({"province_id": pv["id"], "province": pv["name"].title(), "division_id": dv["id"], "division": dv["name"].title(),
                          "portal_id": int(ds["id"]), "portal_name": ds["name"].strip()})
        time.sleep(0.2)
U = pd.DataFrame(units); U.to_csv(os.path.join(RAW, "pbs_portal_district_list.csv"), index=False); print("districts listed:", len(U))

def yearly(level, area):
    d = get_json("POST", f"{B}/GetYearly", data={"level": level, "area": area, "crop": 4}).get("data") or []
    return [{"fiscal_year": x["fiscalyear"].strip(), "area_000ha": x["area"], "production_000t": x["production"], "yield_t_ha": x["yield"]} for x in d]

rows, failed_districts, failed_years = [], [], []
for i, u in U.iterrows():                                        # route 1: one district, all years
    got = yearly(14, u.portal_id)
    if not got: failed_districts.append(u.portal_name)
    for x in got: rows.append({"portal_id": u.portal_id, **x, "route": "GetYearly"})
    time.sleep(0.3)
    if i % 20 == 0: print(i, u.portal_name, flush=True)
years = [y["id"].strip() for y in sel("year", 0)]
for fy in sorted(years):                                         # route 2: all districts, one year
    got = get_json("POST", f"{B}/GetMap", data={"level": 13, "crop": 4, "year": fy}).get("data")
    if not got: failed_years.append(fy)
    for x in got or []:
        rows.append({"portal_id": int(x["id"]), "fiscal_year": fy, "area_000ha": x["area"], "production_000t": x["production"],
                     "yield_t_ha": x["yield"], "route": "GetMap"})
    time.sleep(0.3)
d = pd.DataFrame(rows).sort_values(["portal_id", "fiscal_year", "route"]).drop_duplicates(["portal_id", "fiscal_year"], keep="last")  # prefer GetYearly
d = U.merge(d, on="portal_id", how="right"); d["harvest_year"] = d.fiscal_year.str[:4].astype(int) + 1   # 2024-25 -> harvest 2025
print("empty replies. districts:", failed_districts, "| years:", failed_years)
miss = [(n, fy) for n in failed_districts for fy in failed_years]
print("district-years that neither route returned:", len(miss), miss[:12])
d.to_csv(os.path.join(RAW, "pbs_portal_wheat_districts.csv"), index=False)
prov = []
for pid, pname in U[["province_id", "province"]].drop_duplicates().itertuples(index=False):
    prov += [{"province_id": pid, "province": pname, **x} for x in yearly(12, pid)]
prov += [{"province_id": 0, "province": "Pakistan", **x} for x in yearly(11, 0)]
p = pd.DataFrame(prov); p["harvest_year"] = p.fiscal_year.str[:4].astype(int) + 1
p.to_csv(os.path.join(RAW, "pbs_portal_wheat_provinces.csv"), index=False)
src = [{"table": "district wheat area, production, yield, 1981-82 to 2024-25", "url": f"{B}/GetYearly (POST level=14, area=<district id>, crop=4) and {B}/GetMap (POST level=13, crop=4, year=<fiscal year>)",
        "page": "https://na.data.gov.pk/crops/home", "publisher": "Pakistan Bureau of Statistics"},
       {"table": "province and national wheat, 1981-82 to 2024-25", "url": f"{B}/GetYearly (POST level=12 or 11, crop=4)",
        "page": "https://na.data.gov.pk/crops/home", "publisher": "Pakistan Bureau of Statistics"}]

out = []
for what, unit in (("Area", "area_000acres"), ("Production", "production_000t")):
    url = f"http://www.amis.pk/Agristatistics/Data/HTML%20Final/Wheat/{what}.html"
    t = pd.read_html(io.StringIO(requests.get(url, headers=UA, timeout=90).text))[0]
    t = t[t[0].astype(str).str.match(r"^\d{4}-\d{2}$")].copy()
    t.columns = ["fiscal_year", "Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan", "Pakistan"]
    m = t.melt("fiscal_year", var_name="province", value_name=unit); m[unit] = pd.to_numeric(m[unit], errors="coerce"); out.append(m)
    src.append({"table": f"provincial wheat {what.lower()} 1947-48 to 2022-23", "url": url, "page": "http://www.amis.pk/Agristatistics/Statistics.aspx",
                "publisher": "AMIS Punjab, citing Agricultural Statistics of Pakistan"})
a = out[0].merge(out[1], on=["fiscal_year", "province"]); a["area_000ha"] = a.area_000acres * 0.404686
a["yield_t_ha"] = a.production_000t / a.area_000ha; a["harvest_year"] = a.fiscal_year.str[:4].astype(int) + 1
a.to_csv(os.path.join(RAW, "amis_wheat_provinces.csv"), index=False)
pd.DataFrame(src).to_csv(os.path.join(RAW, "sources_portal.csv"), index=False)
print("district rows:", len(d), "| districts:", d.portal_id.nunique(), "| harvest years:", d.harvest_year.min(), "-", d.harvest_year.max())
