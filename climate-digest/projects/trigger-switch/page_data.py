"""Turns raw/ into the files the page reads: page/data/ISO.json (districts: name, outline, monthly rain) and
page/data/countries.json, plus three pictures. Run after extract.py, false_storms.py and analyse.py."""
import concurrent.futures as cf
import csv
import json
import os

import numpy as np
from PIL import Image, ImageDraw

import analyse
import extract
import switch as sw

ee = extract.ee
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "page", "data")
A64 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"
WEST, EAST, NORTH, SOUTH, PX = -93.5, 180.0, 45.7, -36.5, 10          # world picture: 10 pixels a degree
COLOURS = {"rare": (227, 73, 72), "ok": (150, 158, 176), "often": (42, 120, 214), "land": (128, 136, 150, 58)}


def code(values):
    """Whole millimetres, two characters each (0 to 4095)."""
    v = np.rint(values).astype(int)
    assert v.min() >= 0 and v.max() < 4096, v.max()
    return "".join(A64[x >> 6] + A64[x & 63] for x in v)


def rings(geo):
    t = geo["type"]
    if t == "Polygon":
        return [geo["coordinates"]]
    if t == "MultiPolygon":
        return geo["coordinates"]
    return [p for g in geo.get("geometries", []) for p in rings(g)] if t == "GeometryCollection" else []


def outlines(iso, km):
    fc = extract.areas(iso).map(lambda f: ee.Feature(f.simplify(km * 1000)).select(["shapeID"]))
    out = {f["properties"]["shapeID"]: rings(f["geometry"]) for f in fc.getInfo()["features"]}
    lost = [k for k, v in out.items() if not v]                           # city districts smaller than the simplification
    if lost:
        fine = extract.areas(iso).filter(ee.Filter.inList("shapeID", lost)).map(lambda f: ee.Feature(f.simplify(30)).select(["shapeID"]))
        out.update({f["properties"]["shapeID"]: rings(f["geometry"]) for f in fine.getInfo()["features"]})
    return out


def size(ring):
    a = np.array(ring)
    return abs(np.dot(a[:-1, 0], a[1:, 1]) - np.dot(a[1:, 0], a[:-1, 1])) / 2


def paths(shapes, keep):
    """SVG paths on a grid 1000 wide, small numbers only. Tiny islands are dropped, never a whole district."""
    pts = np.array([q for k in keep for p in shapes[k] for r in p for q in r])
    pts[:, 0] = np.where(pts[:, 0] < -170, pts[:, 0] + 360, pts[:, 0])   # Fiji lies on both sides of 180 degrees
    x0, x1, y0, y1 = pts[:, 0].min(), pts[:, 0].max(), pts[:, 1].min(), pts[:, 1].max()
    c = np.cos(np.radians((y0 + y1) / 2))
    k = 1000 / max((x1 - x0) * c, (y1 - y0))
    out = {}
    for i in keep:
        polys = sorted((r for p in shapes[i] for r in p), key=size, reverse=True)
        big = size(polys[0])
        d = ""
        for n, r in enumerate(polys):
            if n and size(r) * c * k * k < 6 and size(r) < big / 20:
                continue
            q = [(round(((x + 360 if x < -170 else x) - x0) * c * k), round((y1 - y) * k)) for x, y in (z[:2] for z in r)]
            q = [q[0]] + [b for a, b in zip(q, q[1:]) if a != b]
            d += f"M{q[0][0]} {q[0][1]}l" + " ".join(f"{b[0] - a[0]} {b[1] - a[1]}" for a, b in zip(q, q[1:-1])) + "z" if len(q) > 3 else ""
        out[i] = d.replace(" -", "-")
    return out, round((x1 - x0) * c * k), round((y1 - y0) * k)


def country(c, st):
    z = analyse.load(c)
    ok = np.isfinite(z["v2"]).all(1) & np.isfinite(z["v3"]).all(1)
    deg = {"1": 3, "2": 2}[c["level"]]
    shapes = outlines(c["iso3"], deg)
    ids = [str(i) for i in z["ids"]]
    order = sorted((i for i in range(len(ids)) if ok[i] and shapes.get(ids[i])), key=lambda i: str(z["names"][i]).lower())
    d, w, h = paths(shapes, [ids[i] for i in order])
    with open(os.path.join(OUT, c["iso3"] + ".json"), "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(json.dumps(dict(n=str(z["names"][i]), d=d[ids[i]], a=code(z["v2"][i]), b=code(z["v3"][i])), ensure_ascii=False, separators=(",", ":")) for i in order) + "\n]\n")
    first, length = sw.parse_season(c["season1"])
    years, old = sw.season_totals(z["v2"], z["months"], first, length)
    _, new = sw.season_totals(z["v3"], z["months"], first, length)
    start = analyse.CLEAN_FROM if analyse.flagged(st[c["iso3"]]) else 1981
    t = (years >= start) & (years <= analyse.LAST)
    r = sw.compare(old[:, t], new[:, t], analyse.N)
    cls = np.where(~r["usable"], "none", np.where(r["ratio"] <= 2 / 3, "rare", np.where(r["ratio"] >= 1.5, "often", "ok")))
    u = r["usable"]
    info = dict(i=c["iso3"], n=c["country"], r=c["region"], s=[s for s in (c["season1"], c["season2"]) if s], l=int(c["level"]), y=start, w=w, h=h, k=len(order),
                rare=int((cls[u] == "rare").sum()), often=int((cls[u] == "often").sum()), used=int(u.sum()), storms=[round(st[c["iso3"]][x], 3) for x in ("v3_before", "v3_since")])
    return info, [(shapes[ids[i]], cls[i]) for i in range(len(ids)) if shapes.get(ids[i])]


