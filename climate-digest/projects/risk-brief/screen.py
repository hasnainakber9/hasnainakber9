"""Climate risk screen for sites in Pakistan.

Usage:  python3 screen.py sites.csv --out out/

Input:  a CSV with one row per site and the columns name, latitude, longitude (decimal degrees, WGS84).
Output: out/results.json   every number behind the reports
        out/summary.csv    one row per site, one class per indicator, the key numbers
        out/rejected.csv   rows that could not be used, with the reason (only if there are any)
        out/index.html and out/site-*.html   the reports (written by report.py)
Then:   node print_pdf.js out/   prints every report to PDF with Chromium.

The Earth Engine queries are in hazards.py, the class rules in thresholds.py. Answers are cached in .cache/ per
coordinate, so a second run with the same sites is quick. Use --fresh to ask Earth Engine again.
"""
import argparse
import csv
import datetime
import io
import json
import os
import re
import sys
import time

import numpy as np

import thresholds as T

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "0.1"
OUTLINE = os.path.join(HERE, "data", "pakistan_outline.geojson")
NEAR_DEG = 0.1          # a site up to about 10 km outside the simplified outline is still accepted (ports, border posts)
MAX_SITES = 200

NAME_COLS = ("name", "site", "site name", "site_name", "sitename", "location", "place")
LAT_COLS = ("latitude", "lat", "y")
LON_COLS = ("longitude", "lon", "lng", "long", "x")


class SiteError(ValueError):
    """The file as a whole cannot be used (no rows, columns missing)."""


# ---------------------------------------------------------------- reading the sites
_outline = None


def pakistan():
    global _outline
    if _outline is None:
        from shapely.geometry import shape
        with open(OUTLINE, encoding="utf-8") as fh:
            _outline = shape(json.load(fh)["features"][0]["geometry"])
    return _outline


def where(lat, lon):
    """'inside', 'near' (within about 10 km of the outline) or 'outside' Pakistan."""
    from shapely.geometry import Point
    p = Point(lon, lat)
    g = pakistan()
    if g.contains(p):
        return "inside"
    return "near" if g.distance(p) <= NEAR_DEG else "outside"


def _number(text):
    """A coordinate in decimal degrees from text such as '24.86', ' 24,86 ', '24.86 N' or '67.01°E'."""
    t = (text or "").strip().replace("°", "").replace("º", "")
    sign = 1
    m = re.fullmatch(r"(.*?)\s*([NSEWnsew])", t)
    if m:
        t, sign = m.group(1).strip(), (-1 if m.group(2).upper() in "SW" else 1)
    if re.fullmatch(r"-?\d+,\d+", t):            # decimal comma
        t = t.replace(",", ".")
    if not re.fullmatch(r"[-+]?\d+(\.\d+)?", t):
        raise ValueError(f"not a number: {text!r}")
    return sign * float(t)


