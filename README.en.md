# not-skills — record lectures and meetings, transcribe locally, get notes

[Türkçe](README.md)

<img src="docs/tanitim.gif" alt="not-skills walkthrough (Turkish)" width="720">

<img src="docs/ornek-defter.png" alt="Sample study-notebook page" width="420">

Agent skills for [Claude Code](https://claude.com/claude-code) (notes can also be written with Codex, Gemini or a local Ollama model). They record what your computer plays, optionally your screen and microphone, transcribe it **on your own machine** with faster-whisper, and write timestamped notes. No bot joins your call.

**Early version**, Linux only, tested on one machine (longest run: a 277-minute online class). Skill instructions and script messages are in Turkish.

## A day in class

The class will run four and a half hours. The teacher talks fast, the slides keep moving, and you try to listen and write at once. Sooner or later one of the two loses.

Instead you tell Claude Code to **record the class**. The computer's sound is recorded and the screen is captured as it changes. You just listen.

When the teacher says "this matters", you press `Super+Shift+I` and that moment goes to the top of the notes. You drift off for a while and ask **"what has been said so far?"**: without stopping the recording, the new part is transcribed and summed up.

The class ends. Whisper turns the audio into text on your own computer. Claude reads all of it and writes the notes: topic by topic, with the examples, questions and homework, and screenshots cropped to the slide. If the notes are too short, ask for more detail.

Finally Claude asks: **"Shall I delete the audio and the screenshots?"** Nothing is deleted until you say yes.

This is how it went in a real 277-minute class on 12 December 2026 ([numbers](#tried-on-a-real-class)). The first notes were too short and the screenshots showed the browser bar and camera tiles; the "write in detail" and "crop to the slide" rules come from that day.

## Features
- **Lectures and videos:** system audio, screenshots when the picture changes, detailed notes, web research in a separate file, study-notebook PDF
- **Meetings (optional):** Zoom, Microsoft Teams, Google Meet; `--mikrofon` adds your microphone, lines are marked `BEN:` (microphone) and `KARSI:` (system audio). Possible echoes stay in the transcript with an `[OLASI YANKI]` tag. To tell the other speakers apart (optional, about 7 GB more): `uv tool install whisperx`, accept the terms of `pyannote/speaker-diarization-community-1` on Hugging Face, set `HF_TOKEN`, and use `dok.py --konusmaci` or `DERS_KAYIT_KONUSMACI=1`; lines become `KARSI K1:`, `KARSI K2:`…
- **Languages:** `tr en es de ru zh ja` (and `auto` for transcription). `ru`, `zh`, `ja` are not yet tested with real speech

## Shortcuts
`kisayol.sh` adds two GNOME shortcuts (`--kaldir` removes them): **Super+Shift+K** starts and stops a recording, **Super+Shift+I** marks the current moment so the notes list it first.

`kaydet.sh <name> --sure 60` stops by itself after 60 minutes, so an autoplayed next video is not recorded. Without it (the shortcut included) recording runs until you stop it.

## Interim notes during the class
`canli.py` transcribes only the audio added since its last call, without stopping the recording; in Claude Code just ask what has been said so far.

## PDF and slide crops
`kirp.py W:H:X:Y <frames>` crops screenshots to the slide and repoints the notes (you give the box; in Claude Code, Claude picks it by looking at a frame). `pdf.py <session-dir>` turns the notes into A4 PDFs; it needs Chrome or Chromium.

## Your own notes
Put what you wrote yourself in the session folder as `benim-notum.md` (or `.txt`): every point is added to the notes and marked as yours, and disagreements with the transcript are shown both ways. In Claude Code you can also just type it or hand over a photo or PDF (`not.py` reads text files only).

## Notes from a YouTube link
`indir.py <url>` downloads the video (720p at most) into a session folder, uses its captions as the transcript (Whisper if there are none) and keeps the frames that change; in Claude Code just ask for notes from the link. Needs a current `yt-dlp`, plus `deno` or `node` for YouTube. Respect the content's terms and copyright.

## After the recording
Transcription starts by itself, repeated screenshots are set aside (`ayikla.py <frames> --alan W:H:X:Y` compares only the slide), `ara.py <words>` searches every session, `not.py <dir> --tur kart` makes Anki cards and `not.py --son 7` writes a weekly review.

When the notes are ready, Claude asks and only then deletes the screenshots and the audio; the notes, cropped slides and transcript stay.

## Tried on a real class

On 12 December 2026 an online class in Turkish (Zoom in the browser) was recorded from start to end and turned into notes.

| Measure | Value |
|---|---|
| Recording length | 277 minutes (4 h 37 min) |
| Screenshots | 1635 taken (one every 10 s), 730 left after removing repeats, 11 used in the notes |
| Transcript | faster-whisper `large-v3-turbo` on an RTX 4050 Laptop (6 GB); about 8 minutes, 6248 lines |
| Notes | about 6700 words with 11 images cropped to the slide |

**AI tokens** (Claude Code, `claude-sonnet-5-5`; the transcript is made locally and costs no tokens):

| Work | Output | New input | Read from cache |
|---|---|---|---|
| Running the recording and writing the notes | about 71k | about 278k | about 9.6M |
| Developing the skill during the class (separate) | about 11k | about 23k | about 1.2M |

Totals come from the session log. The first row also holds the status questions, the interim note and a first draft that was too short. "Read from cache" is the long conversation being re-read at every step; a fresh session would read far less. Background plugins are not counted.

## Install
```bash
git clone https://github.com/aliugur1/not-skills.git
cd not-skills
./install.sh            # without NVIDIA: NO_GPU=1 ./install.sh; FORCE=1 installs despite missing tools; ./install.sh --kaldir removes it
```
Needs PipeWire, systemd, `flock` (util-linux), ffmpeg, python3, curl; screenshots on X11, or on Wayland with `grim`, `spectacle` or `gnome-screenshot` (tested with a fake tool only, not on a real Wayland desktop; `--pencere` is X11-only and needs `xprop`); `python3-venv` on Debian/Ubuntu; google-chrome and poppler-utils for PDFs.

Check your setup (records nothing): `~/.claude/skills/ders-kayit/scripts/kontrol.sh`

## Without an agent
```bash
cd ~/.claude/skills/ders-kayit/scripts
./kaydet.sh weekly --mikrofon --ekransiz     # Ctrl+C to stop
./dok.py ~/dersler/*weekly/kayit-*.wav --dil en
./not.py ~/dersler/*weekly --tur toplanti --dil en --ai ollama --model <name>
```
Use headphones in meetings. `claude`, `codex` and `gemini` send the transcript to their provider; `ollama` stays local.

## Consent
Get permission before recording anyone, and tell meeting participants. Do not share other people's lecture content. You are responsible for how you use it.

## Contributing
Pull requests welcome; run `python3 -m unittest discover -s tests` and every `tests/test_*.sh` (`kaydet`, `kisayol`, `bitir`, `pencere`, `wayland`, `kareler`) first. Never attach recordings or other people's content to issues or PRs.

Run `bash tests/test_pdf.sh` with Chrome or Chromium and Poppler to check that a sample notebook renders as one page and that its text and code are present.

To test real recording and transcription, start the **test** workflow manually in GitHub Actions or run `bash tests/test_e2e.sh` locally with PipeWire, WirePlumber, `dbus-run-session`, FFmpeg with Flite, and the installed Whisper environment. The test records synthetic speech in a private PipeWire session and checks that Whisper transcribes the expected words. It downloads the model on the first run if needed.

MIT
