#!/usr/bin/env bash
# Build, write the progress json files to OUT_DIR (default build/progress) and add HEAD to progress/history.json.
set -euo pipefail
cd "$(dirname "$0")/.."
out="${1:-build/progress}"
./build.sh
mkdir -p "$out"
python tools/area_progress.py "$out" build/${VERSION:-SPEED_EXE_1_3}/report.json HEAD
cp progress/history.json "$out/"
