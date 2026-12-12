#!/usr/bin/env python3
"""Crop screenshots to the slide and point the notes at the crops. The frames are not changed.

Usage: kirp.py W:H:X:Y FRAME.jpg...    (frames of one screen layout; look at one to find the slide)

The crops go to slaytlar/ in the session folder; links to these frames in not*.md are updated.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path


def frames_dir(frame):
    """The kareler* folder a frame belongs to (also from its elenen/), or None for a loose picture."""
    folder = frame.parent.parent if frame.parent.name == "elenen" else frame.parent
    return folder if folder.name.startswith("kareler") else None


def session_of(frame):
    folder = frames_dir(frame)
    return folder.parent if folder else frame.parent


def crop_name(frame):
    """The crop's file name; parts of one session (kareler-<stamp>) must not collide."""
    folder = frames_dir(frame)
    stamp = folder.name.partition("-")[2] if folder else ""
    return f"{stamp}-{frame.name}" if stamp else frame.name


def relink(text, frame):
    """The note with its links to this frame pointing at the crop."""
    old = re.escape(frame.relative_to(session_of(frame)).as_posix())
    return re.sub(rf"\]\((?:\./)?{old}(?=[)\s])", lambda _: f"](slaytlar/{crop_name(frame)}", text)


def fits(area, width, height):
    """Is W:H:X:Y inside the picture? ffmpeg would silently move a box that is not."""
    w, h, x, y = map(int, area.split(":"))
    return w > 0 and h > 0 and x >= 0 and y >= 0 and x + w <= width and y + h <= height


def size(frame):
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height", "-of", "csv=p=0", str(frame)],
                           check=True, capture_output=True, text=True)
    return tuple(map(int, probe.stdout.strip().split(",")[:2]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("area", help="ffmpeg crop W:H:X:Y")
    parser.add_argument("frames", type=Path, nargs="+")
    args = parser.parse_args()
    for frame in (path.resolve() for path in args.frames):
        width, height = size(frame)
        if not fits(args.area, width, height):
            sys.exit(f"{args.area} kutusu {width}x{height} goruntuye sigmiyor: {frame}")
        session = session_of(frame)
        target = session / "slaytlar" / crop_name(frame)
        target.parent.mkdir(exist_ok=True)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(frame),
                        "-vf", f"crop={args.area}:exact=1", "-q:v", "3", str(target)], check=True)
        linked = False
        for note in session.glob("not*.md"):
            text = note.read_text(encoding="utf-8")
            if relink(text, frame) != text:
                note.write_text(relink(text, frame), encoding="utf-8")
                linked = True
        print(target)
        if not linked:
            print(f"uyari: hicbir notta {frame.name} baglantisi yok", file=sys.stderr)


if __name__ == "__main__":
    main()
