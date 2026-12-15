#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
for b in "$@"; do
 f="cad/$b/NXT-$b"
 kicad-cli sch erc --format json --exit-code-violations -o "evidence/$b.erc.json" "$f.kicad_sch"
 kicad-cli sch export netlist --format kicadxml -o "evidence/$b.xml" "$f.kicad_sch"
 sed -i "s|$PWD/cad/|../cad/|g" "evidence/$b.xml"
 code=0
 kicad-cli pcb drc --format json --all-track-errors --schematic-parity --exit-code-violations -o "evidence/$b.drc.json" "$f.kicad_pcb" || code=$?
 echo "$b DRC exit $code"
 test "$code" = 5
done
python3 -B inspect_candidate.py "$@"
