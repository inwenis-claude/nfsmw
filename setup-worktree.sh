#!/usr/bin/env bash
# Per-worktree setup: configure (downloads tools and MSVC 7.1 compilers into build/), add the
# msvcr71/msvcp71 DLLs the compilers need (not in their zip), check the game exe is present.
set -euo pipefail
cd "$(dirname "$0")"
V="${VERSION:-SPEED_EXE_1_3}"
[ -f orig/SPEED_EXE_1_3/speed.exe ] || { echo "copy your v1.3 speed.exe to orig/SPEED_EXE_1_3/" >&2; exit 1; }
python configure.py -v "$V" "$@"
ninja build/compilers
D=build/compilers/Win32/7.1
if [ ! -f $D/msvcp71.dll ]; then
  # same source and hash winetricks uses for vcrun2003
  curl -fsSL -o build/bzedit.exe "https://downloads.sourceforge.net/project/bzflag/bzedit%20win32/1.6.5/BZEditW32_1.6.5.exe"
  echo "84d1bda5dbf814742898a2e1c0e4bc793e9bc1fba4b7a93d59a7ef12bd0fd802 *build/bzedit.exe" | sha256sum -c -
  "/c/Program Files/7-Zip/7z.exe" e -y -o$D build/bzedit.exe msvcp71.dll msvcr71.dll
fi
