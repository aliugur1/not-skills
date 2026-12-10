#!/usr/bin/env python3
"""Transcribe an audio/video file to timestamped text. Usage: dok.py FILE... [--dil tr|en|es|de|ru|zh|ja|auto] [--model NAME]

The model is large-v3-turbo; --model (or DERS_KAYIT_MODEL) picks another faster-whisper
model, for example "small" on a slow computer.

A kayit-*.wav with a mikrofon-*.wav next to it (a meeting) is written as one
transcript, with each line marked as the user's (BEN) or the others' (KARSI).
"""
import argparse
import ctypes
import difflib
import heapq
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

DEFAULT_MODEL = "large-v3-turbo"
LANGUAGES = ("tr", "en", "es", "de", "ru", "zh", "ja", "auto")
VENV = Path(__file__).resolve().parent.parent / ".venv"
if Path(sys.prefix) != VENV:
    if not (VENV / "bin/python").exists():
        sys.exit(f"{VENV} yok; depodaki install.sh dosyasini calistir")
    os.execv(VENV / "bin/python", [str(VENV / "bin/python"), __file__, *sys.argv[1:]])


def load_cuda_libs():
    """Preload the pip-installed CUDA libraries so ctranslate2 can find them."""
    for pattern in ("nvidia/cublas/lib/libcublas.so.12", "nvidia/cudnn/lib/libcudnn*.so.9"):
        for lib in sorted(VENV.glob(f"lib/python*/site-packages/{pattern}")):
            try:
                ctypes.CDLL(str(lib), mode=ctypes.RTLD_GLOBAL)
            except OSError:
                pass  # broken CUDA libs: the model load fails later and falls back to the CPU


def clock(seconds):
    s = int(seconds)
    return f"{s // 3600:02}:{s % 3600 // 60:02}:{s % 60:02}"


class ModelDownloadError(Exception):
    """The model could not be fetched; a different device would not help."""


def load_model(name, device, compute):
    from faster_whisper import WhisperModel

    # DERS_KAYIT_MODEL_REVISION pins the Hugging Face commit of the model (default: latest)
    revision = os.environ.get("DERS_KAYIT_MODEL_REVISION") or None
    try:
        return WhisperModel(name, device=device, compute_type=compute, revision=revision)
    except OSError as err:
        # faster-whisper raises OSError (or a Hugging Face error) when the download fails
        if device == "cpu" or "huggingface" in f"{type(err).__module__}{err}".lower():
            raise ModelDownloadError(f"{name} modeli yuklenemedi (indirme, disk alani veya izin?): {err}") from err
        raise


def segments_of(model, path, language):
    # No previous-text conditioning: one repeated phrase would otherwise run on through the silence.
    segments, info = model.transcribe(
        str(path),
        language=None if language == "auto" else language,
        vad_filter=True,
        condition_on_previous_text=False,
    )
    # Whisper can invent text after the audio ends; those lines start past the real duration.
    return ((seg.start, seg.text.strip()) for seg in segments if seg.start < info.duration)


def mic_of(path):
    """The microphone track recorded alongside a system-audio file, if any."""
    if not path.name.startswith("kayit-"):
        return None
    mic = path.with_name(path.name.replace("kayit-", "mikrofon-", 1))
    return mic if mic.exists() else None


def without_paired_mics(paths):
    paired = {mic_of(path) for path in paths}
    return [path for path in paths if path not in paired]


def is_echo(start, text, others, window=None, ratio=None):
    """Flag a possible echo, leaving short acknowledgements unmarked.

    The thresholds were tuned on one computer; DERS_KAYIT_YANKI_SN and DERS_KAYIT_YANKI_ORAN change them.
    """
    window = float(os.environ.get("DERS_KAYIT_YANKI_SN", 3)) if window is None else window
    ratio = float(os.environ.get("DERS_KAYIT_YANKI_ORAN", 0.8)) if ratio is None else ratio
    if len(text) < 15:
        return False
    return any(
        abs(start - other_start) <= window
        and difflib.SequenceMatcher(None, text.casefold(), other.casefold()).ratio() >= ratio
        for other_start, other in others
    )


def meeting_lines(model, path, mic, language):
    others = list(segments_of(model, path, language))
    lines = [(start, "KARSI: " + text) for start, text in others]
    for start, text in segments_of(model, mic, language):
        if is_echo(start, text, others):
            text = "[OLASI YANKI] " + text
        lines.append((start, "BEN: " + text))
    return sorted(lines)


def marks_of(path):
    """Moments the user flagged during this recording, as (seconds, text)."""
    if not path.name.startswith("kayit-"):
        return []
    marks = path.with_name(path.name.replace("kayit-", "isaretler-", 1)).with_suffix(".txt")
    if not marks.exists():
        return []
    rows = (line.partition("\t") for line in marks.read_text(encoding="utf-8").splitlines())
    return sorted(
        (int(seconds), f"ISARET: {note}" if note else "ISARET") for seconds, _, note in rows
    )


def transcribe(model, path, language):
    mic = mic_of(path)
    if mic:
        lines = meeting_lines(model, path, mic, language)
    else:
        lines = segments_of(model, path, language)
    marks = marks_of(path)
    if marks:
        lines = heapq.merge(lines, marks, key=lambda line: line[0])
    out = path.with_suffix(".dokum.txt")
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=out.parent, prefix=f".{out.name}.", delete=False
    ) as temp:
        pending = Path(temp.name)
        try:
            for start, text in lines:
                temp.write(f"[{clock(start)}] {text}\n")
            temp.close()
            pending.replace(out)
        finally:
            pending.unlink(missing_ok=True)
    return out


def transcribe_all(paths, language, device, compute, model_name, done):
    model = load_model(model_name, device, compute)
    for path in without_paired_mics(paths):
        if path not in done:  # a CPU retry must not redo the files the GPU finished
            print(transcribe(model, path, language), flush=True)
            done.add(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--dil", default="tr", choices=LANGUAGES)
    parser.add_argument("--model", default=os.environ.get("DERS_KAYIT_MODEL") or DEFAULT_MODEL)
    args = parser.parse_args()
    load_cuda_libs()
    job = (args.files, args.dil)
    done = set()
    try:
        transcribe_all(*job, "cuda", "int8_float16", args.model, done)
    except ModelDownloadError as err:
        sys.exit(str(err))
    except (RuntimeError, ValueError, OSError) as err:
        print(f"GPU ile dokum basarisiz ({type(err).__name__}: {err}); CPU ile yeniden deneniyor", file=sys.stderr)
        try:
            transcribe_all(*job, "cpu", "int8", args.model, done)
        except ModelDownloadError as err:
            sys.exit(str(err))


if __name__ == "__main__":
    main()
