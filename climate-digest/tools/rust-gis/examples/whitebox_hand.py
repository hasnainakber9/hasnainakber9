"""Terrain and drainage layers from one elevation file, with WhiteboxTools.

Steps: fill depressions, D8 flow accumulation, slope, stream cells, and height above the
nearest drainage (HAND). WhiteboxTools calls the last one "ElevationAboveStream".

Usage:  python3 whitebox_hand.py dem.tif out_dir [stream_threshold_cells]

The elevation file should be in a projected system with metres (for example UTM).
"""
import sys
from pathlib import Path

NODATA = -32768.0


def clean_copy(dem, out):
    """Write a float32 copy with a plain nodata value. Earth Engine files use -inf."""
    import numpy as np
    import rasterio

    with rasterio.open(dem) as src:
        data = src.read(1).astype("float32")
        profile = src.profile
        bad = ~np.isfinite(data)
        if src.nodata is not None and np.isfinite(src.nodata):
            bad |= data == src.nodata
    data[bad] = NODATA
    profile.update(dtype="float32", nodata=NODATA, compress="deflate", count=1)
    with rasterio.open(out, "w", **profile) as dst:
        dst.write(data, 1)
    return out


def run_step(tool, output, call, tries=2):
    """Run one WhiteboxTools call and make sure it wrote its file.

    The Python wrapper returns 0 even when the tool wrote nothing, so the file is the real check.
    A missing file gets one more try before the step counts as failed.
    """
    code = None
    for attempt in range(tries):
        Path(output).unlink(missing_ok=True)
        code = call()
        if code == 0 and Path(output).exists():
            return
        print(f"note: WhiteboxTools {tool} wrote no file (try {attempt + 1} of {tries})", file=sys.stderr)
    raise RuntimeError(f"WhiteboxTools step failed: {tool} (code {code})")


def run(dem, out_dir, stream_threshold_cells=1000):
    """Run the five steps. Return a dict of output paths."""
    import whitebox

    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {name: str(out_dir / f"{name}.tif")
             for name in ("dem", "filled", "flow_accum", "slope", "streams", "hand")}
    clean_copy(dem, paths["dem"])

    wbt = whitebox.WhiteboxTools()
    wbt.set_verbose_mode(False)
    wbt.set_working_dir(str(out_dir))

    steps = [
        ("fill_depressions", "filled",
         lambda: wbt.fill_depressions(paths["dem"], paths["filled"], fix_flats=True)),
        ("d8_flow_accumulation", "flow_accum",
         lambda: wbt.d8_flow_accumulation(paths["filled"], paths["flow_accum"], out_type="cells")),
        ("slope", "slope",
         lambda: wbt.slope(paths["dem"], paths["slope"], units="degrees")),
        ("extract_streams", "streams",
         lambda: wbt.extract_streams(paths["flow_accum"], paths["streams"], threshold=stream_threshold_cells)),
        ("elevation_above_stream", "hand",
         lambda: wbt.elevation_above_stream(paths["filled"], paths["streams"], paths["hand"])),
    ]
    for tool, key, step in steps:
        run_step(tool, paths[key], step)
    return paths


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    threshold = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
    for key, value in run(sys.argv[1], sys.argv[2], threshold).items():
        print(f"{key:11s} {value}")
