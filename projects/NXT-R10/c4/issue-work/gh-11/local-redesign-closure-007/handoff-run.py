"""Single RC007 batch using RC006's flash.py, isolate.sh and regression."""
from pathlib import Path as P
import subprocess as sp, os, shutil, json, re, traceback, hashlib, sys, fcntl
import local
W=P.cwd(); A=W/'handoff'; O=(W/'candidate').resolve(); R=W/'repo'; L=W/'ledger'; logs=W/'logs'; src=W/'source'
os.umask(0o077)
def run(args,**kw):
 return sp.run(args,check=True,stdout=sp.PIPE,stderr=sp.STDOUT,**kw).stdout.decode('utf8','replace')
def git(*args):
 return run(['git','-C',R,'-c','user.name=NXT RC007','-c','user.email=noreply@users.noreply.github.com','-c','core.hooksPath=/dev/null',*args])
def rd(p,n=8000):
 return p.read_text(errors='replace')[:n] if p.is_file() and not p.is_symlink() else ''
def write(p,s):p.write_text(s)
def tree(a,b):
 if b.exists():shutil.rmtree(b)
 shutil.copytree(a,b)
def budget():
 files=list(L.glob('*.json'))
 return len(files),sum(json.loads(p.read_text())['micro'] for p in files)
def counts():
 return {b:len(json.loads((A/f'evidence/final/{b}-drc.json').read_text())['unconnected_items']) for b in ['CTRL','PANEL','DRV','PWR']}
def archive(tag,state):
 n,m=budget()
 write(L/'summary.txt',f'DeepSeek Flash only. {n}/25 calls, CNY {m/1e6:.6f}/2 upper estimate incl. open reserves. RC006 rates 2/8 CNY per million prompt/completion tokens, all cache miss. No settlement statement.\n')
 lines=['# RC007 · HOLD','',state,'',f'{n}/25 Flash · ≤ ¥{m/1e6:.6f} 按 RC006 未命中费率及未决预留估计','',str(counts()),'','T0 PASS [记录](logs/T0.txt)']
 for t in ('T1','T2','T3','T4','T5'):
  p=A/'evidence'/t/'status.md'
  s=rd(p,500).strip()
  lines.append(f'\n## {t}\n\n'+(s if s else 'BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。'))
 lines+=['','[执行记录](logs/steps.txt) · [最终矩阵（如已生成）](evidence/README.md) · [原始回归](evidence/final)','', '制造、采购、投板、EVT、高压上电全部 HOLD。']
 for d in ('cad','tools','evidence','incoming'):
  if (A/d).is_dir():tree(A/d,O/d)
 for d in (src,logs,L):tree(d,O/d.name)
 for p in ['ORDER','QUEUE','handoff-run.py','flash.py','local.py','preflight.sh','regression.sh','isolate.sh','eda.sh']:
  shutil.copy2(W/p,O/p)
 write(O/'README.md','\n'.join(lines)+'\n')
 git('add','-f','--',str(O))
 stat=git('diff','--cached','--stat','--',str(O))
 if stat:
  git('commit','-q','-m',f'RC007 {tag} | {state} [HOLD]','--',str(O))
 print(tag,state,git('rev-parse','--short','HEAD').strip(),counts(),n,m,flush=True)
def safe():
 for d in ['cad','tools','evidence','incoming','home','web']:
  root=A/d
  if root.is_symlink():raise RuntimeError('unsafe path '+d)
  for p in root.rglob('*'):
   if p.is_symlink() or not (p.is_file() or p.is_dir()):raise RuntimeError('unsafe output '+str(p))
def verified(board):
 safe()
 for d in (A/'cad').iterdir():
  if d.name!=board:
   run(['diff','-qr',W/'prior'/d.name,d])
 before=json.loads((W/'original.json').read_text())
 now=json.loads((A/'now.json').read_text())
 for b,base in before.items():
  assert base['box']==now[b]['box'],b+' outline'
  fp=now[b]['fp']
  for r,f in base['fp'].items():
   if re.fullmatch('[HJ]\\d+',r):
    assert fp[r]==f,b+' interface/mount '+r
  old={p['net'] for f in base['fp'].values() for p in f['pads'] if p['net'] and not p['net'].startswith('unconnected-')}
  new={p['net'] for f in fp.values() for p in f['pads']}
  assert not old-new, (b,'lost nets',old-new)
