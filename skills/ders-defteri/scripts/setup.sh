#!/bin/bash
# Usage: setup.sh <proje-klasoru> "<Defter Basligi>" [dil: tr|en|es|de|ru|zh|ja]
# Creates the project folder with fonts and head.html (style) so parts p1.html.. can be written.
set -e
P="$1"; T="$2"; L="${3:-tr}"
[ -n "$P" ] && [ -n "$T" ] || { echo "usage: setup.sh <dir> \"<title>\""; exit 1; }
HERE="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$P/fonts"
B=https://raw.githubusercontent.com/google/fonts/main/ofl
fetch() { curl -sfL "$B/$1" -o "$P/fonts/$2" || { echo "font indirilemedi: $1 (ag erisimini kontrol et)" >&2; exit 1; }; }
fetch kalam/Kalam-Regular.ttf kalam-Regular.ttf
fetch kalam/Kalam-Bold.ttf kalam-Bold.ttf
fetch "caveat/Caveat%5Bwght%5D.ttf" caveat-var.ttf
python3 - "$HERE/assets/head.html" "$P/head.html" "$T" "$L" <<'PY'
import sys, html
s=open(sys.argv[1],encoding='utf8').read().replace('__TITLE__',html.escape(sys.argv[3])).replace('__LANG__',sys.argv[4])
open(sys.argv[2],'w',encoding='utf8').write(s)
PY
cp "$HERE/scripts/build.py" "$P/build.py"
echo "ok: $P (fonts + head.html + build.py)"
