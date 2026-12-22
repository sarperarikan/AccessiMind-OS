#!/bin/bash
# Update a private copy of the 1.0 staging trees after installing office/packages.
set -euo pipefail
src=$(cd "$(dirname "$0")/.." && pwd)
project=$(dirname "$src")
R=$(realpath -e "$1")
test "$R" != /
test -f "$1.office"
test -s Sources
test -e "$R/etc/accessimind-release"
bash "$src/office/setup.sh" "$R"
sed -i 's/1\.0"/1.1"/g' "$R/etc/os-release"
echo 'AccessiMind OS 1.1' >"$R/etc/issue"
doc=$R/usr/share/doc/accessimind-os
chroot "$R" dpkg-query -W -f='${binary:Package}\t${Version}\t${source:Package}\t${source:Version}\n' >"$doc/packages.tsv"
python3 "$src/sources.py" "$doc" "$PWD/Sources"
if test "$1" = root; then
  dest="$project/Release-1.1/AccessiMind OS"
  mkdir -p "$dest/Legal"
  cp "$doc"/{copying.txt,PROVENANCE.txt,NOTICE.txt,paths,packages.tsv,debian-sources.tsv,Office.md} "$dest/Legal/"
  install -Dm644 "$src/common/AccessiMind-OS.txt" "$R/home/reader/Desktop/AccessiMind-OS.txt"
  chroot "$R" chown reader:reader /home/reader/Desktop/AccessiMind-OS.txt
fi
if test -f "$R/etc/resolv.conf";then unlink "$R/etc/resolv.conf";fi
find "$R/var/log" -type f -exec truncate -s 0 {} +
touch "$1.localized"
