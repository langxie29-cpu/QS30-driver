from pathlib import Path as P
import tempfile,subprocess as s,json
from evidence_gate import snapshot,assess
with tempfile.TemporaryDirectory() as d:
 root=P(d)
 def check(content,expected=False,finish="stop"):
  raw=root/'raw'
  raw.write_text(content)
  result=s.run(['python3','-I','source/repair/gate.py',raw,finish,'stdout'],capture_output=True)
  assert result.returncode==(0 if expected else 42),(content[:50],result.stderr)
  assert bool(result.stdout)==expected
  return result.stdout
 old=sorted(P('source').glob('[0-9][0-9]-*.sh'))
 assert len(old)==25
 polluted=0
 for p in old:
  text=p.read_text()
  check(text)
  if 'DSML' in text:
   polluted+=1
   check('# RC007_PY\nprint(1)\n# '+text.split('DSML')[0][-3:]+'DSML'+text.split('DSML')[1][:5]+'\n# END_RC007')
 print('historical rejected',len(old),'with DSML',polluted)
 ok='# RC007_PY\nprint("工作目录", 5<9)\n# END_RC007'
 check(ok,True)
 check(ok,finish='length')
 for t in [ok[:-2],ok+' trailing',ok+ok,ok.replace('print(','print(('),ok.replace('print','\x00'),ok.replace('print','<tool_call>'),ok.replace('print','</｜｜DSML｜｜ parameter>')]:
  check(t)
 print('complete control accepted, 8 malformed/truncated cases rejected')
 target='evidence/T1/row.csv';board='cad/DRV/NXT-DRV.kicad_pcb'
 for f in [target,board]:(root/f).parent.mkdir(parents=True,exist_ok=True)
 before=snapshot(root)
 def valid(require=False):return assess(root,before,'DRV',[target],require)[0]
 (root/'evidence/T1/status.md').write_text('PASS')
 assert not valid()
 for x in ['','a,b\n','a,b\n1,2,3\n']:
  (root/target).write_text(x);assert not valid()
 (root/target).write_text('a,b\n1,2\n')
 assert valid() and not valid(True)
 (root/board).write_text('fixture')
 assert valid(True)
 before=snapshot(root)
 assert not valid()
 print('no-op, status-only, invalid CSV, absent CAD, unchanged rejected; both positive controls accepted')
 for raw in sorted(P('source').glob('027-*.out')):
  check(raw.read_text(),True)
