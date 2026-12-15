#!/bin/bash
# KiCad 9 and matching pcbnew, footprints, g++, make. Run in a disposable checkout.
set -euo pipefail
r=$(cd "$(dirname "$0")/.." && pwd)
cd "$r"
: "${KICAD9_FOOTPRINT_DIR:?set KiCad 9 footprint root}"
export HOME=$(mktemp -d)
trap 'rm -rf "$HOME"' EXIT
mkdir -p "$HOME/.config/kicad/9.0"
{ echo '(fp_lib_table (version 7)'
for f in "$KICAD9_FOOTPRINT_DIR"/*.pretty; do
 name=${f##*/}
 printf ' (lib (name "%s") (type "KiCad") (uri "%s") (options "") (descr ""))\n' "${name%.pretty}" "$f"
done
echo ')'; } > "$HOME/.config/kicad/9.0/fp-lib-table"
python3 -B panel/build.py
python3 -B cad/prepare.py
python3 -B cad/mount.py
for n in CTRL DRV PANEL PWR; do
 f=cad/$n/NXT-$n
 kicad-cli sch erc --format json --exit-code-violations -o evidence/$n.erc.json "$f.kicad_sch"
 kicad-cli sch export netlist --format kicadxml -o evidence/$n.xml "$f.kicad_sch"
done
python3 -B cad/layout.py CTRL DRV PANEL PWR
python3 -B cad/route.py
for n in CTRL DRV PANEL PWR; do
 f=cad/$n/NXT-$n.kicad_pcb
 code=0
 kicad-cli pcb drc --format json --all-track-errors --schematic-parity --exit-code-violations -o evidence/$n.drc.json "$f" || code=$?
 echo "$n DRC exit $code"
 if [[ "$code" != 5 && "$code" != 0 ]]; then exit "$code"; fi
 kicad-cli pcb export step --board-only --user-origin 0x0mm -f -o mechanical/$n.step "$f"
done
bash evidence/regress.sh
python3 -B mechanical/draw.py
python3 -B buck/check.py
