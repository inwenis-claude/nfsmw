#!/usr/bin/env python3
"""Check that every `__real@` symbol in symbols.json is named after the value stored in the original exe.

Usage: python tools/check_real_symbols.py [VERSION]   (default SPEED_EXE_1_3)
"""
import json
import re
import struct
import sys
from pathlib import Path

version = sys.argv[1] if len(sys.argv) > 1 else "SPEED_EXE_1_3"
root = Path(__file__).resolve().parent.parent
exe = (root / "orig" / version / "speed.exe").read_bytes()
names = json.loads((root / "config" / version / "symbols.json").read_text(encoding="utf-8"))["names"]

pe = struct.unpack_from("<I", exe, 0x3C)[0]
count, opt_size = struct.unpack_from("<H", exe, pe + 6)[0], struct.unpack_from("<H", exe, pe + 20)[0]
base = struct.unpack_from("<I", exe, pe + 24 + 28)[0]
sections = []
for i in range(count):
    vsize, va, rsize, raw = struct.unpack_from("<IIII", exe, pe + 24 + opt_size + i * 40 + 8)
    sections.append((base + va, max(vsize, rsize), raw))


def read(addr: int, size: int) -> bytes:
    for start, length, raw in sections:
        if start <= addr < start + length:
            return exe[raw + addr - start : raw + addr - start + size]
    raise ValueError(hex(addr))


bad = 0
for sym in names:
    if not re.fullmatch(r"__real@[0-9a-f]+", sym["name"]):
        continue
    size = int(sym.get("size", "0x4"), 16)
    want = "__real@" + read(int(sym["addr"], 16), size)[::-1].hex()
    if want != sym["name"]:
        print(f'{sym["addr"]} {sym["name"]} should be {want}')
        bad += 1
sys.exit(1 if bad else 0)
