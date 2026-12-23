#!/bin/bash
# Check the complete archived runtime against Nix's store closure list.
set -euo pipefail
cd "${1:?AccessiMind Reader export directory required}"
list=$(mktemp)
trap 'unlink "$list"' EXIT
tar -tf runtime.tar > "$list"
diff -u <(LC_ALL=C sort -u paths) <(sed -E 's|^(nix/store/[^/]+).*|\1|' "$list" | LC_ALL=C sort -u)
grep -Fxq "$(sed 's|^/||' app)/bin/linda" "$list"
if grep -Ei '/libeci\.so|/openevv_engine|/openevv\.py|/[^/]+-openevv-|/[^/]*eloquence|/[^/]*viavoice' "$list"; then
    echo 'Unexpected speech engine found' >&2
    exit 1
fi
gzip -t linda-source.tar.gz
test -s copying.txt
test -s PROVENANCE.txt
test -s accessimind_panels.py
tar -xOzf linda-source.tar.gz ./source/globalPlugins/accessimind_panels.py | cmp - accessimind_panels.py
