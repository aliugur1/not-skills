#!/usr/bin/env bash
# One screenshot, now, into the newest session folder. Usage: cek.sh [label]
set -euo pipefail
dir=$(ls -td "$HOME"/dersler/*/ | head -1)
out="${dir}ekran-$(date +%H%M%S)${1:+-$1}.jpg"
ffmpeg -hide_banner -loglevel error -nostdin -f x11grab -i "$DISPLAY" \
  -frames:v 1 -update 1 -q:v 3 "$out"
echo "$out"
