#!/usr/bin/env bash
# Build, then print the progress report (matched code % and matched functions) for $VERSION.
set -euo pipefail
cd "$(dirname "$0")"
V="${VERSION:-SPEED_EXE_1_3}"
./build.sh "$@"
ninja progress
python -c "
import json,sys
m=json.load(open('build/$V/report.json'))['measures']
print('matched_code %.2f%%  matched_functions %s/%s' % (m['matched_code_percent'], m['matched_functions'], m['total_functions']))"
