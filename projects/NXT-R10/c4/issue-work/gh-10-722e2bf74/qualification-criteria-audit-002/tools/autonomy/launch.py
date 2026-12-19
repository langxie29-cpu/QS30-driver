from engine import submit,work,claim,connect
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os,sys,json,subprocess
W=Path.cwd(); G=W/'repo'; A=Path(os.environ['A']); D=A/'evidence/harness'; L=W/'ledger'
root=os.environ['B']+'/footprint-qualification-001'
def task(name,paths,command,verify,files,policy={}):
 return dict(id='QCA002-'+name,kind='tool',goal=name+' digital review only',attempts=1,timeout=150,budget=0,turns=1,paths=paths,command=command,verify=verify,owned=files,required=files,policy=policy)
def launch(tasks,base='42e5dffe5c3a2ccd9dfdc703a253dd61d430b391'):
 m=dict(repo=str(G),base=base,tasks=tasks)
 (D/(tasks[0]['id']+'.json')).write_text(json.dumps(m,ensure_ascii=False,indent=1))
 print(submit(m),flush=True)
 with ThreadPoolExecutor(max_workers=4) as pool:
  fs=[]
  for t in tasks:
   r=claim()
   assert r['id'] in [i['id'] for i in tasks],r
   fs.append(pool.submit(work,r))
  for f in fs:f.result()
 with connect() as db:
  for t in tasks:print(tuple(db.execute('select id,state,next from tasks where id=?',(t['id'],)).fetchone()))
if __name__=='__main__':
 h=['projects/NXT-M3/'+s for s in ['r10/PCB_LAYOUT.md','r11/PCB_ROUTING_REPORT.md','r14_2/INSULATION_COORDINATION_DECISION.md']]+[os.environ['B']+'/drv-dfm/audit.py',root+'/CLEARANCE-RULE-BASIS.md']
 ah='projects/NXT-R10/c4/issue-work/gh-8-148463a7c/r3/dfm/assembly.csv'
 launch([task('C0',h,"grep -nEH '60664|2[.]0|SCREEN_MM|筛查' "+' '.join(h)+' > trace.txt','grep -q SCREEN_MM trace.txt && grep -q 60664 trace.txt',['trace.txt']),
 task('C1',[root+'/tools/B.py',root+'/evidence/B.csv'],'python3 '+root+'/tools/B.py','cmp B.csv '+root+'/evidence/B.csv',['B.csv']),
 task('C2',[ah,root+'/cad/PWR',root+'/cad/DRV'],"grep -E '^(PWR|DRV),' "+ah+" > processes.csv && kicad-cli pcb export pos --format csv --units mm --smd-only --exclude-fp-th --exclude-dnp -o top.csv "+root+"/cad/PWR/NXT-PWR.kicad_pcb","grep 'PWR,Q2,STP7NM60N,manual' processes.csv && grep -q R29 top.csv && ! grep -w Q2 top.csv",['processes.csv','top.csv'])])
