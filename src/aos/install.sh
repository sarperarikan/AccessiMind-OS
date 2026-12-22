#!/bin/bash
# Call inside a private mount namespace, using a pristine Debian amd64 root.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
R=$(realpath "$1")
test "$R" != /
test -f "$R/etc/debian_version"
export DEBIAN_FRONTEND=noninteractive LC_ALL=C
mount -t proc proc "$R/proc"
mount -t sysfs -o ro sysfs "$R/sys"
mkdir -p "$R/dev/pts" "$R/dev/shm"
mount -t devpts -o newinstance,ptmxmode=0666 devpts "$R/dev/pts"
mount -t tmpfs tmpfs "$R/dev/shm"
printf '#!/bin/sh\nexit 101\n' >"$R/usr/sbin/policy-rc.d"
chmod 755 "$R/usr/sbin/policy-rc.d"
echo accessimind >"$R/etc/hostname"
printf '127.0.0.1 localhost\n127.0.1.1 accessimind\n::1 localhost ip6-localhost\n' >"$R/etc/hosts"
echo 'deb https://deb.debian.org/debian trixie main' >"$R/etc/apt/sources.list"
if test -d downloads; then cp -an downloads/*.deb "$R/var/cache/apt/archives/";fi
if [[ "$2" == native-packages ]]; then
    sed -i 's/ main$/ main non-free-firmware/' "$R/etc/apt/sources.list"
    chroot "$R" apt-get update
elif ! ls "$R"/var/lib/apt/lists/*Packages* >/dev/null 2>&1; then chroot "$R" apt-get update;fi
echo 'keyboard-configuration keyboard-configuration/layoutcode string tr' | chroot "$R" debconf-set-selections
extras=()
if [[ "$2" == packages ]];then read -ra extras < "$src/office/packages";fi
chroot "$R" apt-get -o Acquire::Retries=3 -o Dpkg::Use-Pty=0 -o Dpkg::Options::=--force-unsafe-io --no-install-recommends -y install $(cat "$src/$2") "${extras[@]}"
chroot "$R" dpkg --audit
if [[ "$2" = packages ]]; then
    printf 'tr_TR.UTF-8 UTF-8\nen_US.UTF-8 UTF-8\n' >"$R/etc/locale.gen"
    chroot "$R" locale-gen
    echo 'LANG=tr_TR.UTF-8' >"$R/etc/default/locale"
    echo 'LANG=tr_TR.UTF-8' >"$R/etc/locale.conf"
fi
chroot "$R" apt-get clean
unlink "$R/usr/sbin/policy-rc.d"
