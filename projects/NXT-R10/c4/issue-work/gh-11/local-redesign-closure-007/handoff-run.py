"""Single RC007 batch using RC006's flash.py, isolate.sh and regression."""
from pathlib import Path as P
import subprocess as sp, os, shutil, json, re, traceback, hashlib, sys, fcntl
import local
sys.path.insert(0,str(P.cwd()/"source/repair"))
from evidence_gate import snapshot,assess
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
 write(L/'summary.txt',f'DeepSeek Flash only. {n}/125 calls, CNY {m/1e6:.6f}/2 upper estimate incl. open reserves. RC006 rates 2/8 CNY per million prompt/completion tokens, all cache miss. No settlement statement.\n')
 lines=['# RC007 · HOLD','',state,'',f'{n}/125 Flash · ≤ ¥{m/1e6:.6f} 按 RC006 未命中费率及未决预留估计','',str(counts()),'','T0 PASS [记录](logs/T0.txt)']
 for t in ('T1','T2','T3','T4','T5'):
  p=A/'evidence'/t/'status.md'
  s=rd(p,500).strip()
  lines.append(f'\n## {t}\n\n'+(s if s else 'BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。'))
 if (logs/'blocked.txt').exists():lines.extend(['','[未完成步骤](logs/blocked.txt)'])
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
 assert git('rev-parse','HEAD').strip()=='8949a2fae0380d03a49ed08b84b93c55613b6d71'
 assert git('branch','--show-current').strip()=='xl/nxt-local-redesign-closure-007'
 assert list(counts().values())==[0,0,34,24] and not (L/'STOP').exists() and budget()==(29,749430)
 assert not os.environ.get('PYTHONOPTIMIZE') and __debug__
 assert json.loads((A/'evidence/repair/smoke.json').read_text())['ok']
 run(['diff','-qr',A/'cad',O/'cad'])
 run(['diff','-qr',A/'cad',A/'baseline'])
 tree(A/'cad',W/'prior')
 safe();verified('-')
 queue=(W/'QUEUE').read_text().splitlines()
 notes=(src/'repair/notes.txt').read_text().splitlines()
 plan=(src/'repair/plan.tsv').read_text().splitlines()
 assert len(plan)==len(notes)==len(queue)==21
 legacy=A/'evidence/legacy';legacy.mkdir(exist_ok=True)
 for t in ('T1','T2','T3','T4','T5'):
  d=A/'evidence'/t
  if d.exists() and not (legacy/t).exists():d.rename(legacy/t)
  d.mkdir(exist_ok=True)
 with (logs/'steps.txt').open('a') as f:f.write('\nRC007 resume 8949a2f · 026–029 Flash gate and tests PASS · logs/repair-tests.log · HOLD\n')
 archive('FIX','已通过故障回放和沙箱验证，续跑中')
 run(['systemd-notify','--ready','--status=RC007 recovery accepted; Flash only'])
 hist='';last='';bad=0;blocked=[]
 for i,line in enumerate(queue):
  t,b,goal,files=line.split('|')
  num,items,require,maxout=plan[i].split()
  assert int(num)==i+1
  prefix='evidence/'+(t+'/' if t!='FINAL' else '')
  targets=[prefix+x for x in items.split(',')]
  if last!=t:hist=''
  last=t
  must=bool(int(require))
  if t=='T5' and b!='-' and counts()[b]==0:must=False;goal='该板已零开路，禁止盲目再布线，复核几何与网络，写证据。'
  data=''.join('\n'+f+'\n'+rd(A/f,4200 if f.endswith('.py') else 2700) for f in files.split())
  if i==0:data=data.split('rc6/tools/protect.py')[0]+'\n'+rd(A/'rc6/evidence/T4v2/numeric.csv',1700)
  if i in (13,14):data=rd(A/'rc6/tools/increment.py',1200)
  if i==5:data=rd(A/'rc6/evidence/array/MJD340-13.kicad_mod')+rd(A/'evidence/T1/geometry.csv',1700)
  reason='';passed=False
  for attempt in range(4):
   calls,spent=budget()
   if calls>=125 or (L/'STOP').exists():return '调用上限或停止标志'
   # Reserve a share for every pending task and the consolidated report.
   if attempt and 2000000-spent<62000+(len(queue)-i-1)*32500:break
   if attempt>=2 and (not must or 2000000-spent<100000+(len(queue)-i-1)*38000):break
   name=f'{calls+1:03d}-{t}'
   status='\n'.join(rd(A/'evidence'/k/'status.md',460) for k in ('T1','T2','T3','T4','T5') if k==t or t=='FINAL')
   cap=int(maxout)
   if attempt and 'length' in reason:cap=min(8500,cap+2000)
   if attempt>=2:cap=min(cap,5300)
   current=counts()
   prompt=rd(W/'ORDER')+f'\n本步 {num}/21 {t}。唯一可修改CAD板 {b}（- 禁改板）。当前开路 {current}。\n'+goal+'\n'+notes[i]+'\n'
   prompt+='本次程序必须生成以下确切文件（CSV需表头和等宽数据行，md有实质正文）：'+', '.join(targets)+'。'
   if must:prompt+='本步需实际修改目标原生PCB或原理图。'
   if attempt:prompt+='\n修复上一次具体失败，利用留存tools脚本，禁止只读探查。失败时CAD已回退。'
   if attempt>=2:prompt+='之前方案已失败两次，必须更换技术方法，聚焦可检验最小局部实施。如无新方法则在状态文件写具体几何障碍，退出码 65。'
   prompt+=f'\n完整程序上限{cap} tokens，建议不超过{int(cap*.65)}。程序必须以单独的 # RC007_PY 开头和单独的 # END_RC007 结束，无任何其他包裹。\n'+status+'\n'
   if not hist and t in ('T1','T2','T3','T4'):
    sec={'T1':'T3','T2':'T2','T3':'T1','T4':'T4'}[t]
    prompt+='\nRC006 继承证据\n'+rd(A/'rc6/README.md',16000).split('**'+sec+'**')[-1].split('**')[0][:1650]+'\n'
   prompt+=(data if not attempt else '')+'\n上一步输出数据\n'+hist[-6900:]
   prompt=''.join(c if c.isprintable() or c in '\n\t' else ' ' for c in prompt)
   prompt=re.sub(r'(?i)DSML|｜','',prompt)
   available=2000000-spent-2*len(prompt.encode())-14500
   cap=min(cap,available//8)
   if cap<1000:return '达到费用预留边界，停止派单'
   write(W/(name+'.task'),prompt)
   shutil.copyfile(W/(name+'.task'),src/(name+'.task'))
   print('Dispatch',name,'step',num,flush=True)
   assert (A/'cad').is_dir() and (A/'rc6').is_dir()
   with (logs/(name+'.api')).open('wb') as f:
    rc=sp.run(['python3','-B','flash.py',name,str(cap)],stdout=f,stderr=sp.STDOUT,timeout=220).returncode
   if rc:return 'Flash 预算或接口中止，见 logs/'+name+'.api'
   rec=json.loads((L/(name+'.json')).read_text())
   if rec.get('served')!='deepseek-flash':return '返回模型不匹配，停止派单'
   raw=src/(name+'.out');shutil.copyfile(W/(name+'.out'),raw)
   result=sp.run(['python3','-I',src/'repair/gate.py',raw,rec['finish'],'stdout'],capture_output=True,timeout=12)
   if result.returncode:
    bad+=1
    reason='代码准入拒绝 '+rec['finish']+' '+result.stderr.decode(errors='replace')[:160]
    hist=reason+'。未执行。下步用更短完整Python重写，禁止工具标签和围栏。'
    with (logs/'steps.txt').open('a') as f:f.write(name+' '+hist+'\n')
    archive(name,'拒绝不完整程序，CAD未触碰')
    if bad>=2:return '连续两次代码准入失败，已熔断 '+reason
    continue
   bad=0
   job=src/(name+'.py');job.write_bytes(result.stdout)
   shutil.copyfile(job,A/'tools'/job.name)
   tree(A/'cad',W/'prior')
   tree(A/'evidence/final',W/'prior-reports')
   before=snapshot(A)
   statpath=A/'evidence'/t/'status.md'
   prev=rd(statpath,3000)
   logfile=logs/(name+'.log')
   with logfile.open('wb') as f:
    try:code=sp.run(['bash','isolate.sh','python3','tools/'+job.name],stdin=sp.DEVNULL,stdout=f,stderr=sp.STDOUT,timeout=660).returncode
    except sp.TimeoutExpired:code=124
   safe()
   output=logfile.read_text(errors='replace')
   if code and ('bwrap:' in output or 'error while loading shared libraries' in output):raise RuntimeError('sandbox startup '+name)
   diff=sp.run(['git','diff','--no-index','--stat','prior','handoff/cad'],stdout=sp.PIPE)
   assert diff.returncode in (0,1)
   write(logs/(name+'.diffstat'),diff.stdout.decode(errors='replace'))
   evidence,why=assess(A,before,b,targets,must)
   check=regression(name)
   fail=''
   if check:
    report=rd(logs/(name+'.regression'),40000)
    if 'Found ' not in report or 'bwrap:' in report:raise RuntimeError('regression startup '+name)
    fail=report[-460:]
    for p in (A/'evidence/final').glob('*-*.json'):
     j=json.loads(p.read_text())
     v=j.get('violations',[])+j.get('schematic_parity',[])+[x for s in j.get('sheets',[]) for x in s['violations']]
     if v:fail+=str(v[:4])[:1550]
   else:
    try:verified(b)
    except (AssertionError,KeyError,sp.CalledProcessError) as e:fail=str(e) or 'invariant check failed'
    if t=='T5' and must and counts()[b]>=current[b]:fail+=' 未减少目标开路'
   passed=not(code or check or fail) and evidence
   reason=f'exit={code} regression={check} '+why+' '+fail
   if not passed:
    tree(A/'evidence/final',logs/(name+'.rejected'))
    with (logs/(name+'.patch')).open('wb') as f:sp.run(['git','diff','--no-index','prior','handoff/cad'],stdout=f)
    tree(W/'prior',A/'cad');tree(W/'prior-reports',A/'evidence/final')
    if regression(name+'-restore'):raise RuntimeError('rollback regression failed')
    verified('-')
    for target in targets:
     p=A/target
     if p.is_file():
      shutil.copyfile(p,logs/(name+'.trial-'+p.name))
      if (O/target).is_file():shutil.copy2(O/target,p)
      else:p.unlink()
    if t!='FINAL':
     write(logs/(name+'.status'),rd(statpath,4000))
     write(statpath,prev)
   docs=fetch()
   safe()
   step=f'{name} step {num} {goal[:25]} '+('已收集，待复核' if passed else '本步回退')+str(counts())
   hist=step+'\n'+output[-3800:]+'\n'+reason[-2100:]+'\n'+docs
   if not passed:hist+='\n失败程序 tools/'+job.name+' 可读取、修复并重新执行。末段\n'+rd(job,60000)[-1650:]
   with (logs/'steps.txt').open('a') as f:f.write(step+'\n'+reason[:800]+'\n'+docs+'\n')
   write(A/'evidence/dispatch.txt',rd(logs/'steps.txt',120000).split('RC007 resume')[-1])
   archive(name,'执行中 · 见逐项记录')
   if passed or code==65:break
  if not passed:
   item=f'{num} {t} BLOCKED '+','.join(targets)+' '+reason[:360]+' 见 logs/'+name+'.log 及 .regression，修复本步首个失败后重放并核对目标差异。'
   blocked.append(item)
   write(logs/'blocked.txt','\n'.join(blocked)+'\n')
   if t!='FINAL':
    p=A/'evidence'/t/'status.md'
    write(p,'BLOCKED '+item+'\n'+rd(p,1000))
 return '结束本批，待人工复核。未收齐产物的步骤 '+str(len(blocked))
if __name__=='__main__':
 lock=open('batch.lock','w')
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 state='异常熔断，见 logs/stop.txt'
 try:
  state=main() or '已停止'
 except BaseException:
  write(logs/'stop.txt',traceback.format_exc());traceback.print_exc();raise
 finally:
  write(L/'STOP',state+'\n')
  if (logs/'steps.txt').exists() and not (logs/'stop.txt').exists():
   safe()
   if regression('final'):state+=' · 综合回归失败'
   write(L/'STOP',state+'\n')
   archive('STOP',state)
