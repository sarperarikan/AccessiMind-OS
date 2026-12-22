#!/bin/bash
set -euo pipefail
project=$(cd "$(dirname "$0")/../.." && pwd)
src=${LINDA_SRC:-/var/tmp/linda-src}
rev=871900ff363f213b4f618c72d37e3df3bbfb79e9
test "$(id -u)" != 0
dest=${1:-/var/tmp/aos-reader}
mkdir -p "$dest"
dest=$(realpath "$dest")
if ! test -d "$src"; then
    git clone https://github.com/getlinda/linda "$src"
fi
test "$(git -C "$src" rev-parse "$rev^{commit}")" = "$rev"
build=$(mktemp -d /var/tmp/aos-reader-src.XXXXXX)
git -C "$src" archive "$rev" | tar -C "$build" -xf -
python3 "$project/brand_reader.py" "$build"
install -m644 "$project/accessimind_panels.py" "$build/source/globalPlugins/"
cd "$build"
sed -i '9,14d;16s/, openevv//;107,121d;136d;160d;244,245d' flake.nix
sed -i '/openevvDriver ? null,/d; /mesonOption "openevv_driver"/d' nix/linda.nix
python3 - <<'PY'
import json,pathlib
f=pathlib.Path('flake.lock')
d=json.loads(f.read_text())
del d['nodes']['openevv'],d['nodes']['root']['inputs']['openevv']
f.write_text(json.dumps(d,indent=2)+'\n')
PY
if grep -qi openevv flake.{lock,nix}; then exit 1; fi
nix --extra-experimental-features 'nix-command flakes' build "path:$build" --no-write-lock-file --out-link "$dest/result" --cores 4 --max-jobs 2
root=${NIX_ROOT:-$HOME/.local/share/nix/root}
app=$(readlink "$dest/result")
app=${app#"$root"}
test -x "$root$app/bin/linda"
printf '%s\n' "$app" > "$dest/app"
nix-store --store "local?root=$root" -qR "$app" > "$dest/app-closure"
pulse=$(grep -E '/[^/]+-libpulseaudio-[0-9.]+$' "$dest/app-closure" | head -1 || find "$root/nix/store" -name '*-libpulseaudio-17.0' -maxdepth 1 -type d -print -quit)
pulse=${pulse#"$root"}
test -e "$root$pulse/lib/libpulse.so.0"
printf '%s\n' "$pulse" > "$dest/pulse"
nix-store --store "local?root=$root" -qR "$app" "$pulse" | sed 's|^/||' > "$dest/paths"
if grep -Ei 'openevv|libeci|eloquence|ibm[ -]?viavoice|unfree' "$dest/paths"; then exit 1; fi
tar -C "$build" -czf "$dest/linda-source.tar.gz" .
cp copying.txt "$dest/"
cp "$project/aos/reader/PROVENANCE.txt" "$dest/"
cp "$build/source/globalPlugins/accessimind_panels.py" "$dest/"
tar -C "$root" -cf "$dest/runtime.tar" -T "$dest/paths"
echo 'Install accessimind_panels.py into $app/share/linda/globalPlugins after extraction.'
bash "$project/aos/reader/verify.sh" "$dest"
echo READY
