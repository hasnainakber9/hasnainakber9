#!/usr/bin/env bash
# Install the Rust GIS tools that were installed and tested for this folder.
# Safe to run twice: what is already installed is skipped. No keys are needed.
#
#   bash install.sh
#
# Options, as environment variables:
#   CARGO_JOBS=2            limit cargo build jobs (default: cargo decides)
#   SKIP_MARTIN=1           skip the martin build (about 9 minutes on 2 cores)
#   MARTIN_VERSION=1.14.0   martin release to build (see the note below)
#
# If your system Python refuses pip installs, make a virtual environment first:
#   python3 -m venv .venv && . .venv/bin/activate
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Versions tested on 2026-12-23.
WHITEBOX_PY=2.3.6      # Python wrapper; it downloads the WhiteboxTools 2.4.0 binary
RICHDEM_RS=0.2.1
RUSTGIS=0.12.0
TILESERVER=0.1.0
# martin 2.1.0 is the latest release, but it needs Rust 1.98 or newer and was not tested here.
# 1.14.0 is the newest release that builds with Rust 1.94 to 1.97.
MARTIN_VERSION="${MARTIN_VERSION:-1.14.0}"

say() { printf '\n== %s\n' "$*"; }
jobs=()
if [ -n "${CARGO_JOBS:-}" ]; then jobs=(-j "$CARGO_JOBS"); fi

# ---------------------------------------------------------------- Python packages
say "Python packages"
python3 -m pip install --quiet --disable-pip-version-check \
  "whitebox==$WHITEBOX_PY" "richdem-rs==$RICHDEM_RS" \
  numpy rasterio shapely pyproj pillow earthengine-api
if python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)'; then
  python3 -m pip install --quiet --disable-pip-version-check "rustgis==$RUSTGIS"
else
  echo "skipped rustgis: it needs Python 3.12 or newer"
fi

say "WhiteboxTools binary (downloaded from www.whiteboxgeo.com on first use)"
python3 - <<'PY'
import warnings
warnings.filterwarnings("ignore")
import whitebox

try:
    wbt = whitebox.WhiteboxTools()
except Exception:
    # The wrapper also fetches a sample file from GitHub. That part can fail behind a proxy.
    # The binary is already unpacked by then, so a second start works.
    wbt = whitebox.WhiteboxTools()
print(wbt.version().splitlines()[0].split("(c)")[0].strip(), "-", len(wbt.list_tools()), "tools")
PY

# ---------------------------------------------------------------- Rust tools
if ! command -v cargo >/dev/null 2>&1; then
  say "Rust tools skipped"
  echo "cargo was not found. Install Rust from https://rustup.rs and run this script again."
else
  # True when cargo already holds this exact release, so a second run builds nothing.
  have() { cargo install --list | grep -q "^$1 v$2:"; }

  say "tileserver $TILESERVER (small tile server for PMTiles and MBTiles)"
  if have tileserver "$TILESERVER"; then
    echo "already installed"
  else
    cargo install tileserver --version "$TILESERVER" --locked "${jobs[@]}"
  fi

  if [ "${SKIP_MARTIN:-0}" = 1 ]; then
    say "martin skipped (SKIP_MARTIN=1)"
  else
    say "martin $MARTIN_VERSION (tile server; built for local MBTiles and PMTiles files only)"
    # The full build also adds PostGIS, fonts, sprites and a web page. It takes much longer.
    # For all features: cargo install martin --version "$MARTIN_VERSION" --locked
    if have martin "$MARTIN_VERSION"; then
      echo "already installed"
    else
      cargo install martin --version "$MARTIN_VERSION" --locked \
        --no-default-features --features mbtiles,pmtiles "${jobs[@]}"
    fi
  fi

  say "Example crates: geo, geo-algos, richdem"
  (cd "$HERE/examples/rust_demo" && cargo build --release "${jobs[@]}")
fi

# ---------------------------------------------------------------- summary
say "Installed"
python3 - <<'PY'
from importlib.metadata import PackageNotFoundError, version

for name in ("whitebox", "richdem-rs", "rustgis"):
    try:
        print(f"python {name} {version(name)}")
    except PackageNotFoundError:
        print(f"python {name}: not installed")
PY
if command -v cargo >/dev/null 2>&1; then
  cargo install --list | grep -E '^(martin|tileserver) ' | sed 's/:$//; s/^/cargo  /' || true
fi
echo
echo "Not installed by this script (see README.md): sarpro needs the GDAL system library,"
echo "geod-global is a Windows desktop app."
echo "Next: python3 $HERE/smoke_test.py"