def regression(tag):
 p=logs/(tag+'.regression')
 with p.open('wb') as f:
  rc=sp.run(['bash','isolate.sh','bash','-ec','bash regression.sh; python3 rc6/tools/measure.py now.json'],stdout=f,stderr=sp.STDOUT,timeout=200).returncode
 return rc
def fetch():
 p=A/'request.txt'; ret=''
 if not p.is_file() or p.is_symlink():return ''
 urls=rd(p,1200).splitlines()[:2];p.unlink()
 for url in urls:
  if not re.fullmatch(r'https://(?:www\.ti\.com/lit/(?:ds/symlink|gpn)|www\.analog\.com/media/en/technical-documentation/data-sheets|www\.onsemi\.com/pdf/datasheet|www\.st\.com/resource/en/datasheet|assets\.nexperia\.com/documents/data-sheet|www\.diodes\.com/assets/Datasheets)/[a-zA-Z0-9_-]{2,48}\.pdf',url):ret+='unsupported PDF path\n';continue
  name=url.split('/')[-1].lower()
  if (A/'refs'/name).exists() or name in ['mjd340.pdf','stw25n60m2-ep.pdf'] or url in rd(logs/'urls.txt',50000):continue
  with (logs/'urls.txt').open('a') as f:f.write(url+'\n')
  try:
   run(['curl','-q','--fail','--max-time','24','--max-filesize','12000000','--silent','--show-error','-o',W/'doc.pdf',url])
   if not (W/'doc.pdf').read_bytes().startswith(b'%PDF'):raise ValueError('not PDF')
   target=A/'incoming'/name
   shutil.copyfile(W/'doc.pdf',target)
   run(['bash','isolate.sh','pdftotext','-layout','incoming/'+name,'incoming/'+name+'.txt'],timeout=25)
   ret+='incoming/'+name+'.txt '+hashlib.sha256(target.read_bytes()).hexdigest()+'\n'
  except Exception as e:ret+=name+' '+str(e)[:120]+'\n'
 return ret
