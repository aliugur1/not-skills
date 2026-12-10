#!/usr/bin/env bash
# Adds (or removes) two GNOME keyboard shortcuts. Other shortcuts are left as they are.
# Usage: kisayol.sh [--kaldir]
set -euo pipefail
here=$(dirname "$(readlink -f "$0")")
schema=org.gnome.settings-daemon.plugins.media-keys
base=/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings

# prints the current shortcut list with our two entries added or removed
updated_list() {
  python3 -c '
import ast, sys
current, mode, ours = sys.argv[1], sys.argv[2], sys.argv[3:]
paths = [p for p in ast.literal_eval(current.removeprefix("@as ")) if p not in ours]
print(paths + ours if mode == "add" else paths)
' "$(gsettings get $schema custom-keybindings)" "$1" "$base/ders-ac-kapat/" "$base/ders-isaretle/"
}

bind() { # bind <id> <name> <keys> <command>
  local target="$schema.custom-keybinding:$base/$1/"
  gsettings set "$target" name "$2"
  gsettings set "$target" binding "$3"
  gsettings set "$target" command "$4"
}

if [ "${1:-}" = --kaldir ]; then
  gsettings set $schema custom-keybindings "$(updated_list remove)"
  echo "Kisayollar kaldirildi."
  exit
fi
bind ders-ac-kapat "Ders kaydi ac/kapat" "<Super><Shift>k" "$here/ac-kapat.sh ders --pencere"
bind ders-isaretle "Ders kaydinda isaretle" "<Super><Shift>i" "$here/isaretle.sh"
gsettings set $schema custom-keybindings "$(updated_list add)"
echo "Super+Shift+K: kaydi baslat / durdur"
echo "Super+Shift+I: o ani isaretle"
