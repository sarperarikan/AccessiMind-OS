#!/bin/bash
set -euo pipefail
src=$(cd "$(dirname "$0")/.." && pwd)
R=$(realpath -e "$1")
test -f "$R/etc/accessimind-release"
reader=$(sed -n 's@^exec \(/nix/store/[^/]*-linda-[^/]*\)/bin/linda .*@\1@p' "$R/usr/bin/accessimind-reader")
test -n "$reader"
plugins="$R$reader/share/linda/globalPlugins"
test -f "$plugins/accessimind_panels.py"
install -m644 "$src/office/officeFocus.py" "$plugins/officeFocus.py"
install -Dm644 "$src/office/officeFocus.py" "$R/usr/share/doc/accessimind-os/officeFocus.py"
install -m644 "$src/desktop/volumeAccess.py" "$plugins/volumeAccess.py"
install -Dm644 "$src/desktop/volumeAccess.py" "$R/usr/share/doc/accessimind-os/volumeAccess.py"
install -d -m755 "$R/usr/lib/accessimind-store"
for script in accessimind-store store_backend.py; do
    install -m755 "$src/store/$script" "$R/usr/lib/accessimind-store/$script"
done
for data in store_bridge.py local_deb.py repositories.py catalog.txt; do
    install -m644 "$src/store/$data" "$R/usr/lib/accessimind-store/$data"
done
ln -sfn /usr/lib/accessimind-store/accessimind-store "$R/usr/bin/accessimind-store"
install -Dm644 "$src/store/store.desktop" "$R/usr/share/applications/accessimind-store.desktop"
install -Dm644 "$src/store/README.md" "$R/usr/share/doc/accessimind-os/Store.md"
if test -e "$R/usr/local/bin/am-broker"; then
    for file in am-broker am-desktop; do
        install -m755 "$src/panel/session/$file" "$R/usr/local/bin/$file.new"
        mv -fT "$R/usr/local/bin/$file.new" "$R/usr/local/bin/$file"
    done
fi
chroot "$R" update-desktop-database /usr/share/applications
