"""Two lists for a flood, from open data and without any key.

python3 flood_list.py PAK 2025-08-26 2025-09-20 --name "Punjab, September 2025"
python3 flood_list.py BRA 2024-04-29 2024-05-20 --box -58 -34 -49 -27

List 1: districts where the satellite can see, ordered by the share of ground under flood water.
List 2: districts where most ground near people is hidden from the radar. A blank map says nothing there, so they are
ordered by the number of people who live on land that a river floods about once in 100 years.

Sources: Copernicus Global Flood Monitoring (EODC), UN district codes, WorldPop, Open-Meteo rain, and the radar atlas in ../radar-blind.
"""
import argparse
import json
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
CA = "/root/.ccr/ca-bundle.crt"  # only used where this file exists (behind a proxy)
if os.path.exists(CA):
    os.environ.setdefault("SSL_CERT_FILE", CA)
    os.environ.setdefault("CURL_CA_BUNDLE", CA)
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif", GDAL_CACHEMAX="256", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="3")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pyproj  # noqa: E402
import rasterio  # noqa: E402
from rasterio.windows import from_bounds  # noqa: E402

S, STEP = 0.01, 4  # districts on a 0.01 degree grid; every fourth 20 m pixel of the flood map


def get(url, body=None, tries=6):
    for k in range(tries):
        try:
            q = urllib.request.Request(url, json.dumps(body).encode() if body else None, {"Content-Type": "application/json", "User-Agent": "flood-list"})
            return json.load(urllib.request.urlopen(q, timeout=120))
        except Exception as x:  # noqa: BLE001
            err = x
            time.sleep(3 * (k + 1))
    raise err


def scenes(box, a, b):
    """All flood maps of the Copernicus service in a box, from the first day to the last."""
    url, body, out = "https://stac.eodc.eu/api/v1/search", {"collections": ["GFM"], "bbox": box, "datetime": f"{a}T00:00:00Z/{b}T23:59:59Z", "limit": 250}, []
    while url:
        r = get(url, body)
        for f in r["features"]:
            p, s = f["properties"], f["assets"]
            if "ensemble_flood_extent" in s:
                out.append(((tuple(p["proj:bbox"]), p["proj:wkt2"]), p["datetime"], s["ensemble_flood_extent"]["href"]))
        nxt = [x for x in r.get("links", []) if x["rel"] == "next"]
        url, body = (nxt[0]["href"], nxt[0].get("body")) if nxt and r["features"] else (None, None)
    return out


