"""Earth Engine queries for the climate risk screen. One function per indicator.

Every function takes a list of sites ({"id", "name", "lat", "lon"}) and returns {site id: {field: value}}.
Nothing in this file classifies anything: classes come from thresholds.py.

Datasets (all checked in the Earth Engine catalogue on 23 Dec 2026; licences are listed in README.md):
  JRC/CEMS_GLOFAS/FloodHazard/v2_1   modelled river flood depth, 7 return periods, 3 arc-seconds (about 90 m)
  WWF/HydroSHEDS/15ACC               area drained by each stream cell, 15 arc-seconds (added 27 Dec 2026, for the flash flood note)
  JRC/GSW1_4/GlobalSurfaceWater      surface water occurrence 1984-2021 from Landsat, 30 m
  JRC/GSW1_4/YearlyHistory           water class per year 1984-2021 from Landsat, 30 m
  COPERNICUS/S1_GRD                  Sentinel-1 radar, used for the flood of August-September 2022
  USGS/SRTMGL1_003                   elevation, 30 m (slope filter for the radar method; grid-cell height check)
  ECMWF/ERA5_LAND/DAILY_AGGR         daily maximum air temperature at 2 m, 0.1 degrees (about 9 to 11 km)
  UCSB-CHC/CHIRPS/V3/DAILY_RNL and PENTAD   rainfall, CHIRPS version 3, 0.05 degrees (about 5.5 km), used from 1999
                                     (CHIRPS version 2, used in the atlas, stops being produced after December 2026)
  WRI/Aqueduct_Water_Risk/V4/baseline_annual   baseline water stress per sub-basin
  NASA/GDDP-CMIP6                    downscaled daily climate projections, 0.25 degrees (about 25 km)
  UCSB-CHG/CHIRTS/DAILY              second source for heat, daily maximum temperature, 0.05 degrees, 1983-2016
  COPERNICUS/DEM/GLO30_2024_1        elevation and ocean mask, 30 m (coast section, flash flood note)
Optional, off by default because its licence is non-commercial (CC BY-NC 4.0):
  GLOBAL_FLOOD_DB/MODIS_EVENTS/V1    Global Flood Database, 913 flood events 2000-2018, 250 m
"""
import os
import sys
import time
import warnings
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- fixed settings (also quoted in thresholds.md)
BUFFER_M = 500                       # "near the site" means within 500 m
WIDE_M = 2000                        # wider look for observed water only (radar cannot see water between buildings)
RETURN_PERIODS = (10, 100, 500)      # years
HEAT_C = (35, 40, 45)                # degrees Celsius
HEAT_YEARS = (1991, 2025)            # full calendar years read from ERA5-Land
BASE_YEARS = (1991, 2020)            # the climate normal period used by WMO
LAST10 = (2016, 2025)
RAIN_YEARS = (1999, 2025)            # calendar years of CHIRPS; rain years run July to June and start in these years
#                                      Not from 1981: version 3 shows false storms over Pakistan before July 1998,
#                                      when global archives lack satellite images from above the Indian Ocean (see ../chirps-switch/README.md)
RAIN_BASE = (1999, 2025)             # the "normal" for both rain indicators: the whole clean record
RAIN_LAST10 = (2016, 2025)           # rain years 2016/17 to 2025/26
DRY_SHARE = 0.75                     # a rain year "fails" when it brings under 75% of the baseline mean
WATER_YEARS = (2000, 2021)           # Landsat yearly water history used for flood years
RARE_WATER_PCT = 25                  # "normally dry": water returned in under 25% of years (JRC recurrence)
FLOOD22 = ("2022-08-20", "2022-09-16", "2021-08-20", "2021-09-16")
FUTURE_BASE = (1995, 2014)
FUTURE_2040S = (2036, 2055)
SCENARIOS = ("ssp245", "ssp585")
MODELS = ("ACCESS-CM2", "EC-Earth3", "GFDL-ESM4", "INM-CM5-0", "IPSL-CM6A-LR",
          "MIROC6", "MPI-ESM1-2-HR", "MRI-ESM2-0", "NorESM2-MM", "UKESM1-0-LL")
