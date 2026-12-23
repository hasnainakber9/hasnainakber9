"""Step 6. Build one table: unit x harvest year, with yield, climate, ENSO and the rain-fed flag.

A "unit" is a district with constant borders. Districts created after 2000 are added back into their parent
(the crosswalk is the PARENT dictionary below and is also written to out/crosswalk.csv).
Inputs: everything written by scripts 01 to 05. Output: data/panel.csv, data/units.csv, out/crosswalk.csv,
        out/crosscheck_sources.csv, out/sources.csv
Run: python3 scripts/06_build_panel.py
"""
import os, re
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "data"); RAW = os.path.join(DATA, "raw")
OUT = os.path.join(HERE, "..", "out"); os.makedirs(OUT, exist_ok=True)

# ---- 1. names -> portal ids -------------------------------------------------------------------------------------
L = pd.read_csv(os.path.join(RAW, "pbs_portal_district_list.csv"))
def norm(s):
    s = str(s).upper().replace("DISTRICT", "").replace("PROTECTED AREA", "").replace("AGENCY", "")
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z ]", " ", s)).strip()
L["key"] = L.portal_name.map(norm); KEY = dict(zip(L.key, L.portal_id))
ALIAS = {  # spellings in the AMIS pages and the PBS book -> portal spelling
    "RAWALPIDI": "RAWALPINDI", "KHUSAB": "KHUSHAB", "D G KHAN": "DERA GHAZI KHAN", "M GARH": "MUZAFFARGARH", "MUZZAFAR GARH": "MUZAFFARGARH",
    "M B DIN": "MANDI BAHAUDDIN", "RAHIMYAR KHAN": "RAHIM YAR KHAN", "DADIN": "BADIN", "K S KOT": "KAMBAR SHAHDAD KOT",
    "KAMBAR SHAHDADKOT": "KAMBAR SHAHDAD KOT", "KARACHI": "KARACHI CENTRAL", "MIRPURKHAS": "MIRPUR KHAS", "N FEROZE": "NAUSHAHRO FEROZE",
    "NAWABSHAH": "SHAHEED BENAZIRABAD", "SHAHEED BENAZIR ABAD": "SHAHEED BENAZIRABAD", "T M KHAN": "TANDO MUHAMMAD KHAN",
    "UMARKOT": "UMER KOT", "UMERKOT": "UMER KOT", "BAJOUR": "BAJAUR", "BATTAGRAM": "BATAGRAM", "BUNIR": "BUNER", "CHITRAL": "LOWER CHITRAL",
    "D I KHAN": "DERA ISMAIL KHAN", "DIR LOWER": "LOWER DIR", "DIR UPPER": "UPPER DIR", "KOHISTAN": "KOLAI PALAS KOHISTAN",
    "N W": "NORTH WAZIRISTAN", "S W": "SOUTH WAZIRISTAN", "DERA BUGHTI": "DERA BUGTI", "JAFFERABAD": "JAFFARABAD", "K ABDULLAH": "KILLA ABDULLAH",
    "KACCHI": "KACHHI", "BOLAN": "KACHHI", "KILLA SAILFULLAH": "KILLA SAIFULLAH", "MUSA KHAIL": "MUSAKHEL", "PANJGOOR": "PANJGUR", "TURBAT": "KECH",
}
def pid(name):
    k = norm(name); k = ALIAS.get(k, k); return KEY.get(k, np.nan)

