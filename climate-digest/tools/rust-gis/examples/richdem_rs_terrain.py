"""Fill depressions, D8 flow accumulation and slope with richdem-rs (pure Rust, no GDAL).

Usage:  python3 richdem_rs_terrain.py dem.tif out_dir

The elevation file should be in a projected system with metres. Files are read and written
with rasterio. richdem-rs is under GPL-3.0-only.
"""
import sys
from pathlib import Path


def run(dem_path, out_dir):
    import numpy as np
    import rasterio
    import richdem_rs as rd

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with rasterio.open(dem_path) as src:
        dem = src.read(1).astype("float64")
        profile = src.profile
        t = src.transform
    nodata = -32768.0
    dem[~np.isfinite(dem)] = nodata
    grid = rd.rdarray(dem, no_data=nodata, geotransform=(t.c, t.a, 0.0, t.f, 0.0, t.e))

    # "epsilon" adds a very small downhill gradient, so water can cross the filled areas.
    filled = rd.FillDepressions(grid, epsilon=True, in_place=False)
    layers = {
        "filled": np.asarray(filled),
        "flow_accum": np.asarray(rd.FlowAccumulation(filled, method="D8")),
        "slope": np.asarray(rd.TerrainAttribute(grid, attrib="slope_degrees")),
    }
    profile.update(dtype="float32", nodata=nodata, compress="deflate", count=1)
    paths = {}
    for name, data in layers.items():
        paths[name] = out_dir / f"{name}.tif"
        with rasterio.open(paths[name], "w", **profile) as dst:
            dst.write(data.astype("float32"), 1)
    return paths, layers


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    written, values = run(sys.argv[1], sys.argv[2])
    for key, path in written.items():
        print(f"{key:10s} {path}  min {values[key].min():.1f}  max {values[key].max():.1f}")