COAST_KM = 20
HEAT_CHECK_YEARS = (2007, 2016)     # the last ten years of the second heat source (CHIRTS-daily ends in 2016)
LAPSE_C_PER_KM = 6.5                 # standard lapse rate, used only for the height-adjusted heat estimate
HEIGHT_GAP_M = 300                   # adjust heat counts when the grid cell and the site differ by more than this
FLOOD_SHARE_2KM = 0.02               # a "flood year": water on 2% or more of normally dry land within 2 km
FLOOD_SHARE_500M = 0.05              # or on 5% or more within 500 m
THREADS = int(os.environ.get("THREADS", "5"))

IDS = {
    "flood_model": "JRC/CEMS_GLOFAS/FloodHazard/v2_1",
    "rivers": "WWF/HydroSHEDS/15ACC",
    "gsw": "JRC/GSW1_4/GlobalSurfaceWater",
    "gsw_yearly": "JRC/GSW1_4/YearlyHistory",
    "s1": "COPERNICUS/S1_GRD",
    "srtm": "USGS/SRTMGL1_003",
    "era5": "ECMWF/ERA5_LAND/DAILY_AGGR",
    "chirps_daily": "UCSB-CHC/CHIRPS/V3/DAILY_RNL",
    "chirps_pentad": "UCSB-CHC/CHIRPS/V3/PENTAD",
    "aqueduct": "WRI/Aqueduct_Water_Risk/V4/baseline_annual",
    "gddp": "NASA/GDDP-CMIP6",
    "dem": "COPERNICUS/DEM/GLO30_2024_1",
    "chirts": "UCSB-CHG/CHIRTS/DAILY",
    "gfd": "GLOBAL_FLOOD_DB/MODIS_EVENTS/V1",
}
ERA_GRID = [0.1, 0, -180.05, 0, -0.1, 90.05]          # ERA5-Land's own grid in Earth Engine
CHIRPS_GRID = [0.05, 0, -180, 0, -0.05, 60]
GDDP_GRID = [0.25, 0, -180, 0, -0.25, 90]

_ee = None


def ee_init():
    """Sign in once. Uses the repository's tools/ee_auth.py when it is there, else default credentials."""
    global _ee
    if _ee is not None:
        return _ee
    warnings.filterwarnings("ignore")
    sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
    for k in range(30):                  # Earth Engine may refuse even the sign-in when the project is rate limited
        try:
            try:
                import ee_auth  # type: ignore
                ee = ee_auth.init()
            except ImportError:
                import ee  # type: ignore
                ee.Initialize(project=os.environ.get("EE_PROJECT"))
            break
        except Exception as e:  # noqa: BLE001
            if "Too Many Requests" not in str(e) or k == 29:
                raise
            time.sleep(10)
    ee.data.setDeadline(290000)
    _ee = ee
    return ee


def _busy(e):
    m = str(e).lower()
    return "too many requests" in m or "concurrency" in m or "quota" in m or "rate limit" in m or "429" in m


def info(obj):
    """getInfo that waits out Earth Engine's rate limits instead of treating them as a failure."""
    for k in range(40):
        try:
            return obj.getInfo()
        except Exception as e:  # noqa: BLE001
            if not _busy(e):
                raise
            time.sleep(min(60, 5 + 5 * k))
    raise RuntimeError("Earth Engine rate limited for too long")


def _points(ee, sites):
    return ee.FeatureCollection([ee.Feature(ee.Geometry.Point([s["lon"], s["lat"]]), {"sid": s["id"]}) for s in sites])


def _buffers(ee, sites, radius):
    return ee.FeatureCollection([ee.Feature(ee.Geometry.Point([s["lon"], s["lat"]]).buffer(radius), {"sid": s["id"]}) for s in sites])


def _rows(fc):
    """{site id: properties} from a reduced FeatureCollection."""
    out = {}
    for f in info(fc.select([".*"], None, False))["features"]:
        p = dict(f["properties"])
        out[p.pop("sid")] = p
    return out


def _merge(*tables):
    out = {}
    for t in tables:
        for sid, row in t.items():
            out.setdefault(sid, {}).update(row)
    return out


def _parallel(jobs):
    """Run zero-argument functions in a few threads and return their results in order."""
    with ThreadPoolExecutor(THREADS) as ex:
        return list(ex.map(lambda fn: fn(), jobs))


