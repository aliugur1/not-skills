#!/usr/bin/env bash
# --pencere records only the window that is active at start, and the frame loop stops with it.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bin"
printf '#!/bin/sh\nsleep 3\n' > "$tmp/bin/pw-record"
printf '#!/bin/sh\nshift 2\nexec "$@"\n' > "$tmp/bin/systemd-inhibit"
printf '#!/bin/sh\necho "_NET_ACTIVE_WINDOW(WINDOW): window id # 0x1234"\n' > "$tmp/bin/xprop"
printf '#!/bin/sh\necho "$@" >> "%s/ffmpeg.args"\nfor last; do :; done\ntouch "$last"\n' "$tmp" > "$tmp/bin/ffmpeg"
chmod +x "$tmp/bin/"*
export HOME="$tmp" PATH="$tmp/bin:$PATH" XDG_SESSION_TYPE=x11 DISPLAY=:99

timeout 30 "$repo/skills/ders-kayit/scripts/kaydet.sh" test --pencere --dokme >/dev/null 2>&1 || true
grep -q -- '-window_id 0x1234' "$tmp/ffmpeg.args" || { echo "FAIL: pencere cekilmedi"; exit 1; }
ls "$tmp"/dersler/*-test/kareler-*/kare-00000.jpg >/dev/null || { echo "FAIL: kare yok"; exit 1; }
sleep 2
! pgrep -f "kareler.sh pencere:0x1234" >/dev/null || { echo "FAIL: kare dongusu calismaya devam ediyor"; exit 1; }
echo "ok: yalnizca aktif pencere cekildi ve dongu kayitla birlikte durdu"
