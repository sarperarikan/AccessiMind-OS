#!/bin/bash
set -euo pipefail
r=$(realpath "${1:?stage}")
dest=$(realpath -m "${2:?output}")
mkdir -p "$dest"
tmp=$(mktemp -d /var/tmp/reader-deb.XXXXXXXX)
trap 'find "$tmp" -type d -exec chmod u+w {} +; rm -rf -- "$tmp"' EXIT
mkdir -p "$tmp"/{DEBIAN,usr/share/doc/accessimind-reader-preview}
cp -al "$r/opt" "$tmp/"
cp -a "$r/usr/." "$tmp/usr/"
cp "$r/opt/accessimind-reader-preview/docs/copying.txt" "$tmp/usr/share/doc/accessimind-reader-preview/copyright"
cat >"$tmp/DEBIAN/control" <<EOF
Package: accessimind-reader-preview
Version: 1.1.4-1
Section: utils
Priority: optional
Architecture: amd64
Maintainer: AccessiMind <sarperarikan@users.noreply.github.com>
Installed-Size: $(du -sk "$tmp" | cut -f1)
Depends: bash, coreutils, python3 (>= 3.8), bubblewrap | proot, dbus, at-spi2-core
Recommends: dbus-user-session, pulseaudio-utils
Description: Linux desktop screen reader with speech and braille
 AccessiMind Reader Preview is based on the Linda Linux port of NVDA.
 Includes eSpeak NG, Turkish and English settings and panel navigation.
 Use a graphical desktop with PulseAudio or PipeWire Pulse.
EOF
chmod 755 "$tmp"
dpkg-deb --root-owner-group --threads-max=2 -Zzstd -z5 -b "$tmp" "$dest/accessimind-reader-preview_1.1.4-1_amd64.deb"
cd "$dest"
dpkg-scanpackages . /dev/null >Packages
gzip -n -9c Packages >Packages.gz
apt-ftparchive -o APT::FTPArchive::Release::Origin=AccessiMind -o APT::FTPArchive::Release::Label=AccessiMind -o APT::FTPArchive::Release::Architectures=amd64 release . > "$tmp/Release"
cp "$tmp/Release" .
