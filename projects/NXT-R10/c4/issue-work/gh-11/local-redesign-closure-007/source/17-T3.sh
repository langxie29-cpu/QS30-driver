cat > tools/t3_cap_check.sh <<'EOF'
set -e
OUT=evidence/T3
mkdir -p "$OUT"
cd /work
echo "=== PWD ==="; pwd
echo "=== CAD FILES ==="; ls -la cad/ 2>/dev/null | head -40
echo "=== BOM ==="; ls -la cad/BOM.csv 2>/dev/null || echo "NO BOM.csv"
if [ -f cad/BOM.csv ]; then
  echo "--- BOM head ---"; head -5 cad/BOM.csv
  echo "--- BOM C32/C33 ---"; grep -iE 'C32|C33|BXC|400BXC' cad/BOM.csv || echo "no match"
fi
echo "=== PCB C32/C33 ==="
for f in cad/*.kicad_pcb; do
  [ -f "$f" ] || continue
  echo "PCB: $f"
  grep -c 'C32' "$f" || true
  grep -c 'C33' "$f" || true
  grep -n 'C32\|C33' "$f" | head -20 || true
done
echo "=== SCH C32/C33 ==="
for f in cad/*.kicad_sch; do
  [ -f "$f" ] || continue
  echo "SCH: $f"
  grep -n 'C32\|C33' "$f" | head -20 || true
done
echo "=== REFS BXC ==="
ls -la refs/ 2>/dev/null | head -40
if [ -f refs/bxc.txt ]; then
  echo "--- bxc.txt size ---"; wc -l refs/bxc.txt
  echo "--- bxc.txt ESR/Impedance lines ---"
  grep -niE 'esr|impedance|阻抗|tan|dissipation|100k|120' refs/bxc.txt | head -40
fi
echo "=== REQUEST FILE ==="
ls -la /work/request.txt 2>/dev/null || echo "no request.txt"
echo "=== INCOMING ==="
ls -la incoming/ 2>/dev/null || echo "no incoming"
EOF
bash tools/t3_cap_check.sh 2>&1 | tee evidence/T3/cap_check.log | tail -120</｜｜DSML｜｜ parameter>
<｜｜DSML｜｜ parameter name="command">
cat > tools/t3_cap_check.sh <<'EOF'
set -e
OUT=evidence/T3
mkdir -p "$OUT"
cd /work
echo "=== PWD ==="; pwd
echo "=== CAD FILES ==="; ls -la cad/ 2>/dev/null | head -40
echo "=== BOM ==="; ls -la cad/BOM.csv 2>/dev/null || echo "NO BOM.csv"
if [ -f cad/BOM.csv ]; then
  echo "--- BOM head ---"; head -5 cad/BOM.csv
  echo "--- BOM C32/C33 ---"; grep -iE 'C32|C33|BXC|400BXC' cad/BOM.csv || echo "no match"
fi
echo "=== PCB C32/C33 ==="
for f in cad/*.kicad_pcb; do
  [ -f "$f" ] || continue
  echo "PCB: $f"
  grep -c 'C32' "$f" || true
  grep -c 'C33' "$f" || true
  grep -n 'C32\|C33' "$f" | head -20 || true
done
echo "=== SCH C32/C33 ==="
for f in cad/*.kicad_sch; do
  [ -f "$f" ] || continue
  echo "SCH: $f"
  grep -n 'C32\|C33' "$f" | head -20 || true
done
echo "=== REFS BXC ==="
ls -la refs/ 2>/dev/null | head -40
if [ -f refs/bxc.txt ]; then
  echo "--- bxc.txt size ---"; wc -l refs/bxc.txt
  echo "--- bxc.txt ESR/Impedance lines ---"
  grep -niE 'esr|impedance|阻抗|tan|dissipation|100k|120' refs/bxc.txt | head -40
fi
echo "=== REQUEST FILE ==="
ls -la /work/request.txt 2>/dev/null || echo "no request.txt"
echo "=== INCOMING ==="
ls -la incoming/ 2>/dev/null || echo "no incoming"
EOF
bash tools/t3_cap_check.sh 2>&1 | tee evidence/T3/cap_check.log | tail -120