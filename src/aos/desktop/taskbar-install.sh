#!/bin/bash
set -eu
root=$(realpath -e "$1")
cd "$(dirname "$0")"
dir="$root/usr/lib/accessimind-desktop"
install -d "$dir"
install -Dm755 accessimind-computer "$root/usr/local/bin/accessimind-computer"
install -Dm644 computer.desktop "$root/usr/share/applications/accessimind-computer.desktop"
install -Dm644 accessimind_computer.py "$root/usr/share/caja-python/extensions/accessimind_computer.py"
install -m755 accessimind-taskbar accessimind-quick "$dir/"
install -m644 shellkeys.py shelllayout.py shelltray.py notification_service.py notifications.py flightmode.py "$dir/"
install -Dm644 notifications.service "$root/usr/local/share/dbus-1/services/org.freedesktop.Notifications.service"
install -Dm644 taskbar.desktop "$root/etc/xdg/autostart/accessimind-taskbar.desktop"
install -Dm644 settings.desktop "$root/usr/share/applications/accessimind-settings.desktop"
install -Dm644 taskbar.menu "$root/etc/xdg/menus/mate-applications-merged/accessimind-tools.menu"
for page in wifi bluetooth sound; do
    install -Dm644 "quick-$page.desktop" "$root/usr/share/applications/accessimind-quick-$page.desktop"
done
install -Dm644 Taskbar.md "$root/usr/share/doc/accessimind-os/Taskbar.md"
