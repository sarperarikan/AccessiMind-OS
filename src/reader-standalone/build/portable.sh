#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
tree=$(realpath "${1:?stage}")
out=$(realpath -m "${2:?output}")
mkdir -p "$out"
tmp=$(mktemp -d /var/tmp/reader-portable.XXXXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
name=accessimind-reader-preview-1.1.1-linux-x86_64
mkdir "$tmp/$name"
install -m755 build/install.py "$tmp/$name/"
cp build/accessimind-reader-preview.desktop "$tmp/$name/"
tar --sort=name --numeric-owner --owner=0 --group=0 -C "$tree/opt" --transform="flags=rh;s,^accessimind-reader-preview/,${name}/,;s,^accessimind-reader-preview$,$name," -cf - accessimind-reader-preview -C "$tmp" "$name/install.py" "$name/accessimind-reader-preview.desktop" | zstd -T2 -5 -q -o "$out/$name.tar.zst"
zstd -t "$out/$name.tar.zst"
