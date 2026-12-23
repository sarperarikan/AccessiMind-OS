#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
r=$(realpath "${1:?destination tree}")
a=$(realpath "${2:?reader export}")
d="$r/opt/accessimind-reader-preview"
if ! test -d "$d/nix";then
  bash build/verify.sh "$a"
  mkdir -p "$d"
  tar -xf "$a/runtime.tar" --no-same-owner -C "$d"
fi
app=$(cat "$a/app")
[[ $app =~ ^/nix/store/[a-z0-9]+-linda-[0-9.]+$ ]]
chmod u+w "$d$app/share/linda/globalPlugins"
install -m644 globalPlugins/*.py "$a/accessimind_panels.py" "$d$app/share/linda/globalPlugins/"
install -d "$d$app/share/linda/globalPlugins/touchwizAccess"
install -m644 globalPlugins/touchwizAccess/*.py "$d$app/share/linda/globalPlugins/touchwizAccess/"
chmod a-w "$d$app/share/linda/globalPlugins"
install -m644 "$a/app" "$a/pulse" build/{autostart.py,default-*.ini} "$d/"
install -m755 build/start "$d/"
mkdir -p "$r/usr/bin" "$r/usr/share/applications" "$d/docs"
ln -sfn /opt/accessimind-reader-preview/start "$r/usr/bin/accessimind-reader-preview"
install -m644 licenses/* shortcuts.md docs/usage-*.md "$d/docs/"
install -m644 build/accessimind-reader-preview.desktop "$r/usr/share/applications/"
