#!/bin/bash
# Build from clean 1.1 trees in the office11 directory. Separate output, no user disks.
set -euo pipefail
src=$(cd "$(dirname "$0")/.." && pwd)
project=$(dirname "$src")
dest="$project/Release-1.3"
app="$dest/AccessiMind OS"
mkdir -p "$app"
test ! -e "$app/System.tar.gz"
test -e native.localized
test -e root.localized
dir=$(mktemp -d "$PWD/store13.XXXXXX")
echo "$dir"
for tree in root native; do
    R=$dir/$tree
    cp -al "$tree" "$R"
    # Break shared links before regenerating caches or release files.
    for path in usr/share/applications/mimeinfo.cache usr/local/bin/am-broker usr/local/bin/am-desktop;do
        if test -f "$R/$path";then cp -a "$R/$path" "$R/$path.newcopy"; mv -T "$R/$path.newcopy" "$R/$path";fi
    done
    bash "$src/store/setup.sh" "$R"
    install -Dm644 "$src/common/AccessiMind-OS.txt" "$R/etc/skel/Desktop/AccessiMind-OS.txt"
    if test "$tree" = root; then
        install -m644 -o 1000 -g 1000 "$src/common/AccessiMind-OS.txt" "$R/home/reader/Desktop/AccessiMind-OS.txt"
    fi
    install -Dm644 "$src/office/README.md" "$R/usr/share/doc/accessimind-os/Office.md"
    install -Dm644 "$src/chrome/README.md" "$R/usr/share/doc/accessimind-os/Chrome.md"
    sed -i 's/1\.1"/1.3"/g' "$R/etc/os-release"
    printf 'AccessiMind OS 1.3\n' > "$R/etc/issue.new"
    mv -T "$R/etc/issue.new" "$R/etc/issue"
    test -e "$R/usr/lib/accessimind-store/store_backend.py"
    test -e "$R/usr/share/doc/accessimind-os/officeFocus.py"
done
orig=$(realpath -e "${1:-../native-iso.sVJkgA}")
cd "$dir"
touch native.localized
tar -C root --numeric-owner --exclude='./var/lib/apt/lists/*' --exclude='./dev/*' --exclude='./proc/*' --exclude='./sys/*' --exclude='./run/*' --exclude='./tmp/*' -cf - . | ../../tools/usr/bin/pigz -p 4 -1 | dd iflag=fullblock bs=8M of="$app/System.tar.gz" status=none
sha256sum "$app/System.tar.gz" |cut -d' ' -f1 >"$app/System.tar.gz.sha256"
bash "$src/store/pack-iso.sh" "$orig" >iso.log 2>&1
