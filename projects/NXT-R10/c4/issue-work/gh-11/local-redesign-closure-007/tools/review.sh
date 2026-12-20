#!/bin/bash
# Execute in a disposable extracted copy. No network or model calls.
set -euo pipefail
export LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1
kicad-cli version
bash regression.sh
python3 tools/measure.py now.json
python3 tools/audit.py
python3 tools/dfm.py
python3 tools/limits.py
python3 tools/cycles.py
python3 tools/stress_extra.py
python3 tools/accept.py
