"""Step 2. Official irrigated and un-irrigated wheat area by district (used for the rain-fed flag and as a cross-check).

Source: AMIS Punjab (Directorate of Agriculture, Economics and Marketing), "District Wise Crop Data" pages.
  They reprint the federal district tables for all four provinces:
  http://www.amis.pk/Agristatistics/DistrictWise/Wheat.html             (2007-08, 2008-09; totals only)
  http://www.amis.pk/Agristatistics/DistrictWise/2010-2012/Wheat.html   (2010-11, 2011-12; irrigated, un-irrigated, total)
  http://www.amis.pk/Agristatistics/DistrictWise/2012-2014/Wheat.html   (2012-13, 2013-14; irrigated, un-irrigated, total)
Units: area in thousand hectares, production in thousand tonnes.

Output: data/raw/amis_wheat_districts_2008_2014.csv
Run: python3 scripts/02_get_irrigation_split.py
"""
import io, os, re, requests, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(HERE, "..", "data", "raw"); os.makedirs(RAW, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (research script; district wheat panel)"}
B = "http://www.amis.pk/Agristatistics/DistrictWise/"
PROV = {"PUNJAB": "Punjab", "SINDH": "Sindh", "KPK": "Khyber Pakhtunkhwa", "NWFP": "Khyber Pakhtunkhwa", "BALOCHISTAN": "Balochistan"}
num = lambda x: pd.to_numeric(str(x).replace(",", "").replace("*", "").strip(), errors="coerce")
rows = []

def split_pages(url, years):                       # one long table: area block then production block, each split by province
    t = pd.read_html(io.StringIO(requests.get(url, headers=UA, timeout=90).text))[0]
    measure, prov = None, None
    for _, r in t.iterrows():
        v = [str(x).strip() for x in r.values]; head = v[0].upper()
        if "AREA OF WHEAT" in head: measure = "area_000ha"; continue
        if "PRODUCTION OF" in head: measure = "production_000t"; continue
        if head in PROV: prov = PROV[head]; continue
        vals = [num(x) for x in v[1:7]]
        if measure is None or prov is None or pd.isna(vals[2]) or head in ("NAN", "DISTRICT", "PAKISTAN") or head.startswith("TOTAL") or "PROVINCE" in head:
            continue
        for k, fy in enumerate(years):
            rows.append({"fiscal_year": fy, "province": prov, "district": v[0], "measure": measure,
                         "irrigated": vals[3 * k], "unirrigated": vals[3 * k + 1], "total": vals[3 * k + 2], "source_url": url})

split_pages(B + "2010-2012/Wheat.html", ["2010-11", "2011-12"])
split_pages(B + "2012-2014/Wheat.html", ["2012-13", "2013-14"])

url = B + "Wheat.html"                             # 2007-09: four small tables, one per province, totals only
for t, prov in zip(pd.read_html(io.StringIO(requests.get(url, headers=UA, timeout=90).text)), ["Punjab", "Sindh", "Khyber Pakhtunkhwa", "Balochistan"]):
    for _, r in t.iterrows():
        v = [str(x).strip() for x in r.values]
        if not re.match(r"^\d+$", v[0]): continue
        for measure, c0 in (("area_000ha", 2), ("production_000t", 4)):
            for k, fy in enumerate(["2007-08", "2008-09"]):
                rows.append({"fiscal_year": fy, "province": prov, "district": v[1], "measure": measure,
                             "irrigated": float("nan"), "unirrigated": float("nan"), "total": num(v[c0 + k]), "source_url": url})
d = pd.DataFrame(rows); d["harvest_year"] = d.fiscal_year.str[:4].astype(int) + 1
d.to_csv(os.path.join(RAW, "amis_wheat_districts_2008_2014.csv"), index=False)
print(d.groupby(["fiscal_year", "province", "measure"]).agg(n=("district", "size"), total=("total", "sum")).round(1).to_string())

# ---------------------------------------------------------------------------------------------------------------
# Part 2. PBS book "Crops Area and Production (by Districts), 1981-82 to 2008-09", Volume I, Tables 7 to 10 (wheat).
# https://www.pbs.gov.pk/wp-content/uploads/2020/07/area_and_production_by_districts_for_28_years.pdf  (2.2 MB, cached)
# Used to fill years that the portal does not return (for example Rawalpindi, 2003-04 to 2007-08) and to cross-check it.
# Each page holds an area block and then a production block; a row is a year followed by one number per district.
import pdfplumber
PBS_URL = "https://www.pbs.gov.pk/wp-content/uploads/2020/07/area_and_production_by_districts_for_28_years.pdf"
CACHE = os.path.expanduser("~/.cache/wheat_outlook"); os.makedirs(CACHE, exist_ok=True); pdf = os.path.join(CACHE, "pbs_districts_1981_2009.pdf")
if not os.path.exists(pdf):
    open(pdf, "wb").write(requests.get(PBS_URL, headers=UA, timeout=300).content)
PAGES = {  # pdf page index (0-based) -> province, district names in column order (typed from the page headers)
    15: ("Punjab", ["Attock", "Rawalpindi", "Islamabad", "Jhelum", "Chakwal", "Sargodha", "Khushab", "Mianwali", "Bhakkar"]),
    16: ("Punjab", ["Faisalabad", "Toba Tek Singh", "Jhang", "Gujrat", "Mandi Bahauddin", "Sialkot", "Narowal", "Gujranwala", "Hafizabad"]),
    17: ("Punjab", ["Sheikhupura", "Nankana Sahib", "Lahore", "Kasur", "Okara", "Sahiwal", "Pakpattan", "Multan", "Lodhran"]),
    18: ("Punjab", ["Khanewal", "Vehari", "Muzaffargarh", "Layyah", "Dera Ghazi Khan", "Rajanpur", "Bahawalpur", "Rahim Yar Khan", "Bahawalnagar"]),
    19: ("Sindh", ["Khairpur", "Ghotki", "Sukkur", "Naushahro Feroze", "Nawabshah", "Jacobabad", "Kashmore", "Shikarpur"]),
    20: ("Sindh", ["Larkana", "Kambar Shahdadkot", "Sanghar", "Tharparkar", "Mirpur Khas", "Umerkot", "Dadu", "Jamshoro"]),
    21: ("Sindh", ["Hyderabad", "Matiari", "Tando Allahyar", "Tando Muhammad Khan", "Badin", "Thatta", "Karachi"]),
    22: ("Khyber Pakhtunkhwa", ["Peshawar", "Charsadda", "Nowshera", "Mardan", "Swabi", "Kohat", "Hangu", "Karak", "Mansehra"]),
    23: ("Khyber Pakhtunkhwa", ["Batagram", "Abbottabad", "Haripur", "Kohistan", "Malakand", "Swat", "Buner", "Shangla", "Lower Dir"]),
    24: ("Khyber Pakhtunkhwa", ["Upper Dir", "Chitral", "Dera Ismail Khan", "Tank", "Bannu", "Lakki Marwat", "Mohmand", "Khyber", "Kurram"]),
    25: ("Khyber Pakhtunkhwa", ["Orakzai", "Bajaur", "North Waziristan", "South Waziristan", "FR Peshawar", "FR Kohat", "FR Bannu", "FR D.I. Khan"]),
    26: ("Balochistan", ["Quetta", "Pishin", "Killa Abdullah", "Chagai", "Loralai", "Musakhel", "Barkhan", "Zhob", "Killa Saifullah"]),
    27: ("Balochistan", ["Sibi", "Ziarat", "Kohlu", "Kachhi", "Dera Bugti", "Nasirabad", "Jaffarabad", "Tamboo", "Bolan"]),
    28: ("Balochistan", ["Mastung", "Khuzdar", "Awaran", "Kharan", "Lasbela", "Kech", "Panjgur", "Gwadar", "Jhal Magsi", "Kalat"]),
}
prow = []
with pdfplumber.open(pdf) as doc:
    for pg, (prov, names) in PAGES.items():
        measure = "area_000ha"
        for line in (doc.pages[pg].extract_text() or "").split("\n"):
            if "Production in" in line: measure = "production_000t"; continue
            m = re.match(r"^(\d{4}-\d{2})\s+(.*)$", line)
            if not m: continue
            vals = m.group(2).split()
            if len(vals) != len(names): continue                 # a few early rows have blank cells; they are left out
            for n, v in zip(names, vals):
                prow.append({"fiscal_year": m.group(1), "province": prov, "district": n, "measure": measure, "value": num(v)})
pb = pd.DataFrame(prow).pivot_table(index=["fiscal_year", "province", "district"], columns="measure", values="value").reset_index()
pb["harvest_year"] = pb.fiscal_year.str[:4].astype(int) + 1; pb["source_url"] = PBS_URL
pb.to_csv(os.path.join(RAW, "pbs_book_wheat_districts_1982_2009.csv"), index=False)
print("PBS book rows:", len(pb), "| districts:", pb.district.nunique(), "| harvest years:", pb.harvest_year.min(), "-", pb.harvest_year.max())
chk = pb[pb.harvest_year == 2009].groupby("province")[["area_000ha", "production_000t"]].sum().round(1); print(chk.to_string())

# ---------------------------------------------------------------------------------------------------------------
# Part 3. Crop Reporting Service Punjab, final estimate of wheat 2024-25 (with 2023-24), as posted by AMIS Punjab:
# http://www.amis.pk/Agristatistics/DistrictWise/Kharif%20%20Rabi%20Estimates%20in%20Punjab%202024-25.pdf  (2.9 MB, cached)
# Used only to cross-check the newest two years of the portal and to see how it treats the five districts created in 2022-23.
# A row is a name followed by irrigated, un-irrigated, total for 2024-25 and for 2023-24. Blank cells are missing from the
# text, so only the totals are read: 6 numbers -> positions 3 and 6; 4 numbers -> positions 2 and 4.
CRS_URL = "http://www.amis.pk/Agristatistics/DistrictWise/Kharif%20%20Rabi%20Estimates%20in%20Punjab%202024-25.pdf"
crs = os.path.join(CACHE, "crs_punjab_2024-25.pdf")
if not os.path.exists(crs):
    open(crs, "wb").write(requests.get(CRS_URL, headers=UA, timeout=300).content)
crow = []
with pdfplumber.open(crs) as doc:
    for page in doc.pages:
        txt = page.extract_text() or ""
        if "FINAL ESTIMATE OF WHEAT CROP" not in txt: continue
        measure = "area_000ha" if "Area in '000 hect" in txt else "production_000t" if "Production in '000 tons" in txt else None
        if measure is None: continue
        for line in txt.split("\n"):
            m = re.match(r"^([A-Za-z][A-Za-z\. ]+?)\s+([\d\.\s]+)$", line.strip())
            if not m or re.search(r"PUNJAB|DIV|DV:", m.group(1)): continue
            v = [float(x) for x in m.group(2).split()]
            if len(v) == 6: cur, prev = v[2], v[5]
            elif len(v) == 4: cur, prev = v[1], v[3]
            else: continue
            crow += [{"district": m.group(1).strip(), "measure": measure, "fiscal_year": "2024-25", "total": cur},
                     {"district": m.group(1).strip(), "measure": measure, "fiscal_year": "2023-24", "total": prev}]
cr = pd.DataFrame(crow).pivot_table(index=["fiscal_year", "district"], columns="measure", values="total").reset_index()
cr["harvest_year"] = cr.fiscal_year.str[:4].astype(int) + 1; cr["source_url"] = CRS_URL
cr.to_csv(os.path.join(RAW, "crs_punjab_wheat_2024_2025.csv"), index=False)
print("CRS Punjab rows:", len(cr), "| sum of districts 2024-25:", cr[cr.harvest_year == 2025][["area_000ha", "production_000t"]].sum().round(0).to_dict())