def read_sites(path):
    """Return (sites, rejected). sites: [{"id", "name", "lat", "lon", "note"}]; rejected: [{"row", "name", "reason"}].
    Raises SiteError when the file has no usable header or no rows at all."""
    with open(path, encoding="utf-8-sig", newline="") as fh:
        text = fh.read()
    if not text.strip():
        raise SiteError("The file is empty.")
    first = text.splitlines()[0]
    delim = max(",;\t", key=first.count)
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    header = [h.strip().lower() for h in rows[0]]

    def col(options, what):
        for o in options:
            if o in header:
                return header.index(o)
        raise SiteError(f"No {what} column. The first line must name the columns: name, latitude, longitude.")

    ilat, ilon = col(LAT_COLS, "latitude"), col(LON_COLS, "longitude")
    try:
        iname = col(NAME_COLS, "name")
    except SiteError:
        iname = None
    sites, rejected, seen = [], [], {}
    for n, row in enumerate(rows[1:], start=2):
        if not any(c.strip() for c in row):
            continue
        cell = lambda i: row[i].strip() if i is not None and i < len(row) else ""
        name = cell(iname) or f"Site in row {n}"
        try:
            lat, lon = _number(cell(ilat)), _number(cell(ilon))
        except ValueError:
            rejected.append({"row": n, "name": name, "reason": f"Latitude or longitude is missing or not a number ({cell(ilat)!r}, {cell(ilon)!r})."})
            continue
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            rejected.append({"row": n, "name": name, "reason": f"Coordinates out of range ({lat}, {lon}). Latitude runs from -90 to 90, longitude from -180 to 180."})
            continue
        place = where(lat, lon)
        if place == "outside":
            hint = " Latitude and longitude look swapped." if (-90 <= lon <= 90 and where(lon, lat) != "outside") else ""
            rejected.append({"row": n, "name": name, "reason": f"The point ({lat}, {lon}) is outside Pakistan.{hint}"})
            continue
        seen[name] = seen.get(name, 0) + 1
        if seen[name] > 1:
            name = f"{name} ({seen[name]})"
        note = "The point lies just outside the outline used for the country check (coast or border). Check the coordinates." if place == "near" else ""
        sites.append({"id": f"s{len(sites) + 1:02d}", "name": name, "lat": round(lat, 5), "lon": round(lon, 5), "note": note})
    if not sites and not rejected:
        raise SiteError("The file has a header but no sites.")
    if len(sites) > MAX_SITES:
        raise SiteError(f"{len(sites)} sites: the screen takes at most {MAX_SITES} in one run. Split the file.")
    return sites, rejected


# ---------------------------------------------------------------- asking Earth Engine, with a cache per coordinate
def _key(s):
    return f"{s['lat']:.5f},{s['lon']:.5f}"


def collect(sites, parts, cache_dir, fresh=False, log=print):
    """Run the hazards functions named in `parts` and return {part: {site id: values}}."""
    import hazards as H
    os.makedirs(cache_dir, exist_ok=True)
    raw, seconds = {}, {}
    for part in parts:
        path = os.path.join(cache_dir, part + ".json")
        cache = {}
        if os.path.exists(path) and not fresh:
            with open(path, encoding="utf-8") as fh:
                cache = json.load(fh)
        todo = [s for s in sites if _key(s) not in cache]
        t0 = time.time()
        if todo:
            got = getattr(H, part)(todo)
            for s in todo:
                if s["id"] in got:
                    cache[_key(s)] = got[s["id"]]
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(cache, fh)
        seconds[part] = round(time.time() - t0, 1)
        raw[part] = {s["id"]: cache.get(_key(s), {}) for s in sites}
        log(f"  {part:15s} {len(todo):3d} new, {len(sites) - len(todo):3d} from cache, {seconds[part]:6.1f} s")
    return raw, seconds


# ---------------------------------------------------------------- from raw readings to numbers and classes
def _series(row, prefix, y0, y1):
    return [row.get(f"{prefix}_{y}") for y in range(y0, y1 + 1)]


def _mean_years(row, prefix, y0, y1):
    return T.mean(_series(row, prefix, y0, y1)) if all(v is not None for v in _series(row, prefix, y0, y1)) else None


def _round(v, n=1):
    return None if v is None else round(float(v), n)


