#!/bin/bash
set -euo pipefail
# Run inside a private mount namespace against a disposable build overlay.
src=$(cd "$(dirname "$0")" && pwd)
base=$(realpath -e "$1")
test "$base" != /
test -f "$base/etc/accessimind-release"
test -d "$base/var/lib/apt/lists"
tmp=$(mktemp -d /var/tmp/aos-store-test.XXXXXXXX)
mkdir "$tmp"/{upper,work,tree}
r=$tmp/tree
mount -t overlay overlay -o lowerdir="$base",upperdir="$tmp/upper",workdir="$tmp/work" "$r"
trap 'umount "$r"' EXIT
test "$(findmnt -no FSTYPE "$r")" = overlay
test ! -e "$r/usr/bin/mate-calc"
test ! -L "$r/etc/resolv.conf"
cp -L /etc/resolv.conf "$r/etc/resolv.conf"
bash "$src/setup.sh" "$r"
helper=/usr/lib/accessimind-store/store_backend.py
chroot "$r" "$helper" install mate-calc
test -x "$r/usr/bin/mate-calc"
chroot "$r" dpkg-query -W mate-calc
chroot "$r" "$helper" remove mate-calc
test ! -e "$r/usr/bin/mate-calc"
test ! -e "$base/usr/bin/mate-calc"
source "$src/fixture-test.sh"
chroot "$r" dpkg --audit
echo 'Isolated store install and removal passed'
