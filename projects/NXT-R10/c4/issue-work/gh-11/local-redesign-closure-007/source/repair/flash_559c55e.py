import sys,json,fcntl,pathlib,time,http.client,local,hashlib
from pathlib import Path
n=sys.argv[1];d=Path('ledger');f=d/(n+'.json');prompt=Path(n+'.task').read_text()
cap=int(sys.argv[2]) if len(sys.argv)>2 else 4200
assert __debug__ and 1<=cap<=8500
system=Path('source/repair/protocol.txt').read_text()
body=json.dumps(dict(model='deepseek-flash',messages=[dict(role='system',content=system),dict(role='user',content=prompt)],temperature=0,max_tokens=cap,thinking={'type':'disabled'}),ensure_ascii=False).encode()
local.safe_content(body)
reserve=2*(len(body)+4096)+8*cap
with open(d/'lock','w') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 assert len(list(d.glob('*.json')))<125 and sum(json.loads(x.read_text())['micro'] for x in d.glob('*.json'))+reserve<=2000000 and not f.exists() and not (d/'STOP').exists()
 a=dict(task=n,limit=cap,model='deepseek-flash',micro=reserve,request=hashlib.sha256(body).hexdigest())
 f.write_text(json.dumps(a))
c=http.client.HTTPSConnection('api.deepseek.com',timeout=180)
c.request('POST','/chat/completions',body,{'Content-Type':'application/json','Authorization':'Bearer '+local.credential('deepseek')})
r=c.getresponse();o=json.load(r);print(r.status)
if 'usage' not in o:print(o.get('error',{}).get('type'));exit(1)
u=o['usage'];a.update(input=u['prompt_tokens'],output=u['completion_tokens'],micro=u['prompt_tokens']*2+u['completion_tokens']*8)
f.write_text(json.dumps(a));print(a)
choice=o['choices'][0]
a['finish']=choice['finish_reason']
a['served']=o.get('model','')
f.write_text(json.dumps(a))
s=choice['message']['content'] or ''

Path(n+'.out').write_text(s)
