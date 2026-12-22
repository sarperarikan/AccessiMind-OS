#!/bin/bash
# Run after panel and Reader staging. Never edit existing users' profiles.
set -euo pipefail
src=$(cd "$(dirname "$0")/.." && pwd)
root=$(realpath -e "$1")
if [[ "$root" == / && "${2:-}" != --wsl ]]; then exit 2; fi
test -x "$root/usr/bin/accessimind-reader"
install -Dm755 "$src/common/accessimind-session" "$root/usr/bin/accessimind-session"
install -Dm755 "$src/common/accessimind-language" "$root/usr/bin/accessimind-language"
install -Dm644 "$src/common/80accessimind-language" "$root/etc/X11/Xsession.d/80accessimind-language"
install -Dm755 "$src/office/accessimind-office" "$root/usr/bin/accessimind-office"
install -Dm644 "$src/desktop/shelltray.py" "$root/usr/lib/accessimind-desktop/shelltray.py"
if [[ "$root" == / ]]; then exit 0; fi
install -Dm755 "$src/native/preflight.py" "$root/usr/bin/accessimind-install"
install -Dm755 "$src/native/hardware.py" "$root/usr/bin/accessimind-hardware"
ini="$root/etc/skel/.config/linda/nvda.ini"
sed -i 's/^showWelcomeDialogAtStartup = True/showWelcomeDialogAtStartup = False/' "$ini"
for language in tr en; do
    file="$root/etc/accessimind-reader/greeter-$language/nvda.ini"
    install -Dm644 "$ini" "$file"
    if [[ "$language" == en ]]; then
        sed -i 's/^language = tr$/language = en/;s/^voice = tr$/voice = en-us/' "$file"
    fi
done
doc="$root/usr/share/doc/accessimind-os"
install -d "$doc"
for f in AccessiMind-OS.txt Eklentiler.txt; do
    if [[ -f "$root/etc/skel/Desktop/$f" ]]; then
        mv "$root/etc/skel/Desktop/$f" "$doc/original-$f"
    fi
done
install -Dm755 "$src/access/locale-guide" "$root/usr/lib/accessimind-desktop/locale-guide"
install -Dm644 "$src/access/locale-guide.desktop" "$root/etc/xdg/autostart/accessimind-guide.desktop"
