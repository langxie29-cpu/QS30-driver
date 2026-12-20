import subprocess as sp, json, pathlib, tempfile
P=pathlib.Path
def run(path,finish,ok,old=False):
 r=sp.run(['python3','-I','source/repair/'+('gate_559c55e' if old else 'gate')+'.py',path,finish,'stdout'],capture_output=True)
 assert r.returncode==(0 if ok else 42) and bool(r.stdout)==ok,(path,r.stderr)
 return r.stdout if ok else r.stderr
for n in ('033','034'):
 file=P(f'source/{n}-T4.out');finish=json.loads(P(f'ledger/{n}-T4.json').read_text())['finish']
 print(n,'old',run(file,finish,False,True))
 result=run(file,finish,n=='034')
 if n=='034':assert result.decode().strip()=='\n'.join(file.read_text().splitlines()[1:-1]).strip()
 else:run(file,'stop',False)
 print(n,'new',len(result) if n=='034' else result)
with tempfile.TemporaryDirectory() as d:
 p=P(d)/'tmp'
 def test(s,ok=False,f='stop'):
  p.write_text(s);return run(p,f,ok)
 wrap=lambda s:'# RC007_PY\n'+s+'\n# END_RC007'
 block=lambda s:'```python\n'+s+'\n```'
 a='print("ok")'
 for s in [block(wrap(a)),wrap(block(a)),block(wrap(a)).replace('`','~'),wrap(a).replace('\n','\r\n')]:
  assert test(s,True)==(a+'\n').encode()
  test(s,False,'length')
 for s in [block(wrap(a))[:-3],block(wrap(a))+'\n'+block(a),wrap('import socket'),wrap('import os;os.system("true")'),wrap('exec("pass")'),wrap('import subprocess;subprocess.run(["curl","x"])'),wrap('#only'),wrap(a+'\n# ```'),wrap(a)[:-1],wrap('print("""x')]:test(s)
 print('PASS envelopes, syntax, dangerous and incomplete controls')
