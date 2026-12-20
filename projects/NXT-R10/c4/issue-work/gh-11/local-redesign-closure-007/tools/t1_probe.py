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
