set -eu
mkdir -p evidence/final
for b in CTRL PANEL DRV PWR; do
  kicad-cli sch erc --severity-all --format json -o evidence/final/$b-erc.json cad/$b/NXT-$b.kicad_sch
  kicad-cli pcb drc --all-track-errors --severity-all --schematic-parity --format json -o evidence/final/$b-drc.json cad/$b/NXT-$b.kicad_pcb
  kicad-cli sch export netlist --format kicadxml -o evidence/final/$b.xml cad/$b/NXT-$b.kicad_sch
  jq -e '([.sheets[].violations[]]|length)==0' evidence/final/$b-erc.json
  jq -e '(.violations|length)==0 and (.schematic_parity|length)==0' evidence/final/$b-drc.json
  jq -e '(.board.design_settings.drc_exclusions|length)==0' cad/$b/NXT-$b.kicad_pro
  cmp cad/$b/NXT-$b.kicad_pro baseline/$b/NXT-$b.kicad_pro
  if test -e baseline/$b/NXT-$b.kicad_dru; then cmp cad/$b/NXT-$b.kicad_dru baseline/$b/NXT-$b.kicad_dru; fi
done
jq -s 'map(.unconnected_items|length)' evidence/final/{CTRL,PANEL,DRV,PWR}-drc.json
