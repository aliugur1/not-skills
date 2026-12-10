#!/usr/bin/env bash
# Frames stay on the clock even when every shot is slow. Uses a fake grim that takes 1 s per shot.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bin"
for tool in ffmpeg ffprobe bash env sh dirname readlink mktemp rm cat sleep date mkdir awk printf kill; do
  path=$(PATH=/usr/bin:/bin command -v "$tool") && ln -s "$path" "$tmp/bin/$tool"
done
printf '#!/bin/sh\nsleep 1\nffmpeg -loglevel error -y -f lavfi -i color=red:size=64x36 -frames:v 1 "$1"\n' > "$tmp/bin/grim"
chmod +x "$tmp/bin/grim"

# the parent stays alive for 9 s; kareler.sh stops when it ends
t0=$(date +%s.%N)
env -i HOME="$tmp" PATH="$tmp/bin" XDG_SESSION_TYPE=wayland KAYIT_T0="$t0" KARE_ARALIK=2 \
  bash -c '"$0" ekran "$1" & sleep 9; exit 0' "$repo/skills/ders-kayit/scripts/kareler.sh" "$tmp/kareler"
sleep 3
count=$(find "$tmp/kareler" -name 'kare-*.jpg' | wc -l)
[ "$count" -ge 4 ] || { echo "FAIL: ${count} kare var, en az 4 bekleniyordu"; exit 1; }
# frame N is taken at T0 + 2N s and finishes about a second later; without clock scheduling
# the third frame would finish near 3 x 3 = 9 s instead of 7 s
for n in 1 2 3; do
  file=$(printf '%s/kareler/kare-%05d.jpg' "$tmp" "$n")
  [ -f "$file" ] || { echo "FAIL: kare $n yok (atlanmis numara)"; ls "$tmp/kareler"; exit 1; }
  elapsed=$(awk -v t0="$t0" -v end="$(date -r "$file" +%s.%N)" 'BEGIN { printf "%.1f", end - t0 }')
  awk -v e="$elapsed" -v n="$n" 'BEGIN { exit !(e >= 2 * n + 0.8 && e <= 2 * n + 1.9) }' ||
    { echo "FAIL: kare $n ${elapsed} sn'de bitti, $((2 * n + 1)) sn civari bekleniyordu"; exit 1; }
done
echo "ok: kareler saate gore cekildi ($count kare, yavas cekimde bile kayma yok)"
