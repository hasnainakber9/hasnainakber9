"""Step 1. Road lines and their highest stretches.

Source of the road lines: OpenStreetMap (c) OpenStreetMap contributors, ODbL, read from the public
map API (api.openstreetmap.org/api/0.6/map) in small tiles. Pass positions: the OSM nodes tagged
mountain_pass (ids in ROADS). Height: Copernicus GLO-30 (30 m) sampled in Earth Engine every 50 m of road.

For each road:
  1. build a graph of the mapped roads in a box around the pass,
  2. take the shortest driving path between two anchors either side of the top,
  3. keep every part of that path within 300 m in height of its highest point ("highest stretch"),
  4. buffer it by 500 m (the strip the snow series is read from).

Outputs: data/roads.csv, data/roads.geojson (stretch lines, strips and 25 km / 10 km circles used by the predictors).
Run: python3 01_roads.py           (needs internet for OSM and Earth Engine; tiles are cached outside the repo)
"""
import heapq, json, math, os, sys, time
import xml.etree.ElementTree as ET
import numpy as np, pandas as pd, requests
from shapely.geometry import LineString, MultiLineString, Point, mapping
from shapely.ops import transform, unary_union
import pyproj

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("PASS_OUTLOOK_CACHE", os.path.join(os.path.expanduser("~"), ".cache", "pass-outlook", "osm"))
os.makedirs(CACHE, exist_ok=True)
UA = {"User-Agent": "pass-outlook-research/0.1 (open research script)"}

# anchors are rough positions either side of the top; they are snapped to the nearest mapped road node.
ROADS = {
    "babusar": dict(name="Babusar Top", route="Naran-Chilas road (N-15)", pass_node=2433473451, top=(35.1459047, 74.0466335),
                    a=(35.0836, 73.9250), b=(35.2012, 74.0475), box=(73.88, 35.04, 74.12, 35.24)),
    "deosai": dict(name="Deosai plains road", route="Skardu-Sadpara-Sheosar-Chilam", pass_node=None, top=None,
                   a=(35.2050, 75.6300), b=(35.0354, 75.1025), box=(75.06, 34.94, 75.70, 35.26)),
    "shandur": dict(name="Shandur Pass", route="Gilgit-Chitral road", pass_node=747006521, top=(36.0891617, 72.5464571),
                    a=(36.1650, 72.7300), b=(36.0600, 72.4500), box=(72.40, 36.00, 72.78, 36.22)),
    "burzil": dict(name="Burzil Pass", route="Astore-Chilam-Minimarg road", pass_node=2777215036, top=(34.9013235, 75.0849199),
                   a=(35.0354, 75.1025), b=(34.7916, 75.0797), box=(75.00, 34.76, 75.20, 35.06)),
    "khunjerab": dict(name="Khunjerab Pass", route="Karakoram Highway (N-35), Pakistani side", pass_node=13681846537,
                      top=(36.8500993, 75.4283363), a=(36.8624, 74.9984), b=(36.8500993, 75.4283363), box=(74.96, 36.68, 75.46, 36.96)),
}
CLASS_COST = {"motorway": 1, "trunk": 1, "primary": 1, "secondary": 1, "tertiary": 1.1, "unclassified": 1.3, "road": 1.3,
              "residential": 1.6, "service": 2.0, "track": 2.0}
TILE = 0.1


def fetch_tile(w, s, e, n):
    fn = os.path.join(CACHE, f"{w:.2f}_{s:.2f}_{e:.2f}_{n:.2f}.xml")
    if os.path.exists(fn) and os.path.getsize(fn) > 200:
        return [fn]
    for k in range(4):
        r = requests.get("https://api.openstreetmap.org/api/0.6/map", params={"bbox": f"{w},{s},{e},{n}"}, headers=UA, timeout=120)
        if r.status_code == 200:
            open(fn, "wb").write(r.content)
            time.sleep(0.5)
            return [fn]
        if r.status_code == 400 and "too many nodes" in r.text.lower():      # split the tile in four
            mx, my = (w + e) / 2, (s + n) / 2
            return fetch_tile(w, s, mx, my) + fetch_tile(mx, s, e, my) + fetch_tile(w, my, mx, n) + fetch_tile(mx, my, e, n)
        time.sleep(5 * (k + 1))
    raise RuntimeError(f"OSM tile failed {w},{s},{e},{n}: {r.status_code} {r.text[:100]}")


def load_graph(box):
    w0, s0, e0, n0 = box
    files = []
    for x in np.arange(w0, e0 - 1e-9, TILE):
        for y in np.arange(s0, n0 - 1e-9, TILE):
            files += fetch_tile(round(x, 2), round(y, 2), round(min(x + TILE, e0), 2), round(min(y + TILE, n0), 2))
    nodes, ways = {}, {}
    for fn in files:
        for el in ET.parse(fn).getroot():
            if el.tag == "node":
                nodes[int(el.get("id"))] = (float(el.get("lat")), float(el.get("lon")))
            elif el.tag == "way":
                tags = {t.get("k"): t.get("v") for t in el.findall("tag")}
                hw = tags.get("highway", "").replace("_link", "")
                if hw in CLASS_COST:
                    ways[int(el.get("id"))] = (hw, [int(nd.get("ref")) for nd in el.findall("nd")], tags.get("name", ""), tags.get("ref", ""))
    return nodes, ways


