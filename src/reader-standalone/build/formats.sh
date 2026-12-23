#!/bin/bash
# Run as a regular user on a Linux filesystem with rpm, createrepo_c,
# makepkg, bsdtar, pacman, fakeroot and zstd. Never sign with a test key.
set -euo pipefail
umask 022
here=$(cd "$(dirname "$0")" && pwd)
READER_STAGE=$(realpath "${1:?supply the shared package staging tree}")
export READER_STAGE
out=${2:-$here/../packages}
test "$(id -u)" != 0 || { echo 'Run as a non-root builder' >&2; exit 1; }
test -x "$READER_STAGE/opt/accessimind-reader-preview/start"
test -L "$READER_STAGE/usr/bin/accessimind-reader-preview"
test -d "$READER_STAGE/opt/accessimind-reader-preview"
test ! -e "$READER_STAGE/nix"
work=$(mktemp -d "${TMPDIR:-/var/tmp}/am-reader-formats.XXXXXXXX")
echo "Build directory $work"
trap 'if [[ $work == */am-reader-formats.???????? ]]; then chmod -R u+w -- "$work" && rm -rf -- "$work"; fi' EXIT
mkdir -p "$work"/{rpm,arch} "$out"
out=$(realpath "$out")
case "${3:-all}" in
  all|rpm)
    rpmbuild -bb --define "_topdir $work/rpmbuild" --define "_buildhost localhost" \
        --define "_rpmdir $work/rpm" --define '_rpmfilename %{NAME}-%{VERSION}-%{RELEASE}.%{ARCH}.rpm' \
        "$here/accessimind-reader-preview.spec"
    cd "$work/rpm"
    rpm -K ./*.rpm
    rpm -qp --requires ./*.rpm
    rpm -qpl ./*.rpm > "$work/rpm.files"
    grep -Fxq /usr/bin/accessimind-reader-preview "$work/rpm.files"
    ! grep -q '^/nix/' "$work/rpm.files" || exit 1
    createrepo_c --no-database --simple-md-filenames .
    mkdir -p "$out/rpm"
    cp -r ./* "$out/rpm/"
    ;;
  arch) ;;
  *) exit 2;;
esac
if [ "${3:-all}" != rpm ]; then
    cd "$work/arch"
    cp "$here/PKGBUILD" .
    cat /etc/makepkg.conf > makepkg.conf
    cat >> makepkg.conf <<'CONF'
PKGEXT='.pkg.tar.zst'
COMPRESSZST=(zstd -c -q -T2 -3 -)
PACKAGER="AccessiMind <sarperarikan@users.noreply.github.com>"
CONF
    makepkg --config "$PWD/makepkg.conf" --nodeps --nocheck --noconfirm
    zstd -qt ./*.pkg.tar.zst
    pacman -Qip ./*.pkg.tar.zst
    pacman -Qlp ./*.pkg.tar.zst > "$work/arch.files"
    grep -q ' /usr/bin/accessimind-reader-preview$' "$work/arch.files"
    ! grep -q ' /nix/' "$work/arch.files" || exit 1
    repo-add accessimindpreview.db.tar.gz ./*.pkg.tar.zst
    mkdir -p "$out/arch"
    cp -L ./*.pkg.tar.zst accessimindpreview.{db,files}{,.tar.gz} "$out/arch/"
fi
echo "Packages and local unsigned metadata ready in $out"
