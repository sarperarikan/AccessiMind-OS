#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
dest=$(mktemp -d)
chmod 755 "$dest"
bash setup.sh "$dest"
install -Dm644 control "$dest/DEBIAN/control"
pkg="../../accessimind-ai-menu_$(awk '/^Version:/ {print $2}' control)_all.deb"
dpkg-deb --root-owner-group --build "$dest" "$pkg"
(cd ../.. && sha256sum "$(basename "$pkg")") > "$pkg.sha256"
