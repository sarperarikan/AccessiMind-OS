#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
(( EUID )) || { echo 'Build as a regular user'; exit 1; }
dest=$(realpath -m "${1:?new output directory}")
mkdir "$dest"
build="$dest/src"
mkdir "$build"
cp source/accessimind-reader-1.0.0.tar.gz "$dest/linda-source.tar.gz"
tar -xzf "$dest/linda-source.tar.gz" -C "$build"
cp licenses/{PROVENANCE.txt,copying.txt} "$dest/"
cp "$build/source/globalPlugins/accessimind_panels.py" "$dest/"
nix --extra-experimental-features 'nix-command flakes' build "path:$build" ${NIX_BUILD_FLAGS:-} --no-write-lock-file --out-link "$dest/result" --cores 4 --max-jobs 2
root=${NIX_ROOT:-/}
root=${root%/}
app=$(readlink "$dest/result")
if [[ -n $root ]]; then app=${app#"$root"}; fi
test -x "$root$app/bin/linda"
printf '%s\n' "$app" > "$dest/app"
store=()
if [[ -n $root ]]; then store=(--store "local?root=$root"); fi
nix-store "${store[@]}" -qR "$app" > "$dest/app-closure"
pulse=$(grep -E '/[^/]+-libpulseaudio-[0-9.]+$' "$dest/app-closure" | head -1 || true)
if [[ -z "$pulse" ]]; then
 pulse=/$(grep -E '/[^/]+-libpulseaudio-[0-9.]+$' licenses/paths)
fi
test -e "$root$pulse/lib/libpulse.so.0"
printf '%s\n' "$pulse" > "$dest/pulse"
nix-store "${store[@]}" -qR "$app" "$pulse" | sed 's|^/||' > "$dest/paths"
if grep -Ei 'openevv|libeci|eloquence|ibm[ -]?viavoice|unfree' "$dest/paths"; then exit 1; fi
tar -C "${root:-/}" -cf "$dest/runtime.tar" -T "$dest/paths"
bash build/verify.sh "$dest"
