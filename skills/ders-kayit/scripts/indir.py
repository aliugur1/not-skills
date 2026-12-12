#!/usr/bin/env python3
"""Turn a video link into a session folder: transcript and screenshots. Usage: indir.py URL [--dil auto]

The video's own captions become the transcript; without them it is transcribed with dok.py.
Needs yt-dlp (YouTube also needs deno or node).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("DERS_KAYIT_ROOT") or Path.home() / "dersler")


def yt_dlp(*args):
    if not shutil.which("yt-dlp"):
        sys.exit("yt-dlp kurulu degil: pipx install 'yt-dlp[default]'")
    node = ["--js-runtimes", "node"] if not shutil.which("deno") and shutil.which("node") else []
    return subprocess.run(["yt-dlp", "--no-playlist", *node, *args], capture_output=True, text=True)


def pick_captions(info, language="auto"):
    """(key, flag) of the captions in the spoken language, hand-written first; None if there are none."""
    manual = {k for k in info.get("subtitles") or {} if k != "live_chat"}
    auto = set(info.get("automatic_captions") or {})
    originals = [k.removesuffix("-orig") for k in auto if k.endswith("-orig")]
    spoken = info.get("language") or (originals[0] if len(originals) == 1 else "")
    spoken = (spoken if language == "auto" else language).split("-")[0]
    for key in sorted(manual, key=lambda k: (k != spoken, k)):
        if key.split("-")[0] == spoken or (not spoken and len(manual) == 1):
            return key, "--write-subs"
    # the other automatic tracks are machine translations
    for key in sorted(auto):
        if key.endswith("-orig") and key.removesuffix("-orig").split("-")[0] == spoken:
            return key, "--write-auto-subs"
    return None


def transcript_of(captions):
    """YouTube's json3 captions as dok.py transcript lines."""
    lines = []
    for event in captions.get("events", []):
        text = " ".join("".join(seg.get("utf8", "") for seg in event.get("segs", [])).split())
        if text:
            s = event.get("tStartMs", 0) // 1000
            lines.append(f"[{s // 3600:02}:{s % 3600 // 60:02}:{s % 60:02}] {text}\n")
    return "".join(lines)


def session_name(info, today):
    words = re.sub(r"[^\w-]+", "-", info.get("title") or "video").strip("-")[:60]
    return f"{today}-{words}-{re.sub(r'[^A-Za-z0-9_-]', '', str(info.get('id')))[:20]}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--dil", default="auto", help="spoken language; picks the captions, or is passed to Whisper")
    args = parser.parse_args()
    if not args.url.startswith(("https://", "http://")):
        sys.exit("http(s) ile baslayan bir baglanti verin")

    probe = yt_dlp("-J", "--", args.url)
    if probe.returncode:
        sys.exit(f"video bilgisi alinamadi (yt-dlp guncel mi?):\n{probe.stderr[-2000:]}")
    info = json.loads(probe.stdout)
    if info.get("_type") == "playlist" or info.get("is_live"):
        sys.exit("tek ve bitmis bir video verin (oynatma listesi ya da canli yayin olmaz)")

    session = ROOT / session_name(info, date.today().isoformat())
    session.mkdir(parents=True, exist_ok=True)
    target = ["-o", "video.%(ext)s", "-P", str(session)]

    track = pick_captions(info, args.dil)
    if track:
        key, flag = track
        # a failed caption download (rate limit) is not fatal: Whisper takes over
        yt_dlp("--skip-download", flag, "--sub-langs", re.escape(key), "--sub-format", "json3", *target, "--", args.url)

    done = yt_dlp("-f", "bv*[height<=720]+ba/b[height<=720]/b", "--merge-output-format", "mp4", *target, "--", args.url)
    videos = [p for p in session.glob("video.*") if p.suffix in (".mp4", ".mkv", ".webm")]
    if done.returncode or not videos:
        sys.exit(f"video indirilemedi:\n{done.stderr[-2000:]}")
    video = videos[0]

    # only this run's track: an earlier run may have left another language behind
    captions = session / f"video.{track[0]}.json3" if track else None
    text = transcript_of(json.loads(captions.read_text(encoding="utf-8"))) if captions and captions.exists() else ""
    source = "Whisper dokumu"
    if text:
        (session / "video.dokum.txt").write_text(text, encoding="utf-8")
        source = f"videonun altyazisi ({track[0]}, {'otomatik' if 'auto' in track[1] else 'elle yazilmis'})"
    elif subprocess.run([sys.executable, HERE / "dok.py", video, "--dil", args.dil]).returncode:
        sys.exit("dokum basarisiz")

    frames = session / "kareler"
    if not frames.exists():
        # renamed only when complete, so a failed or interrupted run is redone next time
        partial = session / "kareler.yarim"
        shutil.rmtree(partial, ignore_errors=True)
        subprocess.run([HERE / "kareler.sh", video, partial], check=True)
        subprocess.run([sys.executable, HERE / "ayikla.py", partial], check=True)
        partial.rename(frames)

    (session / "kaynak.md").write_text(
        f"- Baslik: {info.get('title')}\n- Kanal: {info.get('channel') or info.get('uploader')}\n"
        f"- Baglanti: {info.get('webpage_url') or args.url}\n- Sure: {info.get('duration_string')}\n"
        f"- Dokum: {source}\n",
        encoding="utf-8",
    )
    print(session)


if __name__ == "__main__":
    main()