# ---------------------------------------------------------------- 1a. river flood, modelled
def flood_model(sites):
    """Modelled river flood depth in metres for the 1-in-10, 1-in-100 and 1-in-500 year flood: at the site's own
    90 m cell (fl_site_rpN) and the deepest cell within 500 m (fl_max_rpN). Cells the model leaves dry are 0.
    Cells the maps mark as permanent water (river channel, lake, sea inlet) are left out, and their share of the
    500 m circle is returned as fl_perm500. fl_spurious = 1 when the maps flag depths near the site as unreliable."""
    ee = ee_init()
    col = ee.ImageCollection(IDS["flood_model"])
    proj = col.first().select("RP100_depth").projection()
    bands = [f"RP{rp}_depth" for rp in RETURN_PERIODS]
    mos = col.mosaic()
    perm = mos.select("permanent_water_class").unmask(0).gt(0)
    img = mos.select(bands).unmask(0).updateMask(perm.Not()).unmask(0)
    extra = ee.Image.cat([perm.rename("fl_perm500"), mos.select("spurious_depth_category").unmask(0).gt(0).rename("fl_spurious")])
    pts, buf = _points(ee, sites), _buffers(ee, sites, BUFFER_M)
    jobs = [
        lambda: _rows(img.rename([f"fl_site_rp{rp}" for rp in RETURN_PERIODS]).reduceRegions(pts, ee.Reducer.first(), crs=proj)),
        lambda: _rows(img.rename([f"fl_max_rp{rp}" for rp in RETURN_PERIODS]).addBands(extra.select("fl_spurious"))
                      .reduceRegions(buf, ee.Reducer.max(), crs=proj)),
        lambda: _rows(extra.select("fl_perm500").reduceRegions(buf, ee.Reducer.mean().setOutputs(["fl_perm500"]), crs=proj)),
    ]
    return _merge(*_parallel(jobs))


# ---------------------------------------------------------------- 1a-2. small rivers that the flood maps leave out
def small_rivers(sites):
    """up_km2: the area drained by the largest stream within 500 m (HydroSHEDS, cells of about 450 m).
    relief_5km: highest minus lowest ground within 5 km, in metres (Copernicus GLO-30 read at 90 m). The screen uses it
    to tell hilly sites, where flash floods happen, from the plains, where HydroSHEDS draws streams that do not exist."""
    ee = ee_init()
    acc = ee.Image(IDS["rivers"]).select("b1")
    km2 = acc.multiply(ee.Image.pixelArea().reproject(acc.projection())).divide(1e6).rename("up_km2")
    dem = ee.ImageCollection(IDS["dem"]).select("DEM").mosaic().setDefaultProjection("EPSG:4326", None, 30)
    jobs = [lambda: _rows(km2.reduceRegions(_buffers(ee, sites, BUFFER_M), ee.Reducer.max().setOutputs(["up_km2"]), 100)),
            lambda: _rows(dem.reduceRegions(_buffers(ee, sites, 5000), ee.Reducer.minMax(), 90))]
    return {sid: {"up_km2": r.get("up_km2"), "relief_5km": r["max"] - r["min"] if r.get("max") is not None else None}
            for sid, r in _merge(*_parallel(jobs)).items()}


# ---------------------------------------------------------------- 1b. water that satellites saw
def flood22_image(ee):
    """1 where Sentinel-1 radar saw new open water between 20 August and 15 September 2022 (100 m pixels).
    Same rule as projects/atlas/flood22.py, minus its height-above-drainage filter (that layer, MERIT Hydro, is
    non-commercial unless results are republished under ODbL). The slope filter does that job here."""
    s1 = ee.ImageCollection(IDS["s1"]).filter(ee.Filter.eq("instrumentMode", "IW")) \
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV")).select("VV")
    p100 = dict(crs="EPSG:4326", scale=92.766)

    def low(a, b):   # lowest VV in the window, read at 100 m (averaging there removes most speckle)
        return s1.filterDate(a, b).map(lambda i: i.updateMask(i.gt(-40))).min().reproject(**p100)

    wet22, wet21 = low(FLOOD22[0], FLOOD22[1]), low(FLOOD22[2], FLOOD22[3])
    season = ee.Image(IDS["gsw"]).select("seasonality").unmask(0)
    slope = ee.Terrain.slope(ee.Image(IDS["srtm"]))
    return wet22.lt(-17).And(wet21.subtract(wet22).gte(3)).And(season.lt(3)).And(slope.lt(5)).unmask(0).rename("w22")