def derive(site, raw, settings):
    """Turn one site's raw readings into the indicator blocks of results.json. Pure function: no network."""
    S = settings
    ind, flags = {}, []
    if site.get("note"):
        flags.append(site["note"])

    # ---- river flood, modelled
    f = raw.get("flood_model") or {}
    if f:
        near = {rp: f.get(f"fl_max_rp{rp}") for rp in S["return_periods"]}
        at = {rp: f.get(f"fl_site_rp{rp}") for rp in S["return_periods"]}
        ind["flood_model"] = {
            "class": T.class_flood_model(near[10], near[100], near[500]),
            "near_m": {str(rp): _round(v, 2) for rp, v in near.items()},
            "site_m": {str(rp): _round(v, 2) for rp, v in at.items()},
            "permanent_water_share_500m": _round(f.get("fl_perm500"), 3),
            "spurious": bool(f.get("fl_spurious")),
        }
        if f.get("fl_spurious"):
            flags.append("The flood maps mark modelled depths near this site as unreliable (very deep water in a small channel). Read the depth with care.")

    # ---- flash floods: not rated, but said plainly where the flood maps cannot see them
    v = raw.get("small_rivers") or {}
    if f and v and (v.get("relief_5km") or 0) >= T.HILLY_M and ind["flood_model"]["class"] == "low":
        up = v.get("up_km2") or 0
        ind["flood_model"].update({"flash_floods_covered": False, "stream_km2": _round(up, 0 if up >= 10 else 1), "relief_5km_m": _round(v["relief_5km"], 0)})
        stream = (f"The large river within {S['buffer_m']} m (it drains about {round(up, -2):,.0f} km²) is in the maps, but its side streams are not." if up >= T.MAPS_START_KM2 else
                  f"The largest stream within {S['buffer_m']} m drains about {up:.0f} km²." if up >= 10 else
                  f"No stream that drains 10 km² or more passes within {S['buffer_m']} m, but smaller ones can flood too.")
        flags.append(f"Flash floods are not covered at this site. The flood maps start at rivers that drain about {T.MAPS_START_KM2} km², and satellites "
                     f"rarely catch a flood that is gone in hours. {stream} So a low flood rating here does not mean safe. "
                     "Ask people who live there about past floods.")

    # ---- flood water seen by satellite
    w = raw.get("water_observed") or {}
    if w:
        y0, y1 = S["water_years"]
        years, pixel_years = [], []
        for y in range(y0, y1 + 1):
            a, b = w.get(f"wy_{y}"), w.get(f"wk_{y}")
            if T.is_flood_year(a, b):
                years.append({"year": y, "share_500m": _round(a, 4), "share_2km": _round(b, 4), "source": "Landsat"})
            if (w.get(f"ws_{y}") or 0) >= 1:
                pixel_years.append(y)
        a, b = w.get("s1_share500"), w.get("s1_share2km")
        if T.is_flood_year(a, b):
            years.append({"year": 2022, "share_500m": _round(a, 4), "share_2km": _round(b, 4), "source": "Sentinel-1 radar"})
        if (w.get("s1_site") or 0) >= 1:
            pixel_years.append(2022)
        widest = max([y["share_2km"] or 0 for y in years], default=0)
        ind["flood_seen"] = {
            "class": T.class_flood_seen(len(years), bool(pixel_years), widest),
            "n_years": len(years), "years": years, "site_pixel_years": pixel_years,
            "radar_2022": {"site_pixel": int(w.get("s1_site") or 0), "share_500m": _round(a, 4), "share_2km": _round(b, 4)},
            "occurrence_site_pct": _round(w.get("occ_site"), 0), "occurrence_max_500m_pct": _round(w.get("occ_max500"), 0),
            "permanent_water_share_500m": _round(w.get("perm_share500"), 3),
            "yearly_share_2km": {str(y): _round(w.get(f"wk_{y}"), 4) for y in range(y0, y1 + 1)},
        }
        if (w.get("occ_site") or 0) >= 50:
            flags.append("The point itself lies on water in most satellite views. Check the coordinates.")
    g = raw.get("gfd_events") or {}
    if g:
        ind["gfd_noncommercial"] = {"years": [y for y in range(2000, 2019) if (g.get(f"gfd_{y}") or 0) >= T.FLOOD_YEAR_SHARE_500M],
                                    "note": "Global Flood Database v1, CC BY-NC 4.0: not for paid work."}

    # ---- heat
    h = raw.get("heat") or {}
    if h:
        y0, y1 = S["heat_years"]
        b0, b1 = S["base_years"]
        l0, l1 = S["last10"]
        yrs = list(range(y0, y1 + 1))
        base = {t: _mean_years(h, f"h{t}", b0, b1) for t in S["heat_c"]}
        last = {t: _mean_years(h, f"h{t}", l0, l1) for t in S["heat_c"]}
        cls, basis = T.class_heat(last[35], last[40]), f"ERA5-Land, {l0}-{l1}"
        block = {
            "base": {str(t): _round(v) for t, v in base.items()}, "last10": {str(t): _round(v) for t, v in last.items()},
            "trend": {str(t): T.trend(yrs, _series(h, f"h{t}", y0, y1)) for t in (35, 40)},
            "series": {"years": yrs, **{f"d{t}": [_round(v) for v in _series(h, f"h{t}", y0, y1)] for t in S["heat_c"]}},
            "filled_from_neighbours": bool(h.get("heat_filled")),
            "cell_elev_m": _round(h.get("cell_elev_m"), 0), "site_elev_m": _round(h.get("site_elev_m"), 0),
            "adjusted_last10": None, "second_source": None,
        }
        if h.get("heat_filled"):
            flags.append("The site's own ERA5-Land cell is sea, so heat is the mean of the land cells around it.")
        if h.get("heat_adjusted"):
            adj = {t: _mean_years(h, f"a{t}", l0, l1) for t in S["heat_c"]}
            block["adjusted_last10"] = {str(t): _round(v) for t, v in adj.items()}
            gap = h["cell_elev_m"] - h["site_elev_m"]
            flags.append(f"The ERA5-Land cell lies on average {abs(gap):.0f} m {'above' if gap > 0 else 'below'} the site, so it reads too {'cool' if gap > 0 else 'warm'}. A height-adjusted count is shown as well.")
            c2 = T.class_heat(adj[35], adj[40])
            if c2 != T.NO_DATA and (cls == T.NO_DATA or T.RANK[c2] > T.RANK[cls]):
                cls, basis = c2, f"ERA5-Land with height adjustment, {l0}-{l1}"
        c = raw.get("heat_check") or {}
        if c:
            c0, c1 = S["heat_check_years"]
            era = {t: _mean_years(h, f"h{t}", c0, c1) for t in S["heat_c"]}
            dis = T.second_source_disagrees(era[35], c.get("ch35"))
            block["second_source"] = {"years": f"{c0}-{c1}", "chirts": {str(t): _round(c.get(f"ch{t}")) for t in S["heat_c"]},
                                      "era5_land_same_years": {str(t): _round(v) for t, v in era.items()}, "disagrees": dis}
            if dis:
                c3 = T.class_heat(c.get("ch35"), c.get("ch40"))
                flags.append("ERA5-Land reads far cooler here than the second source (CHIRTS-daily), as it does on coasts and in highland basins. The heat class uses the second source.")
                if c3 != T.NO_DATA and (cls == T.NO_DATA or T.RANK[c3] > T.RANK[cls]):
                    cls, basis = c3, f"CHIRTS-daily, {c0}-{c1}"
        block["class"], block["basis"] = cls, basis
        ind["heat"] = block

    # ---- heavy rain and failed rains
    r = raw.get("rain") or {}
    if r:
        y0, y1 = S["rain_years"]
        yrs = list(range(y0, y1 + 1))
        rx, r5, ry = _series(r, "rx", y0, y1), _series(r, "r5", y0, y1), _series(r, "ry", y0, y1)
        b0, b1 = S["rain_base"]
        l0, l1 = S["last10"]
        p90 = T.one_in_ten(rx)
        vals = [(v, y) for v, y in zip(rx, yrs) if v is not None]
        top = max(vals) if vals else (None, None)
        ind["rain"] = {
            "class": T.class_rain(p90), "one_in_ten_mm": _round(p90),
            "mean_base_mm": _round(_mean_years(r, "rx", b0, b1)), "mean_last10_mm": _round(_mean_years(r, "rx", l0, l1)),
            "max_mm": _round(top[0]), "max_year": top[1], "trend": T.trend(yrs, rx),
            "pentad": {"one_in_ten_mm": _round(T.one_in_ten(r5)), "mean_base_mm": _round(_mean_years(r, "r5", b0, b1))},
            "series": {"years": yrs, "rx": [_round(v) for v in rx], "r5": [_round(v) for v in r5]},
        }
        rb0, rb1 = S["rain_base"]
        d0, d1 = S["rain_last10"]
        base_mm = _mean_years(r, "ry", rb0, rb1)
        if base_mm:
            pct = [None if v is None else 100.0 * v / base_mm for v in ry]
            last = [(y, p) for y, p in zip(yrs, pct) if d0 <= y <= d1]
            n_dry = sum(1 for _, p in last if p is not None and p < 100 * S["dry_share"])
            ind["drought"] = {
                "class": T.class_drought(n_dry) if all(p is not None for _, p in last) else T.NO_DATA,
                "n_dry_last10": n_dry, "base_mm": _round(base_mm, 0),
                "n_dry_all": sum(1 for p in pct if p is not None and p < 100 * S["dry_share"]), "n_years_all": sum(p is not None for p in pct),
                "last10": [{"rain_year": f"{y}/{str(y + 1)[2:]}", "pct_of_normal": _round(p, 0)} for y, p in last],
                "series": {"years": yrs, "pct": [_round(p, 0) for p in pct]},
            }
            if all(p is not None for _, p in last):
                lo, hi = (sum(1 for _, p in last if p < 100 * S["dry_share"] + d) for d in (-5, 5))
                if T.RANK[T.class_drought(hi)] - T.RANK[T.class_drought(lo)] >= 2:
                    ind["drought"]["firm"] = False
                    flags.append(f"The failed-rains rating is not firm here. {hi - lo} of the last ten rain years lie within 5 points of the "
                                 f"75% line: with a 70% line the count would be {lo}, with an 80% line {hi}.")
        else:
            ind["drought"] = {"class": T.NO_DATA}

    # ---- water stress
    a = raw.get("water_stress")
    if a is not None:
        label = a.get("aq_bws_label")
        ind["water_stress"] = {"class": T.class_water_stress(label), "label": label,
                               "ratio": _round(a.get("aq_bws_raw"), 2) if (a.get("aq_bws_cat") or 0) >= 0 else None,
                               "basin_id": a.get("aq_pfaf_id"), "distance_to_basin_m": _round(a.get("aq_dist_m"), 0)}
        if (a.get("aq_dist_m") or 0) > 0:
            flags.append(f"The point is outside every Aqueduct sub-basin with data. The nearest one, {a['aq_dist_m']:.0f} m away, is used for water stress.")

    # ---- future climate
    fu = raw.get("future")
    if fu is not None:
        models = fu.get("models") or {}
        block = {"models": sorted(models), "baseline_years": "%d-%d" % tuple(S["future_base"]), "future_years": "%d-%d" % tuple(S["future_2040s"])}
        for sc in S["scenarios"]:
            dh, dr = {}, {}
            for m, v in models.items():
                hist, fut = v.get("hist") or {}, v.get(sc) or {}
                if hist.get("d40") is not None and fut.get("d40") is not None:
                    dh[m] = fut["d40"] - hist["d40"]
                if hist.get("rx") and fut.get("rx") is not None:
                    dr[m] = 100.0 * (fut["rx"] / hist["rx"] - 1)

            def stats(d, classer):
                if len(d) < 5:
                    return {"class": T.NO_DATA, "n_models": len(d)}
                v = sorted(d.values())
                med = float(np.median(v))
                return {"class": classer(med), "median": _round(med), "min": _round(v[0]), "max": _round(v[-1]),
                        "n_models": len(v), "n_rising": sum(x > 0 for x in v), "per_model": {m: _round(x) for m, x in sorted(d.items())}}
            block[sc] = {"heat": stats(dh, T.class_future_heat), "rain": stats(dr, T.class_future_rain)}
        hist40 = [v["hist"]["d40"] for v in models.values() if (v.get("hist") or {}).get("d40") is not None]
        histrx = [v["hist"]["rx"] for v in models.values() if (v.get("hist") or {}).get("rx") is not None]
        block["baseline_median"] = {"d40": _round(float(np.median(hist40))) if hist40 else None,
                                    "rx_mm": _round(float(np.median(histrx))) if histrx else None}
        ind["future"] = block

    # ---- coast
    c = raw.get("coast")
    if c is not None:
        sea, elev = c.get("sea_km"), c.get("elev_m")
        coastal = sea is not None and sea <= T.COAST_KM
        ind["coast"] = {"class": T.class_coast(sea, elev), "coastal": coastal, "sea_km": _round(sea), "elev_m": _round(elev)}

    return {"id": site["id"], "name": site["name"], "lat": site["lat"], "lon": site["lon"], "flags": flags, "indicators": ind}


