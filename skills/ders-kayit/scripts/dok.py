#!/usr/bin/env python3
"""Transcribe an audio/video file to timestamped text. Usage: dok.py FILE... [--dil tr|en|es|de|ru|zh|ja|auto] [--model NAME]

The model is large-v3-turbo; --model (or DERS_KAYIT_MODEL) picks another faster-whisper
model, for example "small" on a slow computer.

A kayit-*.wav with a mikrofon-*.wav next to it (a meeting) is written as one
transcript, with each line marked as the user's (BEN) or the others' (KARSI).

--konusmaci (or DERS_KAYIT_KONUSMACI=1) separates the speakers with the optional
whisperx command (K1, K2, ...); without it, or if it fails, the plain transcript is written.
"""
import argparse
import ctypes
import difflib
import heapq
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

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


def audio_seconds(path):
    """Length of the audio in seconds, or None if ffprobe cannot tell."""
    try:
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
            capture_output=True, text=True, timeout=60,
        )
        return float(probe.stdout.strip())
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None


def speaker_lines(segments, duration=None):
    """whisperx segments as (start, label, text); speakers become K1, K2... in order of first appearance."""
    labels = {}
    lines = []
    for seg in segments:
        text = seg.get("text", "").strip()
        # Same guard as segments_of: Whisper can invent text after the audio ends.
        if not text or (duration is not None and seg["start"] >= duration):
            continue
        speaker = seg.get("speaker")
        if speaker is None:
            label = "K?"
        else:
            label = labels.setdefault(speaker, f"K{len(labels) + 1}")
        lines.append((seg["start"], label, text))
    return lines


def diarize(path, language, model_name):
    """Speaker-labelled lines from the whisperx command, or None when it is missing or fails."""
    # The Hugging Face token is read by whisperx from HF_TOKEN, so it never shows up in the process list.
    with TemporaryDirectory() as out:
        command = [
            "whisperx", str(path), "--model", model_name, "--diarize",
            "--output_format", "json", "--output_dir", out,
            "--compute_type", "int8", "--batch_size", "4", "--verbose", "False",
        ]
        if language != "auto":
            command += ["--language", language]
        duration = audio_seconds(path)
        # A stalled download or a stuck GPU must not block the transcript forever.
        timeout = 1800 + 3 * duration if duration else 4 * 3600
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
            if result.returncode != 0:
                raise RuntimeError((result.stderr.strip().splitlines() or [f"cikis kodu {result.returncode}"])[-1])
            data = json.loads((Path(out) / f"{path.stem}.json").read_text(encoding="utf-8"))
            return speaker_lines(data["segments"], duration)
        except (OSError, RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired) as err:
            print(f"Konusmaci ayirma basarisiz ({err}); normal dokum yaziliyor", file=sys.stderr)
            return None


def meeting_lines(model, path, mic, language, speakers=None):
    if speakers:
        others = [(start, text) for start, _, text in speakers]
        lines = [(start, f"KARSI {label}: {text}") for start, label, text in speakers]
    else:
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


def transcribe(model, path, language, speakers=None):
    mic = mic_of(path)
    if mic:
        lines = meeting_lines(model, path, mic, language, speakers)
    elif speakers:
        lines = [(start, f"{label}: {text}") for start, label, text in speakers]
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


def transcribe_all(paths, language, device, compute, model_name, done, speakers=None):
    model = load_model(model_name, device, compute)
    for path in without_paired_mics(paths):
        if path not in done:  # a CPU retry must not redo the files the GPU finished
            print(transcribe(model, path, language, (speakers or {}).get(path)), flush=True)
            done.add(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--dil", default="tr", choices=LANGUAGES)
    parser.add_argument("--model", default=os.environ.get("DERS_KAYIT_MODEL") or DEFAULT_MODEL)
    parser.add_argument(
        "--konusmaci", action="store_true", default=os.environ.get("DERS_KAYIT_KONUSMACI") == "1",
        help="separate the speakers with whisperx (needs HF_TOKEN)",
    )
    args = parser.parse_args()
    # Before our model loads, so whisperx has the GPU memory to itself.
    speakers = {}
    if args.konusmaci:
        for path in without_paired_mics(args.files):
            speakers[path] = diarize(path, args.dil, args.model)
    load_cuda_libs()
    job = (args.files, args.dil)
    done = set()
    try:
        transcribe_all(*job, "cuda", "int8_float16", args.model, done, speakers)
    except ModelDownloadError as err:
        sys.exit(str(err))
    except (RuntimeError, ValueError, OSError) as err:
        print(f"GPU ile dokum basarisiz ({type(err).__name__}: {err}); CPU ile yeniden deneniyor", file=sys.stderr)
        try:
            transcribe_all(*job, "cpu", "int8", args.model, done, speakers)
        except ModelDownloadError as err:
            sys.exit(str(err))


if __name__ == "__main__":
    main()
