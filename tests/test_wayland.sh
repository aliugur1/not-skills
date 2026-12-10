#!/usr/bin/env bash
# Wayland screen capture goes through a screenshot tool. Uses a fake grim; no display needed.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
scripts="$repo/skills/ders-kayit/scripts"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bin"
# a system PATH holding only the basics, so a real grim or gnome-screenshot never answers
for tool in ffmpeg ffprobe bash env sh dirname readlink mktemp rm cat sleep date mkdir; do
  path=$(PATH=/usr/bin:/bin command -v "$tool") && ln -s "$path" "$tmp/bin/$tool"
done
run() { env -i HOME="$tmp" PATH="$tmp/bin" XDG_SESSION_TYPE=wayland "$@"; }

if run "$scripts/ekran-yakala.sh" --var; then
  echo "FAIL: arac yokken yakalama mumkun sanildi"; exit 1
fi
echo "ok: arac yokken yakalama yok"

printf '#!/bin/sh\nffmpeg -loglevel error -y -f lavfi -i color=red:size=320x200 -frames:v 1 "$1"\n' > "$tmp/grim"
install -m 755 "$tmp/grim" "$tmp/bin/grim"
run "$scripts/ekran-yakala.sh" --var || { echo "FAIL: grim varken yakalama yok"; exit 1; }
run "$scripts/ekran-yakala.sh" "$tmp/kare.jpg" 160
size=$(ffprobe -v error -show_entries stream=width,height -of csv=p=0 "$tmp/kare.jpg")
[ "$size" = "160,100" ] || { echo "FAIL: beklenen 160,100 boyutu, gelen $size"; exit 1; }
echo "ok: Wayland'da grim ile ekran goruntusu alindi ($size)"

# cek.sh drops the shot in the newest session folder
mkdir -p "$tmp/dersler/2026-01-01-ders"
run "$scripts/cek.sh" etiket >/dev/null
ls "$tmp/dersler/2026-01-01-ders"/ekran-*-etiket.jpg >/dev/null || { echo "FAIL: cek.sh dosya birakmadi"; exit 1; }
echo "ok: cek.sh Wayland'da calisti"
