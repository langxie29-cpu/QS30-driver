import sys,json,fcntl,pathlib,time,http.client,local,hashlib
from pathlib import Path
n=sys.argv[1];d=Path('ledger');f=d/(n+'.json');prompt=Path(n+'.task').read_text()
body=json.dumps(dict(model='deepseek-flash',messages=[dict(role='user',content=prompt)],temperature=0,max_tokens=9500,thinking={'type':'disabled'}),ensure_ascii=False).encode()
local.safe_content(body)
reserve=2*(len(body)*4+65536)+8*9500
with open(d/'lock','w') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 assert len(list(d.glob('*.json')))<25 and sum(json.loads(x.read_text())['micro'] for x in d.glob('*.json'))+reserve<=2000000 and not f.exists() and not (d/'STOP').exists()
 a=dict(task=n,model='deepseek-flash',micro=reserve,request=hashlib.sha256(body).hexdigest())
 f.write_text(json.dumps(a))
c=http.client.HTTPSConnection('api.deepseek.com',timeout=180)
c.request('POST','/chat/completions',body,{'Content-Type':'application/json','Authorization':'Bearer '+local.credential('deepseek')})
r=c.getresponse();o=json.load(r);print(r.status)
if 'usage' not in o:print(o.get('error',{}).get('type'));exit(1)
u=o['usage'];a.update(input=u['prompt_tokens'],output=u['completion_tokens'],micro=u['prompt_tokens']*2+u['completion_tokens']*8)
f.write_text(json.dumps(a));print(a)
s=o['choices'][0]['message']['content'].strip()
if s.startswith('```'):s=s.split('\n',1)[1].rsplit('```',1)[0]
Path(n+'.out').write_text(s)
