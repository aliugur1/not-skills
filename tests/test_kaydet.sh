#!/usr/bin/env bash
# Stopping a recording early must return at once. Uses a fake pw-record; no audio is captured.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bin"
printf '#!/bin/sh\ntrap "exit 0" INT\nwhile :; do sleep 0.2; done\n' > "$tmp/bin/pw-record"
printf '#!/bin/sh\nshift 2\nexec "$@"\n' > "$tmp/bin/systemd-inhibit"
chmod +x "$tmp/bin/"*

# One SIGINT to the whole process group, which is what Ctrl+C in a terminal does.
HOME="$tmp" PATH="$tmp/bin:$PATH" env --default-signal=INT setsid \
  "$repo/skills/ders-kayit/scripts/kaydet.sh" test --ekransiz >/dev/null 2>&1 &
recorder=$!
sleep 2
second_status=0
HOME="$tmp" PATH="$tmp/bin:$PATH" timeout 1 \
  "$repo/skills/ders-kayit/scripts/kaydet.sh" duplicate --ekransiz >"$tmp/duplicate.log" 2>&1 || second_status=$?
active_session=$(head -n 1 "$tmp/dersler/.aktif" || true)
start=$(date +%s)
kill -INT -- "-$recorder"
wait "$recorder" || true
elapsed=$(($(date +%s) - start))
[ "$elapsed" -lt 10 ] || { echo "FAIL: durdurma ${elapsed} sn surdu"; exit 1; }
sleep 2
! pgrep -g "$recorder" >/dev/null || { echo "FAIL: arkada surec kaldi"; exit 1; }
[ "$second_status" -eq 1 ] && [[ $active_session == *-test ]] || {
  echo "FAIL: ikinci kayit reddedilmedi veya aktif kayit degisti"
  exit 1
}
echo "ok: kayit ${elapsed} sn icinde durdu"

# The recorder dying on its own (e.g. no audio device) must end the script at once too.
printf '#!/bin/sh\nsleep 1\nexit 1\n' > "$tmp/bin/pw-record"
start=$(date +%s)
HOME="$tmp" PATH="$tmp/bin:$PATH" timeout 60 \
  "$repo/skills/ders-kayit/scripts/kaydet.sh" test --ekransiz >/dev/null 2>&1 || true
elapsed=$(($(date +%s) - start))
[ "$elapsed" -lt 10 ] || { echo "FAIL: kayit araci kapaninca betik ${elapsed} sn bekledi"; exit 1; }
echo "ok: kayit araci kapaninca betik ${elapsed} sn icinde bitti"
