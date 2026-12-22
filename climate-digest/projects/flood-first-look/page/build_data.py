"""Map data for the page: python3 page/build_data.py Union_Council.shp ne_10m_rivers.zip -> page/data.json"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import box

sys.path.insert(0, str(Path(__file__).parents[1]))
import analyse as a  # noqa: E402

SHP, RIVERS = sys.argv[1:3]
g = a.load(7)
geo = gpd.read_file("data/councils.geojson")[["uid", "geometry"]]
g = geo.merge(g, on="uid").to_crs(32642)
uc = gpd.read_file(SHP)[["DISTRICT", "geometry"]].dropna(subset=["geometry"])
uc["DISTRICT"] = uc.DISTRICT.str.strip().str.upper()
want = ["BHAKKAR", "CHINIOT", "DERA GHAZI KHAN", "D G KHAN", "D.G.KHAN", "JHANG", "LAYYAH", "LEIAH", "MUZAFFARGARH", "RAJANPUR"]
uc = uc[uc.DISTRICT.isin(want)].to_crs(32642)
uc["geometry"] = uc.buffer(150)
dist = uc.dissolve("DISTRICT").buffer(-150)
x0, y0, x1, y1 = dist.total_bounds
W = 600
k = W / (x1 - x0)
H = round((y1 - y0) * k)


def path(geom, tol):
    geom = geom.simplify(tol)
    polys = geom.geoms if geom.geom_type == "MultiPolygon" else [geom] if geom.geom_type == "Polygon" else [p for p in geom.geoms if p.geom_type == "Polygon"]
    out = ""
    for p in polys:
        if p.area < 4e5:
            continue
        for ring in [p.exterior]:
            pts = [f"{(x - x0) * k:.1f} {(y1 - y) * k:.1f}" for x, y in ring.coords]
            out += "M" + "L".join(pts[:-1]) + "Z"
    return out


riv = gpd.read_file(f"zip://{RIVERS}").to_crs(32642).clip(box(x0 - 3e4, y0 - 3e4, x1 + 3e4, y1 + 3e4))
lines = []
for r in riv.itertuples():
    parts = r.geometry.geoms if r.geometry.geom_type == "MultiLineString" else [r.geometry]
    for p in parts:
        lines.append({"n": r.name, "d": "M" + "L".join(f"{(x - x0) * k:.1f} {(y1 - y) * k:.1f}" for x, y in p.simplify(300).coords)})
by = pd.read_csv("data/by_date_7.csv") if Path("data/by_date_7.csv").exists() else pd.DataFrame(columns=["uid", "until", "flood_share"])
piv = by.pivot_table(index="uid", columns="until", values="flood_share")
rows = []
for r in g.itertuples():
    rows.append({"c": r.council, "t": r.tehsil, "d": {"Leiah": "Layyah"}.get(r.district, r.district), "v": int(r.villages), "h": int(r.houses), "x": int(r.damaged), "p": round(r.population),
                 "f": round(r.flood_share, 4), "z": round(r.hazard_share, 4), "m": str(r.first_visit)[:10],
                 "e": [round(float(v), 4) if pd.notna(v) else 0 for v in piv.loc[r.uid]] if r.uid in piv.index else [], "s": path(r.geometry, 250)})
out = {"w": W, "hgt": H, "dates": list(piv.columns), "councils": rows, "rivers": lines,
       "districts": [{"n": n.title().replace("D G Khan", "Dera Ghazi Khan").replace("D.G.Khan", "Dera Ghazi Khan").replace("Leiah", "Layyah"), "s": path(s, 500), "x": round((s.representative_point().x - x0) * k), "y": round((y1 - s.representative_point().y) * k)} for n, s in dist.items()]}
json.dump(out, open("page/data.json", "w"), separators=(",", ":"), ensure_ascii=False)
print(W, H, len(rows), "councils", [d["n"] for d in out["districts"]], {l["n"] for l in lines}, round(Path("page/data.json").stat().st_size / 1024), "KB")
