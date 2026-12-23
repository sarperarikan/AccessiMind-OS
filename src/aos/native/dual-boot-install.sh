#!/bin/bash
set -eu
src=$(cd "$(dirname "$0")" && pwd)
root=$(realpath -e "$1")
test "$root" != /
test -f "$root/etc/calamares/settings.conf"
dest="$root/usr/lib/accessimind-desktop"
install -Dm755 "$src/dual-boot.py" "$dest/dual-boot"
install -Dm644 "$src/voice-audio.py" "$dest/voice_audio.py"
install -Dm644 "$src/voice-menu.py" "$dest/voice_keys.py"
units="$root/etc/systemd/system"
install -Dm644 "$src/dual-boot.service" "$units/accessimind-dual-boot.service"
mkdir -p "$units/graphical.target.wants"
ln -sfn ../accessimind-dual-boot.service "$units/graphical.target.wants/accessimind-dual-boot.service"
if ! test -e "$root/etc/accessimind-dual-boot.conf"; then
    printf 'enabled=yes\nlanguage=auto\ndefault=linux\ntimeout=30\n' > "$root/etc/accessimind-dual-boot.conf"
fi
