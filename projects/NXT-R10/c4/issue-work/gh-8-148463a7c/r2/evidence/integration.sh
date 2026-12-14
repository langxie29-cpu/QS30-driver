#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME="$tmp/home"
bash "$here/evidence/lib.sh"
cd "$here"/../../../../c2/firmware
make test BUILD="$tmp/build"
cd ../..
python3 -B c4/eda/audit_pwr_issue7.py --output-dir "$tmp"
cmp c4/evidence/pwr_assembly_issue7.csv "$tmp/pwr_assembly_issue7.csv"
cmp c4/evidence/pwr_assembly_issue7.json "$tmp/pwr_assembly_issue7.json"
echo 'PWR audit byte match'
cp -r CTRL PWR PANEL R10_Review.pretty "$tmp/"
for b in CTRL PWR PANEL; do
    kicad-cli sch erc --format json --exit-code-violations -o "$tmp/$b.json" "$tmp/$b/NXT-$b.kicad_sch" | tail -2
    kicad-cli sch export netlist --format kicadxml -o "$tmp/$b.xml" "$tmp/$b/NXT-$b.kicad_sch"
done
python3 -B - "$tmp" "$here" <<'PY'
import sys,pcbnew as p,xml.etree.ElementTree as E
from pathlib import Path
tmp,r=map(Path,sys.argv[1:])
def pins(f):
 return {(q.get('ref'),q.get('pin'),q.get('pinfunction'),net.get('name')) for net in E.parse(f).findall('./nets/net') for q in net.findall('node')}
for b in ['CTRL','PWR','PANEL','DRV']:
 a=pins(tmp/(b+'.xml') if b!='DRV' else r/'drv-cad/native.xml')
 assert a==pins(Path('evidence')/(b+'.xml') if b!='DRV' else Path('c4/eda/drv_smt_issue7/DRV.xml'))
 board=p.LoadBoard(str(r/'layout'/(b+'.kicad_pcb')))
 got={(f.GetReference(),z.GetNumber(),z.GetNetname()) for f in board.GetFootprints() for z in f.Pads() if z.GetNetname()}
 expected={(ref,pin,net) for ref,pin,func,net in a if not net.startswith('unconnected-')}
 assert got==expected,(b,len(got),len(expected),list(got^expected)[:3])
 print(b,len(a),'native nodes',len(got),'matched connected pins')
PY
(cd "$here"/drv-cad && python3 -B ../evidence/drv_check.py)
(cd "$here"/layout && python3 -B ../evidence/geometry.py .)
(cd c4/cost && python3 -B -m unittest -v test_compare_evt_issue7)
