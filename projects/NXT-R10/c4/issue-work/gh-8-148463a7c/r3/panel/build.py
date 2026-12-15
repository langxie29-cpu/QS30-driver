"""Regenerate schematic and harness from NXT-R10 sources. Run with python3 -B."""
from pathlib import Path
import csv,sys,xml.etree.ElementTree as ET,dataclasses,re
from pinout import assign
here=Path(__file__).resolve().parent
root=here.parents[4]
sys.path.insert(0,str(root/'tools'))
import design,generate
b=design.panel()
original=ET.parse(root/'evidence/PANEL.xml')
pin={(p.get('ref'),int(p.get('pin'))):n.get('name') for n in original.findall('./nets/net') for p in n}
bits={'/'+r['net']:(int(r['bit_0_nearest']),int(r['clock_index_0'])) for r in csv.DictReader(open(root/'evidence/PANEL_LED_MAP.csv'))}
def remote(r):return r[0] in 'DS' and r[1:].isdigit()
assert len(bits)==72
b.parts=[dataclasses.replace(p,group='ENCLOSURE / '+('LEDs' if p.ref.startswith('D') else 'Keys'),footprint='') if remote(p.ref) else p for p in b.parts]
b.section('DETACHABLE / keyed 30-way vertical IDC, common anodes per branch')
rows=[];seen=set()
for i in range(3):
 nets=[]; j='J'+str(i+2)
 for k,ends in sorted(assign(i).items()):
  names={pin[e] for e in ends}
  assert len(names)==1
  name=names.pop();nets.append(name[1:]);seen.update(ends)
  peer=[f'{r}.{p}' for (r,p),v in pin.items() if v==name and r.startswith('U')]
  typ='K' if k<=24 else 'A' if k<27 else 'GND' if k==27 else 'KEY_N'
  if typ in ('K','KEY_N'):assert len(peer)==1
  if typ=='K':
   bit,clk=bits[name];assert (bit,clk)==(int(ends[0][0][1:])-1,79-bit) and peer==[f'U{9+bit//16}.{5+bit%16}']
  elif k<27:assert name=='/LED_5V' and len(ends)==24
  elif k==27:assert name=='/GND' and len(ends)==3
  else:assert name==f'/KEY{3*i+k-28}'
  rows.append([j,k,name,' '.join(f'{r}.{p}' for r,p in ends),typ,' '.join(peer),*bits.get(name,('',''))])
 b.add('J30','IDC30-V-TBD','Connector_IDC:IDC-Header_2x15_P2.54mm_Vertical',nets,'idc30',ref=j)
assert len(rows)==90 and seen=={p for p in pin if remote(p[0])} and len(seen)==162
with open(here/'harness.csv','w') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow('connector pin net remote polarity peer bit clock'.split());w.writerows(rows)
with open(here/'assembly.csv','w') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow('ref mpn footprint assembly qty group'.split())
 for p in b.parts:
  if p.cost!='virtual':w.writerow([p.ref,p.mpn,p.footprint,'REMOTE' if remote(p.ref) else 'PCB',int(not p.dnp),p.group])
generate.ROOT=here
generate.boards=lambda:[b]
generate.generate()
path=here/'PANEL/NXT-PANEL.kicad_sch'
s=path.read_text().replace('R10-C4','R3 remote PANEL')
s,n=re.subn(r'(\(symbol \(lib_id "R10:(?:D_LED|SW)"[^\n]+\n[^\n]+?\(on_board )yes',r'\g<1>no',s)
assert n==81,n
path.write_text(s)
(here/'PCB_BOM.csv').unlink()
print(len(rows),len(seen),n)
