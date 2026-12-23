"""Download a small elevation tile around Skardu as a GeoTIFF.

Source: Copernicus GLO-30 on Earth Engine. Output: UTM zone 43N (EPSG:32643), 30 m cells.
The box is about 0.25 by 0.25 degrees, so the file is about 3 MB.

Needs the Earth Engine variables that tools/ee_auth.py reads. No key is written or printed.

Usage:  python3 skardu_dem.py [out.tif]
"""
import sys
from pathlib import Path

BOX = (75.50, 35.20, 75.75, 35.45)  # west, south, east, north (degrees)
SKARDU = (75.6333, 35.2971)         # lon, lat of the town
CELL = 30.0                         # metres
CRS = "EPSG:32643"                  # UTM zone 43N
# The 2024 release replaces the older collection id; the old one is kept as a fallback.
COLLECTIONS = ("COPERNICUS/DEM/GLO30_2024_1", "COPERNICUS/DEM/GLO30")

HERE = Path(__file__).resolve().parent
DEFAULT_OUT = HERE.parent / "data" / "skardu_glo30_utm43n.tif"


def utm_grid():
    """Return (left, top, width, height) of a 30 m grid that covers BOX."""
    from pyproj import Transformer

    tr = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)
    w, s, e, n = BOX
    xs, ys = zip(*(tr.transform(x, y) for x, y in ((w, s), (w, n), (e, s), (e, n))))
    left = CELL * round(min(xs) / CELL)
    top = CELL * round(max(ys) / CELL)
    width = int(round((max(xs) - left) / CELL))
    height = int(round((top - min(ys)) / CELL))
    return left, top, width, height


def download(out=DEFAULT_OUT):
    sys.path.insert(0, str(HERE.parents[1]))  # climate-digest/tools
    import ee_auth

    ee = ee_auth.init()
    w, s, e, n = BOX
    region = ee.Geometry.Rectangle([w, s, e, n], proj="EPSG:4326", geodesic=False)
    left, top, width, height = utm_grid()
    grid = {
        "dimensions": {"width": width, "height": height},
        "affineTransform": {"scaleX": CELL, "shearX": 0, "translateX": left,
                            "shearY": 0, "scaleY": -CELL, "translateY": top},
        "crsCode": CRS,
    }
    last_error = None
    for cid in COLLECTIONS:
        try:
            col = ee.ImageCollection(cid).filterBounds(region).select("DEM")
            native = col.first().projection()
            # Bilinear resampling avoids the stair steps that nearest neighbour leaves in a DEM.
            dem = col.mosaic().setDefaultProjection(native).resample("bilinear").toFloat()
            data = ee.data.computePixels({"expression": dem, "fileFormat": "GEO_TIFF", "grid": grid})
        except Exception as err:  # noqa: BLE001 - try the next collection id
            last_error = err
            continue
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        return out, cid
    raise RuntimeError(f"Earth Engine download failed: {str(last_error)[:200]}")


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    path, source = download(target)
    print(f"saved {path} ({path.stat().st_size / 1e6:.1f} MB) from {source}")
