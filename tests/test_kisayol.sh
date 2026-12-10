#!/usr/bin/env bash
# Start, mark and stop a recording the way keyboard shortcuts do. Nothing real is captured.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
scripts="$repo/skills/ders-kayit/scripts"
tmp=$(mktemp -d)
cleanup() { pkill -f "$tmp/bin/pw-record" 2>/dev/null || true; rm -rf "$tmp"; }
trap cleanup EXIT
mkdir "$tmp/bin"
printf '#!/bin/sh\ntrap "exit 0" INT TERM\nwhile :; do sleep 0.2; done\n' > "$tmp/bin/pw-record"
printf '#!/bin/sh\nshift 2\nexec "$@"\n' > "$tmp/bin/systemd-inhibit"
printf '#!/bin/sh\nexit 0\n' > "$tmp/bin/notify-send"
chmod +x "$tmp/bin/"*
# wayland switches screen capture off, so the test never takes a screenshot
export HOME="$tmp" PATH="$tmp/bin:$PATH" XDG_SESSION_TYPE=wayland
state="$tmp/dersler/.aktif"
fail() { echo "FAIL: $1"; exit 1; }

! "$scripts/isaretle.sh" 2>/dev/null || fail "kayit yokken isaret kabul edildi"
timeout 20 "$scripts/ac-kapat.sh" test >/dev/null
sleep 2
[ -f "$state" ] || fail "kayit baslamadi"
"$scripts/isaretle.sh" "sinavda cikar" >/dev/null
marks=$(cat "$tmp"/dersler/*-test/isaretler-*.txt)
[[ "$marks" =~ ^[1-9][0-9]*$'\t'"sinavda cikar"$ ]] || fail "isaret yanlis: $marks"
timeout 20 "$scripts/ac-kapat.sh" >/dev/null
sleep 2
[ ! -f "$state" ] || fail "durdurulan kayit hala aktif gorunuyor"
! pgrep -f "$tmp/bin/pw-record" >/dev/null || fail "kayit araci hala calisiyor"
echo "ok: kisayolla basla, isaretle, durdur"

# a custom root must be honoured by start, mark and stop alike
export DERS_KAYIT_ROOT="$tmp/baska"
timeout 20 "$scripts/ac-kapat.sh" test >/dev/null
sleep 2
"$scripts/isaretle.sh" "baska klasor" >/dev/null || fail "ozel klasorde isaret kabul edilmedi"
grep -q "baska klasor" "$tmp"/baska/*-test/isaretler-*.txt || fail "isaret ozel klasore yazilmadi"
printf '#!/bin/sh\nfor last; do :; done\ntouch "$last"\n' > "$tmp/bin/ffmpeg"
chmod +x "$tmp/bin/ffmpeg"
active=$(head -n 1 "$DERS_KAYIT_ROOT/.aktif")
mkdir "$DERS_KAYIT_ROOT/yeni-klasor"
out=$(XDG_SESSION_TYPE=x11 DISPLAY=:99 "$scripts/cek.sh" test)
[[ $out == "$active/"* ]] && [ -f "$out" ] || fail "anlik kare aktif kayit klasorune yazilmadi"
timeout 20 "$scripts/ac-kapat.sh" >/dev/null
sleep 2
[ ! -f "$tmp/baska/.aktif" ] || fail "ozel klasorde kayit durmadi"
echo "ok: DERS_KAYIT_ROOT tum betiklerde gecerli"
