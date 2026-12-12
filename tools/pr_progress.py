#!/usr/bin/env python3
"""Writes progress/prs.json (one row per merged PR of the fork) and prints, oldest first,
the full hashes of the PR merge commits and their parents that progress/history.json lacks.
Usage: tools/pr_progress.py [REPO]   (default inwenis-claude/nfsmw)
       tools/pr_progress.py --copy COMMIT
--copy: when COMMIT's first parent has a snapshot and COMMIT changes nothing that affects the build
(BUILD_PATHS), copies the parent's rows to COMMIT in history.json and exits 0, else exits 1."""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(*a):
    return subprocess.check_output(["git", "-C", str(ROOT), *a], text=True).strip()


# Everything the build output depends on; the progress tools themselves are excluded.
BUILD_PATHS = ["src", "config", "include", "symbols", "assets", "configure.py", "requirements.txt", "build.sh", "setup-worktree.sh", "tools",
               ":!tools/area_progress.py", ":!tools/pr_progress.py", ":!tools/update_progress.sh"]

if sys.argv[1:2] == ["--copy"]:
    c = git("rev-parse", "--short=8", sys.argv[2])
    p = git("rev-parse", "--short=8", c + "^1")
    hp = ROOT / "progress/history.json"
    h = json.load(open(hp))
    old = [r for r in h["rows"] if r["commit"] == p]
    if not old or subprocess.call(["git", "-C", str(ROOT), "diff", "--quiet", p, c, "--", *BUILD_PATHS]):
        sys.exit(1)
    date = datetime.fromisoformat(git("log", "-1", "--format=%cI", c)).astimezone(timezone.utc).isoformat(timespec="seconds")
    h["rows"] = sorted([r for r in h["rows"] if r["commit"] != c] + [{**r, "commit": c, "date": date} for r in old],
                       key=lambda r: (r["date"], r["area"]))
    hp.write_text(json.dumps(h, indent=1))
    sys.exit(0)

prs = json.loads(subprocess.check_output(
    ["gh", "pr", "list", "-R", sys.argv[1] if len(sys.argv) > 1 else "inwenis-claude/nfsmw", "--state", "merged", "--limit", "1000",
     "--json", "number,title,url,mergedAt,mergeCommit"], text=True))
rows = [{"number": p["number"], "title": p["title"], "url": p["url"], "merged_at": p["mergedAt"],
         "merge_commit": p["mergeCommit"]["oid"][:8], "parent_commit": git("rev-parse", "--short=8", p["mergeCommit"]["oid"] + "^1")}
        for p in sorted(prs, key=lambda p: p["mergedAt"])]
(ROOT / "progress").mkdir(exist_ok=True)
(ROOT / "progress/prs.json").write_text(json.dumps(
    {"rows": rows, "meta": [{"label": "Made by", "value": Path(__file__).resolve().relative_to(ROOT).as_posix()}]}, indent=1))
hp = ROOT / "progress/history.json"
have = {r["commit"] for r in json.load(open(hp))["rows"]} if hp.exists() else set()
todo = {c for r in rows for c in (r["merge_commit"], r["parent_commit"])} - have
for c in sorted(todo, key=lambda c: git("log", "-1", "--format=%ct", c)):
    print(git("rev-parse", c))
