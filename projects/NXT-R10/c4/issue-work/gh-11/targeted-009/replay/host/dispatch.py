import os,sys,json,subprocess as sp,fcntl,re,hashlib
from pathlib import Path as P
from r2limits import usage,allow
os.umask(0o077)
L=P('ledger'); S=P('state'); W=P('handoff'); T=W/'tools'
def check(raw,finish='stop'):
 p=sp.run(['python3','-I','source/repair/gate.py',raw,finish,'stdout'],capture_output=True,timeout=12)
 if p.returncode:raise ValueError(p.stderr.decode()[:300])
 return p.stdout
def advance(prev,kind):
 return {'kind':kind,'count':(prev.get('count',0)+1 if prev.get('kind')==kind else 1),'blocked':True} if kind else {}
def preflight():
 assert allow(39,1999999,1) and not allow(40,0,1) and not allow(0,2000000,1)
 P('preflight.in').write_text('# RC007_PY\n'+P('prefix').read_text()+'\n# END_RC007\n')
 check('preflight.in')
 assert T.resolve()==T.absolute() and not (L/'STOP').exists()
def main():
 lock=open('batch.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 preflight()
 phase,mode=sys.argv[1:3];assert re.fullmatch('T[0-5]',phase)
 status=S/phase; prev=json.loads(status.read_text()) if status.exists() else {}
 def mark(kind,msg):
  a=advance(prev,kind);a.update(diagnostic=msg[-600:],phase=phase)
  status.write_text(json.dumps(a,ensure_ascii=False))
  with open('logs/events','a') as f:f.write(json.dumps(a,ensure_ascii=False)+'\n')
  print('PAUSED' if a.get('count',0)>=2 else 'DIAGNOSE' if kind else 'OK',phase,usage(L),msg[-650:])
 if mode=='test':
  rejected=0
  for i in (3,4,5,6,8,9,10,11,12,13,14,16,17):
   try:check('../%03d-RC8.out'%i)
   except ValueError as e:assert 'unsafe process' in str(e);rejected+=1
  assert rejected==13
  e=advance({},'PROCESS');assert e['blocked'] and e['count']==1 and advance(e,'PROCESS')['count']==2 and advance(e,'FORMAT')['count']==1
  print('PASS 13/13 historic, first failure hold, second circuit break, costs, prefix');return
 i,m=usage(L)
 if mode=='new':
  assert not prev.get('blocked'),'first diagnose and replay local fix; no paid retries'
  n=i+1;name=f'{n:03d}-{phase}'
  goal=P('goal').read_text()
  context=''
  for x in sys.argv[4:]:
   p=P(x);assert p.resolve().is_relative_to(P.cwd()) and p.is_file()
   context+='\n'+p.name+'\n'+p.read_text(errors='replace')
  prompt=P('order').read_text()+P('prefix').read_text()+'\n'+goal+'\n'+context+'\n本次任务：'+goal
  cap=int(sys.argv[3]);assert 100<=cap<=8500
  P(name+'.task').write_text(prompt)
  with open('logs/'+name+'.api','wb') as f:
   r=sp.run(['python3','-B','flash.py',name,str(cap)],stdout=f,stderr=f,timeout=225)
  if r.returncode:return mark('API','inspect '+name+'.api')
  raw=P(name+'.out')
 elif mode=='repair':
  assert prev.get('blocked') and len(sys.argv)>4 and len(sys.argv[4])>=10
  name=sys.argv[3];assert name.endswith('-'+phase)
  raw=P('logs/'+name+'.fixed')
  with open('logs/events','a') as f:f.write('OFFLINE '+name+' '+sys.argv[4]+'\n')
 else:raise ValueError(mode)
 v=json.loads((L/(name+'.json')).read_text())
 if v.get('served')!='deepseek-flash':return mark('MODEL','unexpected served model')
 try:
  src=check(raw,'stop' if mode=='repair' and v['finish']=='length' and raw.read_bytes()!=P(name+'.out').read_bytes() else v['finish'])
  combo=P('logs/'+name+'.input')
  combo.write_bytes(b'# RC007_PY\n'+P('prefix').read_bytes()+src+b'\n# END_RC007\n')
  code=check(combo)
 except ValueError as e:
  desc=str(e);return mark(next((k for k in ['unsafe process','unsafe operation','unsafe import','SyntaxError','truncated'] if k in desc),'FORMAT'),desc)
 job=T/(name+'.py')
 if job.exists():
  assert not job.is_symlink();job.rename(T/(name+'.'+hashlib.sha256(job.read_bytes()).hexdigest()[:8]+'.old'))
 with job.open('xb') as f:f.write(code)
 log=P('logs/'+name+'.log')
 if log.exists():log.rename(log.with_suffix('.'+hashlib.sha256(log.read_bytes()).hexdigest()[:8]+'.old'))
 with log.open('wb') as f:
  rc=sp.run(['timeout','330','bash','isolate.sh','python3','-u','tools/'+job.name],stdout=f,stderr=sp.STDOUT,stdin=sp.DEVNULL).returncode
 note=log.read_text(errors='replace')[-1200:]
 if rc:
  kind=re.findall(r'^(\w+Error):',note,re.M)
  return mark('TIMEOUT' if rc==124 else kind[-1] if kind else 'RUNTIME',note)
 if re.search(r'(?im)^(gcc rc: [1-9]|test rc: [1-9]|FAIL:)',log.read_text(errors='replace')):return mark('TEST',note)
 if not note.strip():return mark('EMPTY','missing decision packet')
 mark('',note)
if __name__=='__main__':main()
