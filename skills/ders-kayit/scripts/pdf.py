#!/usr/bin/env python3
"""Turn Markdown notes into plain A4 PDFs next to them.

Usage: pdf.py NOTE.md... | SESSION-DIR    (a folder means every not*.md in it)
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

VENV = Path(__file__).resolve().parent.parent / ".venv"
CSS = """@page{size:A4;margin:18mm 16mm}
body{font:11pt/1.5 "DejaVu Sans","Noto Sans CJK SC",sans-serif;color:#111}
h1{font-size:18pt;border-bottom:2px solid #333}h2{font-size:14pt;margin-top:1.4em}h3{font-size:12pt}
h1,h2,h3{break-after:avoid}img{max-width:100%;max-height:100mm;display:block;margin:8px auto;break-inside:avoid}
table{border-collapse:collapse;width:100%}td,th{border:1px solid #999;padding:4px 6px;vertical-align:top}
tr{break-inside:avoid}pre{white-space:pre-wrap;background:#f4f4f4;padding:8px}"""
# the notes hold text from recordings and the web: no scripts, nothing fetched from the network
POLICY = "default-src 'none'; img-src file: data:; style-src 'unsafe-inline'"


def fix_lists(text):
    """Make loosely written lists render: Python-Markdown needs a blank line before a list and
    four spaces per nesting level. Fenced code blocks are left as they are."""
    parts = re.split(r"(?ms)^([ \t]*(?:```|~~~).*?^[ \t]*(?:```|~~~)[ \t]*$)", text)
    for i in range(0, len(parts), 2):
        part = re.sub(r"(?m)^( {2,})(?=(?:[-*]|\d+\.) )", lambda m: " " * ((len(m[1]) + 3) // 4 * 4), parts[i])
        parts[i] = re.sub(r"(?m)^(?![ \t]*(?:[-*] |\d+\. |\||#))(.*\S.*)\n(?=(?:[-*]|1\.) )", r"\1\n\n", part)
    return "".join(parts)


def to_html(text):
    import markdown  # only in the skill's virtualenv

    converter = markdown.Markdown(extensions=["tables", "sane_lists", "fenced_code"])
    # notes mention tags such as <textarea>; show them as text instead of passing raw HTML through
    converter.preprocessors.deregister("html_block")
    converter.inlinePatterns.deregister("html")
    return converter.convert(fix_lists(text))


def render(note, chrome):
    body = to_html(note.read_text(encoding="utf-8"))
    out = note.with_suffix(".pdf")
    # next to the note, not in /tmp: a snap Chromium cannot see the host's /tmp
    with tempfile.TemporaryDirectory(dir=note.parent, prefix="pdf-") as temp:
        page, printed = Path(temp) / "note.html", Path(temp) / "note.pdf"
        page.write_text(f'<!doctype html><meta charset="utf-8">'
                        f'<meta http-equiv="Content-Security-Policy" content="{POLICY}">'
                        f'<base href="{note.parent.as_uri()}/"><style>{CSS}</style>{body}', encoding="utf-8")
        run = subprocess.run([chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                              f"--print-to-pdf={printed}", page.as_uri()], capture_output=True, text=True)
        # Chrome exits 0 even when it wrote nothing
        if run.returncode or not printed.exists():
            sys.exit(f"PDF yazilamadi: {note}\n{run.stderr[-2000:]}")
        printed.replace(out)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", type=Path, nargs="+")
    args = parser.parse_args()
    if Path(sys.prefix) != VENV:
        if not (VENV / "bin/python").exists():
            sys.exit(f"{VENV} yok; depodaki install.sh dosyasini calistir")
        os.execv(VENV / "bin/python", [str(VENV / "bin/python"), __file__, *sys.argv[1:]])
    chrome = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)
    if not chrome:
        sys.exit("google-chrome veya chromium gerekli")
    notes = [n for p in args.paths for n in (sorted(p.glob("not*.md")) if p.is_dir() else [p])]
    if not notes:
        sys.exit("Not bulunamadi.")
    for note in notes:
        print(render(note.resolve(), chrome))


if __name__ == "__main__":
    main()