# ---------------------------------------------------------------- the summary table
def summary_row(s):
    i = s["indicators"]
    g = lambda *path: _get(i, *path)
    row = {"name": s["name"], "latitude": s["lat"], "longitude": s["lon"]}
    row.update({
        "river_flood_modelled_class": g("flood_model", "class"),
        "depth_1in10_within_500m_m": g("flood_model", "near_m", "10"), "depth_1in100_within_500m_m": g("flood_model", "near_m", "100"),
        "depth_1in500_within_500m_m": g("flood_model", "near_m", "500"), "depth_1in100_at_site_m": g("flood_model", "site_m", "100"),
        "flash_floods_covered": "no" if g("flood_model", "flash_floods_covered") is False else None,
        "flood_seen_class": g("flood_seen", "class"),
        "flood_years_seen": " ".join(str(y["year"]) for y in (g("flood_seen", "years") or [])),
        "flood_2022_share_within_2km_pct": _pct(g("flood_seen", "radar_2022", "share_2km")),
        "heat_class": g("heat", "class"), "heat_class_basis": g("heat", "basis"),
        "days_35C_2016_2025": g("heat", "last10", "35"), "days_40C_2016_2025": g("heat", "last10", "40"), "days_45C_2016_2025": g("heat", "last10", "45"),
        "days_40C_1991_2020": g("heat", "base", "40"), "days_40C_trend_per_decade": _round(g("heat", "trend", "40", "per_decade")),
        "days_40C_trend": g("heat", "trend", "40", "word"),
        "heavy_rain_class": g("rain", "class"), "wettest_day_1in10_mm": g("rain", "one_in_ten_mm"),
        "wettest_day_mean_1991_2020_mm": g("rain", "mean_base_mm"), "wettest_day_trend_mm_per_decade": _round(g("rain", "trend", "per_decade")),
        "wettest_day_trend": g("rain", "trend", "word"),
        "failed_rains_class": g("drought", "class"), "failed_rain_years_of_last_10": g("drought", "n_dry_last10"),
        "rain_year_mean_1999_2025_mm": g("drought", "base_mm"),
        "water_stress_class": g("water_stress", "class"), "water_stress_label": g("water_stress", "label"),
    })
    for sc in ("ssp245", "ssp585"):
        row.update({
            f"hotter_days_2040s_{sc}_class": g("future", sc, "heat", "class"), f"more_days_40C_{sc}_median": g("future", sc, "heat", "median"),
            f"more_days_40C_{sc}_min": g("future", sc, "heat", "min"), f"more_days_40C_{sc}_max": g("future", sc, "heat", "max"),
            f"wettest_day_2040s_{sc}_class": g("future", sc, "rain", "class"), f"wettest_day_change_{sc}_median_pct": g("future", sc, "rain", "median"),
            f"wettest_day_change_{sc}_min_pct": g("future", sc, "rain", "min"), f"wettest_day_change_{sc}_max_pct": g("future", sc, "rain", "max"),
        })
    row.update({"coast_class": g("coast", "class"), "distance_to_sea_km": g("coast", "sea_km") if g("coast", "coastal") else None,
                "elevation_m": g("coast", "elev_m"), "notes": " ".join(s["flags"])})
    return row


