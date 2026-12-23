#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(realpath -m "${1:?new build directory}")
mkdir "$work"
bash build/rebuild.sh "$work/export"
bash build/stage.sh "$work/stage" "$work/export"
