#!/bin/bash
# Read-only verification of an assembled Debian live root, before compression.
set -euo pipefail
root=$(realpath -e "$1")
test "$root" != /
v=$(ls "$root/usr/lib/modules/" |sort -V |tail -1)
test -s "$root/boot/vmlinuz-$v"
chroot "$root" apt-get check
test -z "$(chroot "$root" dpkg --audit)"
test -x "$root/usr/lib/accessimind-desktop/accessimind-taskbar"
for module in shellkeys shelltray notification_service notifications flightmode; do
    test -s "$root/usr/lib/accessimind-desktop/$module.py"
done
for entry in etc/xdg/autostart/accessimind-taskbar.desktop usr/local/share/dbus-1/services/org.freedesktop.Notifications.service; do
    grep -qx 'Exec=/usr/lib/accessimind-desktop/accessimind-taskbar' "$root/$entry"
done
chroot "$root" /bin/sh -c 'command -v rfkill && command -v pkexec && command -v xdotool'
for f in accessimind-hardware mate-control-center nm-connection-editor blueman-manager accessimind-install accessimind-disks gnome-disks udisksctl; do
    test -x "$root/usr/bin/$f"
done
for f in accessimind-settings accessimind-hardware matecc; do
    test -s "$root/usr/share/applications/$f.desktop"
done
for package in $(cat "$(dirname "$0")/../native-packages"); do
    if ! chroot "$root" dpkg-query -W -f='${db:Status-Status}\n' "$package" | grep -qx installed; then
        echo "Missing package $package" >&2
        exit 1
    fi
done
entries=$(chroot "$root" lsinitramfs "/boot/initrd.img-$v")
for pattern in '^scripts/live$' '/GenuineIntel.bin$' '/AuthenticAMD.bin$' '/nvme\.ko' '/ahci\.ko' '/usb-storage\.ko' '/vmd\.ko'; do
    grep -qE "$pattern" <<<"$entries" || { echo "Missing initrd entry $pattern";exit 1; }
done
echo "Hardware image checks passed for $v"
