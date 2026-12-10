#!/usr/bin/env bash
# Shows what works on this computer and what is missing. Records nothing.
here=$(dirname "$(readlink -f "$0")")
failed=0

check() { # check <label> <required|optional> <command...>
  local label=$1 level=$2
  shift 2
  if "$@" >/dev/null 2>&1; then
    echo "  tamam   $label"
  elif [ "$level" = required ]; then
    echo "  EKSIK   $label"
    failed=1
  else
    echo "  yok     $label (istege bagli)"
  fi
}

# shellcheck disable=SC2329 # called through check()
has_chrome() { command -v google-chrome || command -v chromium || command -v chromium-browser; }

echo "Kayit"
check "ses kaydi (pw-record)" required command -v pw-record
check "uyku engelleme (systemd-inhibit)" required command -v systemd-inhibit
check "tek kayit kilidi (flock)" required command -v flock
check "ffmpeg" required command -v ffmpeg
check "ekran goruntusu (X11 ya da Wayland + grim/spectacle/gnome-screenshot)" optional "$here/ekran-yakala.sh" --var
check "aktif pencere (xprop, --pencere)" optional command -v xprop
check "bildirim (notify-send)" optional command -v notify-send
echo "Yaziya dokme"
check "python ortami (install.sh)" required test -x "$here/../.venv/bin/python"
check "faster-whisper" required "$here/../.venv/bin/python" -c "import faster_whisper"
check "NVIDIA ekran karti" optional nvidia-smi
echo "Defter PDF"
check "chrome veya chromium" optional has_chrome
check "pdfinfo (poppler-utils)" optional command -v pdfinfo
exit "$failed"
