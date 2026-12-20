# Exercise the ledger guard using a private temporary ledger and no socket.
import tempfile,pathlib,json,subprocess,sys
P=pathlib.Path
s=P('source/repair/flash_559c55e.py').read_text().split('c=http.client.HTTPSConnection')[0].replace('import sys,json,fcntl,pathlib,time,http.client,local,hashlib','import sys,json,fcntl,pathlib,time,http.client,hashlib').replace('local.safe_content(body)','pass')
for n,amount,stop,ok in [(124,800000,False,True),(125,800000,False,False),(29,1999999,False,False),(29,740000,True,False)]:
 with tempfile.TemporaryDirectory() as temp:
  w=P(temp)
  (w/'source/repair').mkdir(parents=True)
  (w/'source/repair/protocol.txt').write_text('test')
  (w/'x.task').write_text('fixture')
  (w/'ledger').mkdir()
  for i in range(n):(w/f'ledger/{i}.json').write_text(json.dumps({'micro':amount if i==0 else 0}))
  if stop:(w/'ledger/STOP').touch()
  p=subprocess.run([sys.executable,'-c',s,'x'],cwd=w,capture_output=True)
  assert (p.returncode==0)==ok and (w/'ledger/x.json').exists()==ok
  print('PASS',n,amount,stop,'allow' if ok else 'blocked')
