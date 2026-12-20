set -eu
pwd
test -r /usr/share/kicad/schemas/api.v1.schema.json
python3 --version
python3 -c 'import pcbnew,shapely; print(pcbnew.GetBuildVersion(),shapely.__version__)'
git --version
kicad-cli version
ngspice -b evidence/T0/smoke.cir > evidence/T0/spice.txt
grep -E '5\.00000+e-01' evidence/T0/spice.txt
for b in CTRL PANEL DRV PWR; do
  kicad-cli sch erc --severity-all --format json -o evidence/T0/$b-erc.json cad/$b/NXT-$b.kicad_sch
  kicad-cli pcb drc --severity-all --all-track-errors --schematic-parity --format json -o evidence/T0/$b-drc.json cad/$b/NXT-$b.kicad_pcb
  jq -e '([.sheets[].violations[]]|length)==0' evidence/T0/$b-erc.json
  jq -e '(.violations|length)==0 and (.schematic_parity|length)==0' evidence/T0/$b-drc.json
  jq -e '(.board.design_settings.drc_exclusions|length)==0' cad/$b/NXT-$b.kicad_pro
done
jq -se 'map(.unconnected_items|length)==[0,0,41,88]' evidence/T0/{CTRL,PANEL,DRV,PWR}-drc.json
