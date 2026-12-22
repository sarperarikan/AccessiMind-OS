#!/bin/bash
set -eu
root=$(realpath -e "$1")
test "$root" != /
cd "$(dirname "$0")"
test -x "$root/usr/bin/aplay"
test -x "$root/usr/bin/espeak-ng"
install -Dm755 boot-speech.py "$root/usr/lib/accessimind-desktop/boot-speech"
unit=accessimind-boot-speech.service
dir="$root/etc/systemd/system"
install -Dm644 "$unit" "$dir/$unit"
mkdir -p "$dir/graphical.target.wants"
ln -sfn "../$unit" "$dir/graphical.target.wants/$unit"