# ---- 2. crosswalk: child district -> parent unit (portal ids) -----------------------------------------------------
PARENT = {  # child: (parent, year the child was created, note)
    33: (35, 2009, "Chiniot from Jhang"), 45: (46, 2005, "Nankana Sahib from Sheikhupura"),
    66: (64, 2005, "Matiari from Hyderabad"), 67: (64, 2005, "Tando Allahyar from Hyderabad"), 68: (64, 2005, "Tando Muhammad Khan from Hyderabad"),
    65: (63, 2004, "Jamshoro from Dadu"), 72: (71, 2004, "Kashmore from Jacobabad"), 74: (73, 2004, "Kambar Shahdadkot from Larkana"),
    79: (76, 2004, "Umerkot restored from Mirpur Khas"), 152: (69, 2013, "Sujawal from Thatta"),
    146: (149, 0, "Karachi districts counted as one"), 147: (149, 0, "Karachi"), 148: (149, 0, "Karachi"), 150: (149, 0, "Karachi"),
    154: (149, 0, "Karachi"), 166: (149, 0, "Karachi"),
    10: (9, 2011, "Torghar from Mansehra"), 170: (15, 2018, "Upper Chitral from Chitral"), 168: (8, 2014, "Upper Kohistan from Kohistan"),
    169: (8, 2014, "Lower Kohistan from Kohistan"),
    91: (87, 2005, "Washuk from Kharan"), 101: (99, 2004, "Nushki from Chagai"), 105: (107, 2007, "Harnai from Sibi"), 113: (114, 2006, "Sherani from Zhob"),
    153: (95, 2013, "Sohbatpur from Jaffarabad"), 165: (111, 2016, "Duki from Loralai"), 167: (100, 2021, "Chaman from Killa Abdullah"),
    164: (86, 2017, "Surab from Kalat"),
}
L["unit_id"] = L.portal_id.map(lambda i: PARENT.get(i, (i,))[0])
nice = lambda s: norm(s).title().replace("Kolai Palas Kohistan", "Kohistan").replace("Lower Chitral", "Chitral").replace("Karachi Central", "Karachi") \
    .replace("Shaheed Benazirabad", "Shaheed Benazirabad (Nawabshah)").replace("Umer Kot", "Umerkot").replace("Kambar Shahdad Kot", "Kambar Shahdadkot")
L["district"] = L.portal_name.map(nice); L["province"] = L.province.replace({"Federal Capital": "Islamabad"})
UN = L[L.portal_id == L.unit_id].set_index("unit_id").district.to_dict()
kids = L[L.portal_id != L.unit_id].groupby("unit_id").district.apply(lambda s: ", ".join(sorted(s))).to_dict()
L["unit"] = L.unit_id.map(lambda u: UN[u] + (" (with " + kids[u] + ")" if u in kids and u != 149 else ""))
L["note"] = L.portal_id.map(lambda i: PARENT.get(i, (0, 0, ""))[2])
L[["province", "portal_id", "district", "unit_id", "unit", "note"]].to_csv(os.path.join(OUT, "crosswalk.csv"), index=False)

# ---- 3. wheat: portal first, PBS book fills what the portal does not return ---------------------------------------
P = pd.read_csv(os.path.join(RAW, "pbs_portal_wheat_districts.csv"))[["portal_id", "harvest_year", "area_000ha", "production_000t"]]
P = P[(P.harvest_year >= 1982) & (P.area_000ha > 0)].assign(source="PBS portal")
B = pd.read_csv(os.path.join(RAW, "pbs_book_wheat_districts_1982_2009.csv")); B["portal_id"] = B.district.map(pid)
print("book names without a portal match (left out):", sorted(B[B.portal_id.isna()].district.unique()))
B = B.dropna(subset=["portal_id"]).astype({"portal_id": int}); B = B[(B.area_000ha > 0)]
B = B.groupby(["portal_id", "harvest_year"], as_index=False)[["area_000ha", "production_000t"]].sum().assign(source="PBS book 1981-82 to 2008-09")
both = P.merge(B, on=["portal_id", "harvest_year"], suffixes=("_portal", "_book"))
fill = B.merge(P[["portal_id", "harvest_year"]], on=["portal_id", "harvest_year"], how="left", indicator=True).query("_merge == 'left_only'").drop(columns="_merge")
W = pd.concat([P, fill], ignore_index=True).merge(L[["portal_id", "unit_id", "unit", "province", "district"]], on="portal_id")
W.sort_values(["portal_id", "harvest_year"]).round(3).to_csv(os.path.join(DATA, "wheat_by_district.csv"), index=False)      # district level, before adding to units
print("district-years from the portal:", len(P), "| filled from the PBS book:", len(fill),
      "|", fill.merge(L, on="portal_id").groupby("district").harvest_year.agg(["min", "max", "count"]).sort_values("count").tail(6).to_dict("index"))