def world(polys, other):
    s = 2                                                                 # draw twice as large, then shrink for smooth edges
    wh = (int((EAST - WEST) * PX * s), int((NORTH - SOUTH) * PX * s))
    im = Image.new("RGBA", wh, (0, 0, 0, 0))
    g = ImageDraw.Draw(im)
    to = lambda r: [((x - WEST) * PX * s, (NORTH - y) * PX * s) for x, y in (q[:2] for q in r)]
    for shp in other:
        for p in shp:
            if len(p[0]) > 3:
                g.polygon(to(p[0]), fill=COLOURS["land"])
    for shp, c in polys:
        for p in shp:
            if len(p[0]) > 3:
                g.polygon(to(p[0]), fill=COLOURS["land"] if c == "none" else COLOURS[c] + (255,))
    im = im.resize((wh[0] // s, wh[1] // s), Image.LANCZOS)
    im.quantize(48, method=Image.Quantize.FASTOCTREE).save(os.path.join(HERE, "page", "world.png"), optimize=True)
    return im.size


def where(shapes_by_country):
    """Which country is under a click on the world picture: half-degree cells, as [run length, country number] per row."""
    im = Image.new("L", (int((EAST - WEST) * 2), int((NORTH - SOUTH) * 2)), 0)
    g = ImageDraw.Draw(im)
    for n, shapes in enumerate(shapes_by_country, 1):
        for shp in shapes:
            for p in shp:
                if len(p[0]) > 3:
                    g.polygon([((q[0] - WEST) * 2, (NORTH - q[1]) * 2) for q in p[0]], fill=n, outline=n)
    a = np.array(im)
    rows = []
    for r in a:
        cut = [0] + [int(i) + 1 for i in np.flatnonzero(np.diff(r))] + [len(r)]
        rows.append([[j - i, int(r[i])] for i, j in zip(cut, cut[1:])])
    return dict(w=a.shape[1], rows=rows)


def storm_maps():
    """Two pictures: how often version 3 alone shows heavy rain, before July 1998 and since. Asia and Africa."""
    z = np.load(os.path.join(analyse.RAW, "_storms.npz"))
    shape = tuple(z["shape"])
    v3 = np.unpackbits(z["v3"])[:int(np.prod(shape))].reshape(shape)
    rows, cols = slice(16, 344), slice(640, 1200)                         # 46 N to 36 S, 20 W to 120 E
    land = z["land"][rows, cols] > 0
    for name, t in (("before", slice(0, 210)), ("since", slice(210, None))):
        rate = v3[t][:, rows, cols].sum(0) / (v3[t].shape[0] / 120)       # months in ten years
        a = np.zeros(rate.shape + (4,), "uint8")
        a[land] = COLOURS["land"]
        for lo, c in ((.3, (244, 166, 200, 255)), (1.5, (225, 60, 130, 255)), (3, (140, 10, 75, 255))):
            a[land & (rate >= lo)] = c
        im = Image.fromarray(a).resize((a.shape[1] * 3, a.shape[0] * 3), Image.NEAREST)
        im.save(os.path.join(HERE, "page", f"storms_{name}.png"), optimize=True)
        print(name, "land points with 0.3+, 1.5+, 3+ such months in ten years:", [int((land & (rate >= x)).sum()) for x in (.3, 1.5, 3)], "of", int(land.sum()))


def main():
    os.makedirs(OUT, exist_ok=True)
    storm_maps()
    st = analyse.storms()
    cs = analyse.countries()
    with cf.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda c: country(c, st), cs))
    infos = [r[0] for r in res]
    have = [c["iso3"] for c in cs]
    adm0 = ee.FeatureCollection("WM/geoLab/geoBoundaries/600/ADM0").filter(ee.Filter.inList("shapeGroup", have + ["ATA", "GRL", "CAN", "RUS", "USA"]).Not())
    other = [rings(f["geometry"]) for f in adm0.map(lambda f: ee.Feature(f.simplify(8000)).select(["shapeGroup"])).getInfo()["features"]]
    usa = ee.FeatureCollection("WM/geoLab/geoBoundaries/600/ADM0").filter(ee.Filter.eq("shapeGroup", "USA")).map(lambda f: ee.Feature(f.simplify(8000)).select(["shapeGroup"])).getInfo()["features"]
    wh = world([p for r in res for p in r[1]], other + [rings(f["geometry"]) for f in usa])
    z = np.load(os.path.join(analyse.RAW, f"{have[0]}_2.npz"))
    json.dump(dict(first=[1981, 1], months=len(z["months"]), last=[int(x) for x in z["months"][-1]], world=dict(w=wh[0], h=wh[1], west=WEST, north=NORTH, px=PX), countries=infos,
                   where=where([[p[0] for p in r[1]] for r in res])),
              open(os.path.join(OUT, "countries.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("countries", len(infos), "| districts", sum(i["k"] for i in infos), "| used", sum(i["used"] for i in infos), "rare", sum(i["rare"] for i in infos), "often", sum(i["often"] for i in infos), "| world", wh)


if __name__ == "__main__":
    main()
