#!/usr/bin/env python3
"""Transcribe what the running recording has gained since the last call. Usage: canli.py [--dil tr|auto|...]

Adds the lines to canli-<stamp>.txt in the session folder and prints them. The recording goes on, and
the full transcript is still written when it stops.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BYTES_PER_SECOND = 32000  # 16 kHz mono s16, as kaydet.sh records


def active(root):
    """(session folder, stamp) of the recording that is running now, or None."""
    try:
        folder, stamp, _, pid = (root / ".aktif").read_text(encoding="utf-8").splitlines()[:4]
        # a killed recording leaves .aktif behind, and the pid may since belong to something else
        if b"kaydet.sh" not in Path(f"/proc/{int(pid)}/cmdline").read_bytes():
            return None
    except (OSError, ValueError):
        return None
    return Path(folder), stamp


def shift_marks(text, start, end):
    """The user's flagged moments that fall in the piece, on the piece's own clock."""
    rows = (line.partition("\t") for line in text.splitlines())
    return "".join(f"{int(t) - start}\t{note}\n" for t, _, note in rows if start <= int(t) < end)


def take(transcript, start, end):
    """(lines on the recording's clock, where the next call starts) for a piece cut at `start`.

    The last line may be a sentence cut in half, so it is left for the next call.
    """
    rows = []
    for line in transcript.splitlines():
        stamp, _, text = line.partition("] ")
        h, m, s = map(int, stamp.lstrip("[").split(":"))
        rows.append((start + h * 3600 + m * 60 + s, text))
    if len(rows) > 1 and rows[-1][0] > start:
        end = rows.pop()[0]
    return [f"[{t // 3600:02}:{t % 3600 // 60:02}:{t % 60:02}] {text}" for t, text in rows], end


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dil", default="auto")
    args = parser.parse_args()
    session = active(Path(os.environ.get("DERS_KAYIT_ROOT") or Path.home() / "dersler"))
    if not session:
        sys.exit("Calisan kayit yok.")
    folder, stamp = session
    position = folder / f"canli-{stamp}.konum"
    start = int(position.read_text()) if position.exists() else 0
    audio = folder / f"kayit-{stamp}.wav"  # not there yet in the first moments of a recording
    end = max(0, audio.stat().st_size - 44) // BYTES_PER_SECOND if audio.exists() else 0
    if end - start < 10:
        print("Yeni ses yok.")
        return
    with TemporaryDirectory() as temp:
        pieces = []
        for name in (f"kayit-{stamp}.wav", f"mikrofon-{stamp}.wav"):
            if (folder / name).exists():
                subprocess.run(
                    ["ffmpeg", "-loglevel", "error", "-ss", str(start), "-t", str(end - start),
                     "-i", folder / name, "-c", "copy", Path(temp) / name],
                    check=True,
                )
                pieces.append(Path(temp) / name)
        marks = folder / f"isaretler-{stamp}.txt"
        if marks.exists():  # dok.py picks these up next to the piece
            (Path(temp) / marks.name).write_text(shift_marks(marks.read_text(encoding="utf-8"), start, end), encoding="utf-8")
        # dok.py writes its file paths to stdout; only the transcript matters here
        # Speaker labels would restart in every piece, and whisperx is too slow for a live refresh.
        env = {k: v for k, v in os.environ.items() if k != "DERS_KAYIT_KONUSMACI"}
        subprocess.run([HERE / "dok.py", *pieces, "--dil", args.dil], check=True, stdout=subprocess.DEVNULL, env=env)
        lines, start = take(pieces[0].with_suffix(".dokum.txt").read_text(encoding="utf-8"), start, end)
    with (folder / f"canli-{stamp}.txt").open("a", encoding="utf-8") as out:
        out.writelines(line + "\n" for line in lines)
    position.write_text(str(start))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
