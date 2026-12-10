#!/usr/bin/env bash
# Render a one-page notebook with Chrome and verify the resulting PDF.
set -euo pipefail
export LC_ALL=C.UTF-8
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"

sed -e 's/__LANG__/tr/g' -e 's/__TITLE__/Örnek çalışma defteri/g' \
  "$repo/skills/ders-defteri/assets/head.html" > head.html
cat > p1.html <<'HTML'
<h1>Örnek çalışma defteri</h1>
<p>İkili arama sıralı dizide çalışır.</p>
<pre class="kod" data-t="Örnek">
if i < 3:
    print("sonuç")
</pre>
HTML

python3 -I "$repo/skills/ders-defteri/scripts/build.py" python defter.pdf
pdfinfo defter.pdf | grep -Ex 'Pages:[[:space:]]+1'
pdftotext -layout defter.pdf defter.txt
grep -F 'İkili arama sıralı dizide çalışır.' defter.txt
grep -F 'if i < 3:' defter.txt
grep -F 'print("sonuç")' defter.txt
