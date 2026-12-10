#!/usr/bin/env bash
# Records what the speakers play until Ctrl+C.
# Usage: kaydet.sh <name> [--ekransiz] [--mikrofon]
#   --ekransiz  do not save the screen (it is saved on change by default)
#   --mikrofon  also record your own voice, for meetings (use headphones)
set -euo pipefail
here=$(dirname "$(readlink -f "$0")")
name=${1:-ders}
shift || true
screen=1 mic=0
for option in "$@"; do
  case $option in
    --ekransiz) screen=0 ;;
    --mikrofon) mic=1 ;;
    *) echo "bilinmeyen secenek: $option" >&2; exit 2 ;;
  esac
done
dir="$HOME/dersler/$(date +%F)-$name"
mkdir -p "$dir"
stamp=$(date +%H%M%S)
out="$dir/kayit-$stamp.wav"

warn_if_silent() {
  # one-second steps, so stopping early never leaves a long sleep behind
  local second
  for second in {1..45}; do sleep 1; done
  local max
  max=$(ffmpeg -hide_banner -i "$out" -af volumedetect -f null - 2>&1 |
    awk '/max_volume/ {print $(NF-1)}')
  if [ -z "$max" ] || awk -v m="$max" 'BEGIN {exit !(m < -50)}'; then
    local msg="Ders kaydinda ses yok! Sesin acik oldugunu kontrol et."
    echo "UYARI: $msg"
    notify-send -u critical "ders-kayit" "$msg" 2>/dev/null || true
  fi
}

warn_pid=
stop_helpers() {
  [ -z "$warn_pid" ] || kill -TERM "$warn_pid" 2>/dev/null || true
  kill -INT $(jobs -p) 2>/dev/null || true
  wait 2>/dev/null || true
  rm -f "$state"
}
# isaretle.sh and ac-kapat.sh find the running recording through this file
state="$HOME/dersler/.aktif"
printf '%s\n' "$dir" "$stamp" "$(date +%s)" "$$" > "$state"
trap stop_helpers EXIT
echo "Kayit: $out  (bitirmek icin Ctrl+C)"
warn_if_silent &
warn_pid=$!
if [ "$screen" = 1 ] && [ "${XDG_SESSION_TYPE:-}" = wayland ]; then
  echo "UYARI: Wayland'da ekran goruntusu alinamiyor; yalnizca ses kaydediliyor."
  screen=0
fi
if [ "$screen" = 1 ]; then
  "$here/kareler.sh" ekran "$dir/kareler-$stamp" &
fi
if [ "$mic" = 1 ]; then
  echo "Mikrofon da kaydediliyor."
  pw-record --rate 16000 --channels 1 "$dir/mikrofon-$stamp.wav" &
fi
systemd-inhibit --what=idle:sleep --why="ders kaydi" \
  pw-record -P '{ stream.capture.sink=true }' --rate 16000 --channels 1 "$out"
