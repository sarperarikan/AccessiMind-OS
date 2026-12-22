#!/bin/bash
# After install.sh completes, from staging directory. Creates separate native and WSL trees.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
project=$(dirname "$src")
test -e ready.reader
test ! -e native
test ! -e "$project/AccessiMind OS/System.tar.gz"
mkdir -p "$project/AccessiMind OS/Legal"
rsync -aH --numeric-ids root/ native/
(
  unshare -m --propagation private bash "$src/install.sh" native native-packages >native-install.log 2>&1
  bash "$src/stage.sh" native native >native-stage.log 2>&1
  bash "$src/native/build.sh" "$PWD/native" "$project/AccessiMind-OS-amd64.iso" >iso.log 2>&1
  touch native.ok
) &
job=$!
bash "$src/stage.sh" root app >app-stage.log 2>&1
touch app.staged
out="$project/AccessiMind OS/System.tar.gz"
compressor=pigz
if test -x tools/usr/bin/pigz;then compressor=tools/usr/bin/pigz;fi
tar -C root --numeric-owner --exclude='./dev/*' --exclude='./proc/*' --exclude='./sys/*' --exclude='./run/*' --exclude='./tmp/*' -cf - . | "$compressor" -p 4 -1 > "$out"
sha256sum "$out" |cut -d' ' -f1 >"$out.sha256"
touch app.ok
wait "$job"
