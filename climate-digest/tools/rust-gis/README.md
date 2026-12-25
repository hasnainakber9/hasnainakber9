# Rust GIS toolbox

Rust tools for terrain, geometry and map tiles. Each one was checked on 23 December 2026:
the repository exists, the licence and latest release were read from the source, and the
tool was installed and run here where that was possible.

Test machine: Ubuntu 24.04, Python 3.13, Rust 1.97, 4 cores.

## Tools

| Tool | Verified link | What it is for | Licence | Latest release | Pure Rust | Installed and tested here | Install command |
|---|---|---|---|---|---|---|---|
| WhiteboxTools | [jblindsay/whitebox-tools](https://github.com/jblindsay/whitebox-tools) | Terrain, hydrology and raster analysis from the command line. The binary here lists 484 tools. | MIT | 2.4.0, 17 May 2024 | Yes | **Yes** | `pip install whitebox` (wrapper 2.3.6; it downloads the binary from whiteboxgeo.com) |
| geo | [georust/geo](https://github.com/georust/geo) | Geometry types and algorithms: area, centroid, hull, overlay, simplify, geodesic distance. | MIT or Apache-2.0 | 0.34.0, 30 Nov 2026 | Yes. PROJ is only an optional feature. | **Yes** | `cargo add geo` |
| geo-algos | [AbdeldjalilChougui/geo-algos](https://github.com/AbdeldjalilChougui/geo-algos) | Classic algorithms written from scratch for learning: point in polygon, haversine, Vincenty, Douglas-Peucker, R-tree. | MIT | 0.1.0, 18 Oct 2026 | Yes, no dependencies | **Yes** | `cargo add geo-algos` |
| richdem-rs | [opengeos/richdem-rs](https://github.com/opengeos/richdem-rs) | Port of RichDEM: depression filling and breaching, flow accumulation, slope, aspect, curvature. | GPL-3.0-only | 0.2.1, 24 Nov 2026 | Yes. It reads rasters with `terrio`, not GDAL. | **Yes** (Python wheel and Rust crate) | `pip install richdem-rs` or `cargo add richdem` |
| martin | [maplibre/martin](https://github.com/maplibre/martin) | Tile server for PostGIS, MBTiles and PMTiles. | MIT or Apache-2.0 | 2.1.0, 7 Dec 2026 | Rust code. The build also compiles some C (SQLite, TLS). | **Yes, release 1.14.0** (18 Aug 2026). 2.1.0 needs Rust 1.98. | `cargo install martin --version 1.14.0 --locked --no-default-features --features mbtiles,pmtiles` |
| tileserver | [AbdeldjalilChougui/tileserver](https://github.com/AbdeldjalilChougui/tileserver) | Small tile server for PMTiles and MBTiles files. | MIT | 0.1.0, 18 Oct 2026 | Rust code with bundled SQLite | **Yes** | `cargo install tileserver --locked` |
| RustGIS | [opengeos/RustGIS](https://github.com/opengeos/RustGIS) | Desktop GIS with a command line and a Python package. The engine runs without a screen. | Apache-2.0 | 0.12.0, 21 Dec 2026 | Rust code. No GDAL or PROJ. The build compiles some C (Zstandard, SQLite, TLS). | **Yes** (Python package) | `pip install rustgis` (Python 3.12 or newer) |
| sarpro | [bogwi/sarpro](https://github.com/bogwi/sarpro) | Turns Sentinel-1 GRD products into GeoTIFF or JPEG pictures. | MIT or Apache-2.0 | 0.3.2, 1 Sep 2025 (crates.io) | **No.** It needs the GDAL C library. | **No.** GDAL is not on this machine. | `sudo apt-get install -y libgdal-dev gdal-bin pkg-config && cargo install sarpro --no-default-features --locked` (not tested) |
| geod-global | [gaopengbin/geod-global](https://github.com/gaopengbin/geod-global) | Desktop app to search and download Sentinel, Landsat, elevation and other data. | GPL-3.0-only | 0.2.6, 6 Nov 2026 | No. Its build needs Rust and Node. | **No.** Windows 10/11 only. | Windows installer from the release page |

Run `bash install.sh` to install the working set again. It is safe to run twice.
The second run here took 17 seconds and built nothing.

## Smoke test on real data

`python3 smoke_test.py` runs everything on a 30 m Copernicus GLO-30 tile around Skardu
(763 x 929 cells, 638 km2, UTM 43N). The saved run is in `smoke_test_output.txt`:
37 checks passed, none failed.

- **WhiteboxTools.** Five steps in under one second. Fill raised about 45,000 cells, 53.8 m at most.
  Flow accumulation runs from 1 to 665,900 cells. The largest value is on the west edge at
  75.4999 E, 35.4112 N and 2,177.6 m, where the Indus leaves the tile. The 709 cells with the
  most flow all lie below 2,190 m. The tile median is 2,736 m. Slope runs from 0 to 78.2 degrees,
  median 26.3.
- **Height above nearest drainage.** 0 to 2,041 m, median 140 m. 117 km2 is below 5 m and
  148 km2 is below 10 m. Skardu town is 24.9 m above the nearest drainage.
- **richdem-rs.** Its fill equals a plain priority-flood fill written in Python, to the last digit.
  Its slope equals the Horn (1981) formula. Its largest flow accumulation is 660,787 cells,
  0.8% below WhiteboxTools, with the outlet 120 m away on the same edge.
- **geo against shapely.** On a real 870-vertex polygon (the valley floor), area, perimeter,
  centroid, hull and overlap agree to 1 part in a billion. The Skardu to Gilgit geodesic is
  138,089.424 m in both `geo` and pyproj.
- **RustGIS.** Buffer and zonal statistics match numpy (mean 121.08 m over 87,173 cells).
  It wrote a 560 kB PMTiles archive of the height layer.
- **Tile servers.** martin and tileserver each served a zoom 11 PNG tile of that archive to curl
  (HTTP 200, 41,557 bytes) and a tile from a demo MBTiles file. Both were stopped by process id.

Things the test showed that are worth knowing:

- WhiteboxTools and the plain fill differ on 195 cells, all within 17 cells of the tile edge,
  by 1.13 m at most. WhiteboxTools raises some low cells on the edge itself. Cut the elevation
  tile a little larger than the area you need.
- WhiteboxTools 2.x fits slope on a 5 x 5 window. richdem-rs uses the 3 x 3 Horn formula.
  The median difference here is 0.35 degrees.
- Flow accumulation only counts cells inside the tile. The Indus enters this tile with a large
  basin upstream that the numbers do not include.
- WhiteboxTools 2.4.0 crashes at random in about 1 of 100 runs, and its Python wrapper hides it. On 25 December I ran
  `FillDepressions` 600 times on the same tile: 5 runs stopped with "Error unwrapping 'output'" and exit code 101, and
  wrote no file. The wrapper does not look at the exit code, so it returns 0 (success). The same command works on the
  next try. `examples/whitebox_hand.py` checks each output file and tries once more. Do the same in your own scripts.
- The fill result changes by a few cells between runs, because WhiteboxTools runs in parallel.

The elevation tile comes from Earth Engine through `tools/ee_auth.py`. The service account can
compute but cannot make download links, so the script uses `computePixels`.

## Where these help our projects

- **projects/risk-brief.** Height above nearest drainage is a cheap extra flood indicator.
  `examples/whitebox_hand.py` makes it from any elevation tile in about a second. Low values
  mark ground that a rising river reaches first.
- **projects/pass-outlook and projects/mountain-watch.** Slope, flow paths and filled surfaces
  for roads, passes and lake basins. WhiteboxTools and richdem-rs give two independent answers,
  which is a useful check in steep terrain.
- **projects/atlas.** RustGIS turns a raster into a PMTiles archive in one call
  (`examples/rustgis_tiles.py`). A PMTiles file can sit on a static host such as GitHub Pages.
  martin or tileserver serve it during local work (`examples/serve_tiles.sh`).
- **Flood projects (flood-benchmark, flood-first-look, flood-list, radar-blind).** sarpro makes
  quick pictures from Sentinel-1 GRD scenes. It does not do terrain correction, and its output is
  scaled for viewing. It does not replace the Copernicus flood maps or the Earth Engine
  Sentinel-1 collection these projects use. Height above nearest drainage from this folder is
  the more direct gain: it can flag flood pixels that sit far above any stream.
- **Geometry in any project.** `geo` matches shapely on the checks here. It is an option when a
  step must run without Python or GDAL.

## Not found or not as described

All nine names resolve to real repositories. These points differ from the list we were given:

- **geod-global** is a Windows desktop app, not a Linux command-line tool. It has no Linux or
  macOS build. It was not installed, and no request was made with it.
- **sarpro** is not pure Rust. It needs GDAL, which this machine does not have, and the package
  lists for apt are not available here. A real test also needs a Sentinel-1 scene of about 1 GB.
- **tileserver** serves PMTiles and MBTiles only, not PostGIS. It is new and small
  (release 0.1.0, 14 downloads on crates.io). **geo-algos** is by the same author and is
  meant for learning. Use `geo` for real work.
- **"opengeos/richdem-rs"** is the repository. The crate is named `richdem` and the Python
  package `richdem-rs`. Its README says the port was written with an AI model. It passed the
  checks above.
- **martin 2.1.0** needs Rust 1.98. This machine has 1.97, so 1.14.0 was built, with local
  MBTiles and PMTiles support only. To get the latest: `rustup update stable`, then
  `MARTIN_VERSION=2.1.0 bash install.sh`. That build was not tested here.
- **RustGIS and Whitebox.** RustGIS says it offers over 1,000 GeoLibre and Whitebox tools through
  an optional `geolibre` program. The Python package alone listed 53 tools and 646 commands here.
  `geolibre` was not installed.
- **WhiteboxTools** release dates come from the notes shipped with the binary. Release 2.4.0 is
  still the newest on GitHub.

## Files

| Path | What |
|---|---|
| `install.sh` | Installs the working set. Safe to run twice. |
| `smoke_test.py` | The test above. Skips a part when its tool is missing. |
| `smoke_test_output.txt` | Saved output of the last run. |
| `examples/skardu_dem.py` | Downloads the Skardu elevation tile from Earth Engine. |
| `examples/whitebox_hand.py` | Fill, flow accumulation, slope and height above nearest drainage. |
| `examples/richdem_rs_terrain.py` | The same terrain steps with richdem-rs. |
| `examples/rustgis_tiles.py` | Raster to PMTiles with RustGIS. |
| `examples/serve_tiles.sh` | Starts a tile server, fetches one tile with curl, stops the server. |
| `examples/rust_demo/` | Rust examples for `geo`, `geo-algos` and `richdem`. |

`data/` and `target/` are not in the repository (see `.gitignore`). The smoke test rebuilds them.
