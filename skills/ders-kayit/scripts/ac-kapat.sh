#!/usr/bin/env bash
# One command to start and stop a recording, for a keyboard shortcut.
# Usage: ac-kapat.sh [name] [kaydet.sh options]
set -euo pipefail
here=$(dirname "$(readlink -f "$0")")
root="${DERS_KAYIT_ROOT:-$HOME/dersler}"
state="$root/.aktif"

say() {
  echo "$1"
  notify-send -t 4000 "ders-kayit" "$1" 2>/dev/null || true
}

running() {
  [ -f "$state" ] || return 1
  { read -r dir; read -r stamp; read -r _; read -r pid; } < "$state"
  kill -0 "$pid" 2>/dev/null && grep -q kaydet.sh "/proc/$pid/cmdline" 2>/dev/null # not a reused pid
}

stop() {
  # ending the recorder ends kaydet.sh, which then stops its own helpers
  pkill -INT -f "(^|/)pw-record .*kayit-$stamp\.wav" || kill -TERM "$pid"
  say "Kayit durduruldu: $dir"
}

start() {
  mkdir -p "$root"
  setsid -f "$here/kaydet.sh" "$@" > "$root/.kayit.log" 2>&1
  sleep 1
  running || { say "Kayit baslatilamadi: $root/.kayit.log" >&2; exit 1; }
  say "Kayit basladi. Durdurmak icin ayni kisayola bas."
}

if running; then
  stop
else
  start "$@"
fi
