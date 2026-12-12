#!/usr/bin/env bash
# Build, write the progress json files to OUT_DIR (default build/progress) and add to progress/history.json
# every PR merge commit and PR parent commit of the fork that it lacks (HEAD is only recorded when it is one of them).
# A missing commit that changes no build input copies its parent's rows; otherwise it uses the upstream CI report when one exists, else is built in a scratch worktree.
set -euo pipefail
cd "$(dirname "$0")/.."
out="${1:-build/progress}"
V=${VERSION:-SPEED_EXE_1_3}
./build.sh
mkdir -p "$out" build/progress-tmp
python tools/area_progress.py "$out" build/$V/report.json
scratch=build/progress-scratch
trap 'git worktree remove --force $scratch 2>/dev/null || true' EXIT
todo=$(python tools/pr_progress.py | tr -d "\r")  # captured first so a failure stops the script
for c in $todo; do
  if python tools/pr_progress.py --copy $c; then continue  # no build-relevant change: same numbers as its parent
  elif [ "$c" = "$(git rev-parse HEAD)" ]; then report=build/$V/report.json
  else
    report=build/progress-report.json
    id=$(gh api "repos/dbalatoni13/nfsmw/actions/artifacts?name=${V}_report&per_page=100" --jq ".artifacts[]|select(.workflow_run.head_sha==\"$c\")|.id" | head -1)
    if [ -n "$id" ]; then
      gh api repos/dbalatoni13/nfsmw/actions/artifacts/$id/zip > build/progress-report.zip
      unzip -p build/progress-report.zip report.json > $report
    else
      if [ -d $scratch ]; then git -C $scratch checkout -qf --detach $c; else
        git worktree add -f --detach $scratch $c
        mkdir -p $scratch/orig/$V && cp orig/$V/speed.exe $scratch/orig/$V/
      fi
      # the current scripts work on the scratch tree because they cd to their own directory
      cp setup-worktree.sh build.sh $scratch/
      (cd $scratch && ./setup-worktree.sh && ./build.sh)
      report=$scratch/build/$V/report.json
    fi
  fi
  python tools/area_progress.py build/progress-tmp "$report" $c
done
cp progress/history.json progress/prs.json "$out/"
