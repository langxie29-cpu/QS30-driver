set -eu
mkdir -p final
python3 measure.py final/geometry.json
for b in CTRL DRV PANEL PWR; do
 kicad-cli sch erc --severity-all --format json -o final/$b-erc.json cad/$b/NXT-$b.kicad_sch
 kicad-cli pcb drc --all-track-errors --severity-all --schematic-parity --format json -o final/$b-drc.json cad/$b/NXT-$b.kicad_pcb
 kicad-cli sch export netlist --format kicadxml -o final/$b.xml cad/$b/NXT-$b.kicad_sch
 kicad-cli pcb export pos --format csv --units mm --smd-only -o final/$b.pos.csv cad/$b/NXT-$b.kicad_pcb
done
