set -eu
echo REPRO > build.request
cd PMR-017
bash host.sh
mkdir -p ../fresh
for b in PWR DRV CTRL PANEL; do
 p=cad/$b/NXT-$b
 mkdir -p ../fresh/$b
 kicad-cli sch erc --severity-all --exit-code-violations --format json -o ../fresh/$b/erc.json "$p.kicad_sch"
 kicad-cli pcb drc --all-track-errors --severity-all --schematic-parity --exit-code-violations --format json -o ../fresh/$b/drc.json "$p.kicad_pcb"
 kicad-cli sch export netlist --format kicadxml -o ../fresh/$b/net.xml "$p.kicad_sch"
 kicad-cli pcb export pos --format csv --units mm --smd-only -o ../fresh/$b/cpl.csv "$p.kicad_pcb"
 cmp ../fresh/$b/cpl.csv checks/$b/cpl.csv
 kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts -o ../fresh/$b/gerber/ "$p.kicad_pcb"
done
