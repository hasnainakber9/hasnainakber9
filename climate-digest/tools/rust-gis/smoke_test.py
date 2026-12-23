#!/usr/bin/env python3
"""Smoke test for the Rust GIS tools in this folder, on real data.

Data: a 30 m Copernicus GLO-30 elevation tile around Skardu (about 0.25 by 0.25 degrees).
It runs WhiteboxTools, richdem-rs, the Rust `geo` crate, RustGIS and two tile servers,
and prints simple checks. Nothing here needs a new account.

Run:  python3 smoke_test.py 2>&1 | tee smoke_test_output.txt

Each part is skipped, not failed, when its tool is not installed (see install.sh).
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
EX = HERE / "examples"
sys.path.insert(0, str(EX))

RESULTS = []


def section(title):
    print(f"\n== {title}")


def check(name, ok, detail=""):
    status = "PASS" if ok else "FAIL"
    RESULTS.append(status)
    print(f"  [{status}] {name}" + (f": {detail}" if detail else ""))
    return ok


def skip(name, why):
    RESULTS.append("SKIP")
    print(f"  [SKIP] {name}: {why}")


def info(text):
    print(f"  {text}")


def rel(path):
    return str(Path(path).resolve().relative_to(HERE))


def read(path):
    """Read band 1 as float64 with nodata set to NaN."""
    import numpy as np
    import rasterio

    with rasterio.open(path) as src:
        data = src.read(1).astype("float64")
        if src.nodata is not None:
            data[data == src.nodata] = np.nan
        data[~np.isfinite(data)] = np.nan
        return data, src.transform, src.crs


# ---------------------------------------------------------------- 1. versions
def versions():
    section("1. Versions")
    from importlib.metadata import PackageNotFoundError, version

    for pkg in ("whitebox", "richdem-rs", "rustgis", "shapely", "rasterio", "pyproj"):
        try:
            info(f"python {pkg} {version(pkg)}")
        except PackageNotFoundError:
            info(f"python {pkg}: not installed")
    for cmd in (["rustc", "--version"], ["cargo", "--version"]):
        if shutil.which(cmd[0]):
            info(subprocess.run(cmd, capture_output=True, text=True).stdout.strip())
    if shutil.which("cargo"):
        listed = subprocess.run(["cargo", "install", "--list"], capture_output=True, text=True).stdout
        for line in listed.splitlines():
            if line and not line.startswith(" "):
                info("cargo install: " + line.rstrip(":"))
    lock = EX / "rust_demo" / "Cargo.lock"
    if lock.exists():
        text = lock.read_text().split("[[package]]")
        for name in ("geo", "geo-algos", "richdem"):
            for block in text:
                if f'name = "{name}"\n' in block:
                    info(f"crate {name} " + block.split('version = "')[1].split('"')[0])


# ---------------------------------------------------------------- 2. elevation tile
def elevation():
    section("2. Elevation tile (Copernicus GLO-30, Skardu)")
    import numpy as np
    import skardu_dem
    from pyproj import Transformer

    path = skardu_dem.DEFAULT_OUT
    if path.exists():
        info(f"using cached {rel(path)}")
    else:
        _, source = skardu_dem.download(path)
        info(f"downloaded {rel(path)} from Earth Engine ({source})")
    dem, transform, crs = read(path)
    rows, cols = dem.shape
    info(f"{cols} x {rows} cells of {transform.a:.0f} m, {crs}, {path.stat().st_size / 1e6:.1f} MB, "
         f"{cols * rows * transform.a ** 2 / 1e6:.0f} km2")
    info(f"elevation min / median / max: {np.nanmin(dem):.1f} / {np.nanmedian(dem):.1f} / {np.nanmax(dem):.1f} m")
    x, y = Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform(*skardu_dem.SKARDU)
    col, row = (int(v) for v in ~transform * (x, y))
    check("tile is in UTM 43N with 30 m cells", crs.to_epsg() == 32643 and abs(transform.a - 30) < 1e-6)
    check("no empty cells", int(np.isnan(dem).sum()) == 0)
    check("elevation range fits the Karakoram", 2000 < np.nanmin(dem) < 2300 and 5000 < np.nanmax(dem) < 6500)
    check("Skardu town is near 2,230 m", 2180 < dem[row, col] < 2300, f"{dem[row, col]:.1f} m")
    return path, (row, col), (x, y)


# ---------------------------------------------------------------- 3. WhiteboxTools
def whitebox_part(dem_path, town_cell):
    section("3. WhiteboxTools: fill, flow accumulation, slope, height above nearest drainage")
    try:
        import whitebox  # noqa: F401
    except ImportError:
        skip("WhiteboxTools", "python package 'whitebox' is not installed")
        return None
    import numpy as np
    import whitebox_hand
    from pyproj import Transformer

    threshold = 1000  # cells; 1000 cells of 30 m are 0.9 km2
    start = time.time()
    paths = whitebox_hand.run(dem_path, DATA / "wbt", threshold)
    info(f"5 steps in {time.time() - start:.1f} s, outputs in {rel(DATA / 'wbt')}/")

    dem, transform, crs = read(paths["dem"])
    filled, _, _ = read(paths["filled"])
    accum, _, _ = read(paths["flow_accum"])
    slope, _, _ = read(paths["slope"])
    streams, _, _ = read(paths["streams"])
    hand, _, _ = read(paths["hand"])
    cell_km2 = transform.a ** 2 / 1e6
    to_lonlat = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)

    # Fill depressions
    raise_m = filled - dem
    info(f"fill: {int((raise_m > 0.001).sum()):,} cells raised, largest raise {np.nanmax(raise_m):.1f} m")
    check("filled surface is never below the input", np.nanmin(raise_m) > -1e-3, f"min change {np.nanmin(raise_m):.4f} m")

    # Flow accumulation
    row, col = np.unravel_index(np.nanargmax(accum), accum.shape)
    lon, lat = to_lonlat.transform(*(transform * (col + 0.5, row + 0.5)))
    top = accum >= np.percentile(accum, 99.9)
    info(f"flow accumulation: {np.nanmin(accum):.0f} to {np.nanmax(accum):,.0f} cells "
         f"({np.nanmax(accum) * cell_km2:.0f} km2 of the {accum.size * cell_km2:.0f} km2 tile)")
    info(f"largest value at {lon:.4f} E, {lat:.4f} N, elevation {dem[row, col]:.1f} m, on the west edge "
         f"where the Indus leaves the tile" if col == 0 else
         f"largest value at {lon:.4f} E, {lat:.4f} N, elevation {dem[row, col]:.1f} m")
    info(f"the {int(top.sum())} cells with the most flow: median elevation {np.median(dem[top]):.1f} m, "
         f"highest {dem[top].max():.1f} m (tile median {np.nanmedian(dem):.1f} m)")
    profile = []
    for c in (int(f * (accum.shape[1] - 1)) for f in (0.92, 0.66, 0.39, 0.13, 0.0)):
        r = int(np.nanargmax(accum[:, c]))
        profile.append(f"{accum[r, c] / 1000:.0f}k at {dem[r, c]:.0f} m")
    info("main stem, east to west: " + " -> ".join(profile))
    check("every cell has a flow value of 1 or more", np.nanmin(accum) >= 1 and not np.isnan(accum).any())
    check("the outlet is the lowest point of the filled surface",
          abs(filled[row, col] - np.nanmin(filled)) < 1.0,
          f"outlet {filled[row, col]:.1f} m, lowest {np.nanmin(filled):.1f} m")
    check("the Indus valley floor has the highest flow accumulation",
          dem[top].max() < np.percentile(dem, 10) and (dem < dem[row, col]).mean() < 0.01,
          f"top flow cells all below {dem[top].max():.0f} m; 10th percentile of the tile is {np.percentile(dem, 10):.0f} m")
    check("the outlet is on the tile edge", row in (0, accum.shape[0] - 1) or col in (0, accum.shape[1] - 1))

    # Slope
    info(f"slope min / median / max: {np.nanmin(slope):.1f} / {np.nanmedian(slope):.1f} / {np.nanmax(slope):.1f} degrees")
    check("slope stays between 0 and 90 degrees", np.nanmin(slope) >= 0 and np.nanmax(slope) < 90)

    # Height above nearest drainage
    has = np.isfinite(hand)
    stream_cells = int(np.nansum(streams > 0))
    info(f"streams: {stream_cells:,} cells with {threshold}+ cells upstream")
    info(f"height above nearest drainage: 0 to {np.nanmax(hand):.0f} m, median {np.nanmedian(hand):.0f} m; "
         f"{int((~has).sum()):,} cells have no value (they leave the tile before reaching a stream)")
    for limit in (5, 10, 20):
        info(f"  below {limit:>2} m: {(hand < limit).sum() * cell_km2:6.1f} km2 "
             f"({100 * (hand < limit).sum() / has.sum():.1f}% of cells with a value)")
    flat = has & (hand < 10)
    info(f"median slope where height is below 10 m: {np.nanmedian(slope[flat]):.1f} degrees; elsewhere {np.nanmedian(slope[has & ~flat]):.1f} degrees")
    info(f"Skardu town: elevation {dem[town_cell]:.1f} m, height above nearest drainage {hand[town_cell]:.1f} m, slope {slope[town_cell]:.1f} degrees")
    check("height above drainage is 0 on stream cells", float(np.nanmax(hand[streams > 0])) < 0.01)
    check("height above drainage is never negative", np.nanmin(hand) >= 0)
    check("low ground is flat ground", np.nanmedian(slope[flat]) < 5 < np.nanmedian(slope[has & ~flat]))
    return paths


# ---------------------------------------------------------------- 4. richdem-rs
def priority_flood(dem):
    """Plain priority-flood fill (Barnes et al. 2014) in Python, as an independent reference."""
    import heapq

    rows, cols = dem.shape
    out = dem.copy()
    seen = [[False] * cols for _ in range(rows)]
    heap = []
    for r in range(rows):
        for c in range(cols):
            if r in (0, rows - 1) or c in (0, cols - 1):
                seen[r][c] = True
                heap.append((out[r, c], r, c))
    heapq.heapify(heap)
    while heap:
        level, r, c = heapq.heappop(heap)
        for rr in (r - 1, r, r + 1):
            for cc in (c - 1, c, c + 1):
                if 0 <= rr < rows and 0 <= cc < cols and not seen[rr][cc]:
                    seen[rr][cc] = True
                    if out[rr, cc] < level:
                        out[rr, cc] = level
                    heapq.heappush(heap, (out[rr, cc], rr, cc))
    return out


def richdem_part(paths):
    section("4. richdem-rs (pure Rust port of RichDEM) against WhiteboxTools")
    try:
        import richdem_rs as rd
    except ImportError:
        skip("richdem-rs", "python package 'richdem-rs' is not installed")
        return
    if not paths:
        skip("richdem-rs", "needs the WhiteboxTools outputs from part 3")
        return
    import numpy as np
    import whitebox
    import whitebox_hand

    dem, transform, _ = read(paths["dem"])
    wbt_accum, _, _ = read(paths["flow_accum"])
    wbt_slope, _, _ = read(paths["slope"])
    # WhiteboxTools fill again, without its small gradient on flats, to compare like with like.
    plain = str(Path(paths["filled"]).with_name("filled_plain.tif"))
    wbt = whitebox.WhiteboxTools()
    wbt.set_verbose_mode(False)
    whitebox_hand.run_step("fill_depressions", plain,
                           lambda: wbt.fill_depressions(paths["dem"], plain, fix_flats=False))
    wbt_filled, _, _ = read(plain)
    geotransform = (transform.c, transform.a, 0.0, transform.f, 0.0, transform.e)

    start = time.time()
    grid = rd.rdarray(dem, no_data=-32768.0, geotransform=geotransform)
    filled = np.asarray(rd.FillDepressions(grid, epsilon=False, in_place=False))
    sloped = rd.FillDepressions(grid, epsilon=True, in_place=False)  # small gradient so water crosses flats
    accum = np.asarray(rd.FlowAccumulation(sloped, method="D8"))
    slope = np.asarray(rd.TerrainAttribute(grid, attrib="slope_degrees"))
    info(f"fill, D8 flow accumulation and slope in {time.time() - start:.1f} s")

    # Fill
    reference = priority_flood(dem)
    check("richdem-rs fill equals a plain priority-flood fill written in Python",
          np.abs(filled - reference).max() < 1e-6, f"largest difference {np.abs(filled - reference).max():.6f} m")
    differ = np.abs(filled - wbt_filled) > 0.01
    rows, cols = np.nonzero(differ)
    from_edge = np.minimum.reduce([rows, cols, dem.shape[0] - 1 - rows, dem.shape[1] - 1 - cols]) if differ.any() else np.array([0])
    info(f"fill against WhiteboxTools: {int(differ.sum())} of {dem.size:,} cells differ by more than 1 cm, "
         f"largest difference {np.abs(filled - wbt_filled).max():.2f} m, all within {int(from_edge.max())} cells of the tile edge")
    info("  (WhiteboxTools also raises some low cells on the edge itself; the plain method never does)")
    check("the two fills agree away from the tile edge", differ.mean() < 0.001 and from_edge.max() <= 30,
          f"{100 * differ.mean():.3f}% of cells differ")

    # Flow accumulation
    here = np.unravel_index(accum.argmax(), accum.shape)
    there = np.unravel_index(np.nanargmax(wbt_accum), wbt_accum.shape)
    apart = max(abs(int(here[0]) - int(there[0])), abs(int(here[1]) - int(there[1])))
    info(f"flow accumulation: largest value {accum.max():,.0f} cells (WhiteboxTools {np.nanmax(wbt_accum):,.0f})")
    check("both tools put the outlet in the same place", apart <= 10, f"{apart} cells ({apart * transform.a:.0f} m) apart on the same edge")
    check("largest flow accumulation agrees within 1%", abs(accum.max() / np.nanmax(wbt_accum) - 1) < 0.01,
          f"ratio {accum.max() / np.nanmax(wbt_accum):.4f}")

    # Slope: richdem uses Horn (1981) on a 3 x 3 window. WhiteboxTools 2.x uses a 5 x 5 window.
    z, cell = dem, transform.a
    dzdx = ((z[:-2, 2:] + 2 * z[1:-1, 2:] + z[2:, 2:]) - (z[:-2, :-2] + 2 * z[1:-1, :-2] + z[2:, :-2])) / (8 * cell)
    dzdy = ((z[2:, :-2] + 2 * z[2:, 1:-1] + z[2:, 2:]) - (z[:-2, :-2] + 2 * z[:-2, 1:-1] + z[:-2, 2:])) / (8 * cell)
    horn = np.degrees(np.arctan(np.hypot(dzdx, dzdy)))
    inner = (slice(1, -1), slice(1, -1))
    rd_diff = np.abs(slope[inner] - horn)
    wbt_diff = np.abs(wbt_slope[inner] - horn)
    corr = np.corrcoef(wbt_slope[inner].ravel(), horn.ravel())[0, 1]
    info(f"slope medians: richdem-rs {np.median(slope[inner]):.2f}, WhiteboxTools {np.nanmedian(wbt_slope[inner]):.2f}, "
         f"Horn formula in numpy {np.median(horn):.2f} degrees")
    info(f"WhiteboxTools against the Horn formula: median difference {np.nanmedian(wbt_diff):.2f} degrees, correlation {corr:.4f} "
         f"(it fits a 5 x 5 window, so small differences are expected)")
    check("richdem-rs slope equals the Horn (1981) formula", rd_diff.max() < 1e-3, f"largest difference {rd_diff.max():.1e} degrees")
    check("WhiteboxTools slope follows the same pattern", corr > 0.99 and np.nanmedian(wbt_diff) < 1.0)


# ---------------------------------------------------------------- 5. geo crate
def cargo_run(binary, stdin_text=""):
    cmd = ["nice", "-n", "10", "cargo", "run", "--release", "--quiet", "-j", "2", "--bin", binary]
    out = subprocess.run(cmd, cwd=EX / "rust_demo", input=stdin_text, capture_output=True, text=True, timeout=1500)
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip()[-400:])
    return json.loads(out.stdout)


def geo_part(paths, town_xy):
    section("5. Rust crates geo and geo-algos against shapely and pyproj")
    if not shutil.which("cargo"):
        skip("geo crate", "cargo is not installed")
        return
    if not paths:
        skip("geo crate", "needs the WhiteboxTools outputs from part 3")
        return
    import numpy as np
    from pyproj import Geod
    from rasterio import features
    from shapely.geometry import LineString, Point, Polygon, shape

    # A real polygon: the largest patch of ground less than 10 m above the nearest drainage.
    hand, transform, _ = read(paths["hand"])
    low = np.isfinite(hand) & (hand < 10)
    patches = [shape(g) for g, _ in features.shapes(low.astype("uint8"), mask=low, transform=transform, connectivity=4)]
    patch = max(patches, key=lambda p: p.area)
    outline = Polygon(patch.exterior).simplify(60, preserve_topology=True).buffer(0)
    if outline.geom_type == "MultiPolygon":
        outline = max(outline.geoms, key=lambda p: p.area)
    ring_a = [(round(x, 3), round(y, 3)) for x, y in outline.exterior.coords[:-1]]
    ring_b = [(round(x, 3), round(y, 3)) for x, y in Point(town_xy).buffer(5000, quad_segs=32).exterior.coords[:-1]]
    town = (round(town_xy[0], 3), round(town_xy[1], 3))
    floor, circle = Polygon(ring_a), Polygon(ring_b)
    text = "\n".join(f"{x:.3f} {y:.3f}" for x, y in ring_a) + "\n--\n"
    text += "\n".join(f"{x:.3f} {y:.3f}" for x, y in ring_b) + f"\n--\n{town[0]:.3f} {town[1]:.3f}\n"

    rust = cargo_run("geo_demo", text)
    # Douglas-Peucker on the outline as a line, so both libraries do the same thing.
    simple = LineString(list(floor.exterior.coords)).simplify(100, preserve_topology=False)
    geodesic_m = Geod(ellps="WGS84").inv(75.6333, 35.2971, 74.3144, 35.9208)[2]
    info(f"polygon: valley floor (below 10 m above drainage), {len(ring_a)} vertices, {floor.area / 1e6:.2f} km2")
    rows = [
        ("area (m2)", rust["area_m2"], floor.area),
        ("perimeter (m)", rust["perimeter_m"], floor.exterior.length),
        ("centroid x (m)", rust["centroid"][0], floor.centroid.x),
        ("centroid y (m)", rust["centroid"][1], floor.centroid.y),
        ("convex hull area (m2)", rust["hull_area_m2"], floor.convex_hull.area),
        ("overlap with 5 km circle at Skardu (m2)", rust["overlap_area_m2"], floor.intersection(circle).area),
        ("outline length after simplify 100 m (m)", rust["simplified_length_m"], simple.length),
        ("Skardu to Gilgit, geodesic (m)", rust["geodesic_m_geo"], geodesic_m),
    ]
    info(f"{'measure':42s} {'geo (Rust)':>18s} {'shapely / pyproj':>18s} {'difference':>12s}")
    worst = 0.0
    for name, a, b in rows:
        info(f"{name:42s} {a:18.3f} {b:18.3f} {a - b:12.2e}")
        if "simplify" not in name:
            worst = max(worst, abs(a - b) / max(abs(b), 1.0))
    check("geo agrees with shapely and pyproj on area, perimeter, centroid, hull, overlap and distance",
          worst < 1e-6, f"largest relative difference {worst:.1e}")
    # A raster outline has many exact ties, and the two libraries break ties differently,
    # so the simplified lines can differ by a vertex or two.
    check("simplify (Douglas-Peucker, 100 m) gives nearly the same line",
          abs(rust["simplified_vertices"] - len(simple.coords)) <= 0.01 * len(simple.coords)
          and abs(rust["simplified_length_m"] / simple.length - 1) < 1e-3,
          f"vertices: geo {rust['simplified_vertices']}, shapely {len(simple.coords)}; "
          f"length differs by {abs(rust['simplified_length_m'] - simple.length):.1f} m")
    check("point in polygon agrees (geo, geo-algos, shapely)",
          rust["point_inside_geo"] == rust["point_inside_geo_algos"] == floor.contains(Point(town)),
          f"Skardu town inside the valley floor polygon: {floor.contains(Point(town))}")
    check("geodesic distance agrees with pyproj within 1 mm", abs(rust["geodesic_m_geo"] - geodesic_m) < 1e-3)
    check("geo-algos Vincenty agrees with the geodesic within 1 cm",
          abs(rust["vincenty_m_geo_algos"] - geodesic_m) < 1e-2,
          f"{rust['vincenty_m_geo_algos']:.3f} m; haversine gives {rust['haversine_m_geo']:.0f} m")

    demo = cargo_run("richdem_demo")
    info(f"richdem crate {demo['richdem_version']} on a synthetic {demo['cells']:,}-cell terrain: "
         f"{demo['cells_raised']:,} cells raised, largest flow accumulation {demo['flow_accum_max']:,.0f} cells")
    check("richdem crate removes every depression", demo["depressions_before_fill"] and not demo["depressions_after_fill"])


# ---------------------------------------------------------------- 6. RustGIS
def rustgis_part(paths, town_xy):
    section("6. RustGIS (Python package): buffer, zonal statistics, PMTiles export")
    try:
        import rustgis
    except ImportError:
        skip("RustGIS", "python package 'rustgis' is not installed")
        return None
    if not paths:
        skip("RustGIS", "needs the WhiteboxTools outputs from part 3")
        return None
    import numpy as np
    import skardu_dem
    from pyproj import Transformer
    from rasterio import features
    from shapely.geometry import shape
    from shapely.ops import transform as reproject

    session = rustgis.Session()
    info(f"session: {len(session.commands())} commands, {len(session.tools())} built-in tools")
    layer = session.add_data(paths["hand"], name="hand")
    lon, lat = skardu_dem.SKARDU
    point = {"type": "FeatureCollection", "features": [{
        "type": "Feature", "properties": {"name": "Skardu"},
        "geometry": {"type": "Point", "coordinates": [lon, lat]}}]}
    town = session.add_geojson(point, name="town")
    ring = session.run_tool("buffer", input=town, distance=5, units="Kilometers")
    stats_layer = session.run_tool("zonalStats", raster=layer, polygons=ring, stats="mean,max,count")
    stats = stats_layer.to_geojson()
    stats = json.loads(stats) if isinstance(stats, str) else stats
    props = stats["features"][0]["properties"]

    # The same numbers with numpy: cells whose centre is inside the buffer.
    hand, transform, crs = read(paths["hand"])
    buffer_geojson = ring.to_geojson()
    buffer_geojson = json.loads(buffer_geojson) if isinstance(buffer_geojson, str) else buffer_geojson
    to_utm = Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform
    zone = reproject(to_utm, shape(buffer_geojson["features"][0]["geometry"]))
    inside = features.geometry_mask([zone], hand.shape, transform, invert=True) & np.isfinite(hand)
    info(f"5 km buffer around Skardu: {zone.area / 1e6:.2f} km2 (a circle would be 78.54 km2)")
    info(f"height above drainage in the buffer: RustGIS mean {props['hand_mean']:.2f} m over {props['hand_count']:,} cells; "
         f"numpy mean {hand[inside].mean():.2f} m over {int(inside.sum()):,} cells")
    check("buffer area is close to a 5 km circle", abs(zone.area / (np.pi * 25e6) - 1) < 0.005)
    check("zonal mean agrees with numpy within 1%", abs(props["hand_mean"] / hand[inside].mean() - 1) < 0.01)
    check("zonal cell count agrees with numpy within 1%", abs(props["hand_count"] / inside.sum() - 1) < 0.01)

    tiles = DATA / "tiles"
    tiles.mkdir(parents=True, exist_ok=True)
    archive = tiles / "skardu_hand.pmtiles"
    archive.unlink(missing_ok=True)
    session.run_tool("rasterToPmtiles", input=layer, minZoom=8, maxZoom=12, output=str(archive))
    head = archive.read_bytes()[:8] if archive.exists() else b""
    check("PMTiles archive written (zoom 8 to 12)", head[:7] == b"PMTiles" and head[7] == 3,
          f"{rel(archive)}, {archive.stat().st_size / 1e3:.0f} kB" if archive.exists() else "no file")
    return archive if archive.exists() else None


# ---------------------------------------------------------------- 7. tile servers
def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def curl(url, out=None):
    """Fetch with curl. Return (http status, content type, bytes)."""
    cmd = ["curl", "-s", "--noproxy", "*", "-m", "10", "-o", str(out or os.devnull),
           "-w", "%{http_code}|%{content_type}|%{size_download}", url]
    parts = subprocess.run(cmd, capture_output=True, text=True).stdout.split("|")
    return (int(parts[0]), parts[1], int(parts[2])) if len(parts) == 3 else (0, "", 0)


def serve_and_fetch(name, command, port, tiles):
    """Start one server, fetch tiles with curl, then stop the server by its process id."""
    from PIL import Image

    proc = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        base = f"http://127.0.0.1:{port}"
        ready = False
        for _ in range(50):
            if proc.poll() is not None:
                break
            if curl(f"{base}/health")[0] == 200:
                ready = True
                break
            time.sleep(0.2)
        if not check(f"{name} starts and answers /health", ready):
            return
        for source, path in tiles:
            out = DATA / "tiles" / f"_{name}_{source}.png"
            status, kind, size = curl(f"{base}/{path}", out)
            detail = f"/{path} -> HTTP {status}, {kind}, {size} bytes"
            ok = status == 200 and kind == "image/png" and out.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
            if ok:
                image = Image.open(out)
                shown = sum(1 for a in image.convert("RGBA").getdata(3) if a > 0)
                detail += f", {image.size[0]} x {image.size[1]} px, {100 * shown / (image.size[0] * image.size[1]):.0f}% of pixels drawn"
            check(f"{name} serves a PNG tile from {source}", ok, detail)
            out.unlink(missing_ok=True)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        check(f"{name} stopped (process {'ended' if proc.poll() is not None else 'still running'})", proc.poll() is not None)


def tile_servers(archive):
    section("7. Tile servers: tileserver and martin, one tile each with curl")
    tiles_dir = DATA / "tiles"
    tiles_dir.mkdir(parents=True, exist_ok=True)
    wanted = []
    if archive:
        # Zoom 11 tile that holds Skardu town (x 1454, y 809).
        wanted.append(("the Skardu PMTiles archive", "skardu_hand/11/1454/809"))
    if shutil.which("tileserver"):
        if not (tiles_dir / "grid-mb.mbtiles").exists():
            subprocess.run(["tileserver", "fixtures", str(tiles_dir)], capture_output=True)
        wanted.append(("a demo MBTiles archive", "grid-mb/2/1/1"))
        port = free_port()
        serve_and_fetch("tileserver", ["tileserver", "serve", "--dir", str(tiles_dir), "--addr", f"127.0.0.1:{port}"],
                        port, [(s, p + ".png") for s, p in wanted])
    else:
        skip("tileserver", "not installed (cargo install tileserver)")
    if shutil.which("martin"):
        if not wanted:
            skip("martin", "no tile archive to serve")
            return
        port = free_port()
        serve_and_fetch("martin", ["martin", str(tiles_dir), "--listen-addresses", f"127.0.0.1:{port}"], port, wanted)
    else:
        skip("martin", "not installed (see install.sh)")


def main():
    print("Rust GIS toolbox smoke test")
    print(time.strftime("run on %Y-%m-%d %H:%M UTC", time.gmtime()))
    versions()
    dem_path, town_cell, town_xy = elevation()
    paths = archive = None
    for part in (lambda: whitebox_part(dem_path, town_cell),):
        try:
            paths = part()
        except Exception as err:  # noqa: BLE001 - report and go on
            check("WhiteboxTools part ran", False, str(err)[:300])
    for label, part in (("richdem-rs", lambda: richdem_part(paths)),
                        ("geo crate", lambda: geo_part(paths, town_xy))):
        try:
            part()
        except Exception as err:  # noqa: BLE001
            check(f"{label} part ran", False, str(err)[:300])
    try:
        archive = rustgis_part(paths, town_xy)
    except Exception as err:  # noqa: BLE001
        check("RustGIS part ran", False, str(err)[:300])
    try:
        tile_servers(archive)
    except Exception as err:  # noqa: BLE001
        check("tile server part ran", False, str(err)[:300])

    section("Summary")
    counts = {s: RESULTS.count(s) for s in ("PASS", "FAIL", "SKIP")}
    print(f"  {counts['PASS']} passed, {counts['FAIL']} failed, {counts['SKIP']} skipped")
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
