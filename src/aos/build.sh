#!/bin/bash
# Run in a new, isolated Linux build environment as root after reader/build.sh.
set -euo pipefail
test "$(id -u)" = 0
src=$(cd "$(dirname "$0")" && pwd)
export READER=$(realpath "${READER:-/var/tmp/aos-reader}")
test -s "$READER/runtime.tar"
work=$(mktemp -d /var/tmp/aos-build.XXXXXX)
echo "Build directory $work"
cd "$work"
base=https://deb.debian.org/debian
key=/usr/share/keyrings/debian-archive-keyring.gpg
debootstrap --keyring="$key" --arch=amd64 --variant=minbase --include=ca-certificates,gnupg,dirmngr trixie root "$base"
curl -fsSL "$base/dists/trixie/InRelease" -o InRelease
gpgv --keyring "$key" InRelease
curl -fsSL "$base/dists/trixie/main/source/Sources.xz" -o Sources.xz
awk 'length($1)==64 && $3=="main/source/Sources.xz"{print $1"  Sources.xz"}' InRelease | sha256sum -c -
xz -dc Sources.xz >Sources
curl -fsSL "$base/dists/trixie/non-free-firmware/source/Sources.xz" -o FirmwareSources.xz
awk 'length($1)==64 && $3=="non-free-firmware/source/Sources.xz"{print $1"  FirmwareSources.xz"}' InRelease | sha256sum -c -
xz -dc FirmwareSources.xz >>Sources
unshare -m --propagation private bash "$src/install.sh" root packages
mkdir image
tar -C image -xf "$READER/runtime.tar"
touch ready.reader
bash "$src/finish.sh"
