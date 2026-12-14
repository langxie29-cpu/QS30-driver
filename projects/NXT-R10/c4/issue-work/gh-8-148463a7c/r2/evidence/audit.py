"""Offline check of the published tool chain evidence, no API credentials needed."""
from pathlib import Path
from hashlib import sha256
import json
import subprocess
import tempfile

root=Path(__file__).resolve().parent
read=lambda name:json.loads((root/name).read_text())
history=read('round1.json')
assert len(history['runs'])==10
assert all(r['request_matches']==r['tool_use']==r['http200']==10 and not r['changed'] for r in history['runs'])
tools=history['tools']
assert len(tools)==162 and len({t['ticket'] for t in tools})==100
assert sum(t['tool']=='shell' for t in tools)==103
assert sum(t['exit']==0 for t in tools)==100
assert sum(t['turn']<10 and t.get('cut_json',False) for t in tools)==35
assert all(t['request_hash_matches'] for t in tools)
print('R1 summary counts and execution records match')
gate=read('gate.json')
dag=read('dag.json')
assert {p['model'] for p in gate.values()}=={'deepseek-flash','glm-5.3-flash'}
for name,r in gate.items():
    patch=r['diff'].encode()
    ck=r['checkpoint']
    assert sha256(patch).hexdigest()==ck['sha256']
    assert r['worker']['result']['exit']==r['verify']['exit']==0
    assert 'Ran 1 test' in r['verify']['stdout']
    with tempfile.TemporaryDirectory() as directory:
        def git(*args,data=None):
            return subprocess.check_output(['git',*args],input=data,cwd=directory)
        git('init','-q')
        target=Path(directory)/'projects/NXT-R10/c4/README.md'
        target.parent.mkdir(parents=True)
        target.write_bytes((root.parents[3]/'README.md').read_bytes())
        git('add','-f','.')
        git('apply','--cached','-',data=patch)
        assert git('write-tree').decode().strip()==ck['tree']
        print(name,'exact Git tree replayed',ck['tree'])
nodes={t['id']:t for t in dag['nodes']}
assert len(nodes)==16
for n in nodes.values():
    assert all(nodes[k]['state']=='PASS' and nodes[k]['ended']<=n['created'] for k in n['deps'])
    if n['state']=='PASS':
        assert sorted(n['required'])==n['checkpoint']['changed']
        assert n['verifier']['exit']==0
for pool in dag['pools_micro_CNY']:
    assert pool['settled']+pool['remaining']+pool['reserved']==pool['ceiling']==20000000
print('R2 ordering, ownership and provider balances OK')
