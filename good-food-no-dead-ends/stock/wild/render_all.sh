#!/bin/bash
# Resumable render queue: 1080p loops first, then two 4K stills per scene. Existing frames are skipped.
# SHARED=--shared leaves room for one preview render beside the queue. NOSTILLS=1 skips the 4K stills.
# usage: render_all.sh <python-with-bpy> <out_dir> scene1 scene2 ...      STILLS="1,60" picks the still frames
PY=$1; OUT=$2; shift 2
cd "$(dirname "$0")"
for s in "$@"; do "$PY" render_wild.py $SHARED "$s" "$OUT/$s" 2>&1 | grep --line-buffered -E "^$s frame|rror"; done
[ -n "$NOSTILLS" ] || for s in "$@"; do "$PY" render_wild.py $SHARED "$s" "$OUT/stills" --res 3840x2160 --samples 32 --only "${STILLS:-1,60}" --tag _4k 2>&1 | grep --line-buffered -E "^$s frame|rror"; done
echo ALL DONE
