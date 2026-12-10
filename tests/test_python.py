"""Tests for the pure parts of the scripts (no model, audio or network needed)."""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

SCRIPTS = Path(__file__).resolve().parent.parent / "skills/ders-kayit/scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(f"{name}_script", SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    # dok.py restarts itself inside its virtualenv unless it believes it is already there
    real_prefix, sys.prefix = sys.prefix, str(SCRIPTS.parent / ".venv")
    try:
        spec.loader.exec_module(module)
    finally:
        sys.prefix = real_prefix
    return module


dok, notes = load("dok"), load("not")
search, frames = load("ara"), load("ayikla")


class FakeModel:
    def __init__(self, tracks, duration=1000):
        self.tracks = tracks
        self.duration = duration

    def transcribe(self, path, **_):
        rows = self.tracks[Path(path).name]
        info = SimpleNamespace(duration=self.duration)
        return [SimpleNamespace(start=t, text=f" {text} ") for t, text in rows], info


class Folder(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def write(self, name, text=""):
        path = self.dir / name
        path.write_text(text, encoding="utf-8")
        return path


class MeetingTest(Folder):
    def test_microphone_is_merged_in_time_order(self):
        others = self.write("kayit-1.wav")
        mine = self.write("mikrofon-1.wav")
        model = FakeModel({others.name: [(0, "hello"), (70, "bye")], mine.name: [(5, "hi")]})
        out = dok.transcribe(model, others, "en")
        self.assertEqual(
            out.read_text(encoding="utf-8").splitlines(),
            ["[00:00:00] KARSI: hello", "[00:00:05] BEN: hi", "[00:01:10] KARSI: bye"],
        )
        self.assertEqual(dok.without_paired_mics([others, mine]), [others])


class MarksTest(Folder):
    def test_marks_are_placed_on_the_timeline(self):
        audio = self.write("kayit-1.wav")
        self.write("isaretler-1.txt", "65\tsinavda cikar\n3\t\n")
        model = FakeModel({audio.name: [(0, "a"), (60, "b"), (90, "c")]})
        out = dok.transcribe(model, audio, "tr")
        self.assertEqual(
            out.read_text(encoding="utf-8").splitlines(),
            ["[00:00:00] a", "[00:00:03] ISARET", "[00:01:00] b",
             "[00:01:05] ISARET: sinavda cikar", "[00:01:30] c"],
        )

    def test_lines_after_the_audio_ends_are_dropped(self):
        audio = self.write("kayit-1.wav")
        model = FakeModel({audio.name: [(2, "real"), (40, "invented")]}, duration=36)
        text = dok.transcribe(model, audio, "en").read_text(encoding="utf-8")
        self.assertEqual(text, "[00:00:02] real\n")

    def test_failed_transcription_preserves_previous_output(self):
        audio = self.write("kayit-1.wav")
        original = "[00:00:00] Önceki tam döküm\n"
        output = self.write("kayit-1.dokum.txt", original)

        class InterruptedModel:
            def transcribe(self, *_args, **_kwargs):
                def segments():
                    yield SimpleNamespace(start=0, text="Eksik döküm")
                    raise RuntimeError("transcription interrupted")
                return segments(), SimpleNamespace(duration=1000)

        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            dok.transcribe(InterruptedModel(), audio, "tr")
        self.assertEqual(output.read_text(encoding="utf-8"), original)
        self.assertCountEqual(self.dir.iterdir(), [audio, output])


class NotesTest(Folder):
    def test_each_part_is_named_because_its_clock_restarts(self):
        self.write("kayit-1.dokum.txt", "[00:00:01] a\n")
        self.write("kayit-2.dokum.txt", "[00:00:01] b\n")
        self.assertEqual(
            notes.read_transcripts(self.dir),
            "## kayit-1\n[00:00:01] a\n\n## kayit-2\n[00:00:01] b\n",
        )

    def test_single_part_has_no_heading(self):
        self.write("kayit-1.dokum.txt", "[00:00:01] a\n")
        self.assertEqual(notes.read_transcripts(self.dir), "[00:00:01] a\n")

    def test_split_keeps_lines_whole(self):
        text = "aaaa\nbbbb\ncccc\n"
        chunks = notes.split_lines(text, 10)
        self.assertEqual("".join(chunks), text)
        self.assertEqual(chunks, ["aaaa\nbbbb\n", "cccc\n"])


    def test_zero_flashcards_fails_and_preserves_existing_cards(self):
        self.write("kayit-1.dokum.txt", "[00:00:00] Örnek\n")
        output = self.write("kartlar.csv", "Soru;Cevap\n")
        provider = self.write("claude", "#!/bin/sh\nprintf 'Kart üretilemedi\\n'\n")
        provider.chmod(0o755)
        result = subprocess.run(
            [sys.executable, SCRIPTS / "not.py", self.dir, "--tur", "kart"],
            env={**os.environ, "PATH": f"{self.dir}:{os.environ['PATH']}"},
            capture_output=True, text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("kart", result.stderr)
        self.assertEqual(output.read_text(encoding="utf-8"), "Soru;Cevap\n")


class EchoTest(Folder):
    def test_keeps_speech_that_could_be_echo(self):
        others = self.write("kayit-1.wav")
        mine = self.write("mikrofon-1.wav")
        repeated = "We ship the report on Friday."
        model = FakeModel({
            others.name: [(0, "Yes."), (10, repeated)],
            mine.name: [(1, "Yes."), (11, repeated), (60, repeated)],
        })
        output = dok.transcribe(model, others, "en")
        self.assertEqual(
            output.read_text(encoding="utf-8").splitlines(),
            ["[00:00:00] KARSI: Yes.", "[00:00:01] BEN: Yes.",
             f"[00:00:10] KARSI: {repeated}",
             f"[00:00:11] BEN: [OLASI YANKI] {repeated}",
             f"[00:01:00] BEN: {repeated}"],
        )


class SearchTest(Folder):
    def test_finds_lines_ignoring_turkish_letter_case(self):
        lesson = self.dir / "2026-01-02-algoritma"
        lesson.mkdir()
        (lesson / "kayit-1.dokum.txt").write_text("[00:03:00] İKİLİ arama\n[00:04:00] sıralama\n", encoding="utf-8")
        self.assertEqual(
            search.matches(self.dir, "ikili ARAMA"),
            [("2026-01-02-algoritma", "kayit-1.dokum.txt", "[00:03:00] İKİLİ arama")],
        )


class FramesTest(Folder):
    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required")
    def test_short_video_keeps_first_frame(self):
        video = self.dir / "short.mkv"
        frames_dir = self.dir / "kareler"
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
             "color=blue:size=320x240:rate=1:duration=2", "-c:v", "ffv1", video],
            check=True,
        )
        subprocess.run([SCRIPTS / "kareler.sh", video, frames_dir], check=True)
        self.assertTrue((frames_dir / "kare-00000.jpg").is_file())

    def test_keeps_the_last_of_each_run_of_similar_frames(self):
        blank, written, other = bytes(100), bytes(99) + b"\xff", bytes([200]) * 100
        thumbs = {"a": blank, "b": blank, "c": written, "d": other, "e": other}
        # a and b are identical; c adds writing; e repeats d
        self.assertEqual(frames.redundant(list(thumbs), thumbs.get, changed=0.005), ["a", "d"])


