"""Tests for the pure parts of the scripts (no model, audio or network needed)."""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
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
link = load("indir")
live = load("canli")
crop, export = load("kirp"), load("pdf")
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


class SpeakerTest(Folder):
    def test_speakers_are_numbered_in_order_of_appearance(self):
        segments = [
            {"start": 0, "text": " hi ", "speaker": "SPEAKER_03"},
            {"start": 4, "text": "yo", "speaker": "SPEAKER_00"},
            {"start": 6, "text": " ", "speaker": "SPEAKER_00"},
            {"start": 9, "text": "again", "speaker": "SPEAKER_03"},
            {"start": 12, "text": "who"},
        ]
        self.assertEqual(
            dok.speaker_lines(segments),
            [(0, "K1", "hi"), (4, "K2", "yo"), (9, "K1", "again"), (12, "K?", "who")],
        )

    def test_speaker_lines_after_the_audio_ends_are_dropped(self):
        segments = [{"start": 2, "text": "real", "speaker": "A"}, {"start": 40, "text": "invented", "speaker": "A"}]
        self.assertEqual(dok.speaker_lines(segments, duration=36), [(2, "K1", "real")])

    def test_meeting_keeps_microphone_and_labels_the_others(self):
        others = self.write("kayit-1.wav")
        mine = self.write("mikrofon-1.wav")
        model = FakeModel({mine.name: [(5, "hi")]})
        speakers = [(0, "K1", "hello"), (70, "K2", "bye")]
        out = dok.transcribe(model, others, "en", speakers)
        self.assertEqual(
            out.read_text(encoding="utf-8").splitlines(),
            ["[00:00:00] KARSI K1: hello", "[00:00:05] BEN: hi", "[00:01:10] KARSI K2: bye"],
        )

    def test_single_recording_gets_speaker_labels(self):
        audio = self.write("kayit-1.wav")
        out = dok.transcribe(FakeModel({}), audio, "tr", [(3, "K1", "merhaba")])
        self.assertEqual(out.read_text(encoding="utf-8"), "[00:00:03] K1: merhaba\n")

    def test_missing_whisperx_falls_back_to_plain_transcript(self):
        audio = self.write("kayit-1.wav")
        old_path = os.environ["PATH"]
        os.environ["PATH"] = str(self.dir)
        try:
            with unittest.mock.patch("sys.stderr"):
                self.assertIsNone(dok.diarize(audio, "tr", "small"))
        finally:
            os.environ["PATH"] = old_path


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

    def test_own_notes_are_read_from_text_files_only(self):
        self.assertEqual(notes.own_notes(self.dir), "")
        self.write("benim-notum.md", "sinavda cikacak\n")
        self.write("benim-notum-2.jpg", "x")
        self.assertEqual(notes.own_notes(self.dir), "\n## KULLANICI NOTLARI (benim-notum.md)\nsinavda cikacak\n\n")

    def test_long_own_notes_keep_their_header_in_every_piece(self):
        self.write("benim-notum.TXT", "bir\n" * 30)
        pieces = notes.split_material("[00:00:01] a\n" + notes.own_notes(self.dir), 60)
        self.assertEqual(pieces[0], "[00:00:01] a\n")
        self.assertTrue(all(p.startswith(notes.OWN_HEADER) for p in pieces[1:]))
        self.assertEqual(sum(p.count("bir\n") for p in pieces), 30)

    def test_own_notes_in_another_encoding_name_the_file(self):
        (self.dir / "benim-notum.txt").write_bytes("şğ".encode("cp1254"))
        with self.assertRaisesRegex(SystemExit, "benim-notum.txt"):
            notes.own_notes(self.dir)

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


class LinkTest(unittest.TestCase):
    def test_captions_in_the_spoken_language_hand_written_first(self):
        auto = {"tr": [], "en": [], "en-orig": []}
        info = {"language": "en", "subtitles": {"tr": [], "en-GB": []}, "automatic_captions": auto}
        self.assertEqual(link.pick_captions(info), ("en-GB", "--write-subs"))
        info["subtitles"] = {"tr": []}
        self.assertEqual(link.pick_captions(info), ("en-orig", "--write-auto-subs"))
        self.assertIsNone(link.pick_captions({"language": "en", "automatic_captions": {"tr": []}}))
        unknown = {"subtitles": {"de": [], "en": []}}
        self.assertIsNone(link.pick_captions(unknown))
        self.assertEqual(link.pick_captions(unknown, "en"), ("en", "--write-subs"))

    def test_captions_become_transcript_lines(self):
        captions = {"events": [{"tStartMs": 0}, {"tStartMs": 3723000, "segs": [{"utf8": "bir\n"}, {"utf8": "iki"}]},
                               {"tStartMs": 3724000, "segs": [{"utf8": "\n"}]}]}
        self.assertEqual(link.transcript_of(captions), "[01:02:03] bir iki\n")

    def test_session_name_cannot_leave_the_root(self):
        name = link.session_name({"title": "../../Ders 1: giriş?", "id": "a/../b"}, "2026-01-01")
        self.assertEqual(name, "2026-01-01-Ders-1-giriş-ab")


