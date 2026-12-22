#!/bin/bash
set -euo pipefail
root=$(realpath "${1:?stage root required}")
test "$root" != /
cd "$(dirname "$0")/../.."
echo "44f7acf9dfda1a2277925e15db7a3452d6d2364ecabb48640bc5049318febac6  opendive-linux.tar.gz" | sha256sum -c -
dest="$root/opt/accessimind-opendive"
mkdir -p "$dest"
tar -xzf opendive-linux.tar.gz -C "$dest" --strip-components=1 --no-same-owner
chmod 755 "$dest/opendive" "$dest/chrome-sandbox"
install -m644 aos-build-opendive/app.asar "$dest/resources/app.asar"
install -Dm644 opendive-src/LICENSE "$root/usr/share/doc/accessimind-opendive/copyright"
install -Dm755 aos/opendive/accessimind-opendive "$root/usr/bin/accessimind-opendive"
install -Dm644 aos/opendive/accessimind-opendive.desktop "$root/usr/share/applications/accessimind-opendive.desktop"
