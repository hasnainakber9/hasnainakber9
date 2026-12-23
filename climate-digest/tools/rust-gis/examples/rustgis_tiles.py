"""Turn a raster into a PMTiles archive with RustGIS. No GDAL is needed.

The archive holds Web Mercator PNG tiles. A tile server (martin, tileserver) or a static
host can serve it, and MapLibre can read it.

Usage:  python3 rustgis_tiles.py raster.tif out.pmtiles [min_zoom max_zoom] [preview.png]
"""
import sys
from pathlib import Path


def export(raster, out, min_zoom=8, max_zoom=12, preview=None):
    """Write `out` and return its path. `preview` is an optional PNG map of the layer."""
    import rustgis

    out = Path(out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    session = rustgis.Session()
    layer = session.add_data(str(raster), name=Path(raster).stem)
    session.run_tool("rasterToPmtiles", input=layer, minZoom=min_zoom, maxZoom=max_zoom, output=str(out))
    if preview:
        session.to_png(str(preview), width=800, height=900)
    return out


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    zooms = [int(v) for v in sys.argv[3:5]] if len(sys.argv) >= 5 else [8, 12]
    picture = sys.argv[5] if len(sys.argv) > 5 else None
    path = export(sys.argv[1], sys.argv[2], zooms[0], zooms[1], picture)
    print(f"wrote {path} ({path.stat().st_size / 1e3:.0f} kB), zoom {zooms[0]} to {zooms[1]}")
