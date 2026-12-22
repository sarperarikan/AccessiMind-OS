#!/bin/bash
set -euo pipefail
root=$(realpath -e "$1")
cd "$(dirname "$0")"
install -Dm644 accessimind-os.png "$root/usr/share/pixmaps/accessimind-os.png"
install -Dm644 accessimind-support.svg "$root/usr/share/pixmaps/accessimind-support.svg"
install -Dm644 support.desktop "$root/usr/share/applications/accessimind-support.desktop"
for name in vision magnifier reader-control welcome; do
    install -Dm755 "$name.py" "$root/usr/bin/accessimind-$name"
    install -Dm644 "$name.desktop" "$root/usr/share/applications/accessimind-$name.desktop"
done
install -Dm644 accessibility.directory "$root/usr/share/desktop-directories/accessimind-access.directory"
menu="$root/etc/xdg/menus/mate-applications.menu"
sed -i 's|<Directory>mate-utility-accessibility.directory</Directory>|<Directory>accessimind-access.directory</Directory>|' "$menu"
grep -q 'accessimind-access.directory' "$menu"
if [[ ${2:-} != --wsl ]]; then
    test "$root" != /
    install -Dm644 welcome-start.desktop "$root/etc/xdg/autostart/accessimind-welcome.desktop"
    brand=$root/etc/calamares/branding/debian
    install -m644 accessimind-os.png "$brand/accessimind-os.png"
    sed -i -E 's/"computer.svg"/"accessimind-os.png"/g;s/^([ ]+(version|shortVersion):).*/\1 "1.4"/' "$brand/branding.desc"
    sed -i 's/^Name\[tr\]=.*/Name[tr]=AccessiMind Okuyucu/' "$root/etc/xdg/autostart/accessimind-reader.desktop"
    sed -i 's/^Icon=.*/Icon=accessimind-os/' "$root/usr/share/applications/calamares-install-debian.desktop"
fi
