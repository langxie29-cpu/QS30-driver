set -eu
b=$1
d=evidence/final
f=cad/$b/NXT-$b
kicad-cli sch erc --severity-all --format json -o $d/$b-erc.json $f.kicad_sch
kicad-cli pcb drc --all-track-errors --severity-all --schematic-parity --format json -o $d/$b-drc.json $f.kicad_pcb
jq -c '(.violations+.schematic_parity)[:5][]|[.type,.description,.items[].description]' $d/$b-drc.json
jq -c '[.sheets[].violations[]][:2]' $d/$b-erc.json