class ExportTest(Folder):
    def test_list_under_a_paragraph_gets_a_blank_line(self):
        self.assertEqual(export.fix_lists("Ozet:\n- a\n- b\n"), "Ozet:\n\n- a\n- b\n")
        self.assertEqual(export.fix_lists("- a\n- b\n1. c\n"), "- a\n- b\n1. c\n")

    def test_code_blocks_stay_and_nested_items_indent(self):
        code = "```yaml\nfruits:\n- apple\n  - red\n```\n"
        self.assertEqual(export.fix_lists(code), code)
        self.assertEqual(export.fix_lists("- a\n  - b\n"), "- a\n    - b\n")

    @unittest.skipUnless(importlib.util.find_spec("markdown"), "markdown required")
    def test_tags_in_a_note_are_shown_not_run(self):
        self.assertIn("&lt;textarea&gt;", export.to_html("Bkz <textarea> etiketi\n\n<script>x</script>\n").split("</p>")[0])
        self.assertNotIn("<script>", export.to_html("<script>x</script>\n"))

    def test_frames_outside_kareler_keep_their_session(self):
        self.assertEqual(crop.session_of(Path("/s/kareler-1/elenen/kare-1.jpg")), Path("/s"))
        self.assertEqual(crop.session_of(Path("/s/ekran-1.jpg")), Path("/s"))
        self.assertEqual(crop.relink('![](./ekran-1.jpg "t")', Path("/s/ekran-1.jpg")), '![](slaytlar/ekran-1.jpg "t")')
        self.assertFalse(crop.fits("200:100:500:500", 320, 240))

    def test_parts_of_a_session_do_not_collide(self):
        self.assertEqual(crop.crop_name(Path("/s/kareler/kare-1.jpg")), "kare-1.jpg")
        self.assertEqual(crop.crop_name(Path("/s/kareler-101010/kare-1.jpg")), "101010-kare-1.jpg")

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required")
    def test_crop_writes_the_slide_and_repoints_the_note(self):
        frame = self.dir / "kareler" / "kare-00001.jpg"
        frame.parent.mkdir()
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=blue:size=320x240",
                        "-frames:v", "1", frame], check=True)
        note = self.dir / "not.md"
        note.write_text("![a](kareler/kare-00001.jpg)\n", encoding="utf-8")
        subprocess.run([sys.executable, SCRIPTS / "kirp.py", "101:81:10:10", frame], check=True, capture_output=True)
        self.assertEqual(note.read_text(encoding="utf-8"), "![a](slaytlar/kare-00001.jpg)\n")
        self.assertTrue((self.dir / "slaytlar" / "kare-00001.jpg").is_file())
        self.assertTrue(frame.is_file())


class LiveTest(unittest.TestCase):
    def test_finds_only_a_running_recording(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertIsNone(live.active(root))
            recorder = subprocess.Popen(["bash", "-c", "sleep 30; :", "kaydet.sh"])
            try:
                (root / ".aktif").write_text(f"/x/2026-veri yapilari\n101010\n0\n{recorder.pid}\n")
                self.assertEqual(live.active(root), (Path("/x/2026-veri yapilari"), "101010"))
            finally:
                recorder.kill()
                recorder.wait()
            self.assertIsNone(live.active(root))

    def test_marks_move_to_the_piece_clock(self):
        self.assertEqual(live.shift_marks("5\teski\n70\tonemli\n200\tsonra\n", 60, 100), "10\tonemli\n")

    def test_holds_back_the_last_line(self):
        lines, resume = live.take("[00:00:05] bir\n[00:01:00] yarim\n", 3600, 3700)
        self.assertEqual((lines, resume), (["[01:00:05] bir"], 3660))

    def test_single_or_no_line_moves_to_the_end(self):
        self.assertEqual(live.take("[00:00:00] tek\n", 10, 40), (["[00:00:10] tek"], 40))
        self.assertEqual(live.take("", 10, 40), ([], 40))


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

    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required")
    def test_area_ignores_changes_outside_it(self):
        paths = [self.dir / "a.jpg", self.dir / "b.jpg"]
        for path, box in zip(paths, ("black", "white"), strict=True):
            subprocess.run(
                ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=blue:size=320x240",
                 "-vf", f"drawbox=x=0:y=0:w=100:h=100:color={box}:t=fill", "-frames:v", "1", path],
                check=True,
            )
        whole, area = (
            frames.similar(*(frames.thumbnail(p, crop) for p in paths), 0.005)
            for crop in (None, "200:240:120:0")
        )
        self.assertEqual((whole, area), (False, True))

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


