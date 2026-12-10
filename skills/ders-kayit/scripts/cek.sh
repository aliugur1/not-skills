#!/usr/bin/env bash
# One screenshot in the active session, or the newest session between recordings.
# Usage: cek.sh [label]
set -euo pipefail
[ "${XDG_SESSION_TYPE:-}" != wayland ] || { echo "Wayland'da ekran goruntusu alinamiyor." >&2; exit 1; }
root="${DERS_KAYIT_ROOT:-$HOME/dersler}"
state="$root/.aktif"
dir=
if [ -f "$state" ] && mapfile -t recording 2>/dev/null < "$state"; then
  pid=${recording[3]:-}
  if [[ $pid =~ ^[0-9]+$ ]] && grep -q kaydet.sh "/proc/$pid/cmdline" 2>/dev/null &&
    [ -d "${recording[0]}" ]; then
    dir=${recording[0]}
  fi
fi
if [ -z "$dir" ]; then
  for candidate in "$root"/*/; do
    if [ -d "$candidate" ] && [[ -z $dir || $candidate -nt $dir ]]; then
      dir=${candidate%/}
    fi
  done
fi
[ -n "$dir" ] || { echo "Ekran goruntusu icin kayit klasoru bulunamadi: $root" >&2; exit 1; }
out="$dir/ekran-$(date +%H%M%S)${1:+-$1}.jpg"
ffmpeg -hide_banner -loglevel error -nostdin -f x11grab -i "$DISPLAY" \
  -frames:v 1 -update 1 -q:v 3 "$out"
echo "$out"
