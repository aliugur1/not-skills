#!/usr/bin/env python3
"""Move screenshots that repeat the next one into an 'elenen' folder. Nothing is deleted.

Usage: ayikla.py <frames-dir> [--degisim 0.005] [--alan G:Y:X:Y]
"""
import argparse
import subprocess
from pathlib import Path

SIZE = "64:36"


def thumbnail(path, area=None):
    """The picture (or its W:H:X:Y area) as a tiny grayscale byte string, for cheap comparison."""
    crop = f"crop={area}," if area else ""
    command = ["ffmpeg", "-loglevel", "error", "-i", str(path),
               "-vf", f"{crop}scale={SIZE},format=gray", "-f", "rawvideo", "-"]
    return subprocess.run(command, capture_output=True, check=True).stdout


def similar(a, b, changed):
    """True when only a small share of pixels differ noticeably."""
    different = sum(abs(x - y) > 25 for x, y in zip(a, b, strict=False))
    return different / len(a) < changed


def redundant(paths, read, changed):
    """Paths that look like the one after them. The last of a run is the most complete."""
    thumbs = [read(path) for path in paths]
    return [path for path, a, b in zip(paths, thumbs, thumbs[1:], strict=False) if similar(a, b, changed)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--degisim", type=float, default=0.005)
    parser.add_argument("--alan", help="compare only this part (ffmpeg crop W:H:X:Y), e.g. the slide without cameras and chat")
    args = parser.parse_args()
    frames = sorted(args.folder.glob("kare-*.jpg"))
    drop = redundant(frames, lambda path: thumbnail(path, args.alan), args.degisim)
    if drop:
        (args.folder / "elenen").mkdir(exist_ok=True)
    for path in drop:
        path.rename(path.parent / "elenen" / path.name)
    print(f"{len(frames)} goruntuden {len(drop)} tekrar ayrildi")


if __name__ == "__main__":
    main()