def water_observed(sites):
    """Water seen by satellites at and around each site.

    occ_site, occ_max500   JRC surface-water occurrence (% of clear Landsat views with water, 1984-2021)
    perm_share500          share of the land within 500 m that is water in half or more of the views
    wy_YYYY, wk_YYYY       share of the land within 500 m (wy) and within 2 km (wk) that Landsat mapped as water in
                           year YYYY (2000-2021), counting only pixels that are normally dry (water returns in
                           under 25% of years)
    ws_YYYY                the same test for the site's own 30 m pixel (0 or 1)
    s1_site, s1_share500, s1_share2km   the 2022 flood from radar: the site's own 100 m pixel (0 or 1) and the
                           share of land within 500 m and within 2 km
    """
    ee = ee_init()
    gsw = ee.Image(IDS["gsw"])
    occ = gsw.select("occurrence").unmask(0)
    rare = gsw.select("recurrence").unmask(0).lt(RARE_WATER_PCT)
    yearly = ee.ImageCollection(IDS["gsw_yearly"])
    years = list(range(WATER_YEARS[0], WATER_YEARS[1] + 1))
    wet = ee.Image.cat([yearly.filter(ee.Filter.eq("year", y)).first().select("waterClass").gte(2).And(rare).unmask(0)
                        for y in years])
    pts, buf, wide = _points(ee, sites), _buffers(ee, sites, BUFFER_M), _buffers(ee, sites, WIDE_M)
    w22 = flood22_image(ee)
    jobs = [
        lambda: _rows(ee.Image.cat([occ.rename("occ_site"), wet.rename([f"ws_{y}" for y in years])])
                      .reduceRegions(pts, ee.Reducer.first(), scale=30)),
        lambda: _rows(occ.rename("occ_max500").reduceRegions(buf, ee.Reducer.max().setOutputs(["occ_max500"]), scale=30)),
        lambda: _rows(ee.Image.cat([occ.gte(50).rename("perm_share500"), wet.rename([f"wy_{y}" for y in years])])
                      .reduceRegions(buf, ee.Reducer.mean(), scale=30)),
        lambda: _rows(wet.rename([f"wk_{y}" for y in years]).reduceRegions(wide, ee.Reducer.mean(), scale=30)),
        lambda: _rows(w22.rename("s1_site").reduceRegions(pts, ee.Reducer.first().setOutputs(["s1_site"]), crs="EPSG:4326", scale=92.766)),
        lambda: _rows(w22.rename("s1_share500").reduceRegions(buf, ee.Reducer.mean().setOutputs(["s1_share500"]), crs="EPSG:4326", scale=92.766)),
        lambda: _rows(w22.rename("s1_share2km").reduceRegions(wide, ee.Reducer.mean().setOutputs(["s1_share2km"]), crs="EPSG:4326", scale=92.766)),
    ]
    return _merge(*_parallel(jobs))


def gfd_events(sites):
    """NON-COMMERCIAL DATA (CC BY-NC 4.0). Years 2000-2018 in which the Global Flood Database mapped flood water
    within 500 m: gfd_YYYY = share of land within 500 m, keeping floods of 3 days or more and dropping permanent
    water (the filter used in projects/atlas/layers.py, without its height-above-drainage test)."""
    ee = ee_init()
    gfd = ee.ImageCollection(IDS["gfd"])
    years = list(range(2000, 2019))

    def year(y):
        c = gfd.filterDate(f"{y}-01-01", f"{y + 1}-01-01")
        return c.map(lambda i: i.select("flooded").And(i.select("duration").gte(3)).And(i.select("jrc_perm_water").Not())) \
            .max().unmask(0).rename(f"gfd_{y}")

    img = ee.Image.cat([year(y) for y in years])
    return _rows(img.reduceRegions(_buffers(ee, sites, BUFFER_M), ee.Reducer.mean(), scale=250))


