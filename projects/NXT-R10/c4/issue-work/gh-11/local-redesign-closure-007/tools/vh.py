from pathlib import Path as P
import re
base=P('before_vh');d=P('cad')
def pads(s,ind):
 s,n=re.subn(r'^'+ind+r'\(pad "[23]" thru_hole oval\n.*?^'+ind+r'\)\n','',s,flags=re.M|re.S)
 assert n==2
 s=re.sub(r'^'+ind+r'\(model .*?^'+ind+r'\)\n','',s,flags=re.M|re.S)
 return s.replace('B4P-VH','B2P4-VH').replace('VH_244','VH_B2P4').replace('1x04_P3.96','1x02_P11.88')
l='ED004.pretty/'
(d/l/'VH_B2P4.kicad_mod').write_text(pads((base/l/'VH_244.kicad_mod').read_text(),'\t'))
for b,rs in [('DRV',['J2']),('PWR',['J5','J6','J7'])]:
 f=base/b;t=d/b
 pcb='NXT-'+b+'.kicad_pcb';sch='NXT-'+b+'.kicad_sch'
 s=(f/pcb).read_text()
 s,n=re.subn(r'^\t\(footprint "ED004:VH_244".*?^\t\)\n',lambda m:pads(m[0],'\t\t'),s,flags=re.S|re.M)
 assert n==len(rs)
 for r in rs:
  s,n=re.subn(r'^\t\(net \d+ "unconnected-\('+r+r'-Pad[23]\)"\)\n','',s,flags=re.M)
  assert n==2
 (t/pcb).write_text(s)
 for file in [sch,'R10.kicad_sym']:
  s=(f/file).read_text()
  def symbol(m):
   return re.sub(r'^\(pin passive .*?\(number "[23]".*?\n','',m[0].replace('J4','J_VH14'),flags=re.M)
  s,n=re.subn(r'^\(symbol "(?:R10:)?J4" .*?\n\)\n\)',symbol,s,flags=re.S|re.M)
  assert n==1
  if file==sch:
   def inst(m):
    a=m[0].replace('R10:J4','R10:J_VH14').replace('B4P-VH','B2P4-VH').replace('VH_244','VH_B2P4')
    a,c=re.subn(r'^\(pin "[23]".*?\n|^\(no_connect .*?\n','',a,flags=re.M);assert c==4
    return a
   s,n=re.subn(r'^\(symbol \(lib_id "R10:J4"[^\n]+\n.*?(?=^\(symbol \(lib_id )',inst,s,flags=re.S|re.M)
   assert n==len(rs)
  (t/file).write_text(s)
 (t/'BOM.csv').write_text((f/'BOM.csv').read_text().replace('B4P-VH','B2P4-VH').replace('VH_244','VH_B2P4'))