def hav(p, q):
    la1, lo1, la2, lo2 = map(math.radians, (p[0], p[1], q[0], q[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(h))


def route(nodes, ways, a, b):
    adj = {}
    for hw, nds, _, _ in ways.values():
        for u, v in zip(nds[:-1], nds[1:]):
            if u in nodes and v in nodes:
                d = hav(nodes[u], nodes[v])
                adj.setdefault(u, []).append((v, d * CLASS_COST[hw], d))
                adj.setdefault(v, []).append((u, d * CLASS_COST[hw], d))
    snap = lambda p: min(adj, key=lambda k: hav(nodes[k], p))
    sa, sb = snap(a), snap(b)
    dist, prev, pq = {sa: 0.0}, {}, [(0.0, sa)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == sb:
            break
        if d > dist.get(u, 1e18):
            continue
        for v, c, _ in adj[u]:
            nd = d + c
            if nd < dist.get(v, 1e18):
                dist[v] = nd; prev[v] = u; heapq.heappush(pq, (nd, v))
    if sb not in dist:
        raise RuntimeError("no mapped route between the anchors")
    path = [sb]
    while path[-1] != sa:
        path.append(prev[path[-1]])
    path = path[::-1]
    used = {}
    for wid, (hw, nds, name, ref) in ways.items():
        s = set(nds)
        k = sum(1 for p in path if p in s)
        if k > 1:
            used[wid] = (hw, name, ref, k)
    return [nodes[p] for p in path], hav(nodes[sa], a), hav(nodes[sb], b), used


def densify(latlon, step=50.0):
    out = [latlon[0]]
    for p, q in zip(latlon[:-1], latlon[1:]):
        d = hav(p, q); n = max(1, int(d // step))
        for i in range(1, n + 1):
            out.append((p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n))
    return out


def main():
    sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
    import ee_auth
    ee = ee_auth.init()
    dem = ee.ImageCollection("COPERNICUS/DEM/GLO30").select("DEM").mosaic().setDefaultProjection("EPSG:4326", None, 30)
    to_m = pyproj.Transformer.from_crs(4326, 32643, always_xy=True).transform
    to_ll = pyproj.Transformer.from_crs(32643, 4326, always_xy=True).transform
    rows, feats = [], []
    for key, R in ROADS.items():
        nodes, ways = load_graph(R["box"])
        path, da, db, used = route(nodes, ways, R["a"], R["b"])
        pts = densify(path)
        fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([lo, la]), {"i": i}) for i, (la, lo) in enumerate(pts)])
        elev = {}
        for k in range(0, len(pts), 2500):                                    # getInfo limit is 5,000 features
            sub = fc.filter(ee.Filter.rangeContains("i", k, k + 2499))
            for f in dem.reduceRegions(sub, ee.Reducer.first(), 30).getInfo()["features"]:
                elev[f["properties"]["i"]] = f["properties"].get("first")
        z = np.array([elev.get(i, np.nan) for i in range(len(pts))], float)
        zs = pd.Series(z).rolling(5, center=True, min_periods=1).median().values   # 250 m running median against DEM spikes
        itop = int(np.nanargmax(zs)); ztop = float(zs[itop])
        keep = zs >= ztop - 300
        segs, cur = [], []
        for p, k in zip(pts, keep):
            if k:
                cur.append((p[1], p[0]))
            else:
                if len(cur) > 1: segs.append(cur)
                cur = []
        if len(cur) > 1: segs.append(cur)
        line = MultiLineString(segs)
        line_m = transform(to_m, line)
        strip = transform(to_ll, line_m.buffer(500).simplify(30))
        c25 = transform(to_ll, transform(to_m, Point(pts[itop][1], pts[itop][0])).buffer(25000).simplify(200))
        near10 = transform(to_ll, line_m.buffer(10000).simplify(200))
        step = np.r_[0, [hav(p, q) for p, q in zip(pts[:-1], pts[1:])]]
        km_total = step.sum() / 1000; km_high = step[keep].sum() / 1000
        classes = sorted({v[0] for v in used.values()}); names = sorted({v[1] for v in used.values() if v[1]}); refs = sorted({v[2] for v in used.values() if v[2]})
        osm_top = R["top"]
        rows.append(dict(road=key, name=R["name"], route=R["route"], top_lat=round(pts[itop][0], 5), top_lon=round(pts[itop][1], 5),
                         top_elev_m=round(ztop), osm_pass_node=R["pass_node"],
                         osm_pass_lat=osm_top[0] if osm_top else None, osm_pass_lon=osm_top[1] if osm_top else None,
                         top_to_osm_pass_km=round(hav(pts[itop], osm_top) / 1000, 2) if osm_top else None,
                         stretch_km=round(km_high, 1), stretch_min_elev_m=round(ztop - 300), n_pieces=len(segs),
                         route_km=round(km_total, 1), strip_km2=round(transform(to_m, strip).area / 1e6, 1),
                         anchor_snap_m=f"{da:.0f}/{db:.0f}", osm_classes="|".join(classes), osm_names="|".join(names)[:120], osm_refs="|".join(refs)))
        for kind, g in (("stretch", line), ("strip", strip), ("circle25", c25), ("near10", near10)):
            feats.append({"type": "Feature", "properties": {"road": key, "kind": kind, "name": R["name"]}, "geometry": mapping(g)})
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(HERE, "data", "roads.csv"), index=False)

    def rnd(o):
        if isinstance(o, (list, tuple)):
            return [rnd(x) for x in o]
        return round(o, 5) if isinstance(o, float) else o
    for f in feats:
        f["geometry"]["coordinates"] = rnd(f["geometry"]["coordinates"])
    json.dump({"type": "FeatureCollection", "features": feats}, open(os.path.join(HERE, "data", "roads.geojson"), "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
