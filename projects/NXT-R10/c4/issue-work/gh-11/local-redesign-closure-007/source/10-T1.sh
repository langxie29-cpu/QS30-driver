cat > tools/t1_probe.py <<'PY'
import re, json, os, subprocess
from pathlib import Path
print("=== cwd ===", os.getcwd())
for d in ["cad","cad/DRV","baseline","rc6","rc6/tools","rc6/evidence","evidence","tools","refs","ed","web","incoming"]:
    p=Path(d)
    print("DIR", d, p.exists(), (len(list(p.iterdir())) if p.is_dir() else "-"))
print("=== cad/DRV files ===")
for f in sorted(Path("cad/DRV").iterdir()):
    print(" ", f.name, f.stat().st_size)
print("=== rc6/tools ===")
for f in sorted(Path("rc6/tools").iterdir()):
    print(" ", f.name, f.stat().st_size)
print("=== evidence ===")
for f in sorted(Path("evidence").rglob("*")):
    print(" ", f, f.stat().st_size if f.is_file() else "dir")
print("=== baseline ===")
for f in sorted(Path("baseline").rglob("*"))[:60]:
    print(" ", f, f.stat().st_size if f.is_file() else "dir")
PY
python3 tools/t1_probe.py
echo "=== t0.json head ==="
head -c 1200 t0.json 2>/dev/null || echo "no t0.json"
echo
echo "=== rc6/README.md ==="
head -c 3000 rc6/README.md 2>/dev/null || echo "no README"
echo
echo "=== rc6/tools/measure.py ==="
head -c 2500 rc6/tools/measure.py 2>/dev/null || echo "no measure"
echo
echo "=== rc6/tools/increment.py head ==="
head -c 2500 rc6/tools/increment.py 2>/dev/null || echo "no increment"
echo
echo "=== rc6/tools/router.cpp head ==="
head -c 2500 rc6/tools/router.cpp 2>/dev/null || echo "no router"
echo
echo "=== cad/DRV/fp-lib-table ==="
cat cad/DRV/fp-lib-table 2>/dev/null
echo "=== cad/DRV/sym-lib-table ==="
cat cad/DRV/sym-lib-table 2>/dev/null
echo "=== cad/DRV/NXT-DRV.kicad_dru ==="
cat cad/DRV/NXT-DRV.kicad_dru 2>/dev/null
echo "=== BOM head ==="
head -5 cad/DRV/BOM.csv 2>/dev/null
echo "=== BOM MJD/Q rows ==="
grep -n -E "MJD|Q[0-9]+|SOT" cad/DRV/BOM.csv 2>/dev/null | head -50
echo "=== Issue7.pretty ==="
ls -la cad/DRV/Issue7.pretty 2>/dev/null | head -40
echo "=== kicad-cli version ==="
kicad-cli version 2>&1 | head -3
echo "=== python pcbnew ==="
python3 -c "import pcbnew; print(pcbnew.GetBuildVersion())" 2>&1 | head -3
echo "=== shapely/numpy ==="
python3 -c "import shapely,numpy; print(shapely.__version__, numpy.__version__)" 2>&1 | head -3
echo "=== g++ ==="
g++ --version 2>&1 | head -1
echo "=== jq ==="
jq --version 2>&1 | head -1
echo "=== ngspice ==="
ngspice --version 2>&1 | head -2
echo "=== evidence/final ==="
ls -la evidence/final 2>/dev/null
echo "=== evidence/T0 ==="
ls -la evidence/T0 2>/dev/null
echo "=== evidence/T4 ==="
ls -la evidence/T4 2>/dev/null
echo "=== logs ==="
ls -la logs 2>/dev/null | head -20
echo "=== .regression ==="
ls -la .regression 2>/dev/null | head -20
echo "=== QUEUE ==="
ls -la QUEUE* 2>/dev/null; head -c 2000 QUEUE* 2>/dev/null
echo
echo "=== rc6/evidence/array ==="
ls -la rc6/evidence/array 2>/dev/null
echo "=== rc6/evidence ==="
ls -la rc6/evidence 2>/dev/null | head -40
echo "=== ed ==="
ls -la ed 2>/dev/null | head -40
echo "=== web ==="
ls -la web 2>/dev/null | head -40
echo "=== refs ==="
ls -la refs 2>/dev/null | head -40
echo "=== incoming ==="
ls -la incoming 2>/dev/null | head -20
echo "=== /work/request.txt ==="
cat /work/request.txt 2>/dev/null || echo "none"
echo "=== git status ==="
git -C . status --short 2>&1 | head -20 || true
echo "=== git log ==="
git -C . log --oneline -5 2>&1 | head -10 || true
echo "=== md5 cad/DRV ==="
md5sum cad/DRV/* 2>/dev/null | head -20
echo "=== md5 baseline ==="
md5sum baseline/*/* 2>/dev/null | head -20
echo "=== md5 baseline/DRV ==="
md5sum baseline/DRV/* 2>/dev/null | head -20
echo "=== baseline tree ==="
find baseline -maxdepth 3 2>/dev/null | head -60
echo "=== cad tree ==="
find cad -maxdepth 3 2>/dev/null | head -60
echo "=== rc6 tree ==="
find rc6 -maxdepth 3 2>/dev/null | head -80
echo "=== evidence tree ==="
find evidence -maxdepth 3 2>/dev/null | head -80
echo "=== tools tree ==="
find tools -maxdepth 2 2>/dev/null | head -40
echo "=== root ls ==="
ls -la
echo "=== DONE PROBE ==="
</｜｜DSML｜｜ parameter>
</｜｜DSML｜｜ invoke>
</｜｜DSML｜｜ calls>