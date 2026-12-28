#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
checks=$(realpath "$1")
drills=$(realpath "$2")
tmpdir=$(mktemp -d)
trap 'rm -f "$tmpdir/timing"; rmdir "$tmpdir"' EXIT
fw=../PMR-017/firmware
gcc -std=c11 -I"$fw" -I"$fw/mock" -I"$fw/main" ../PMR-017/timing.c -o "$tmpdir/timing"
python3 latency.py "$tmpdir/timing"
python3 pulse.py
python3 join.py
python3 scope.py
python3 refs.py
python3 cross.py
python3 test_copper.py
for board in PWR CTRL DRV PANEL; do python3 flash.py "$board" "$checks"; done
python3 holes.py "$drills"
python3 islands.py "$checks"
echo PASS