# cross-checks between sources (same district, same year)
A = pd.read_csv(os.path.join(RAW, "amis_wheat_districts_2008_2014.csv")); A["portal_id"] = A.district.map(pid)
A = A.dropna(subset=["portal_id"]).astype({"portal_id": int}).pivot_table(index=["portal_id", "harvest_year"], columns="measure", values="total", aggfunc="sum").reset_index()
pa = P.merge(A, on=["portal_id", "harvest_year"], suffixes=("_portal", "_amis"))
C = pd.read_csv(os.path.join(RAW, "crs_punjab_wheat_2024_2025.csv"))
CN = {"Muree": "Rawalpindi", "Talagang": "Chakwal", "Wazirabad": "Gujranwala", "Kot Addu": "Muzaffargarh", "Taunsa": "Dera Ghazi Khan", "Muzzafargargh": "Muzaffargarh",
      "T.T. Singh": "Toba Tek Singh", "Rajan Pur": "Rajanpur"}
C["portal_id"] = C.district.map(lambda s: pid(CN.get(s, s)))
C = C.dropna(subset=["portal_id"]).astype({"portal_id": int}).groupby(["portal_id", "harvest_year"], as_index=False)[["area_000ha", "production_000t"]].sum()
pc = P.merge(C, on=["portal_id", "harvest_year"], suffixes=("_portal", "_crs"))
rows = []
for name, t, sfx in (("PBS portal vs PBS book, 1982-2009", both, "book"), ("PBS portal vs AMIS pages, 2008-2014", pa, "amis"), ("PBS portal vs CRS Punjab final estimate, 2024-2025", pc, "crs")):
    for m, tol in (("area_000ha", 0.5), ("production_000t", 1.5)):
        diff = (t[f"{m}_portal"] - t[f"{m}_{sfx}"]).abs()
        rows.append({"comparison": name, "measure": m, "district_years": len(t), "share_equal_within_rounding": round(float((diff <= tol).mean()), 3),
                     "share_within_5pct": round(float((diff / t[f"{m}_{sfx}"].clip(lower=1e-9) <= 0.05).mean()), 3),
                     "correlation": round(float(np.corrcoef(t[f"{m}_portal"], t[f"{m}_{sfx}"])[0, 1]), 4)})
X = pd.DataFrame(rows); X.to_csv(os.path.join(OUT, "crosscheck_sources.csv"), index=False); print(X.to_string(index=False))

# units: add children to parents
U = W.groupby(["province", "unit_id", "unit", "harvest_year"], as_index=False).agg(area_000ha=("area_000ha", "sum"), production_000t=("production_000t", "sum"),
                                                                                  n_districts=("portal_id", "nunique"), source=("source", lambda s: " + ".join(sorted(set(s)))))
U["yield_t_ha"] = U.production_000t / U.area_000ha

