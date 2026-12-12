#!/usr/bin/env bash
# Installs the skills into ~/.claude/skills (run it again to update).
# Usage: install.sh [--kaldir]      NO_GPU=1 skips the CUDA libraries, FORCE=1 installs despite missing tools.
set -euo pipefail
here=$(dirname "$(readlink -f "$0")")
target="$HOME/.claude/skills"

check_tools() {
  local tool missing=0
  for tool in python3 ffmpeg pw-record systemd-inhibit flock curl; do
    command -v "$tool" >/dev/null || { echo "eksik: $tool"; missing=1; }
  done
  python3 -c "import ensurepip, venv" 2>/dev/null || { echo "eksik: python3-venv"; missing=1; }
  command -v yt-dlp >/dev/null || echo "eksik: yt-dlp, video baglantisindan not alinamaz"
  command -v xprop >/dev/null || echo "eksik: xprop (x11-utils), --pencere calismaz"
  command -v pdfinfo >/dev/null || echo "eksik: pdfinfo (poppler-utils), defter PDF'i denetlenemez"
  command -v google-chrome >/dev/null || command -v chromium >/dev/null ||
    command -v chromium-browser >/dev/null || echo "eksik: google-chrome veya chromium, defter PDF'i uretilemez"
  [ "$missing" = 0 ] && return 0
  echo "Eksik araclar ilgili ozellikleri calismaz hale getirir (README: Gereksinimler)."
  [ -n "${FORCE:-}" ] || { echo "Yine de kurmak icin: FORCE=1 ./install.sh" >&2; exit 1; }
}

uninstall() {
  local skill
  for skill in ders-kayit ders-defteri toplanti-notu; do
    rm -rf "${target:?}/$skill"
    # remove only the links this script made
    for link in "${CLAUDE_CONFIG_DIR:-/nonexistent}/skills/$skill" "$HOME/.agents/skills/$skill"; do
      [ ! -L "$link" ] || [ "$(readlink -f "$link")" != "$(readlink -m "$target/$skill")" ] || rm -f "$link"
    done
  done
  echo "Kaldirildi: $target (kayitlar ${DERS_KAYIT_ROOT:-$HOME/dersler} icinde kaldi)."
}

copy_skill() {
  mkdir -p "$target/$1"
  cp -R "$here/skills/$1/." "$target/$1/"
  # Claude Code reads skills from CLAUDE_CONFIG_DIR when it is set
  if [ -n "${CLAUDE_CONFIG_DIR:-}" ] && [ "$CLAUDE_CONFIG_DIR" != "$HOME/.claude" ]; then
    mkdir -p "$CLAUDE_CONFIG_DIR/skills"
    ln -sfn "$target/$1" "$CLAUDE_CONFIG_DIR/skills/$1"
  fi
  # ~/.agents/skills is the shared skill folder of Codex, Gemini CLI and others
  if [ -d "$HOME/.agents" ] || command -v codex >/dev/null || command -v gemini >/dev/null; then
    mkdir -p "$HOME/.agents/skills"
    [ -e "$HOME/.agents/skills/$1" ] && [ ! -L "$HOME/.agents/skills/$1" ] ||
      ln -sfn "$target/$1" "$HOME/.agents/skills/$1"
  fi
}

install_python_libs() {
  local dir="$target/ders-kayit"
  python3 -m venv "$dir/.venv"
  # hash-checked versions first; another Python version may need the looser list
  "$dir/.venv/bin/pip" install -q --require-hashes -r "$dir/requirements.lock" ||
    "$dir/.venv/bin/pip" install -q -r "$dir/requirements.txt"
  if [ -z "${NO_GPU:-}" ] && command -v nvidia-smi >/dev/null; then
    "$dir/.venv/bin/pip" install -q -r "$dir/requirements-gpu.txt"
  fi
}

if [ "${1:-}" = "--kaldir" ]; then
  uninstall
  exit 0
fi
check_tools
copy_skill ders-kayit
copy_skill ders-defteri
copy_skill toplanti-notu
install_python_libs
echo "Kuruldu: $target. Claude Code'u yeniden baslat ve \"dersi kaydet\" de."
