#!/bin/bash
set -euo pipefail
test "$(kicad-cli version)" = 9.0.2
sha256sum --quiet -c evidence/inputs/BASE.sha256
mkdir -p evidence/cli
for i in CTRL PANEL DRV PWR;do
 s=cad/$i/NXT-$i
 o=evidence/cli/$i
 kicad-cli sch export netlist --format kicadxml -o "$o.xml" "$s.kicad_sch"
 if ! test -f "$o-pos.csv";then kicad-cli pcb export pos --format csv --units mm --smd-only --exclude-fp-th --exclude-dnp -o "$o-pos.csv" "$s.kicad_pcb";fi
 kicad-cli sch erc --format json --exit-code-violations -o "$o-ERC.json" "$s.kicad_sch"
 rc=0
 kicad-cli pcb drc --format json --all-track-errors --schematic-parity --exit-code-violations -o "$o-DRC.json" "$s.kicad_pcb" || rc=$?
 echo "$i $rc" >> evidence/cli/exits.txt
 case "$i:$rc" in CTRL:0|PANEL:0|DRV:5|PWR:5) ;; *) exit 1;; esac
done
