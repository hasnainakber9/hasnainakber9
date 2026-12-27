"""Flash floods: what the flood maps can and cannot see, and three tests of a possible rating. Writes FLASH_FLOODS.md.

Run: python3 checks/flash_floods.py (about a minute, needs Earth Engine).
Coordinates: GeoNames (CC BY 4.0). Height above the nearest river: ASF GLO-30 HAND (CC0), read on 27 December 2026.
"""
import csv, os, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import hazards as H, screen as S, thresholds as T  # noqa: E402

EDGES = [10, 50, 100, 200, 300, 400, 500, 750, 1000, 2000, 5000]


def map_coverage(ee):
    """Share of mountain stream cells (ground above 500 m) with modelled 1-in-100 year water within 500 m, by stream size."""
    pk = ee.FeatureCollection("WM/geoLab/geoBoundaries/600/ADM0").filter(ee.Filter.eq("shapeGroup", "PAK"))
    acc = ee.Image(H.IDS["rivers"]).select("b1"); proj = acc.projection()
    km2 = acc.multiply(ee.Image.pixelArea().reproject(proj)).divide(1e6)
    col = ee.ImageCollection(H.IDS["flood_model"])
    dem = ee.ImageCollection(H.IDS["dem"]).select("DEM").mosaic().setDefaultProjection("EPSG:4326", None, 30)
    cls = ee.Image(0)
    for i in range(len(EDGES) - 1):
        cls = cls.where(km2.gte(EDGES[i]).And(km2.lt(EDGES[i + 1])), i + 1)
    img = cls.rename("cls").toInt().updateMask(cls.gt(0)).updateMask(dem.gt(500))
    pts = img.stratifiedSample(numPoints=150, classBand="cls", region=pk.geometry().bounds(), projection=proj, seed=1, geometries=True).filterBounds(pk)
    r = col.mosaic().select("RP100_depth").unmask(0).reduceRegions(pts.map(lambda f: f.buffer(500)), ee.Reducer.max().setOutputs(["d"]), crs=col.first().select("RP100_depth").projection())
    got = {}
    for f in H.info(r.map(lambda f: f.setGeometry(None)))["features"]:
        got.setdefault(f["properties"]["cls"], []).append(f["properties"]["d"] >= T.FLOOD_WET_M)
    return [(EDGES[c - 1], EDGES[c], len(v), float(np.mean(v))) for c, v in sorted(got.items())]


def auc(hit, rnd):
    """Chance that a flooded village scores higher than a random one (0.5 = useless, 1 = perfect)."""
    return float(np.mean([(rnd < x).mean() + .5 * (rnd == x).mean() for x in hit]))


