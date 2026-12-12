#!/usr/bin/env bash
# Configure for $VERSION (default SPEED_EXE_1_3) and build with ninja.
set -euo pipefail
cd "$(dirname "$0")"
python configure.py -v "${VERSION:-SPEED_EXE_1_3}"
exec ninja "$@"
