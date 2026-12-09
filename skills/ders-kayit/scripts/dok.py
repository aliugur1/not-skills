#!/usr/bin/env python3
"""Transcribe an audio/video file to timestamped text. Usage: dok.py FILE... [--dil tr]"""
import argparse
import ctypes
import os
import sys
from pathlib import Path

VENV = Path(__file__).resolve().parent.parent / ".venv"
if Path(sys.prefix) != VENV:
    os.execv(VENV / "bin/python", [str(VENV / "bin/python"), __file__, *sys.argv[1:]])


def load_cuda_libs():
    """Preload the pip-installed CUDA libraries so ctranslate2 can find them."""
    for pattern in ("nvidia/cublas/lib/libcublas.so.12", "nvidia/cudnn/lib/libcudnn*.so.9"):
        for lib in sorted(VENV.glob(f"lib/python*/site-packages/{pattern}")):
            ctypes.CDLL(str(lib), mode=ctypes.RTLD_GLOBAL)


def clock(seconds):
    s = int(seconds)
    return f"{s // 3600:02}:{s % 3600 // 60:02}:{s % 60:02}"


def load_model(device, compute):
    from faster_whisper import WhisperModel

    return WhisperModel("large-v3-turbo", device=device, compute_type=compute)


def transcribe(model, path, language):
    segments, _ = model.transcribe(str(path), language=language, vad_filter=True)
    out = path.with_suffix(".dokum.txt")
    with out.open("w", encoding="utf-8") as f:
        for seg in segments:
            f.write(f"[{clock(seg.start)}] {seg.text.strip()}\n")
            f.flush()
    return out


def transcribe_all(paths, language, device, compute):
    model = load_model(device, compute)
    for path in paths:
        print(transcribe(model, path, language), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--dil", default="tr")
    args = parser.parse_args()
    load_cuda_libs()
    job = (args.files, args.dil)
    try:
        transcribe_all(*job, "cuda", "int8_float16")
    except (RuntimeError, ValueError, OSError) as err:
        print(f"GPU kullanilamadi ({err}); CPU ile devam", file=sys.stderr)
        transcribe_all(*job, "cpu", "int8")


if __name__ == "__main__":
    main()