# ---------------------------------------------------------------- 2. heat
def heat(sites):
    """Days per calendar year with a daily maximum of 35, 40 and 45 degrees C or more (hNN_YYYY), 1991-2025,
    from ERA5-Land. heat_filled = 1 when the site's own cell is sea in ERA5-Land and the mean of the land cells
    around it (3 x 3) was used. cell_elev_m is the mean height of the 0.1 degree cell, site_elev_m the height at the
    site (SRTM), to show when the cell is much higher or lower than the site."""
    ee = ee_init()
    era = ee.ImageCollection(IDS["era5"]).select("temperature_2m_max")
    pts = _points(ee, sites)

    def block(y0, y1):
        def one(y):
            c = era.filterDate(f"{y}-01-01", f"{y + 1}-01-01")
            return ee.Image.cat([c.map(lambda i, t=t: i.gte(273.15 + t)).sum().rename(f"h{t}_{y}") for t in HEAT_C])
        raw = ee.Image.cat([one(y) for y in range(y0, y1 + 1)]).setDefaultProjection("EPSG:4326", ERA_GRID)
        fill = raw.focalMean(1, "square", "pixels").rename(raw.bandNames().map(lambda b: ee.String(b).cat("_f")))
        return _rows(ee.Image.cat([raw, fill]).reduceRegions(pts, ee.Reducer.first(), crs="EPSG:4326", crsTransform=ERA_GRID))

    spans = [(y, min(y + 4, HEAT_YEARS[1])) for y in range(HEAT_YEARS[0], HEAT_YEARS[1] + 1, 5)]
    table = _merge(*_parallel([lambda a=a, b=b: block(a, b) for a, b in spans]))
    out = {}
    for sid, row in table.items():
        raw = {k: v for k, v in row.items() if not k.endswith("_f")}
        filled = any(v is None for v in raw.values())
        out[sid] = {k: (row.get(k + "_f") if filled else v) for k, v in raw.items()}
        out[sid]["heat_filled"] = int(filled)

    # height of the grid cell against the height of the site
    srtm = ee.Image(IDS["srtm"])
    cells = []
    for s in sites:
        x0 = ERA_GRID[2] + 0.1 * int((s["lon"] - ERA_GRID[2]) // 0.1)
        y1 = ERA_GRID[5] - 0.1 * int((ERA_GRID[5] - s["lat"]) // 0.1)
        cells.append(ee.Feature(ee.Geometry.Rectangle([x0, y1 - 0.1, x0 + 0.1, y1], None, False), {"sid": s["id"]}))
    cell = _rows(srtm.rename("cell_elev_m").reduceRegions(ee.FeatureCollection(cells), ee.Reducer.mean().setOutputs(["cell_elev_m"]), scale=300))
    site = _rows(srtm.rename("site_elev_m").reduceRegions(pts, ee.Reducer.first().setOutputs(["site_elev_m"]), scale=30))
    out = _merge(out, cell, site)

    # Height-adjusted estimate where the cell and the site differ by more than HEIGHT_GAP_M: the same daily values,
    # shifted by 6.5 degrees C per km of height difference (a textbook average, not a local measurement).
    def adjusted(s, shift):
        def block(y0, y1):
            def one(y):
                c = era.filterDate(f"{y}-01-01", f"{y + 1}-01-01")
                return ee.Image.cat([c.map(lambda i, t=t: i.gte(273.15 + t - shift)).sum().rename(f"a{t}_{y}") for t in HEAT_C])
            img = ee.Image.cat([one(y) for y in range(y0, y1 + 1)]).setDefaultProjection("EPSG:4326", ERA_GRID)
            if out[s["id"]]["heat_filled"]:
                img = img.focalMean(1, "square", "pixels")
            return info(img.reduceRegion(ee.Reducer.first(), ee.Geometry.Point([s["lon"], s["lat"]]), crs="EPSG:4326", crsTransform=ERA_GRID))
        row = {}
        for part in [block(a, b) for a, b in spans]:
            row.update(part)
        return s["id"], row

    jobs = []
    for s in sites:
        r = out[s["id"]]
        if r.get("cell_elev_m") is None or r.get("site_elev_m") is None or r["heat_filled"]:
            continue
        gap = r["cell_elev_m"] - r["site_elev_m"]          # positive: the cell is higher, so cooler, than the site
        if abs(gap) > HEIGHT_GAP_M:
            jobs.append(lambda s=s, gap=gap: adjusted(s, LAPSE_C_PER_KM * gap / 1000.0))
    for sid, row in _parallel(jobs):
        out[sid].update(row)
        out[sid]["heat_adjusted"] = 1
    return out


def heat_check(sites):
    """Second source for heat: mean days a year at 35, 40 and 45 degrees C or more in 2007-2016 from CHIRTS-daily
    (0.05 degrees, built from satellite infrared, station records and ERA5). Fields ch35, ch40, ch45.
    The screen compares these with ERA5-Land for the same ten years (see thresholds.py)."""
    ee = ee_init()
    col = ee.ImageCollection(IDS["chirts"]).select("maximum_temperature")
    pts = _points(ee, sites)
    y0, y1 = HEAT_CHECK_YEARS

    def block(a, b):
        c = col.filterDate(f"{a}-01-01", f"{b + 1}-01-01")
        img = ee.Image.cat([c.map(lambda i, t=t: i.gte(t)).sum().rename(f"n{t}") for t in HEAT_C])
        return _rows(img.reduceRegions(pts, ee.Reducer.first(), crs="EPSG:4326", crsTransform=[0.05, 0, -180, 0, -0.05, 70]))

    parts = _parallel([lambda a=a: block(a, min(a + 1, y1)) for a in range(y0, y1 + 1, 2)])
    out = {}
    for s in sites:
        row = {}
        for t in HEAT_C:
            vals = [p.get(s["id"], {}).get(f"n{t}") for p in parts]
            row[f"ch{t}"] = None if any(v is None for v in vals) else sum(vals) / (y1 - y0 + 1)
        out[s["id"]] = row
    return out


# ---------------------------------------------------------------- 3 and 4. heavy rain and failed rains
def rain(sites):
    """rx_YYYY: the wettest day of calendar year YYYY in mm (CHIRPS v3 daily, ERA5-based split), 1999-2025.
    r5_YYYY: the wettest pentad (CHIRPS's own 5 or 6 day step) of calendar year YYYY in mm.
    ry_YYYY: rain in the rain year that starts on 1 July YYYY, in mm (CHIRPS v3 pentads), 1999/2000-2025/26."""
    ee = ee_init()
    daily = ee.ImageCollection(IDS["chirps_daily"])
    pentad = ee.ImageCollection(IDS["chirps_pentad"])
    pts = _points(ee, sites)

    def rx(y0, y1):
        img = ee.Image.cat([daily.filterDate(f"{y}-01-01", f"{y + 1}-01-01").max().rename(f"rx_{y}") for y in range(y0, y1 + 1)])
        return _rows(img.reduceRegions(pts, ee.Reducer.first(), crs="EPSG:4326", crsTransform=CHIRPS_GRID))

    def pent(y0, y1):
        img = ee.Image.cat([pentad.filterDate(f"{y}-07-01", f"{y + 1}-07-01").sum().rename(f"ry_{y}") for y in range(y0, y1 + 1)] +
                           [pentad.filterDate(f"{y}-01-01", f"{y + 1}-01-01").max().rename(f"r5_{y}") for y in range(y0, y1 + 1)])
        return _rows(img.reduceRegions(pts, ee.Reducer.first(), crs="EPSG:4326", crsTransform=CHIRPS_GRID))

    spans = [(y, min(y + 8, RAIN_YEARS[1])) for y in range(RAIN_YEARS[0], RAIN_YEARS[1] + 1, 9)]
    jobs = [lambda a=a, b=b: rx(a, b) for a, b in spans] + [lambda: pent(RAIN_YEARS[0], 2002), lambda: pent(2003, RAIN_YEARS[1])]
    return _merge(*_parallel(jobs))


# ---------------------------------------------------------------- 5. water stress
AQ_FIELDS = ["bws_raw", "bws_cat", "bws_score", "bws_label", "pfaf_id"]


def water_stress(sites):
    """WRI Aqueduct 4.0 baseline water stress for the sub-basin that holds the site (aq_ fields). A site on the
    shoreline can fall just outside every sub-basin, so the nearest one with data within 5 km is used and
    aq_dist_m says how far away it is (0 = the site is inside it)."""
    ee = ee_init()
    aq = ee.FeatureCollection(IDS["aqueduct"]).filter(ee.Filter.neq("bws_cat", -9999))
    near = ee.Filter.withinDistance(distance=5000, leftField=".geo", rightField=".geo", maxError=10)
    joined = ee.Join.saveBest("aq", "aq_dist_m").apply(_points(ee, sites), aq, near)
    fc = joined.map(lambda f: ee.Feature(None, ee.Feature(f.get("aq")).toDictionary(AQ_FIELDS))
                    .set("sid", f.get("sid")).set("dist", ee.Feature(f.get("aq")).get("aq_dist_m")))
    out = {}
    for sid, row in _rows(fc).items():
        out[sid] = {"aq_" + k: v for k, v in row.items() if k != "dist"}
        out[sid]["aq_dist_m"] = row.get("dist")
    return out


# ---------------------------------------------------------------- 6. future climate
def future(sites, models=MODELS):
    """NASA NEX-GDDP-CMIP6, per model: mean days a year at 40 degrees C or more and the typical (median) wettest day
    of the year in mm, for 1995-2014 (historical run) and 2036-2055 under SSP2-4.5 and SSP5-8.5.
    Returns {sid: {"models": {model: {"hist": {"d40": .., "rx": ..}, "ssp245": {...}, "ssp585": {...}}}}}."""
    ee = ee_init()
    col = ee.ImageCollection(IDS["gddp"])
    pts = _points(ee, sites)

    def one(model, scenario, y0, y1):
        c = col.filter(ee.Filter.eq("model", model)).filter(ee.Filter.eq("scenario", scenario)) \
            .filter(ee.Filter.calendarRange(y0, y1, "year"))
        n = y1 - y0 + 1
        d40 = c.select("tasmax").map(lambda i: i.gte(313.15)).sum().divide(n).rename("d40")
        # Median, not mean, of the 20 yearly values: the dataset holds a few impossible single-day rain values in
        # dry regions (see checks/RESULTS.md), and one of them would swamp a mean.
        rx = ee.ImageCollection([c.filter(ee.Filter.calendarRange(y, y, "year")).select("pr").max() for y in range(y0, y1 + 1)]) \
            .median().multiply(86400).rename("rx")
        rows = _rows(ee.Image.cat([d40, rx]).reduceRegions(pts, ee.Reducer.first(), crs="EPSG:4326", crsTransform=GDDP_GRID))
        return model, scenario, rows

    jobs = []
    for m in models:
        jobs.append(lambda m=m: one(m, "historical", *FUTURE_BASE))
        for s in SCENARIOS:
            jobs.append(lambda m=m, s=s: one(m, s, *FUTURE_2040S))
    out = {s["id"]: {"models": {}} for s in sites}
    for model, scenario, rows in _parallel(jobs):
        key = "hist" if scenario == "historical" else scenario
        for sid, row in rows.items():
            out[sid]["models"].setdefault(model, {})[key] = {"d40": row.get("d40"), "rx": row.get("rx")}
    return out


def model_licences(models=MODELS):
    """The licence property that each model's images carry in Earth Engine."""
    ee = ee_init()
    col = ee.ImageCollection(IDS["gddp"]).filterDate("2040-01-01", "2040-01-02").filter(ee.Filter.eq("scenario", "ssp245"))
    rows = info(col.filter(ee.Filter.inList("model", list(models))).reduceColumns(ee.Reducer.toList(2), ["model", "license"]))["list"]
    return dict(rows)


# ---------------------------------------------------------------- 7. coast
def coast(sites):
    """elev_m: height at the site in the Copernicus 30 m surface model (it includes buildings and trees).
    sea_km: distance to the nearest ocean pixel in the same product's water mask, measured on a 90 m grid out to
    about 23 km; None means the sea is further away than that."""
    ee = ee_init()
    dem = ee.ImageCollection(IDS["dem"])
    elev = dem.select("DEM").mosaic().rename("elev_m")
    ocean = dem.select("WBM").mosaic().eq(1).unmask(0)
    g90 = dict(crs="EPSG:4326", scale=92.766)
    sea = ocean.reproject(**g90)
    dist = sea.fastDistanceTransform(256).sqrt().multiply(92.766 / 1000).rename("sea_km")
    pts = _points(ee, sites)
    a = _rows(elev.reduceRegions(pts, ee.Reducer.first().setOutputs(["elev_m"]), scale=30))
    b = _rows(dist.reduceRegions(pts, ee.Reducer.first().setOutputs(["sea_km"]), **g90))
    out = _merge(a, b)
    for row in out.values():
        if row.get("sea_km") is not None and row["sea_km"] > 23:
            row["sea_km"] = None
    return out
