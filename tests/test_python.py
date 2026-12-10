"""Tests for the pure parts of the scripts (no model, audio or network needed)."""
import importlib.util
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


class FakeModel:
    def __init__(self, tracks):
        self.tracks = tracks

    def transcribe(self, path, **_):
        rows = self.tracks[Path(path).name]
        return [SimpleNamespace(start=t, text=f" {text} ") for t, text in rows], None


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


if __name__ == "__main__":
    unittest.main()
