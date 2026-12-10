#!/usr/bin/env bash
# Marks the current moment of the running recording as important. Usage: isaretle.sh [note]
set -euo pipefail
state="${DERS_KAYIT_ROOT:-$HOME/dersler}/.aktif"

say() {
  echo "$1"
  notify-send -t 2000 "ders-kayit" "$1" 2>/dev/null || true
}

[ -f "$state" ] || { say "Calisan kayit yok." >&2; exit 1; }
{ read -r dir; read -r stamp; read -r started; read -r pid; } < "$state"
{ kill -0 "$pid" 2>/dev/null && grep -q kaydet.sh "/proc/$pid/cmdline" 2>/dev/null; } || { say "Calisan kayit yok." >&2; exit 1; }

seconds=$(($(date +%s) - started))
note=${*:-}
printf '%d\t%s\n' "$seconds" "${note//$'\n'/ }" >> "$dir/isaretler-$stamp.txt"
say "$(printf 'Isaretlendi: %02d:%02d:%02d' $((seconds / 3600)) $((seconds % 3600 / 60)) $((seconds % 60)))"
