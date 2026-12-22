#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
dest=$(mktemp -d)
trap 'rm -rf -- "$dest"' EXIT
chmod 755 "$dest"
bash aos/opendive/setup.sh "$dest"
install -Dm644 aos/opendive/control "$dest/DEBIAN/control"
pkg=accessimind-opendive_0.4.0-1+am12_amd64.deb
dpkg-deb --root-owner-group -Zzstd -z3 --build "$dest" "$pkg"
sha256sum "$pkg" > "$pkg.sha256"
