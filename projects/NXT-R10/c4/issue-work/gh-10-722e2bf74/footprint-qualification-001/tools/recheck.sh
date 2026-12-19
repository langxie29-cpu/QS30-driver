#!/bin/bash
# Recompute in a temporary copy only. KiCad 9 CLI + pcbnew + shapely + numpy.
set -euo pipefail
cd "$(dirname "$0")/.."
src=$PWD
test "$(kicad-cli version)" = 9.0.2
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cp -a cad tools trial-only evidence "$d/"
cd "$d"
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
export XDG_DATA_HOME=$d/xdg-data XDG_CACHE_HOME=$d/cache
mkdir -p "$XDG_DATA_HOME" "$XDG_CACHE_HOME"
cp -a cad before
cp evidence/baseline/PANEL/NXT-PANEL.kicad_pcb before/PANEL/
(cd evidence && python3 ../tools/B.py && python3 ../tools/C.py)
for i in CTRL DRV PWR PANEL; do
 kicad-cli sch export netlist --format kicadxml -o "evidence/$i.xml" "cad/$i/NXT-$i.kicad_sch"
done
python3 tools/qualify.py
for f in CLEARANCE-MATRIX.csv VOLTAGE-DOMAIN-MATRIX.csv CONNECTOR-EXTENSION.csv evidence/B.csv evidence/C.csv evidence/Q2-stagger.csv trial-only/measurement.csv; do cmp "$f" "$src/$f"; done
python3 tools/verify_final.py cad evidence/final
for i in CTRL PANEL; do python3 tools/dump_board.py "cad/$i/NXT-$i.kicad_pcb" "evidence/$i.dump.json"; done
python3 tools/dump_board.py before/PANEL/NXT-PANEL.kicad_pcb evidence/PANEL.before.json
python3 tools/regress.py before
python3 tools/lv.py
python3 tools/native_coverage.py
for f in evidence/{coverage,paths,decoupling,coupling}.csv; do cmp "$f" "$src/$f"; done
# Replay the selected plan on a new PCB and compare copper without generated UUIDs.
python3 tools/apply_plan.py PANEL before/PANEL/NXT-PANEL.kicad_pcb before/PANEL/NXT-PANEL.kicad_pcb evidence/PANEL-plan.json
python3 tools/dump_board.py before/PANEL/NXT-PANEL.kicad_pcb replay.json
python3 - <<'PY'
import json
x,y=[json.load(open(p)) for p in ['replay.json','evidence/PANEL.dump.json']]
def metal(d,key):return sorted(json.dumps({k:v for k,v in row.items() if k!='uuid'},sort_keys=True) for row in d[key])
for key in ('tracks','vias','pads','footprints','drawings'):assert metal(x,key)==metal(y,key),key
PY
kicad-cli pcb drc --all-track-errors --schematic-parity --format json --exit-code-violations -o repeat.json before/PANEL/NXT-PANEL.kicad_pcb
# Recheck the independent trial against project-specific libraries.
export HOME="$d/trialhome"
mkdir -p "$HOME/.config/kicad/9.0"
python3 - <<'PY'
from pathlib import Path
import os
p=Path('trial-only/PWR').resolve()
table=(p/'fp-lib-table').read_text().replace('${KIPRJMOD}',str(p)).replace('${KICAD9_FOOTPRINT_DIR}',os.environ['KICAD9_FOOTPRINT_DIR'])
table=table.rstrip()[:-1]+' (lib (name "MountingHole") (type "KiCad") (uri "'+os.environ['KICAD9_FOOTPRINT_DIR']+'/MountingHole.pretty") (options "") (descr ""))\n)\n'
(Path.home()/'.config/kicad/9.0/fp-lib-table').write_text(table)
PY
kicad-cli sch erc --format json --exit-code-violations -o trial-erc.json trial-only/PWR/NXT-PWR.kicad_sch
kicad-cli pcb drc --all-track-errors --schematic-parity --format json --exit-code-violations -o trial-drc.json trial-only/PWR/NXT-PWR.kicad_pcb || test $? = 5
python3 - <<'PY'
import json
d=json.load(open('trial-drc.json'))
assert not d['violations'] and not d['schematic_parity'] and len(d['unconnected_items'])==279
PY
echo 'REPRODUCED 77 rows, four-board verification, LV metrics, PANEL copper, independent resistor trial. NON-RELEASE.'