# ---- 4. rain-fed flag ----------------------------------------------------------------------------------------------
I = pd.read_csv(os.path.join(RAW, "amis_wheat_districts_2008_2014.csv")); I = I[(I.measure == "area_000ha") & I.unirrigated.notna()].copy()
I["portal_id"] = I.district.map(pid); I = I.dropna(subset=["portal_id"]).astype({"portal_id": int}).merge(L[["portal_id", "unit_id"]], on="portal_id")
I.groupby("portal_id", as_index=False)[["irrigated", "unirrigated"]].sum().round(2).to_csv(os.path.join(DATA, "wheat_area_irrigated_unirrigated_2011_2014.csv"), index=False)
off = I.groupby("unit_id")[["irrigated", "unirrigated", "total"]].sum(); off["unirrigated_share_official"] = off.unirrigated / (off.irrigated + off.unirrigated)
K = pd.read_csv(os.path.join(DATA, "cropland_classes_by_district.csv")).merge(L[["portal_id", "unit_id"]], on="portal_id")
K["crop_px"] = K[[f"class_{i}" for i in range(1, 6)]].sum(axis=1); K["irr_px"] = K.class_1 + K.class_2
g = K.groupby("unit_id")[["crop_px", "irr_px"]].sum(); g["rainfed_share_gfsad"] = 1 - g.irr_px / g.crop_px
units = U.groupby(["province", "unit_id", "unit"], as_index=False).agg(first_year=("harvest_year", "min"), last_year=("harvest_year", "max"),
        years_2001_on=("harvest_year", lambda s: int((s >= 2001).sum())), mean_area_000ha_2016_2025=("area_000ha", lambda s: float("nan")))
recent = U[U.harvest_year >= 2016].groupby("unit_id").agg(mean_area_000ha_2016_2025=("area_000ha", "mean"), mean_yield_t_ha_2016_2025=("yield_t_ha", "mean"))
units = units.drop(columns="mean_area_000ha_2016_2025").merge(recent, on="unit_id", how="left").merge(off[["unirrigated_share_official"]], on="unit_id", how="left") \
    .merge(g[["crop_px", "rainfed_share_gfsad"]], on="unit_id", how="left")
units["flag_source"] = np.where(units.unirrigated_share_official.notna(), "official wheat area 2010-11 to 2013-14 (AMIS pages)", "GFSAD1000 cropland classes")
share = units.unirrigated_share_official.fillna(units.rainfed_share_gfsad)
units["rainfed"] = (share >= 0.5).astype(int); units["rainfed_share_used"] = share.round(3)
units.round(3).to_csv(os.path.join(DATA, "units.csv"), index=False)
print("units:", len(units), "| rain-fed:", int(units.rainfed.sum()), "| by province:", units.groupby("province").rainfed.agg(["size", "sum"]).to_dict("index"))
print("agreement of the two flags where both exist:", round(float(((units.unirrigated_share_official >= .5) == (units.rainfed_share_gfsad >= .5))[units.unirrigated_share_official.notna()].mean()), 3))

# ---- 5. climate: districts -> units, weighted by cropland pixels ----------------------------------------------------
Cl = pd.read_csv(os.path.join(DATA, "climate_by_district.csv")).merge(K[["portal_id", "unit_id", "crop_px"]], on="portal_id")
val = [c for c in Cl.columns if c not in ("portal_id", "harvest_year", "unit_id", "crop_px")]
def wmean(gp):
    w = gp.crop_px.values; out = {}
    for c in val:
        v = gp[c].values; ok = ~np.isnan(v) & (w > 0); out[c] = float(np.sum(v[ok] * w[ok]) / np.sum(w[ok])) if ok.any() else np.nan
    return pd.Series(out)
CU = Cl.groupby(["unit_id", "harvest_year"]).apply(wmean, include_groups=False).reset_index()
for v, pre in (("", "rain_"), ("2", "rain2_")):                         # season totals; empty if any month is missing
    CU[f"rain{v}_on"] = CU[[pre + "oct", pre + "nov"]].sum(axis=1, min_count=2)
    CU[f"rain{v}_ond"] = CU[[pre + "oct", pre + "nov", pre + "dec"]].sum(axis=1, min_count=3)
    CU[f"rain{v}_nf"] = CU[[pre + "nov", pre + "dec", pre + "jan", pre + "feb"]].sum(axis=1, min_count=4)
    CU[f"rain{v}_nm"] = CU[[pre + "nov", pre + "dec", pre + "jan", pre + "feb", pre + "mar"]].sum(axis=1, min_count=5)

