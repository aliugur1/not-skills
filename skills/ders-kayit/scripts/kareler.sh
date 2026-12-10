#!/usr/bin/env bash
# Saves a frame only when the picture changes (checked every 10 s).
# Usage: kareler.sh <video-file | ekran | pencere:WINDOW-ID> <out-dir>
# On Wayland "ekran" works through ekran-yakala.sh (grim, spectacle or gnome-screenshot); "pencere" does not.
# kare-NNNNN.jpg: NNNNN x 10 = seconds from the start.
set -euo pipefail
src=$1 out=$2
mkdir -p "$out"

# One shot every 10 s, so a window that changes size (full screen) is still captured.
# A window covered by others is captured too; a minimised one is not.
shoot_window() {
  local id=$1 number=0 _
  while kill -0 "$PPID" 2>/dev/null; do
    ffmpeg -hide_banner -loglevel error -nostdin -y -f x11grab -window_id "$id" -i "$DISPLAY" \
      -frames:v 1 -vf "scale='min(1600,iw)':-2" -update 1 -q:v 4 \
      "$(printf '%s/kare-%05d.jpg' "$out" "$number")" || true
    number=$((number + 1))
    for _ in {1..10}; do
      kill -0 "$PPID" 2>/dev/null || return 0
      sleep 1
    done
  done
}

if [[ $src == pencere:* ]]; then
  shoot_window "${src#pencere:}"
  exit
fi
if [ "$src" = ekran ] && [ "${XDG_SESSION_TYPE:-}" = wayland ]; then
  # no x11grab on Wayland: one screenshot every 10 s, repeats are thinned by ayikla.py after the recording
  here=$(dirname "$(readlink -f "$0")")
  number=0
  while kill -0 "$PPID" 2>/dev/null; do
    "$here/ekran-yakala.sh" "$(printf '%s/kare-%05d.jpg' "$out" "$number")" || true
    number=$((number + 1))
    for _ in {1..10}; do
      kill -0 "$PPID" 2>/dev/null || exit 0
      sleep 1
    done
  done
  exit 0
fi
if [ "$src" = ekran ]; then
  input=(-f x11grab -framerate 1 -i "$DISPLAY")
else
  input=(-i "$src")
fi
exec ffmpeg -hide_banner -loglevel error -nostdin "${input[@]}" -an \
  -vf "fps=1/10:start_time=0:round=up,select='eq(n,0)+gt(scene,0.06)',scale='min(1600,iw)':-2" \
  -fps_mode passthrough -frame_pts 1 -threads 1 -q:v 4 "$out/kare-%05d.jpg"
