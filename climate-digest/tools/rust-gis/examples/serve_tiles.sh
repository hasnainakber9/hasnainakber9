#!/usr/bin/env bash
# Serve a folder of .pmtiles and .mbtiles files, fetch one tile with curl, then stop the server.
#
# Usage:   serve_tiles.sh tileserver|martin TILE_DIR SOURCE/Z/X/Y [PORT]
# Example: serve_tiles.sh martin ../data/tiles skardu_hand/11/1454/809
#
# The source name is the file name without its ending. The server is stopped by its process id.
set -euo pipefail

server=${1:?tileserver or martin}
dir=${2:?folder with tile archives}
tile=${3:?tile path, for example skardu_hand/11/1454/809}
port=${4:-3911}

case "$server" in
  tileserver) tileserver serve --dir "$dir" --addr "127.0.0.1:$port" >/dev/null 2>&1 & ;;
  martin)     martin "$dir" --listen-addresses "127.0.0.1:$port" >/dev/null 2>&1 & ;;
  *) echo "unknown server: $server" >&2; exit 2 ;;
esac
pid=$!
out=$(mktemp)
cleanup() {
  kill "$pid" 2>/dev/null || true
  wait "$pid" 2>/dev/null || true
  rm -f "$out"
  echo "$server stopped (process $pid)"
}
trap cleanup EXIT

ready=no
for _ in $(seq 1 50); do
  if curl -s --noproxy '*' -m 2 -o /dev/null "http://127.0.0.1:$port/health"; then ready=yes; break; fi
  sleep 0.2
done
if [ "$ready" != yes ]; then echo "$server did not start on port $port" >&2; exit 1; fi

echo "$server is serving $dir on http://127.0.0.1:$port"
curl -s --noproxy '*' -m 10 -o "$out" \
  -w "GET /$tile -> HTTP %{http_code}, %{content_type}, %{size_download} bytes\n" \
  "http://127.0.0.1:$port/$tile"
