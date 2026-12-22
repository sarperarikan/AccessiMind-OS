#!/bin/bash
# Install into a staged Debian filesystem or into a running AccessiMind OS.
set -euo pipefail
src=$(cd "$(dirname "$0")/.." && pwd)
R=$(realpath -e "$1")
test -e "$R/etc/accessimind-release"
test -x "$R/usr/bin/libreoffice"
reader=$(sed -n 's@^exec \(/nix/store/[^/]*-linda-[^/]*\)/bin/linda .*@\1@p' "$R/usr/bin/accessimind-reader")
test -n "$reader"
plugins="$R$reader/share/linda/globalPlugins"
test -f "$plugins/accessimind_panels.py"
install -m644 "$src/office/officeFocus.py" "$plugins/officeFocus.py"
install -Dm644 "$src/office/officeFocus.py" "$R/usr/share/doc/accessimind-os/officeFocus.py"
install -Dm755 "$src/office/accessimind-office" "$R/usr/bin/accessimind-office"
install -Dm755 "$src/common/accessimind-language" "$R/usr/bin/accessimind-language"
install -Dm644 "$src/common/language.desktop" "$R/usr/share/applications/accessimind-language.desktop"
install -Dm644 "$src/common/80accessimind-language" "$R/etc/X11/Xsession.d/80accessimind-language"
install -Dm755 "$src/common/accessimind-session" "$R/usr/bin/accessimind-session"
install -Dm644 "$src/common/AccessiMind-OS.txt" "$R/etc/skel/Desktop/AccessiMind-OS.txt"
install -Dm755 "$src/chrome/install.sh" "$R/usr/local/sbin/accessimind-install-chrome"
install -Dm644 "$src/chrome/README.md" "$R/usr/share/doc/accessimind-os/Chrome.md"
install -Dm644 "$src/office/README.md" "$R/usr/share/doc/accessimind-os/Office.md"
if test -x "$R/usr/local/bin/am-desktop";then
    install -Dm755 "$src/panel/session/am-desktop" "$R/usr/local/bin/am-desktop"
elif test -x "$R/usr/bin/accessimind-install";then
    install -Dm755 "$src/native/preflight.py" "$R/usr/bin/accessimind-install"
    install -Dm644 "$src/native/live.desktop" "$R/usr/share/applications/calamares-install-debian.desktop"
    install -Dm644 "$src/native/reader.desktop" "$R/etc/xdg/autostart/accessimind-reader.desktop"
    install -Dm644 "$src/native/tune.desktop" "$R/etc/xdg/autostart/accessimind-tune.desktop"
    install -Dm644 "$src/chrome/install.desktop" "$R/usr/share/applications/accessimind-install-chrome.desktop"
fi
mkdir -p "$R/usr/local/share/applications"
for app in writer calc impress draw base math startcenter; do
    id=libreoffice-$app.desktop
    desktop=$R/usr/local/share/applications/$id
    sed -E 's@^Exec=(/usr/bin/)?libreoffice( |$)@Exec=/usr/bin/accessimind-office\2@' "$R/usr/share/applications/$id" > "$desktop"
    grep -q '^Exec=/usr/bin/accessimind-office' "$desktop"
done
chroot "$R" update-desktop-database /usr/local/share/applications
cat >"$R/usr/share/glib-2.0/schemas/95_accessimind_office.gschema.override" <<'KEYS'
[org.mate.Marco.global-keybindings]
run-command-9='<Alt><Mod4>w'
[org.mate.Marco.keybinding-commands]
command-9='accessimind-office --writer'
KEYS
chroot "$R" glib-compile-schemas --strict /usr/share/glib-2.0/schemas
