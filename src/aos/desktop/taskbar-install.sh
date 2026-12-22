#!/bin/bash
set -eu
root=$(realpath -e "$1")
cd "$(dirname "$0")"
dir="$root/usr/lib/accessimind-desktop"
install -d "$dir"
install -m755 accessimind-taskbar accessimind-quick "$dir/"
install -m644 shellkeys.py shelllayout.py shelltray.py "$dir/"
install -Dm644 taskbar.desktop "$root/etc/xdg/autostart/accessimind-taskbar.desktop"
install -Dm644 settings.desktop "$root/usr/share/applications/accessimind-settings.desktop"
install -Dm644 taskbar.menu "$root/etc/xdg/menus/mate-applications-merged/accessimind-tools.menu"
for page in wifi bluetooth sound; do
    install -Dm644 "quick-$page.desktop" "$root/usr/share/applications/accessimind-quick-$page.desktop"
done
install -Dm644 Taskbar.md "$root/usr/share/doc/accessimind-os/Taskbar.md"
