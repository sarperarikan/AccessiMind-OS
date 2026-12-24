#!/bin/bash
set -eu
cd "$(dirname "$0")"
test "$(id -u)" != 0
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
for lang in tr_TR.UTF-8 en_US.UTF-8; do
    export HOME="$work/$lang"
    export XDG_RUNTIME_DIR="$HOME" XDG_DATA_HOME="$HOME/.local/share"
    export XDG_CURRENT_DESKTOP=MATE LANG="$lang" LC_ALL="$lang" LANGUAGE="${lang%%_*}"
    export XDG_CONFIG_HOME="$HOME/.config" XDG_CACHE_HOME="$HOME/.cache"
    mkdir -m700 "$HOME"
    mkdir -p "$HOME/Desktop" "$XDG_DATA_HOME/caja-python/extensions" "$XDG_DATA_HOME/applications" "$HOME/.config/menus/mate-applications-merged"
    cp accessimind_computer.py "$XDG_DATA_HOME/caja-python/extensions/"
    cp taskbar.menu "$HOME/.config/menus/mate-applications-merged/accessimind-tools.menu"
    install -m755 accessimind-computer "$HOME/accessimind-computer"
    sed "s|Exec=/usr/local/bin|Exec=$HOME|" computer.desktop > "$XDG_DATA_HOME/applications/accessimind-computer.desktop"
    timeout 50 xvfb-run -a -s "-screen 0 1600x900x24" dbus-run-session -- python3 test_computer.py
done
