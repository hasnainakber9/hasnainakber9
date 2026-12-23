#!/bin/sh
# Rebuild every result, the page and the paper from data/ (no satellite access needed).
# sh run_all.sh ZCTA.parquet MUNICIPALITIES.parquet SDN_ADMIN2.geojson
set -e
for s in analyse trust official model checks normal; do echo "== $s"; python3 -W ignore $s.py; done
# sindh.py and punjab_official.py need satellite access; their tables are in out/
python3 -W ignore page/build_data.py "$1" "$2" "$3"
python3 page/build.py
python3 -W ignore paper/figures.py "$1" "$2"
PYTHONPATH=. python3 -W ignore paper/build_paper.py
soffice --headless --convert-to pdf --outdir paper paper/paper.docx
PYTHONPATH=. python3 -W ignore dataset/build.py && (cd dataset && python3 -W ignore baseline.py)
