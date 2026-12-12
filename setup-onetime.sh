#!/usr/bin/env bash
# One-time machine setup: python deps, ninja, 7-Zip (used to unpack the MSVC 7.1 runtime DLLs).
set -euo pipefail
cd "$(dirname "$0")"
python -m pip install -r requirements.txt ninja "$@"
[ -x "/c/Program Files/7-Zip/7z.exe" ] || winget install --id 7zip.7zip -e --silent
