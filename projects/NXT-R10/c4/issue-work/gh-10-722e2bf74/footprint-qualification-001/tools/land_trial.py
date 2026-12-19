"""Run ONLY on an isolated copy of cad/ with KICAD9_FOOTPRINT_DIR configured."""
import os,re,sys
from pathlib import Path
p=Path(sys.argv[1])/'PWR'
lib=p/'Trial.pretty'
lib.mkdir()
old='Resistor_SMD:R_1206_3216Metric'
new='Trial:R1206_Reflow_FQ001'
def lands(s):
 assert s.count('(size 1.125 1.75)')==2 and s.count('1.4625 0)')==2
 s=s.replace('1.4625 0)','1.6 0)').replace('1.125 1.75','1 1.5').replace('smd roundrect','smd rect')
 s=re.sub(r'\s*\(roundrect_rratio 0.222222\)','',s)
 s=re.sub(r'\(descr "[^"]+"\)','(descr "FQ001 NON-RELEASE Yageo mounting V10 table 1 trial only")',s)
 return s
base=Path(os.environ['KICAD9_FOOTPRINT_DIR'])/'Resistor_SMD.pretty/R_1206_3216Metric.kicad_mod'
(lib/'R1206_Reflow_FQ001.kicad_mod').write_text(lands(base.read_text()).replace('(footprint "R_1206_3216Metric"','(footprint "R1206_Reflow_FQ001"'))
table=p/'fp-lib-table'
table.write_text(table.read_text().rstrip()[:-1]+'  (lib (name "Trial") (type "KiCad") (uri "${KIPRJMOD}/Trial.pretty") (options "") (descr ""))\n)\n')
for name in ('NXT-PWR.kicad_sch','BOM.csv','NXT-PWR.kicad_pcb'):
 f=p/name;s=f.read_text()
 assert s.count(old)==13
 if name.endswith('_pcb'):
  chunks=s.split('\n\t(footprint ')
  s='\n\t(footprint '.join(lands(c) if c.startswith('"'+old+'"') else c for c in chunks)
 f.write_text(s.replace(old,new))