def read(url):
    for k in range(5):
        try:
            with rasterio.open("/vsicurl/" + url) as s:
                return s.read(1, out_shape=(s.height // STEP, s.width // STEP))
        except Exception:  # noqa: BLE001
            time.sleep(3 * (k + 1))
    return None


def lonlat(bb, wkt, n):
    """Longitude and latitude of every pixel centre: exact on a coarse net, straight lines in between."""
    m = 101
    e = np.linspace(0, n, m)
    px = (bb[2] - bb[0]) / n
    X, Y = np.meshgrid(bb[0] + e * px, bb[3] - e * px)
    lon, lat = pyproj.Transformer.from_crs(pyproj.CRS.from_wkt(wkt), 4326, always_xy=True).transform(X, Y)
    c = np.arange(n) + 0.5
    k = np.minimum((c / n * (m - 1)).astype(int), m - 2)
    t = (c - e[k]) / (e[k + 1] - e[k])
    f = lambda a: (lambda r: (r[:, k] * (1 - t) + r[:, k + 1] * t))(a[k] * (1 - t)[:, None] + a[k + 1] * t[:, None]).astype("float32")  # noqa: E731
    return f(lon), f(lat)


def rain(d, a, b):
    """Most rain in any three days, at the middle of each district (Open-Meteo, ERA5 and ECMWF)."""
    a0 = (pd.Timestamp(a) - pd.Timedelta(days=5)).date()
    out = []
    for i in range(0, len(d), 80):
        q = d.iloc[i:i + 80]
        r = get("https://archive-api.open-meteo.com/v1/archive?daily=precipitation_sum&timezone=UTC" + f"&start_date={a0}&end_date={b}&latitude={','.join(q.lat.round(3).astype(str))}&longitude={','.join(q.lon.round(3).astype(str))}")
        for x in r if isinstance(r, list) else [r]:
            v = pd.Series([0 if y is None else y for y in x["daily"]["precipitation_sum"]], dtype=float)
            out.append(v.rolling(3, min_periods=1).sum().max())
        time.sleep(1)
    return np.round(out, 0)


def water(it, ids, w):
    """Pixels under flood water and dry pixels in each 0.01 degree cell. A pixel is wet if any image shows a flood."""
    h, wd = ids.shape
    wet, dry, used = np.zeros(h * wd), np.zeros(h * wd), 0
    for key in sorted({i[0] for i in it}):
        bb, wkt = key
        n = int((bb[2] - bb[0]) / 20) // STEP
        lon, lat = lonlat(bb, wkt, n)
        r, c = np.floor((w[3] - lat) / S), np.floor((lon - w[0]) / S)
        ok = (r >= 0) & (r < h) & (c >= 0) & (c < wd)
        cell = np.where(ok, r * wd + c, 0).astype("int64")
        ok &= ids.ravel()[cell] > 0
        del lon, lat, r, c
        if not ok.any():
            continue
        W, Y = np.zeros(ok.shape, bool), np.zeros(ok.shape, bool)
        with ThreadPoolExecutor(12) as ex:
            for m in ex.map(read, [i[2] for i in it if i[0] == key]):
                if m is not None:
                    W |= m == 1
                    Y |= m == 0
                    used += 1
        wet += np.bincount(cell[W & ok], minlength=h * wd)
        dry += np.bincount(cell[(Y & ~W) & ok], minlength=h * wd)
    return wet, dry, used


def run(iso, a, b, box=None, name=None, normal=0, quiet=False):
    say = (lambda *x: None) if quiet else (lambda *x: print(*x, flush=True))
    t0 = time.time()
    D = pd.read_csv(HERE / "data/districts.csv")
    mine = D[D.iso_3 == iso]
    if mine.empty:
        raise SystemExit(f"No UN district codes for {iso}. The list has: {' '.join(sorted(D.iso_3.unique()))}")
    w = box or [mine.x0.min(), mine.y0.min(), mine.x1.max(), mine.y1.max()]
    w = [np.floor(w[0] * 10) / 10, np.floor(w[1] * 10) / 10, np.ceil(w[2] * 10) / 10, np.ceil(w[3] * 10) / 10]
    with rasterio.open(HERE / "data/districts.tif") as s:
        ids = s.read(1, window=from_bounds(*w, s.transform)).astype(int)
    ids[~np.isin(ids, mine.index + 1)] = 0
    h, wd = ids.shape
    it = scenes([float(v) for v in w], a, b)
    say(f"{len(it)} flood maps from {len({i[1][:10] for i in it})} days")
    wet, dry, used = water(it, ids, w)
    say(f"{used} maps read, {time.time() - t0:.0f} s")
    f = ids.ravel()
    k = np.unique(f[f > 0])
    d = D.iloc[k - 1].copy()
    n1 = f.max() + 1
    seen = wet + dry
    d["images_cover"] = np.bincount(f, seen > 0, n1)[k] / np.bincount(f, minlength=n1)[k]
    d["flooded_share"] = np.where(np.bincount(f, seen, n1)[k] > 0, np.bincount(f, wet, n1)[k] / np.maximum(np.bincount(f, seen, n1)[k], 1), np.nan)
    past = []
    for y in range(1, normal + 1):
        back = lambda v: str((pd.Timestamp(v) - pd.DateOffset(years=y)).date())  # noqa: B023, E731
        x, z, u = water(scenes([float(v) for v in w], back(a), back(b)), ids, w)
        t = np.bincount(f, x + z, n1)[k]
        past.append(np.where(t > 0, np.bincount(f, x, n1)[k] / np.maximum(t, 1), np.nan))
        say(f"{y} year{'s' * (y > 1)} before: {u} maps, {time.time() - t0:.0f} s")
    d["normal_share"] = pd.DataFrame(past).mean().values if past else np.nan
    d["extra_share"] = d.flooded_share - d.normal_share if past else d.flooded_share
    try:
        d["rain_3_days_mm"] = rain(d, a, b)
    except Exception as x:  # noqa: BLE001
        say("rain not available:", repr(x)[:80])
        d["rain_3_days_mm"] = np.nan
    H = d.hidden_where_people_live
    d["trust"] = np.select([d.images_cover < 0.5, H.isna(), H < 0.25, H < 0.5], ["no image", "unknown", "good", "fair"], "hidden")
    one = d[d.trust.isin(["good", "fair"])].sort_values("extra_share", ascending=False)
    two = d[~d.trust.isin(["good", "fair"])].sort_values("people_flood_prone", ascending=False)
    share = np.where(seen > 0, np.round(100 * wet / np.maximum(seen, 1)), 255).reshape(h, wd).astype("uint8")
    return dict(iso=iso, a=str(a), b=str(b), name=name or f"{iso} {a} to {b}", box=[float(v) for v in w], maps=used, days=len({i[1][:10] for i in it}), all=d, seen=one, hidden=two, grid=share, ids=ids, minutes=(time.time() - t0) / 60)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("country", help="three-letter code, such as PAK")
    p.add_argument("first_day")
    p.add_argument("last_day")
    p.add_argument("--box", nargs=4, type=float, metavar=("WEST", "SOUTH", "EAST", "NORTH"), help="only this part of the country")
    p.add_argument("--normal", type=int, default=0, metavar="YEARS", help="take away the water of the same days in the last YEARS years (rice, wetlands); good for spotting false water, it does not make the ranking better")
    p.add_argument("--name")
    p.add_argument("--out", default="out")
    o = p.parse_args()
    r = run(o.country.upper(), o.first_day, o.last_day, o.box, o.name, o.normal)
    out = Path(o.out)
    out.mkdir(exist_ok=True)
    stem = f"{r['iso']}_{r['a']}_{r['b']}"
    cols = ["adm2_pcode", "adm2_name", "adm1_name", "people", "flooded_share", "normal_share", "hidden_where_people_live", "trust", "images_cover", "rain_3_days_mm", "people_flood_prone"]
    pd.concat([r["seen"].assign(list=1), r["hidden"].assign(list=2)])[["list", *cols]].round(3).to_csv(out / f"{stem}.csv", index=False)
    show = lambda t: print(t.head(12).assign(flooded=lambda x: (100 * x.flooded_share).round(1).astype(str) + "%", hidden=lambda x: (100 * x.hidden_where_people_live).round(0).astype(str) + "%")[["adm2_name", "adm1_name", "people", "flooded", "hidden", "people_flood_prone", "rain_3_days_mm"]].to_string(index=False))  # noqa: E731
    print(f"\nLIST 1. The satellite can see here ({len(r['seen'])} districts)")
    show(r["seen"])
    print(f"\nLIST 2. Do not trust a blank map here ({len(r['hidden'])} districts)")
    show(r["hidden"])
    np.savez_compressed(out / f"{stem}.npz", grid=r["grid"], ids=r["ids"].astype("int32"), box=r["box"])
    json.dump({k: r[k] for k in ("iso", "a", "b", "name", "box", "maps", "days")}, open(out / f"{stem}.json", "w"))
    print("\nwritten", out / f"{stem}.csv", f"{r['minutes']:.1f} minutes")