class WeeklyTest(Folder):
    def test_collects_notes_of_recent_sessions_only(self):
        for day, text in (("2026-01-01", "old"), ("2026-01-09", "new")):
            lesson = self.dir / f"{day}-ders"
            lesson.mkdir()
            (lesson / "not.md").write_text(text, encoding="utf-8")
        out = notes.read_recent(self.dir, 7, today=notes.date(2026, 1, 10))
        self.assertEqual(out, "## 2026-01-09-ders\nnew")

    def test_main_notes_win_over_other_ai_notes(self):
        (self.dir / "not-claude.md").write_text("claude", encoding="utf-8")
        (self.dir / "not.md").write_text("main", encoding="utf-8")
        self.assertEqual(notes.session_text(self.dir), "main")

    def test_weekly_review_uses_seven_calendar_days_through_today(self):
        for name in ("2026-01-03-old", "2026-01-04-first", "2026-01-10-today",
                     "2026-01-11-future", "2026-01-99-invalid", "misc"):
            session = self.dir / name
            session.mkdir()
            (session / "not.md").write_text(name, encoding="utf-8")
        out = notes.read_recent(self.dir, 7, today=notes.date(2026, 1, 10))
        self.assertEqual(
            [line for line in out.splitlines() if line.startswith("## ")],
            ["## 2026-01-04-first", "## 2026-01-10-today"],
        )


if __name__ == "__main__":
    unittest.main()
