#!/usr/bin/env bash
# Saves a frame only when the picture changes (checked every 10 s).
# Usage: kareler.sh <video-file | ekran | pencere:WINDOW-ID> <out-dir>
# On Wayland "ekran" works through ekran-yakala.sh (grim, spectacle or gnome-screenshot); "pencere" does not.
# kare-NNNNN.jpg: NNNNN x 10 = seconds from the start.
set -euo pipefail
src=$1 out=$2
mkdir -p "$out"

# Shots are scheduled against the clock, not "10 s after the last one": a shot takes time, and
# adding that up would push frame NNNNN minutes away from second NNNNN x 10 in a long recording.
# KAYIT_T0 (set by kaydet.sh) is the recording's start; KARE_ARALIK is only for the tests.
T0=${KAYIT_T0:-$(date +%s.%N)}
INTERVAL=${KARE_ARALIK:-10}

# wait_next N: sleep until T0 + N x INTERVAL; fails when the recording has ended
wait_next() {
  local left
  while :; do
    kill -0 "$PPID" 2>/dev/null || return 1
    left=$(awk -v t0="$T0" -v n="$1" -v i="$INTERVAL" -v now="$(date +%s.%N)" \
      'BEGIN { d = t0 + n * i - now; print (d > 1 ? 1 : (d > 0 ? d : 0)) }')
    [ "$left" = 0 ] && return 0
    sleep "$left"
  done
}

# shoot_loop <command...>: runs the command with the frame path as its last argument at every step.
# A slow shot makes the loop skip the steps it missed, so the numbers stay true to the clock.
shoot_loop() {
  local number=0
  while wait_next "$number"; do
    "$@" "$(printf '%s/kare-%05d.jpg' "$out" "$number")" || true
    number=$(awk -v t0="$T0" -v i="$INTERVAL" -v cur="$number" -v now="$(date +%s.%N)" \
      'BEGIN { n = int((now - t0) / i) + 1; print (n < cur + 1 ? cur + 1 : n) }')
  done
}

# One shot every 10 s, so a window that changes size (full screen) is still captured.
# A window covered by others is captured too; a minimised one is not.
shoot_window() {
  local id=$1
  window_frame() {
    ffmpeg -hide_banner -loglevel error -nostdin -y -f x11grab -window_id "$id" -i "$DISPLAY" \
      -frames:v 1 -vf "scale='min(1600,iw)':-2" -update 1 -q:v 4 "$1"
  }
  shoot_loop window_frame
}

if [[ $src == pencere:* ]]; then
  shoot_window "${src#pencere:}"
  exit
fi
if [ "$src" = ekran ] && [ "${XDG_SESSION_TYPE:-}" = wayland ]; then
  # no x11grab on Wayland: one screenshot every 10 s, repeats are thinned by ayikla.py after the recording
  here=$(dirname "$(readlink -f "$0")")
  shoot_loop "$here/ekran-yakala.sh"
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