def main():
    rows = list(csv.DictReader(open(os.path.join(HERE, "flash_floods.csv"), encoding="utf-8")))
    sites = [{"id": f"v{i:03d}", "name": r["name"], "lat": float(r["latitude"]), "lon": float(r["longitude"]), "note": ""} for i, r in enumerate(rows)]
    n = sum(r["kind"] == "flooded" for r in rows)
    ee = H.ee_init()
    with ThreadPoolExecutor(4) as ex:
        a, b, c, d = ex.submit(map_coverage, ee), ex.submit(H.flood_model, sites), ex.submit(H.small_rivers, sites), ex.submit(H.water_observed, sites[:n])
        cover, fm, sr, wo = a.result(), b.result(), c.result(), d.result()
    out = ["# Flash floods: what this screen cannot see", "", "Written by `python3 checks/flash_floods.py` (added on 27 December 2026).", "",
           "## 1. From which river size do the flood maps show water?", "",
           "Random stream cells in the mountains of Pakistan (ground above 500 m). A cell counts when the maps show 0.1 m or more within 500 m in the 1-in-100 year flood.", "",
           "| Area that the stream drains | Cells | Maps show water |", "|---|---|---|"]
    out += [f"| {lo:,} to {hi:,} km² | {k} | {100 * s:.0f}% |" for lo, hi, k, s in cover]
    small = [(k, s) for lo, hi, k, s in cover if hi <= T.MAPS_START_KM2]; big = [(k, s) for lo, hi, k, s in cover if lo >= T.MAPS_START_KM2]
    share = lambda q: 100 * sum(k * s for k, s in q) / sum(k for k, _ in q)
    out += ["", f"Below {T.MAPS_START_KM2} km² the maps show water near {share(small):.0f}% of the streams, probably where a larger river is close. From {T.MAPS_START_KM2} km² it is {share(big):.0f}%. "
            "The map makers write that islands with basins under 500 km² are left out. In practice the same limit holds for small mountain rivers.", "",
            "## 2. Twelve places that were hit", "",
            "I first listed the places from memory. Then I looked for a source for each one. For the three Swat towns on the main river the source is about the flood of 2022.", "",
            "| Place | Flood | Largest stream within 500 m | River flood (modelled) | Flood water seen | Flash flood note |", "|---|---|---|---|---|---|"]
    st, both, note = S.settings(), 0, 0
    for s, r in zip(sites[:n], rows):
        q = S.derive(s, {"flood_model": fm[s["id"]], "small_rivers": sr[s["id"]], "water_observed": wo[s["id"]]}, st)["indicators"]
        low = q["flood_model"]["class"] == "low" and q["flood_seen"]["class"] == "low"; w = q["flood_model"].get("flash_floods_covered") is False
        both += low; note += w
        out.append(f"| {s['name']} | [{r['event']}]({r['source']}) | {sr[s['id']]['up_km2']:,.0f} km² | {q['flood_model']['class']} | {q['flood_seen']['class']} | {'yes' if w else 'no'} |")
    nr = sum(S.derive(s, {"flood_model": fm[s["id"]], "small_rivers": sr[s["id"]]}, st)["indicators"]["flood_model"].get("flash_floods_covered") is False for s in sites[n:])
    out += ["", f"**{both} of the {n} places get \"low\" on both flood ratings.** A reader could take that for safe. So the report now says at such sites that flash floods are not covered. "
            f"The note appears at {note} of the {n} places. The other {n - note} lie on a large river and are rated for that.", "",
            f"The note is not a danger sign. It appears where the maps show no river flood and the ground within 5 km differs by {T.HILLY_M} m or more. {nr} of {len(sites) - n} random villages in the same districts get it too.", "",
            "## 3. Can a simple terrain sign find the dangerous villages? No.", "",
            f"The {n} places against {len(sites) - n} random villages of Buner, Swat, Bajaur, Shangla and Ghizer. \"Score\" is the chance that a flooded place ranks above a random one: 0.5 is useless, 1 is perfect.", "",
            "| Sign | Flooded places | Random villages | Score |", "|---|---|---|---|"]
    y = np.arange(len(sites)) < n
    hand = np.array([float(r["height_above_river_m"] or "nan") for r in rows]); up = np.array([sr[s["id"]]["up_km2"] or 0 for s in sites])
    ok = ~np.isnan(hand)
    out.append(f"| Height above the nearest river, median | {np.median(hand[y & ok]):.0f} m | {np.median(hand[~y & ok]):.0f} m | {auc(-hand[y & ok], -hand[~y & ok]):.2f} |")
    out.append(f"| At most 5 m above the river | {100 * (hand[y & ok] <= 5).mean():.0f}% | {100 * (hand[~y & ok] <= 5).mean():.0f}% | |")
    out.append(f"| Largest stream within 500 m drains 10 km² or more | {100 * (up[y] >= 10).mean():.0f}% | {100 * (up[~y] >= 10).mean():.0f}% | {auc(up[y], up[~y]):.2f} |")
    out += ["", "Both signs point the right way, but they are far too weak for a rating. Many villages lie low and near a stream and were not hit. What decides is where the storm falls, and a map of the ground cannot tell that. "
            "So the screen has no flash flood rating. Twelve places are also too few for a finer test."]
    open(os.path.join(HERE, "FLASH_FLOODS.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
