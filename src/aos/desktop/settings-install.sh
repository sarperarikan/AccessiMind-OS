#!/bin/bash
# Marco already binds Mod4+i to mate-control-center. Preserve user bindings.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
root=$(realpath -e "${1:?target root required}")
test -x "$root/usr/bin/mate-control-center"
install -Dm644 "$src/settings.desktop" "$root/usr/share/applications/accessimind-settings.desktop"