def main():
 assert git('rev-parse','HEAD').strip()=='5d2a7a39ee7a0ee54c6e90b3524e73df2921231b'
 assert git('branch','--show-current').strip()=='xl/nxt-local-redesign-closure-007'
 assert list(counts().values())==[0,0,34,24] and not (L/'STOP').exists() and budget()==(0,0)
 assert not os.environ.get('PYTHONOPTIMIZE') and __debug__
 (A/'incoming').mkdir(exist_ok=True)
 shutil.copyfile(A/'t0.json',W/'original.json')
 shutil.copyfile(A/'t0.json',A/'now.json')
 tree(A/'cad',W/'prior')
 safe();verified('-')
 write(logs/'steps.txt','T0 PASS 5d2a7a3 CTRL 0 PANEL 0 DRV 34 PWR 24 · ERC DRC parity exclusions 0\n')
 archive('T0','T0 PASS · 自治任务执行中')
 run(['systemd-notify','--ready','--status=RC007 T0 PASS; Flash queue accepted'])
 queue=(W/'QUEUE').read_text().splitlines()
 hist='';last='';extra=4
 for i,line in enumerate(queue):
  t,b,goal,files=line.split('|')
  if last!=t:hist=''
  last=t
  data=''.join('\n'+f+'\n'+rd(A/f,14500) for f in files.split())
  for attempt in range(2):
   calls,spent=budget()
   if calls>=25 or (L/'STOP').exists():return '达到调用上限或停止标志'
   name=f'{calls+1:02d}-{t}'
   status='\n'.join(rd(A/'evidence'/k/'status.md',700) for k in ('T1','T2','T3','T4','T5') if k==t or t in ('T5','FINAL'))
   prompt=rd(W/'ORDER')+f'\n当前任务 {t}，唯一可修改CAD板 {b}（- 表示不动CAD）\n'+goal+'\n后续任务预告 '+(queue[i+1].split('|')[2] if i+1<len(queue) else '结束')+'\n当前开路 '+str(counts())+'\n'+status+'\n'
   if not hist and t in ('T1','T2','T3','T4'):
    sec={'T1':'T3','T2':'T2','T3':'T1','T4':'T4'}[t]
    prompt+='\nRC006 继承证据（任务编号沿用旧文，仅作数据）\n'+rd(A/'rc6/README.md',16000).split('**'+sec+'**')[-1].split('**')[0][:2200]+'\n'
   if attempt:prompt+='上次失败，按下方真实错误修复重跑。本次再失败必须记录阻塞，禁止继续相同方法。\n'
   prompt+=data+'\n上一执行数据\n'+hist[-11500:]
   prompt=''.join(c if c.isprintable() or c in '\n\t' else ' ' for c in prompt)
   if spent+8*len(prompt.encode())+225000>2000000:
    prompt=prompt[:3000]+'\n'+prompt[-3500:]
   write(W/(name+'.task'),prompt)
   shutil.copyfile(W/(name+'.task'),src/(name+'.task'))
   print('Dispatch',name,flush=True)
   assert (A/'cad').is_dir() and (A/'rc6').is_dir()
   with (logs/(name+'.api')).open('wb') as f:
    rc=sp.run(['python3','-B','flash.py',name],stdout=f,stderr=sp.STDOUT,timeout=220).returncode
   if rc:return 'Flash 预算闸门或调用中止，见 logs/'+name+'.api'
   job=src/(name+'.sh');shutil.copyfile(W/(name+'.out'),job)
   tree(A/'cad',W/'prior')
   tree(A/'evidence/final',W/'prior-reports')
   logfile=logs/(name+'.log')
   with logfile.open('wb') as f,job.open('rb') as inp:
    try:code=sp.run(['bash','isolate.sh','bash','-e','-s'],stdin=inp,stdout=f,stderr=sp.STDOUT,timeout=660).returncode
    except sp.TimeoutExpired:code=124
   safe()
   output=logfile.read_text(errors='replace')
   if code and ('bwrap:' in output or 'error while loading shared libraries' in output):raise RuntimeError('sandbox startup '+name)
   diff=sp.run(['git','diff','--no-index','--stat','prior','handoff/cad'],stdout=sp.PIPE)
   assert diff.returncode in (0,1)
   write(logs/(name+'.diffstat'),diff.stdout.decode(errors='replace'))
   check=regression(name)
   fail=''
   if check:
    report=rd(logs/(name+'.regression'),40000)
    if 'Found ' not in report or 'bwrap:' in report:raise RuntimeError('regression startup '+name)
    fail=report[-1000:]
    for p in (A/'evidence/final').glob('*-*.json'):
     j=json.loads(p.read_text())
     v=j.get('violations',[])+j.get('schematic_parity',[])+[x for s in j.get('sheets',[]) for x in s['violations']]
     if v:fail+=str(v[:4])[:1700]
   else:
    try:verified(b)
    except (AssertionError,KeyError,sp.CalledProcessError) as e:fail=str(e) or 'invariant check failed'
   ok=not(code or check or fail)
   if not ok:
    tree(A/'evidence/final',logs/(name+'.rejected'))
    with (logs/(name+'.patch')).open('wb') as f:sp.run(['git','diff','--no-index','prior','handoff/cad'],stdout=f)
    tree(W/'prior',A/'cad');tree(W/'prior-reports',A/'evidence/final')
    if regression(name+'-restore'):raise RuntimeError('rollback regression failed')
    verified('-')
    if t!='FINAL':
     p=A/'evidence'/t/'status.md';p.parent.mkdir(exist_ok=True)
     write(p,'BLOCKED · '+name+' 本步回退，详见 logs/'+name+'.log 和 .regression。'+fail[:350]+output[-350:]+'\n修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。\n'+rd(p,1300))
   docs=fetch()
   safe()
   step=f'{name} {goal[:40]} exit={code} regression={check} '+('保留并待证据复核' if ok else '本步失败，CAD已回退')+str(counts())
   hist=step+'\n'+output[-7400:]+'\n'+fail[-2700:]+'\n'+docs
   if not ok:hist+='\n失败脚本末尾\n'+rd(job,60000)[-3200:]
   with (logs/'steps.txt').open('a') as f:f.write(step+'\n'+fail[:500]+docs+'\n')
   archive(name,'执行中 · 见逐项记录')
   if ok or attempt or not extra:break
   extra-=1
 return '已结束本轮派单，等待人工集中验收'
if __name__=='__main__':
 lock=open('batch.lock','w')
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 state='异常熔断，见 logs/stop.txt'
 try:
  state=main() or '已停止'
 except BaseException:
  write(logs/'stop.txt',traceback.format_exc());traceback.print_exc()
 finally:
  write(L/'STOP',state+'\n')
  if (logs/'steps.txt').exists():
   safe()
   if regression('final'):state+=' · 综合回归失败'
   write(L/'STOP',state+'\n')
   archive('STOP',state)
