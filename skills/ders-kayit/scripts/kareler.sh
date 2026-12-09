#!/usr/bin/env bash
# Saves a frame only when the picture changes (checked every 10 s).
# Usage: kareler.sh <video-file | ekran> <out-dir>
# kare-NNNNN.jpg: NNNNN x 10 = seconds from the start.
set -euo pipefail
src=$1 out=$2
mkdir -p "$out"
if [ "$src" = ekran ]; then
  input=(-f x11grab -framerate 1 -i "$DISPLAY")
else
  input=(-i "$src")
fi
exec ffmpeg -hide_banner -loglevel error -nostdin "${input[@]}" -an \
  -vf "fps=1/10,select='eq(n,0)+gt(scene,0.06)',scale='min(1600,iw)':-2" \
  -fps_mode passthrough -frame_pts 1 -threads 1 -q:v 4 "$out/kare-%05d.jpg"
