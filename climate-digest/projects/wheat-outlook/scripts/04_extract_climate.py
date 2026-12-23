"""Step 4. Climate and greenness by district and harvest year, through Google Earth Engine.

Harvest year y means the crop sown in Oct-Dec of y-1 and cut in Apr-May of y.
For each of the 156 portal districts, averaged over cropland pixels only (GFSAD1000 classes 1 to 5, 1 km):
  rain_oct ... rain_mar     monthly rain, mm, CHIRPS v3 pentads (UCSB-CHC/CHIRPS/V3/PENTAD)
  rain2_oct ... rain2_mar   the same from CHIRPS v2 (UCSB-CHG/CHIRPS/PENTAD), kept as a check; v2 ends after Dec 2026
  tmax_feb, tmax_mar        mean daily maximum 2 m air temperature, deg C, ERA5-Land (ECMWF/ERA5_LAND/DAILY_AGGR)
  hot30_mar                 number of March days with a maximum of 30 deg C or more
  ndvi_t033, ndvi_t049      Terra MOD13A2 16-day NDVI, composites starting 2 Feb and 18 Feb (good and marginal pixels only)
  ndvi_a041, ndvi_a057      Aqua MYD13A2 16-day NDVI, composites starting 10 Feb and 26 Feb
Months that are not yet in the archive are left empty (today: December 2026 onward).

Output: data/climate_by_district.csv, data/cropland_classes_by_district.csv
Run: python3 scripts/04_extract_climate.py      (about 10 minutes; needs EE_PROJECT and EE_SERVICE_ACCOUNT_KEY, see ../../tools/ee_auth.py)
     YEARS=2027 python3 scripts/04_extract_climate.py   refreshes one harvest year only (used for the updates)
"""
import calendar, concurrent.futures as cf, datetime as dt, json, os, sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "data")
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools")); import ee_auth; ee = ee_auth.init()

shapes = json.load(open(os.path.join(DATA, "districts_1km.geojson")))["features"]
fc = ee.FeatureCollection([ee.Feature(ee.Geometry(f["geometry"]), {"pid": f["properties"]["portal_id"]}) for f in shapes])
lc = ee.Image("USGS/GFSAD1000_V1").select("landcover"); crop = lc.gte(1).And(lc.lte(5))
C3 = ee.ImageCollection("UCSB-CHC/CHIRPS/V3/PENTAD").select("precipitation")
C2 = ee.ImageCollection("UCSB-CHG/CHIRPS/PENTAD").select("precipitation")
E5 = ee.ImageCollection("ECMWF/ERA5_LAND/DAILY_AGGR").select("temperature_2m_max")
TERRA = ee.ImageCollection("MODIS/061/MOD13A2"); AQUA = ee.ImageCollection("MODIS/061/MYD13A2")

def last_day(col): return dt.datetime.fromtimestamp(col.aggregate_max("system:time_start").getInfo() / 1000, dt.timezone.utc).date()
def feb_dates(col):
    ts = col.filter(ee.Filter.calendarRange(2, 2, "month")).aggregate_array("system:time_start").getInfo()
    return {dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc).strftime("%Y-%m-%d") for t in ts}
LAST = {"c3": last_day(C3), "c2": last_day(C2), "e5": last_day(E5)}
FEB = {"t": feb_dates(TERRA), "a": feb_dates(AQUA)}
print("archives end:", LAST, "| last Terra Feb composite:", max(FEB["t"]), "| last Aqua:", max(FEB["a"]), flush=True)
MONTHS = [("oct", -1, 10), ("nov", -1, 11), ("dec", -1, 12), ("jan", 0, 1), ("feb", 0, 2), ("mar", 0, 3)]

def month_ok(key, yy, mm):                     # is the whole month in the archive?
    if key == "e5": return LAST[key] >= dt.date(yy, mm, calendar.monthrange(yy, mm)[1])
    return LAST[key] >= dt.date(yy, mm, 26)    # pentads start on days 1, 6, 11, 16, 21, 26
def nxt(yy, mm): return (yy + 1, 1) if mm == 12 else (yy, mm + 1)

def year_image(y):
    bands = []
    for name, off, mm in MONTHS:
        yy = y + off; a = f"{yy}-{mm:02d}-01"; ny, nm = nxt(yy, mm); b = f"{ny}-{nm:02d}-01"
        if month_ok("c3", yy, mm): bands.append(C3.filterDate(a, b).sum().rename(f"rain_{name}"))
        if month_ok("c2", yy, mm): bands.append(C2.filterDate(a, b).sum().rename(f"rain2_{name}"))
        if name in ("feb", "mar") and month_ok("e5", yy, mm):
            d = E5.filterDate(a, b)
            bands.append(d.mean().subtract(273.15).rename(f"tmax_{name}"))
            if name == "mar": bands.append(d.map(lambda i: i.gte(303.15)).sum().rename("hot30_mar"))
    for sat, col, doys in (("t", TERRA, (33, 49)), ("a", AQUA, (41, 57))):
        for doy in doys:
            day = (dt.date(y, 1, 1) + dt.timedelta(days=doy - 1)).isoformat()
            if day in FEB[sat] or (day[5:7] == "02" and day in FEB[sat]):
                im = col.filterDate(day, (dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()).first()
                bands.append(im.select("NDVI").updateMask(im.select("SummaryQA").lte(1)).multiply(0.0001).rename(f"ndvi_{sat}{doy:03d}"))
    return ee.Image.cat(bands).updateMask(crop) if bands else None

def pull(y):
    im = year_image(y)
    if im is None: return []
    for attempt in range(4):
        try:
            feats = im.reduceRegions(fc, ee.Reducer.mean(), scale=1000, tileScale=4).getInfo()["features"]; break
        except Exception as e:
            if attempt == 3: raise
            print("retry", y, str(e)[:100], flush=True)
    out = []
    for f in feats:
        p = f["properties"]; out.append({"portal_id": p.pop("pid"), "harvest_year": y, **p})
    print("done", y, len(out), flush=True); return out

years = [int(v) for v in os.environ["YEARS"].split(",")] if os.environ.get("YEARS") else list(range(1982, 2028))
rows = []
with cf.ThreadPoolExecutor(6) as ex:
    for r in ex.map(pull, years): rows += r
new = pd.DataFrame(rows)
path = os.path.join(DATA, "climate_by_district.csv")
if os.environ.get("YEARS") and os.path.exists(path):                       # refresh only the requested years
    old = pd.read_csv(path); new = pd.concat([old[~old.harvest_year.isin(years)], new])
cols = ["portal_id", "harvest_year"] + sorted(c for c in new.columns if c not in ("portal_id", "harvest_year"))
new[cols].sort_values(["portal_id", "harvest_year"]).round(4).to_csv(path, index=False)
print("rows:", len(new), "| columns:", cols)

if not os.environ.get("YEARS"):                                             # cropland classes per district, counted once
    h = lc.reduceRegions(fc, ee.Reducer.frequencyHistogram(), scale=1000, tileScale=4).getInfo()["features"]
    k = pd.DataFrame([{"portal_id": f["properties"]["pid"], **{f"class_{int(float(c))}": n for c, n in f["properties"]["histogram"].items()}} for f in h]).fillna(0)
    k.round(1).sort_values("portal_id").to_csv(os.path.join(DATA, "cropland_classes_by_district.csv"), index=False)
    print(k.drop(columns="portal_id").sum().round(0).to_dict())
