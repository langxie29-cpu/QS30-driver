import os,sys,json,subprocess as sp,hashlib,shlex,time,concurrent.futures,re
from pathlib import Path as P
W=P.cwd(); O=W.parent/'outputs'; B=O/'ODR-001'; A=O/'PMR-016'; C=A/'NON-RELEASE'
boards='PWR DRV CTRL PANEL'.split()
def run(d,k,args,cwd=W):
 d.mkdir(exist_ok=True,parents=True); args=list(map(str,args));t=time.time()
 with (d/(k+'.log')).open('w') as f:r=sp.run(args,cwd=cwd,stdout=f,stderr=sp.STDOUT)
 (d/(k+'.json')).write_text(json.dumps(dict(cwd=str(cwd),command=shlex.join(args),exit=r.returncode,elapsed_s=round(time.time()-t,3),sources={str(a):hashlib.sha256(P(a).read_bytes()).hexdigest() for a in args if a.endswith(('.kicad_sch','.kicad_pcb')) and P(a).exists()}),indent=1))
 if r.returncode:print(k,r.returncode,flush=True)
def job(b):
 v=B/b; v.mkdir(exist_ok=True);d=v/'logs';src=B/'native'/b/('NXT-'+b); sch=src.with_suffix('.kicad_sch'); pcb=src.with_suffix('.kicad_pcb')
 def k(key,args,file,out):run(d,key,['kicad-cli',*args.split(),'-o',v/out,file])
 if mode=='view':
  k('schematic','sch export pdf',sch,'schematic.pdf'); k('sch','sch export svg',sch,'.')
  k('xml','sch export netlist --format kicadxml',sch,'net.xml')
  for key,lay in [('front','F.Silkscreen,F.Fab,F.Cu'),('back','B.Silkscreen,B.Fab,B.Cu'),('F.Cu','F.Cu'),('B.Cu','B.Cu'),('silk','F.Silkscreen,B.Silkscreen'),('pads','F.Mask,B.Mask')]:
   k(key,'pcb export svg --mode-single --page-size-mode 2 --exclude-drawing-sheet --layers '+lay+',Edge.Cuts'+(' --mirror' if key=='back' else ''),pcb,key+'.svg')
 if mode in ('3d','iso','render'):
  for key,a in [('top','--side top'),('bottom','--side bottom'),('iso','--rotate 54.7356,0,45 --zoom 0.97')]:
   if mode=='iso' and key!='iso': continue
   k(key,'pcb render -w 1920 -h 1440 --background opaque '+a,pcb,key+'.png')
  if mode=='3d':k('step','pcb export step -f --no-dnp',pcb,b+'.step')
 if mode=='reg':
  v=C/'manufacturing'/b;v.mkdir(exist_ok=True,parents=True); d=A/'regression'/b/'logs';r=d.parent;src=C/'cad'/b/('NXT-'+b);sch=src.with_suffix('.kicad_sch');pcb=src.with_suffix('.kicad_pcb')
  for key,args,file,out in [('erc','sch erc --severity-all --exit-code-violations --format json',sch,r/'erc.json'),('drc','pcb drc --all-track-errors --severity-all --schematic-parity --exit-code-violations --format json',pcb,r/'drc.json'),('xml','sch export netlist --format kicadxml',sch,r/'net.xml'),('gerber','pcb export gerbers --layers F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts',pcb,'gerber/'),('drill','pcb export drill --format excellon',pcb,'drill/'),('cpl','pcb export pos --format csv --units mm --smd-only',pcb,'CPL.csv'),('assy','pcb export svg --mode-single --page-size-mode 2 --exclude-drawing-sheet --layers F.Fab,F.Silkscreen,Edge.Cuts',pcb,'assembly.svg'),('step','pcb export step -f --no-dnp',pcb,b+'-NON-RELEASE.step'),('sch','sch export pdf',sch,'schematic.pdf')]:k(key,args,file,out)
if __name__=='__main__':
 mode=sys.argv[1]
 with concurrent.futures.ThreadPoolExecutor(2) as e:list(e.map(job,sys.argv[2:] or boards))
