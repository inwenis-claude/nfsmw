#!/usr/bin/env python3
"""Per-source-file and per-area match progress from a report.json.

objdiff reports per jumbo unit (SourceLists/z*.cpp). Each jumbo unit compiles its .cpp
files in include order, so functions sit in the exe in file order. Named functions whose
definition is found in exactly one included file anchor that file; every other function
goes to the nearest anchor before it, or to the unit's first file (file attribution is an
estimate). A unit whose SourceList includes no .cpp/.c file is reported as "<unit> (file
unknown)". Units outside SourceLists are reported as not yet placed in a source file.

Usage: tools/area_progress.py OUT_DIR [report.json [COMMIT]]
Writes OUT_DIR/areas.json and OUT_DIR/files.json as {rows, meta}.
With COMMIT, also replaces that commit's rows in progress/history.json: one row per area,
dated with the commit's committer date. Files are always anchored with the current source
tree, so the area split of an old report is an estimate.
"""
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"

# The first area with a prefix that is a substring of the file path (relative to the Src/
# folder when it has one) wins.
AREAS = [
    ("Traffic cars", ["AI/Activities/AITrafficManager", "AI/Actions/AIActionTraffic",
                      "AI/Common/AIVehicleTraffic", "Physics/Behaviors/SuspensionTraffic",
                      "Physics/Behaviors/EngineTraffic"]),
    ("Opponent racers", ["AI/Actions/AIActionRace", "AI/Common/AIVehicleRacecar",
                         "AI/Common/AIVehicle.cpp", "AI/Common/AISteer", "AI/Common/AITarget",
                         "AI/Common/AIAction.cpp", "AI/Common/AIGoal", "AI/Common/AIMath",
                         "AI/Common/AdaptivePIDController", "AI/Actions/AIActionGetUnstuck",
                         "AI/Actions/AIActionAirborne", "AI/Actions/AIActionTooDamaged",
                         "AI/Actions/AIActionNone", "AI/Common/AISpawnManager"]),
    ("Car looks", ["World/CarRender", "World/CarRenderConn", "World/VehicleRenderConn",
                   "World/CarLoader", "World/CarSkin", "World/CarInfo", "World/CarPartNames",
                   "World/VehicleFX", "World/VehiclePartDamage", "World/VehicleFragmentConn",
                   "Physics/Behaviors/DrawVehicle", "Physics/Behaviors/DrawCar", "World/Skids"]),
    ("Car behaviour (physics)", ["Physics/", "zDynamics"]),
    ("Map and streets", ["World/Common/", "World/Track", "World/Scenery", "World/VisibleSection",
                         "World/WorldConn", "World/DamageZones", "World/WorldModel",
                         "World/SpaceNode", "AI/Gps"]),
]
UNASSIGNED = "Not yet placed in a source file"
OTHER = "Rest of the game"


def area_of(path):
    for name, prefixes in AREAS:
        if any(p in path for p in prefixes):
            return name
    return OTHER


def includes(unit):
    f = SRC / "Speed/Indep/SourceLists" / (unit + ".cpp")
    if not f.exists():
        return []
    return re.findall(r'^\s*#\s*include\s+"((?:Speed|Libs)/[^"]+\.(?:cpp|c))"', f.read_text(errors="ignore"), re.M)


def qualified(fn):
    d = fn.get("metadata", {}).get("demangled_name") or fn["name"]
    m = re.search(r"((?:\w+::)+~?\w+)\s*\(", d)
    return m.group(1) if m else None


def in_namespace(text, q):
    """Defined namespace-style, as `namespace Math { void PredictPosition(`."""
    ns, _, fn = q.rpartition("::")
    return bool(re.search(r"namespace\s+" + ns.rsplit("::", 1)[-1] + r"\b", text)
                and re.search(r"\b" + re.escape(fn) + r"\s*\(", text))


def main():
    out = Path(sys.argv[1])
    report_path = Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / "build/SPEED_EXE_1_3/report.json")
    report = json.load(open(report_path))
    files = {}
    for unit in report["units"]:
        fns = unit.get("functions", [])
        name = unit["name"].removeprefix("main/")
        if not fns:
            continue
        if not name.startswith("Speed/"):
            keys = [UNASSIGNED] * len(fns)
        else:
            short = name.rsplit("/", 1)[1]
            inc = includes(short)
            texts = {p.split("/Src/", 1)[-1]: (SRC / p).read_text(errors="ignore") if (SRC / p).exists() else "" for p in inc}
            keys, cur = [], next(iter(texts), short + " (file unknown)")
            for fn in fns:
                q = qualified(fn)
                if q:
                    hits = [p for p, t in texts.items() if in_namespace(t, q)] or \
                           [p for p, t in texts.items() if q + "(" in t]
                    if len(hits) == 1:
                        cur = hits[0]
                keys.append(cur)
        for fn, key in zip(fns, keys):
            size = int(fn.get("size", 0))
            done = fn.get("fuzzy_match_percent", 0) == 100.0
            e = files.setdefault(key, {"file": key, "unit": name, "area": UNASSIGNED if key == UNASSIGNED else area_of(key),
                                       "bytes": 0, "matched_bytes": 0, "functions": 0, "matched_functions": 0})
            e["bytes"] += size
            e["functions"] += 1
            if done:
                e["matched_bytes"] += size
                e["matched_functions"] += 1
    areas = {}
    for e in files.values():
        a = areas.setdefault(e["area"], {"area": e["area"], "bytes": 0, "matched_bytes": 0, "functions": 0, "matched_functions": 0})
        for k in ("bytes", "matched_bytes", "functions", "matched_functions"):
            a[k] += e[k]
    meta = [{"label": "area_progress.py", "value": Path(__file__).read_text(), "type": "code", "lang": "python"},
            {"label": "Input", "value": report_path.name},
            {"label": "Generated", "value": datetime.now(timezone.utc).isoformat(timespec="seconds")}]
    for name, rows in (("areas", areas.values()), ("files", files.values())):
        rows = sorted(rows, key=lambda r: -r["bytes"])
        for r in rows:
            r["remaining_bytes"] = r["bytes"] - r["matched_bytes"]
            r["matched_pct"] = round(100 * r["matched_bytes"] / r["bytes"], 1) if r["bytes"] else 0.0
        (out / f"{name}.json").write_text(json.dumps({"rows": rows, "meta": meta}, indent=1))
        if name == "areas" and len(sys.argv) > 3:
            update_history(sys.argv[3], rows)


def update_history(commit, areas):
    sha = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "--short=8", commit], text=True).strip()
    date = subprocess.check_output(["git", "-C", str(ROOT), "log", "-1", "--format=%cI", commit], text=True).strip()
    date = datetime.fromisoformat(date).astimezone(timezone.utc).isoformat(timespec="seconds")
    path = ROOT / "progress/history.json"
    rows = json.load(open(path))["rows"] if path.exists() else []
    rows = [r for r in rows if r["commit"] != sha]
    rows += [{"date": date, "commit": sha, **{k: a[k] for k in ("area", "bytes", "matched_bytes", "functions", "matched_functions", "matched_pct")}} for a in areas]
    rows.sort(key=lambda r: (r["date"], r["area"]))
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({"rows": rows, "meta": [{"label": "Made by", "value": Path(__file__).resolve().relative_to(ROOT).as_posix()}]}, indent=1))


if __name__ == "__main__":
    main()