def _get(d, *path):
    for p in path:
        if not isinstance(d, dict) or p not in d:
            return None
        d = d[p]
    return d


def _pct(v):
    return None if v is None else round(100 * v, 1)


def write_summary(results, path):
    rows = [summary_row(s) for s in results["sites"]]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return rows


# ---------------------------------------------------------------- command line
def settings():
    import hazards as H
    return {"buffer_m": H.BUFFER_M, "wide_m": H.WIDE_M, "return_periods": list(H.RETURN_PERIODS), "heat_c": list(H.HEAT_C),
            "heat_years": list(H.HEAT_YEARS), "base_years": list(H.BASE_YEARS), "last10": list(H.LAST10),
            "heat_check_years": list(H.HEAT_CHECK_YEARS), "rain_years": list(H.RAIN_YEARS), "rain_base": list(H.RAIN_BASE),
            "rain_last10": list(H.RAIN_LAST10), "dry_share": H.DRY_SHARE, "water_years": list(H.WATER_YEARS),
            "future_base": list(H.FUTURE_BASE), "future_2040s": list(H.FUTURE_2040S), "scenarios": list(H.SCENARIOS),
            "models": list(H.MODELS), "datasets": dict(H.IDS)}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Climate risk screen for sites in Pakistan.")
    ap.add_argument("sites", help="CSV with the columns name, latitude, longitude")
    ap.add_argument("--out", default="out", help="folder for the results (default: out)")
    ap.add_argument("--client", default="", help="name to print on the cover of the reports")
    ap.add_argument("--no-future", action="store_true", help="skip the climate projections (the slowest part)")
    ap.add_argument("--no-coast", action="store_true", help="skip the coast section")
    ap.add_argument("--no-water-stress", action="store_true", help="skip WRI Aqueduct water stress")
    ap.add_argument("--with-gfd", action="store_true", help="add the Global Flood Database (CC BY-NC 4.0: research and non-commercial use only)")
    ap.add_argument("--fresh", action="store_true", help="ignore the cache and ask Earth Engine again")
    ap.add_argument("--cache", default=os.path.join(HERE, ".cache"), help="cache folder")
    ap.add_argument("--no-report", action="store_true", help="write results.json and summary.csv only")
    a = ap.parse_args(argv)

    t0 = time.time()
    try:
        sites, rejected = read_sites(a.sites)
    except (SiteError, OSError) as e:
        print("Cannot read the sites:", e, file=sys.stderr)
        return 2
    os.makedirs(a.out, exist_ok=True)
    rej_path = os.path.join(a.out, "rejected.csv")
    if rejected:
        with open(rej_path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["row", "name", "reason"])
            w.writeheader()
            w.writerows(rejected)
        for r in rejected:
            print(f"  row {r['row']} left out: {r['reason']}")
    elif os.path.exists(rej_path):
        os.remove(rej_path)
    if not sites:
        print("No usable site in the file. See rejected.csv.", file=sys.stderr)
        return 2
    print(f"{len(sites)} sites to screen, {len(rejected)} rows left out.")

    parts = ["flood_model", "small_rivers", "water_observed", "heat", "heat_check", "rain"]
    if not a.no_water_stress:
        parts.append("water_stress")
    if not a.no_coast:
        parts.append("coast")
    if not a.no_future:
        parts.append("future")
    if a.with_gfd:
        parts.append("gfd_events")
    raw, seconds = collect(sites, parts, a.cache, a.fresh)
    S = settings()
    results = {
        "meta": {"tool": "Climate risk screen for sites in Pakistan", "version": VERSION, "client": a.client,
                 "created": datetime.date.today().isoformat(), "settings": S, "seconds_per_part": seconds,
                 "rejected": rejected, "noncommercial_extras": bool(a.with_gfd)},
        "sites": [derive(s, {p: raw[p].get(s["id"]) for p in parts}, S) for s in sites],
    }
    results["meta"]["seconds_total"] = round(time.time() - t0, 1)
    with open(os.path.join(a.out, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=1)
    write_summary(results, os.path.join(a.out, "summary.csv"))
    if not a.no_report:
        import report
        n = report.build(a.out)
        print(f"Wrote {n} reports to {a.out}. Print them to PDF with: node print_pdf.js {a.out}")
    print(f"Done in {time.time() - t0:.0f} s.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
