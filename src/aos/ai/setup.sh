#!/bin/bash
set -euo pipefail
root=${1:?target root required}
root=$(realpath "$root")
cd "$(dirname "$0")"
install -Dm755 accessimind-ai "$root/usr/bin/accessimind-ai"
install -Dm644 accessimind-ai.directory "$root/usr/share/desktop-directories/accessimind-ai.directory"
install -Dm644 accessimind-ai.menu "$root/etc/xdg/menus/mate-applications-merged/accessimind-ai.menu"
for id in chatgpt gemini; do
    install -Dm644 "accessimind-$id.desktop" "$root/usr/share/applications/accessimind-$id.desktop"
done
