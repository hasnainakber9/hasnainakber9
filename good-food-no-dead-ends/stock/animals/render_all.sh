#!/bin/bash
# Resumable render queue for the animal set: 4K hero stills for every species first, then the 1080p orbit loops.
# SKIP_STILLS=1 renders only the loops.
# usage: render_all.sh <python-with-bpy> <out_dir> species1 species2 ...
PY=$1; OUT=$2; shift 2
cd "$(dirname "$0")"
[ -n "$SKIP_STILLS" ] || for s in "$@"; do
  "$PY" render_animal.py "$s" "$OUT/stills" --res 3840x2160 --samples 32 --only 1,40 --tag _4k 2>&1 | grep -E "^frame|Error|rror:"
done
for s in "$@"; do
  "$PY" render_animal.py "$s" "$OUT/$s" --frames 125 --samples 16 2>&1 | grep -E "^frame|Error|rror:" | sed "s/^/$s /"
done
echo ALL DONE
