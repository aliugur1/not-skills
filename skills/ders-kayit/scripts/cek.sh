#!/usr/bin/env bash
# One screenshot, now, into the newest session folder. Usage: cek.sh [label]
set -euo pipefail
[ "${XDG_SESSION_TYPE:-}" != wayland ] || { echo "Wayland'da ekran goruntusu alinamiyor." >&2; exit 1; }
dir=$(ls -td "${DERS_KAYIT_ROOT:-$HOME/dersler}"/*/ | head -1)
out="${dir}ekran-$(date +%H%M%S)${1:+-$1}.jpg"
ffmpeg -hide_banner -loglevel error -nostdin -f x11grab -i "$DISPLAY" \
  -frames:v 1 -update 1 -q:v 3 "$out"
echo "$out"
