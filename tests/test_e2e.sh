#!/usr/bin/env bash
# Record synthetic speech through a private PipeWire server and check the automatic Whisper transcript.
set -euo pipefail
shopt -s nullglob

if [[ ${1:-} != --private-bus ]]; then
  for tool in dbus-run-session pipewire wireplumber wpctl pw-play ffmpeg; do
    command -v "$tool" >/dev/null || { echo "Missing test dependency: $tool" >&2; exit 1; }
  done
  venv=$(realpath "${1:-$HOME/.claude/skills/ders-kayit/.venv}")
  "$venv/bin/python" -c 'import faster_whisper'
  exec dbus-run-session -- bash "$0" --private-bus "$venv"
fi

repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
pipewire_pid='' wireplumber_pid='' recorder_pid=''

cleanup() {
  local status=$?
  if [[ -n $recorder_pid ]]; then
    kill -INT -- "-$recorder_pid" 2>/dev/null || true
    wait "$recorder_pid" 2>/dev/null || true
  fi
  if [[ -n $wireplumber_pid ]]; then
    kill "$wireplumber_pid" 2>/dev/null || true
    wait "$wireplumber_pid" 2>/dev/null || true
  fi
  if [[ -n $pipewire_pid ]]; then
    kill "$pipewire_pid" 2>/dev/null || true
    wait "$pipewire_pid" 2>/dev/null || true
  fi
  if [[ $status != 0 ]]; then
    local log
    for log in "$tmp"/*.log "$tmp"/recordings/*/*.log; do
      echo "--- $(basename "$log") ---" >&2
      tail -n 40 "$log" >&2
    done
  fi
  rm -rf "$tmp"
}
trap cleanup EXIT

export XDG_RUNTIME_DIR="$tmp/runtime" PIPEWIRE_RUNTIME_DIR="$tmp/runtime" PIPEWIRE_REMOTE=pipewire-0
export XDG_CONFIG_HOME="$tmp/config" XDG_STATE_HOME="$tmp/state"
export DERS_KAYIT_ROOT="$tmp/recordings" CUDA_VISIBLE_DEVICES=-1
mkdir -m 700 "$XDG_RUNTIME_DIR"
mkdir -p "$XDG_CONFIG_HOME/pipewire/pipewire.conf.d" "$tmp/skill/scripts" "$tmp/bin"
cp "$repo"/skills/ders-kayit/scripts/{kaydet.sh,bitir.sh,dok.py} "$tmp/skill/scripts/"
ln -s "$2" "$tmp/skill/.venv"

# Hosted runners lack a logind session. Bypass sleep inhibition only.
cat > "$tmp/bin/systemd-inhibit" <<'SH'
#!/bin/sh
shift 2
exec "$@"
SH
chmod +x "$tmp/bin/systemd-inhibit"
export PATH="$tmp/bin:$PATH"

cat > "$XDG_CONFIG_HOME/pipewire/pipewire.conf.d/e2e.conf" <<'CONF'
context.objects = [
    { factory = adapter
      args = {
          factory.name = support.null-audio-sink
          node.name = not_skills_test_sink
          media.class = Audio/Sink
          priority.session = 20000
          audio.position = [ FL FR ]
      }
    }
]
CONF

wait_for() {
  local seconds=$1 description=$2
  shift 2
  local deadline=$((SECONDS + seconds))
  until "$@"; do
    if (( SECONDS >= deadline )); then
      echo "Timed out: $description" >&2
      return 1
    fi
    sleep 0.2
  done
}

test_sink_ready() {
  wpctl inspect @DEFAULT_AUDIO_SINK@ 2>/dev/null | grep -F 'node.name = "not_skills_test_sink"' >/dev/null
}

audio_ready() {
  local wavs=("$DERS_KAYIT_ROOT"/*/kayit-*.wav)
  [[ ${#wavs[@]} == 1 ]] && [[ $(stat -c %s "${wavs[0]}") -gt 32000 ]]
}

transcript_ready() {
  local logs=("$DERS_KAYIT_ROOT"/*/dokum-*.log)
  local markers=("$DERS_KAYIT_ROOT"/*/.dokuluyor-*)
  local transcripts=("$DERS_KAYIT_ROOT"/*/kayit-*.dokum.txt)
  if (( ${#logs[@]} > 0 && ${#markers[@]} == 0 && ${#transcripts[@]} == 0 )); then
    echo "Automatic transcription ended without an output file." >&2
    exit 1
  fi
  (( ${#transcripts[@]} == 1 ))
}

ffmpeg -v error -f lavfi \
  -i 'flite=text=The blue bicycle is parked beside the library. The blue bicycle is parked beside the library.:voice=slt' \
  -af apad=pad_dur=1 -ar 16000 "$tmp/speech.wav"
pipewire >"$tmp/pipewire.log" 2>&1 &
pipewire_pid=$!
wait_for 10 "private PipeWire socket" test -S "$XDG_RUNTIME_DIR/pipewire-0"
wireplumber >"$tmp/wireplumber.log" 2>&1 &
wireplumber_pid=$!
wait_for 15 "private test sink" test_sink_ready

env --default-signal=INT setsid "$tmp/skill/scripts/kaydet.sh" e2e --ekransiz --dil en \
  >"$tmp/recording.log" 2>&1 &
recorder_pid=$!
wait_for 15 "system audio recording" audio_ready
timeout 20 pw-play --target not_skills_test_sink "$tmp/speech.wav"
kill -INT -- "-$recorder_pid"
if wait "$recorder_pid"; then
  :
else
  status=$?
  [[ $status == 130 ]] || exit "$status"
fi
recorder_pid=

wait_for 480 "automatic Whisper transcript" transcript_ready
transcripts=("$DERS_KAYIT_ROOT"/*/kayit-*.dokum.txt)
if ! grep -Ei '^\[[0-9]{2}:[0-9]{2}:[0-9]{2}\].*\bblue bicycle\b.*\blibrary\b' "${transcripts[0]}"; then
  echo "Missing expected words and timestamp. Transcript:" >&2
  cat "${transcripts[0]}" >&2
  exit 1
fi
echo "ok: real PipeWire recording and automatic Whisper transcript"