# ---- 6. merge everything ---------------------------------------------------------------------------------------------
E = pd.read_csv(os.path.join(DATA, "enso_by_harvest_year.csv"))
grid = pd.MultiIndex.from_product([units.unit_id, range(1982, 2028)], names=["unit_id", "harvest_year"]).to_frame(index=False)
panel = grid.merge(units[["province", "unit_id", "unit", "rainfed", "rainfed_share_used"]], on="unit_id").merge(
    U[["unit_id", "harvest_year", "area_000ha", "production_000t", "yield_t_ha", "n_districts", "source"]], on=["unit_id", "harvest_year"], how="left").merge(
    CU, on=["unit_id", "harvest_year"], how="left").merge(E, on="harvest_year", how="left")
panel.round(4).to_csv(os.path.join(DATA, "panel.csv"), index=False)
print("panel rows:", len(panel), "| unit-years with yield:", int(panel.yield_t_ha.notna().sum()), "| years:", int(panel[panel.yield_t_ha.notna()].harvest_year.min()), "-",
      int(panel[panel.yield_t_ha.notna()].harvest_year.max()))

src = pd.concat([pd.read_csv(os.path.join(RAW, "sources_portal.csv")), pd.DataFrame([
    {"table": "district wheat, all provinces, 1981-82 to 2008-09 (Tables 7-10)", "url": "https://www.pbs.gov.pk/wp-content/uploads/2020/07/area_and_production_by_districts_for_28_years.pdf",
     "page": "https://www.pbs.gov.pk/agriculture-sector-of-pakistan-importance-role-key-statistics/", "publisher": "Federal Bureau of Statistics (now PBS), Crops Area and Production by Districts, Volume I"},
    {"table": "district wheat 2007-08, 2008-09", "url": "http://www.amis.pk/Agristatistics/DistrictWise/Wheat.html", "page": "http://www.amis.pk/Agristatistics/DistrictWise/DistrictWiseData.aspx", "publisher": "AMIS Punjab"},
    {"table": "district wheat 2010-11, 2011-12, irrigated and un-irrigated", "url": "http://www.amis.pk/Agristatistics/DistrictWise/2010-2012/Wheat.html", "page": "http://www.amis.pk/Agristatistics/DistrictWise/DistrictWiseData.aspx", "publisher": "AMIS Punjab"},
    {"table": "district wheat 2012-13, 2013-14, irrigated and un-irrigated", "url": "http://www.amis.pk/Agristatistics/DistrictWise/2012-2014/Wheat.html", "page": "http://www.amis.pk/Agristatistics/DistrictWise/DistrictWiseData.aspx", "publisher": "AMIS Punjab"},
    {"table": "Punjab final estimate of wheat 2024-25 with 2023-24", "url": "http://www.amis.pk/Agristatistics/DistrictWise/Kharif%20%20Rabi%20Estimates%20in%20Punjab%202024-25.pdf", "page": "http://www.amis.pk/Agristatistics/DistrictWise/DistrictWiseData.aspx", "publisher": "Crop Reporting Service Punjab, posted by AMIS Punjab"},
    {"table": "district shapes", "url": "https://na.data.gov.pk/Scripts/polygons/Districts.json", "page": "https://na.data.gov.pk/crops/home", "publisher": "Pakistan Bureau of Statistics"},
    {"table": "ONI", "url": "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt", "page": "https://www.cpc.ncep.noaa.gov/", "publisher": "NOAA Climate Prediction Center"},
    {"table": "RONI", "url": "https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt", "page": "https://www.cpc.ncep.noaa.gov/", "publisher": "NOAA Climate Prediction Center"},
])], ignore_index=True)
src.to_csv(os.path.join(OUT, "sources.csv"), index=False)
