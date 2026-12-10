#!/usr/bin/env bash
# Stopping a recording must start its transcription by itself. The recorder and dok.py are fakes.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/bin" "$tmp/scripts"
cp "$repo"/skills/ders-kayit/scripts/*.sh "$tmp/scripts/"
printf '#!/bin/sh\nfor last; do :; done\nhead -c 64000 /dev/zero > "$last"\n' > "$tmp/bin/pw-record"
printf '#!/bin/sh\nshift 2\nexec "$@"\n' > "$tmp/bin/systemd-inhibit"
printf '#!/bin/sh\nexit 0\n' > "$tmp/bin/notify-send"
printf '#!/bin/sh\nfor f; do case $f in *.wav) echo ok > "${f%%.wav}.dokum.txt";; esac; done\necho "$@" >> "%s/dok.args"\n' "$tmp" > "$tmp/scripts/dok.py"
chmod +x "$tmp/bin/"* "$tmp/scripts/"*
export HOME="$tmp" PATH="$tmp/bin:$PATH" XDG_SESSION_TYPE=wayland

"$tmp/scripts/kaydet.sh" test --dil en >/dev/null 2>&1 || true
for _ in {1..50}; do ls "$tmp"/dersler/*-test/*.dokum.txt >/dev/null 2>&1 && break; sleep 0.2; done
grep -q -- '--dil en' "$tmp/dok.args" || { echo "FAIL: dokum baslamadi"; exit 1; }

rm "$tmp/dok.args" "$tmp"/dersler/*-test/*.dokum.txt
# with no --dil (the keyboard shortcut) the language must be detected, not assumed
"$tmp/scripts/kaydet.sh" test3 >/dev/null 2>&1 || true
for _ in {1..50}; do [ -f "$tmp/dok.args" ] && break; sleep 0.2; done
grep -q -- '--dil auto' "$tmp/dok.args" || { echo "FAIL: varsayilan dil algilama degil"; exit 1; }
rm "$tmp/dok.args"
"$tmp/scripts/kaydet.sh" test2 --dokme >/dev/null 2>&1 || true
sleep 1
[ ! -f "$tmp/dok.args" ] || { echo "FAIL: --dokme verildigi halde dokum basladi"; exit 1; }
echo "ok: kayit bitince dokum kendiliginden basliyor"
