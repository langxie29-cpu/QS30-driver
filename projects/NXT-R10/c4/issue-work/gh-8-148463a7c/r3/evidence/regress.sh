#!/bin/bash
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
root=$(cd "$r/../../../.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$root"
make -C c2/firmware test BUILD="$tmp/build"
python3 -B c4/eda/audit_pwr_issue7.py --output-dir "$tmp" > /dev/null
for i in csv json; do cmp "c4/evidence/pwr_assembly_issue7.$i" "$tmp/pwr_assembly_issue7.$i"; done
echo 'PWR audit unchanged'
(cd c4/cost && python3 -B -m unittest -v test_compare_evt_issue7)
python3 -B "$r/panel/check.py"
python3 -B "$r/cost/rollup.py"
python3 -B "$r/evidence/inspect_boards.py"
