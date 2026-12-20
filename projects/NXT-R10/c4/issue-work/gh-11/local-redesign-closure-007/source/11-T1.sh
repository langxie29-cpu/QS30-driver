cat > tools/t1_probe.py <<'PY'
import os, json, subprocess, sys
from pathlib import Path
root = Path('/work')
print("=== root ===")
for f in sorted(root.iterdir()):
    print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== cad ===")
for f in sorted((root/'cad').iterdir()):
    print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== cad/DRV ===")
for f in sorted((root/'cad'/'DRV').iterdir()):
    print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== baseline ===")
for f in sorted((root/'baseline').iterdir()):
    print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== baseline/DRV ===")
for f in sorted((root/'baseline'/'DRV').iterdir()):
    print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== rc6 ===")
for f in sorted((root/'rc6').iterdir()):
    print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== rc6/tools ===")
for f in sorted((root/'rc6'/'tools').iterdir()):
    print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== rc6/evidence ===")
for f in sorted((root/'rc6'/'evidence').iterdir()):
    print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== evidence ===")
for f in sorted((root/'evidence').iterdir()):
    print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== evidence/T1 ===")
p = root/'evidence'/'T1'
if p.exists():
    for f in sorted(p.iterdir()):
        print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== tools ===")
for f in sorted((root/'tools').iterdir()):
    print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== logs ===")
p = root/'logs'
if p.exists():
    for f in sorted(p.iterdir()):
        print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== .regression ===")
p = root/'.regression'
if p.exists():
    for f in sorted(p.iterdir()):
        print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== QUEUE ===")
for f in sorted(root.glob('QUEUE*')):
    print(" ", f.name, f.stat().st_size)
    print(f.read_text()[:2000])
print("=== ed ===")
p = root/'ed'
if p.exists():
    for f in sorted(p.iterdir()):
        print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== refs ===")
p = root/'refs'
if p.exists():
    for f in sorted(p.iterdir()):
        print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== web ===")
p = root/'web'
if p.exists():
    for f in sorted(p.iterdir()):
        print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== incoming ===")
p = root/'incoming'
if p.exists():
    for f in sorted(p.iterdir()):
        print(" ", f.name, f.stat().st_size if f.is_file() else "dir")
print("=== request.txt ===")
p = root/'request.txt'
print(p.read_text() if p.exists() else "none")
print("=== t0.json ===")
p = root/'t0.json'
print(p.read_text()[:1500] if p.exists() else "none")
print("=== rc6/README.md ===")
p = root/'rc6'/'README.md'
print(p.read_text()[:3000] if p.exists() else "none")
PY
python3 tools/t1_probe.py
echo "=== kicad-cli ==="
kicad-cli version 2>&1 | head -3
echo "=== pcbnew ==="
python3 -c "import pcbnew; print(pcbnew.GetBuildVersion())" 2>&1 | head -3
echo "=== shapely/numpy ==="
python3 -c "import shapely,numpy; print(shapely.__version__, numpy.__version__)" 2>&1 | head -3
echo "=== g++ ==="
g++ --version 2>&1 | head -1
echo "=== jq ==="
jq --version 2>&1 | head -1
echo "=== ngspice ==="
ngspice --version 2>&1 | head -2
echo "=== git ==="
git -C /work status --short 2>&1 | head -20 || true
git -C /work log --oneline -5 2>&1 | head -10 || true
echo "=== DONE ==="