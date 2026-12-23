"""Step 3. District shapes that carry the same ids as the wheat tables.

Source: the map layer of the PBS portal, https://na.data.gov.pk/Scripts/polygons/Districts.json (19 MB, 157 districts).
The file is too large to commit. This script downloads it and writes two simplified copies:
  data/districts_1km.geojson   corners merged within about 1 km, used for the Earth Engine extraction
  data/districts_page.geojson  corners merged within about 4 km, used for the small map on the page
Borders are used for analysis only and imply no position on disputed territory.
Run: python3 scripts/03_get_shapes.py
"""
import json, os, requests
from shapely.geometry import shape, mapping
from shapely.validation import make_valid

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "..", "data")
CACHE = os.path.expanduser("~/.cache/wheat_outlook"); os.makedirs(CACHE, exist_ok=True); p = os.path.join(CACHE, "Districts.json")
if not os.path.exists(p):
    r = requests.get("https://na.data.gov.pk/Scripts/polygons/Districts.json", timeout=300, headers={"User-Agent": "Mozilla/5.0 (research script)"})
    r.raise_for_status(); open(p, "wb").write(r.content)
raw = json.load(open(p))
PROV = {"1": "Khyber Pakhtunkhwa", "2": "Punjab", "3": "Sindh", "4": "Balochistan", "6": "Islamabad", "7": "Gilgit-Baltistan", "8": "Azad Jammu and Kashmir"}

def polys_only(g):                                              # keep polygon parts only, drop slivers
    if g.geom_type in ("Polygon", "MultiPolygon"): return g
    parts = [x for x in getattr(g, "geoms", []) if x.geom_type in ("Polygon", "MultiPolygon")]
    from shapely.ops import unary_union
    return unary_union(parts)

for tol, name, nd in ((0.01, "districts_1km.geojson", 4), (0.04, "districts_page.geojson", 3)):
    feats = []
    for x in raw:
        if x["prv_code"] not in PROV: continue                 # drops the one polygon outside Pakistan-administered areas
        g = polys_only(make_valid(shape(x["boundary"])).buffer(0)).simplify(tol, preserve_topology=True)
        g = polys_only(make_valid(g))
        gj = json.loads(json.dumps(mapping(g)), parse_float=lambda s: round(float(s), nd))
        feats.append({"type": "Feature", "properties": {"portal_id": int(x["code"]), "name": x["name"].replace(" DISTRICT", "").title(),
                                                         "province": PROV[x["prv_code"]]}, "geometry": gj})
    json.dump({"type": "FeatureCollection", "features": feats}, open(os.path.join(DATA, name), "w"), separators=(",", ":"))
    print(name, len(feats), "districts,", os.path.getsize(os.path.join(DATA, name)) // 1024, "KB")
