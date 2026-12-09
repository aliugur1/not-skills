#!/usr/bin/env bash
# Records what the speakers play (not the mic) until Ctrl+C.
# Usage: kaydet.sh <name> [--ekransiz]   (the screen is saved on change unless --ekransiz)
set -euo pipefail
here=$(dirname "$(readlink -f "$0")")
name=${1:-ders}
dir="$HOME/dersler/$(date +%F)-$name"
mkdir -p "$dir"
stamp=$(date +%H%M%S)
out="$dir/kayit-$stamp.wav"

warn_if_silent() {
  sleep 45
  local max
  max=$(ffmpeg -hide_banner -i "$out" -af volumedetect -f null - 2>&1 |
    awk '/max_volume/ {print $(NF-1)}')
  if [ -z "$max" ] || awk -v m="$max" 'BEGIN {exit !(m < -50)}'; then
    local msg="Ders kaydinda ses yok! Sesin acik oldugunu kontrol et."
    echo "UYARI: $msg"
    notify-send -u critical "ders-kayit" "$msg" 2>/dev/null || true
  fi
}

stop_helpers() {
  kill -INT $(jobs -p) 2>/dev/null || true
  wait 2>/dev/null || true
}
trap stop_helpers EXIT
echo "Kayit: $out  (bitirmek icin Ctrl+C)"
warn_if_silent &
if [ "${2:-}" != --ekransiz ]; then
  "$here/kareler.sh" ekran "$dir/kareler-$stamp" &
fi
systemd-inhibit --what=idle:sleep --why="ders kaydi" \
  pw-record -P '{ stream.capture.sink=true }' --rate 16000 --channels 1 "$out"
