#!/bin/bash
# Usage: setup.sh <proje-klasoru> "<Defter Basligi>" [dil: tr|en|es|de|ru|zh|ja]
# Creates the project folder with fonts and head.html (style) so parts p1.html.. can be written.
set -e
P="$1"; T="$2"; L="${3:-tr}"
[ -n "$P" ] && [ -n "$T" ] || { echo "usage: setup.sh <dir> \"<title>\""; exit 1; }
HERE="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$P/fonts"
B=https://raw.githubusercontent.com/google/fonts/main/ofl
curl -sfL $B/kalam/Kalam-Regular.ttf -o "$P/fonts/kalam-Regular.ttf"
curl -sfL $B/kalam/Kalam-Bold.ttf -o "$P/fonts/kalam-Bold.ttf"
curl -sfL "$B/caveat/Caveat%5Bwght%5D.ttf" -o "$P/fonts/caveat-var.ttf"
python3 - "$HERE/assets/head.html" "$P/head.html" "$T" "$L" <<'PY'
import sys
s=open(sys.argv[1],encoding='utf8').read().replace('__TITLE__',sys.argv[3]).replace('__LANG__',sys.argv[4])
open(sys.argv[2],'w',encoding='utf8').write(s)
PY
cp "$HERE/scripts/build.py" "$P/build.py"
echo "ok: $P (fonts + head.html + build.py)"
