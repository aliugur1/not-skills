#!/usr/bin/env bash
# Saves the whole screen as one JPEG, on X11 and (with a screenshot tool) on Wayland.
# Usage: ekran-yakala.sh <out.jpg> [max-width]     ekran-yakala.sh --var  (exit 0 if capture is possible)
# Wayland needs one of: grim (wlroots), spectacle (KDE), gnome-screenshot (GNOME).
set -euo pipefail

wayland_tool() {
  local tool
  for tool in grim spectacle gnome-screenshot; do
    command -v "$tool" >/dev/null && { echo "$tool"; return 0; }
  done
  return 1
}

if [ "${XDG_SESSION_TYPE:-}" = wayland ]; then
  tool=$(wayland_tool) || exit 1
  [ "${1:-}" != --var ] || exit 0
else
  [ -n "${DISPLAY:-}" ] || exit 1
  [ "${1:-}" != --var ] || exit 0
fi

out=${1:?cikti dosyasi gerekli}
width=${2:-1600}
if [ "${XDG_SESSION_TYPE:-}" = wayland ]; then
  tmp=$(mktemp --suffix=.png)
  trap 'rm -f "$tmp"' EXIT
  case $tool in
    grim) grim "$tmp" ;;
    spectacle) spectacle --background --nonotify --fullscreen --output "$tmp" ;;
    gnome-screenshot) gnome-screenshot --file="$tmp" ;;
  esac
  ffmpeg -hide_banner -loglevel error -nostdin -y -i "$tmp" \
    -vf "scale='min($width,iw)':-2" -frames:v 1 -update 1 -q:v 4 "$out"
else
  ffmpeg -hide_banner -loglevel error -nostdin -y -f x11grab -i "$DISPLAY" \
    -vf "scale='min($width,iw)':-2" -frames:v 1 -update 1 -q:v 4 "$out"
fi
