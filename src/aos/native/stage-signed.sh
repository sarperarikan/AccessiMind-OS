#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(realpath -e "$1")
test "$root" != /
source_dir=${AOS_SIGNED_DEBS:-/var/tmp/aos-build/voice17/debs}
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
(cd "$source_dir"; sha256sum -c "$here/boot-media.sha256")
while read -r hash file; do
    case "$file" in
        grub-efi-amd64-signed_*|shim-helpers-amd64-signed_*|shim-signed_*|sbsigntool_*)
            dpkg-deb -x "$source_dir/$file" "$stage" ;;
    esac
done < "$here/boot-media.sha256"
target=$root/usr/lib/accessimind-desktop/signed
mkdir -p "$target"
for n in shimx64 mmx64; do
    install -m644 "$stage/usr/lib/shim/$n.efi.signed" "$target/$n.efi"
done
install -m644 "$stage/usr/lib/grub/x86_64-efi-signed/grubx64.efi.signed" "$target/grubx64.efi"
for doc in "$stage"/usr/share/doc/{shim-signed,shim-helpers-amd64-signed,grub-efi-amd64-signed};do
    if test -f "$doc/copyright";then install -Dm644 "$doc/copyright" "$root/usr/share/doc/accessimind-efi/$(basename "$doc")/copyright";fi
done
for f in "$target"/*.efi "$root"/boot/vmlinuz-*; do
    "$stage/usr/bin/sbverify" --list "$f" | grep '^signature 1'
done
(cd "$here";python3 -B - "$root" <<'PY'
import sys
from pathlib import Path
import secure_boot as sb
root = Path(sys.argv[1])
sb.payload(root / "usr/lib/accessimind-desktop/signed")
sb.verified(sb.KERNEL, (root/"boot"/sb.KERNEL).read_bytes())
PY
)
