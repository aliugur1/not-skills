#!/usr/bin/env python3
"""Search every lesson and meeting. Usage: ara.py <words...>"""
import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get("DERS_KAYIT_ROOT") or Path.home() / "dersler")


def fold(text):
    """Lower case in which Turkish and English i letters match each other."""
    return text.replace("İ", "i").replace("I", "i").replace("ı", "i").casefold()


def searchable_files(root):
    return sorted(list(root.glob("*/*.dokum.txt")) + list(root.glob("*/*.md")))


def matches(root, query):
    """(session, file name, line) for every line containing all the words."""
    words = fold(query).split()
    found = []
    for path in searchable_files(root):
        for line in path.read_text(encoding="utf-8").splitlines():
            if all(word in fold(line) for word in words):
                found.append((path.parent.name, path.name, line.strip()))
    return found


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    found = matches(ROOT, " ".join(sys.argv[1:]))
    for session, name, line in found:
        print(f"{session} / {name}: {line}")
    print(f"{len(found)} sonuc")


if __name__ == "__main__":
    main()
