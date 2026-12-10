#!/usr/bin/env bash
# Runs after a recording stops: thins the screenshots and transcribes the audio.
# Usage: bitir.sh <session-dir> <stamp> <language>
set -uo pipefail
here=$(dirname "$(readlink -f "$0")")
dir=$1 stamp=$2 lang=$3
log="$dir/dokum-$stamp.log"
marker="$dir/.dokuluyor-$stamp" # exists while the transcript is being written

say() {
  notify-send -t 6000 "ders-kayit" "$1" 2>/dev/null || true
}

touch "$marker"
trap 'rm -f "$marker"' EXIT
say "Dokum basladi."
if [ -d "$dir/kareler-$stamp" ]; then
  "$here/ayikla.py" "$dir/kareler-$stamp" >> "$log" 2>&1 || true
fi
if "$here/dok.py" "$dir/kayit-$stamp.wav" --dil "$lang" >> "$log" 2>&1; then
  say "Dokum hazir: $dir"
else
  say "Dokum basarisiz: $log"
fi