class EchoThresholdTest(unittest.TestCase):
    def test_environment_changes_the_thresholds(self):
        text = "aynı uzun cümle burada"
        others = [(10, text)]
        self.assertFalse(dok.is_echo(20, text, others))
        os.environ["DERS_KAYIT_YANKI_SN"] = "15"
        self.addCleanup(os.environ.pop, "DERS_KAYIT_YANKI_SN")
        self.assertTrue(dok.is_echo(20, text, others))


class OllamaMergeTest(unittest.TestCase):
    def run_ollama(self, prompt, transcript_chars, replies):
        calls = []

        def fake(_model, text):
            calls.append(text)
            return replies.pop(0)

        original, notes.ollama_generate = notes.ollama_generate, fake
        self.addCleanup(setattr, notes, "ollama_generate", original)
        transcript = "\n".join("[00:00:00] " + "x" * 99 for _ in range(transcript_chars // 100))
        return notes.ask_ollama(prompt, transcript, "m"), calls

    def test_notes_of_several_chunks_are_merged_by_a_second_pass(self):
        prompt = notes.build_prompt("ders", "tr")
        answer, calls = self.run_ollama(prompt, 30000, ["a", "b", "c", "merged"])
        self.assertEqual(answer, "merged")
        self.assertTrue(calls[-1].startswith(notes.MERGE_PROMPT))
        self.assertIn("a\n\n---\n\nb\n\n---\n\nc", calls[-1])

    def test_flashcards_are_only_joined(self):
        prompt = notes.build_prompt("kart", "tr")
        answer, calls = self.run_ollama(prompt, 30000, ["q1;a1", "q2;a2", "q3;a3"])
        self.assertEqual(len(calls), 3)
        self.assertEqual(answer, "q1;a1\n\n---\n\nq2;a2\n\n---\n\nq3;a3")

    def test_short_transcript_needs_no_merge(self):
        answer, calls = self.run_ollama(notes.build_prompt("ders", "tr"), 1000, ["only"])
        self.assertEqual((answer, len(calls)), ("only", 1))


class CpuRetryTest(Folder):
    def test_retry_skips_files_that_are_already_done(self):
        first, second = self.write("kayit-1.wav"), self.write("kayit-2.wav")
        loaded, transcribed = [], []
        original = dok.load_model, dok.transcribe
        dok.load_model = lambda name, device, compute: loaded.append((name, device)) or "model"
        dok.transcribe = lambda model, path, language, speakers=None: transcribed.append(path) or path
        self.addCleanup(lambda: (setattr(dok, "load_model", original[0]), setattr(dok, "transcribe", original[1])))
        done = {first}
        dok.transcribe_all([first, second], "tr", "cpu", "int8", "small", done)
        self.assertEqual(loaded, [("small", "cpu")])
        self.assertEqual(transcribed, [second])
        self.assertEqual(done, {first, second})


class NotebookBuildTest(unittest.TestCase):
    def test_code_is_highlighted_and_placeholders_never_leak(self):
        spec = importlib.util.spec_from_file_location(
            "build_script", SCRIPTS.parent.parent / "ders-defteri/scripts/build.py"
        )
        source = Path(spec.origin).read_text(encoding="utf-8").split("parts = sorted", 1)[0]
        namespace = {}
        sys_argv, sys.argv = sys.argv, ["build.py", "python"]
        try:
            exec(compile(source, "build.py", "exec"), namespace)  # noqa: S102
        finally:
            sys.argv = sys_argv
        out = namespace["hl"]('def f(x):\n    return "a<b" + 12  # not', "Ornek")
        self.assertIn('<span class="k">def</span>', out)
        self.assertIn('<span class="t">"a&lt;b"</span>', out)
        self.assertIn('<span class="n">12</span>', out)
        self.assertIn('<span class="c"># not</span>', out)
        self.assertNotIn("\x00", out)


if __name__ == "__main__":
    unittest.main()
