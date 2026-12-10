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

start=$(date +%s)
HOME="$tmp" PATH="$tmp/bin:$PATH" timeout -s INT 3 \
  "$repo/skills/ders-kayit/scripts/kaydet.sh" test --ekransiz >/dev/null 2>&1 || true
elapsed=$(($(date +%s) - start))
[ "$elapsed" -lt 10 ] || { echo "FAIL: durdurma ${elapsed} sn surdu"; exit 1; }
echo "ok: kayit ${elapsed} sn icinde durdu"
