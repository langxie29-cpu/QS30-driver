set -eo pipefail
cd /work
mkdir -p drill

for b in PWR CTRL PANEL DRV; do
  kicad-cli pcb export drill --excellon-separate-th -o drill/ PMR-017/cad/$b/NXT-$b.kicad_pcb
done

cd /work/PMR-018
python3 holes.py ../drill
python3 test_copper.py

cd /work/spice
for f in *.cir; do
  ngspice -n -b "$f" > "$f.log" 2>&1
  gzip -cd "${f%.cir}.dat.gz" | cmp - "${f%.cir}.dat"
  echo "IDENTICAL: $f"
done
