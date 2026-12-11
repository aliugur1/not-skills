#!/usr/bin/env bash
# Records what the speakers play until Ctrl+C.
# Usage: kaydet.sh <name> [--ekransiz | --pencere] [--mikrofon] [--dil auto] [--dokme] [--sure DK]
#   --ekransiz  do not save the screen (it is saved on change by default)
#   --pencere   save only the window that is active now, not the whole screen (or --pencere=ID)
#   --mikrofon  also record your own voice, for meetings (use headphones)
#   --dil       language spoken (default: detected), for the transcript written after you stop
#   --dokme     do not transcribe automatically
#   --sure      stop by itself after this many minutes
set -euo pipefail
here=$(dirname "$(readlink -f "$0")")
name=ders
# a leading option is not a name
if [ $# -gt 0 ] && [[ $1 != -* ]]; then name=$1; shift; fi
screen=1 mic=0 auto=1 lang=auto source=ekran limit=
while [ $# -gt 0 ]; do
  case $1 in
    --ekransiz) screen=0 ;;
    --pencere) source=pencere ;;
    --pencere=*) source="pencere:${1#*=}" ;;
    --mikrofon) mic=1 ;;
    --dokme) auto=0 ;;
    --dil) lang=${2:?--dil icin dil kodu gerekli}; shift ;;
    --sure)
      limit=${2:-}
      [[ $limit =~ ^[0-9]+([.][0-9]+)?$ && $limit =~ [1-9] ]] || { echo "--sure icin dakika gerekli (0'dan buyuk)" >&2; exit 2; }
      shift ;;
    *) echo "bilinmeyen secenek: $1" >&2; exit 2 ;;
  esac
  shift
done
root="${DERS_KAYIT_ROOT:-$HOME/dersler}"
mkdir -p "$root"
command -v flock >/dev/null || { echo "flock gerekli (util-linux)." >&2; exit 1; }
# Hold the lock until cleanup finishes. Long-running child processes close fd 9.
exec 9>"$root/.kayit.lock"
if ! flock -n 9; then
  echo "Bir kayit zaten calisiyor." >&2
  exit 1
fi
dir="$root/$(date +%F)-$name"
mkdir -p "$dir"
stamp=$(date +%H%M%S)
out="$dir/kayit-$stamp.wav"

warn_if_silent() {
  # one-second steps, so stopping early never leaves a long sleep behind
  local _
  for _ in {1..45}; do sleep 1; done
  local max
  max=$(ffmpeg -hide_banner -i "$out" -af volumedetect -f null - 2>&1 |
    awk '/max_volume/ {print $(NF-1)}')
  if [ -z "$max" ] || awk -v m="$max" 'BEGIN {exit !(m < -50)}'; then
    local msg="Ders kaydinda ses yok! Sesin acik oldugunu kontrol et."
    echo "UYARI: $msg"
    notify-send -u critical "ders-kayit" "$msg" 2>/dev/null || true
  fi
}

stop_helpers() {
  # TERM, not INT: background jobs of a script ignore INT
  # shellcheck disable=SC2046 # one pid per job, so splitting is wanted
  kill -TERM $(jobs -p) 2>/dev/null || true
  wait 2>/dev/null || true
  rm -f "$state"
  # less than a second of audio is not worth transcribing
  if [ "$auto" = 1 ] && [ -f "$out" ] && [ "$(stat -c %s "$out")" -gt 32000 ]; then
    echo "Dokum arka planda basladi."
    setsid -f "$here/bitir.sh" "$dir" "$stamp" "$lang" >/dev/null 2>&1 9>&-
  fi
}
# isaretle.sh and ac-kapat.sh find the running recording through this file
state="$root/.aktif"
printf '%s\n' "$dir" "$stamp" "$(date +%s)" "$$" > "$state"
trap stop_helpers EXIT
echo "Kayit: $out  (bitirmek icin Ctrl+C)"
warn_if_silent 9>&- &
if [ "$screen" = 1 ] && [ "${XDG_SESSION_TYPE:-}" = wayland ]; then
  if [ "$source" != ekran ]; then
    echo "UYARI: Wayland'da --pencere desteklenmiyor; ekran goruntusu alinmiyor."
    screen=0
  elif ! "$here/ekran-yakala.sh" --var; then
    echo "UYARI: Wayland'da ekran goruntusu icin grim, spectacle veya gnome-screenshot gerekli; yalnizca ses kaydediliyor."
    screen=0
  fi
fi
if [ "$screen" = 1 ] && [ "$source" = ekran ]; then
  echo "UYARI: TUM EKRAN 10 sn'de bir kaydediliyor (bildirim ve sifreler dahil). Yalnizca ders penceresi icin --pencere, kapatmak icin --ekransiz."
fi
if [ "$screen" = 1 ] && [ "$source" = pencere ]; then
  window=$(xprop -root _NET_ACTIVE_WINDOW 2>/dev/null | grep -o '0x[0-9a-f]*' | head -1 || true)
  if [ -z "$window" ] || [ "$window" = 0x0 ]; then
    echo "UYARI: aktif pencere bulunamadi; ekran goruntusu alinmiyor."
    screen=0
  elif [ -n "${WINDOWID:-}" ] && [ "$((window))" = "$WINDOWID" ]; then
    echo "UYARI: aktif pencere bu terminal; ekran goruntusu alinmiyor. Kaydi ders penceresindeyken kisayolla baslat."
    screen=0
  else
    source="pencere:$window"
  fi
fi
# frames are timed against this moment (see kareler.sh)
KAYIT_T0=$(date +%s.%N)
export KAYIT_T0
if [ "$screen" = 1 ]; then
  "$here/kareler.sh" "$source" "$dir/kareler-$stamp" 9>&- &
fi
if [ "$mic" = 1 ]; then
  echo "Mikrofon da kaydediliyor."
  pw-record --rate 16000 --channels 1 "$dir/mikrofon-$stamp.wav" 9>&- &
fi
record=(pw-record -P '{ stream.capture.sink=true }' --rate 16000 --channels 1 "$out")
# --foreground keeps the recorder in this process group, so Ctrl+C and ac-kapat.sh still reach it
[ -z "$limit" ] || record=(timeout --foreground -s INT "${limit}m" "${record[@]}")
status=0
interrupted=
trap 'interrupted=1' INT # pw-record catches Ctrl+C and exits 1, which is not a failure
systemd-inhibit --what=idle:sleep --why="ders kaydi" "${record[@]}" 9>&- || status=$?
if [ -n "$limit" ] && [ "$status" = 124 ]; then # the time limit, not a failure
  echo "Sure doldu ($limit dk), kayit durduruldu."
  notify-send "ders-kayit" "Sure doldu, kayit durduruldu." 2>/dev/null || true
elif [ -n "$interrupted" ]; then
  exit 130
else
  exit "$status"
fi
