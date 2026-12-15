"""Independent, offline verification of Git objects, native CAD, raw reports and rebuild."""
import os, shutil, base64, collections, hashlib, json, subprocess, tempfile, zlib
from pathlib import Path
d=Path(__file__).resolve().parent
root=d.parents[5]
r=Path('projects/NXT-R10/c4/issue-work/gh-8-148463a7c/r3')
review='fac5a8cd1775744d632bb31b4a5ea84ffcda29b1'
eng='3b276ec8b833427f59e3ae4078f42f5be28c5b66'
p=json.loads((d/'preflight.json').read_bytes())
def digest(data):
    return hashlib.sha256(data).hexdigest()
def oid(kind,raw):
    return hashlib.sha1(f'{kind} {len(raw)}\0'.encode()+raw).hexdigest()
def obj(k):
    return base64.b64decode(p['git_objects'][k],validate=True)
def entries(tree):
    while tree:
        field,rest=tree.split(b'\0',1)
        mode,name=field.decode().split(' ',1)
        yield mode,name,rest[:20].hex()
        tree=rest[20:]
def check_tree(rev,path,expected):
    tree=obj(rev+':'+path)
    assert oid('tree',tree)==expected
    for mode,name,h in entries(tree):
        sub=str(Path(path)/name)
        if not (sub==str(r) or sub.startswith(str(r)+'/') or str(r).startswith(sub+'/')):
            continue
        if mode=='40000':
            check_tree(rev,sub,h)
        elif rev==review or sub.startswith(str(r/'cad')+'/'):
            f=root/sub
            assert mode in ('100644','100755') and not f.is_symlink()
            data=f.read_bytes()
            assert oid('blob',data)==h
            if rev==review:
                expected_files[sub]=digest(data)
expected_files={}
assert __debug__ and (p['review_commit'],p['engineering_commit'])==(review,eng)
assert obj(review).splitlines()[1]==b'parent '+eng.encode()
for rev in (review,eng):
    assert oid('commit',obj(rev))==rev
    check_tree(rev,'',obj(rev).splitlines()[0].split()[1].decode())
assert obj(eng+':'+str(r/'cad'))==obj(review+':'+str(r/'cad'))
assert {str(f.relative_to(root)) for f in (root/r).rglob('*') if f.is_file()}==set(expected_files)
assert expected_files==p['before']==p['after'] and p['r3_source_changes']==0
assert all((root/r/f).stat().st_size for f in ['README.md','RC1.md','mechanical/interface.json','dfm/REVIEW.md'])
assert all('## '+str(k)+' /' in (root/r/'evidence/owner-amendments.md').read_text() for k in range(12,16))
artifacts=json.loads((root/r/'evidence/dashboard/artifacts.json').read_bytes())['data']
assert {a['task'].split('-')[-1] for a in p['checkpoints']}=={'route','pack','pinout'}
for a in p['checkpoints']:
    assert a in artifacts and a['verified'] and a['published_in']==eng and a['commit']
    assert all(str(r/f) in expected_files for f in a['files'])
raw=(d/'drc-baseline.json').read_bytes()
assert digest(raw)==p['report_sha256']
reports=json.loads(raw)
rebuild=p['rebuild']
log=base64.b64decode(rebuild['log_b64'],validate=True)
assert digest(log)==rebuild['log_sha256'] and rebuild['exit']==0 and b'buck/check.py' in log
assert rebuild['results']==json.loads((root/r/'evidence/results.json').read_bytes())
assert subprocess.check_output(['kicad-cli','version'],timeout=5).strip()==b'9.0.2'
# Match the R3 rebuild, including the global MountingHole library in a clean HOME.
home=tempfile.TemporaryDirectory()
os.environ['HOME']=home.name
lib=Path(home.name)/'.config/kicad/9.0/fp-lib-table'
lib.parent.mkdir(parents=True)
libs=sorted(Path(os.environ['KICAD9_FOOTPRINT_DIR']).glob('*.pretty'))
assert libs
lib.write_text('(fp_lib_table (version 7)\n'+''.join(
    f' (lib (name "{f.stem}") (type "KiCad") (uri "{f}") (options "") (descr ""))\n' for f in libs)+')\n')
shutil.copytree(root/r/'cad',Path(home.name)/'cad')
for b,num in zip(['CTRL','DRV','PANEL','PWR'],[122,286,291,295]):
    rec=reports[b]
    assert num==p[b.lower()+'_unconnected']==rebuild['results'][b]['unconnected']
    assert rec['exit']==5 and (b+' DRC exit 5').encode() in log
    pcb=Path(home.name)/'cad'/b/f'NXT-{b}.kicad_pcb'
    settings=json.loads(pcb.with_suffix('.kicad_pro').read_bytes())
    ds=settings['board']['design_settings']
    assert rec['rules']==ds['rules'] and rec['severity']==ds['rule_severities']
    assert rec['net_settings']==settings['net_settings']
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)/'check.json'
        cmd=['kicad-cli','pcb','drc','--format','json','--schematic-parity','--all-track-errors',
             '--exit-code-violations','-o',str(target),str(pcb)]
        assert subprocess.run(cmd,timeout=12).returncode==5
        live=json.loads(target.read_bytes())
    for key,h in [('raw_zlib_b64','sha256'),('rebuilt_zlib_b64','rebuilt_sha256')]:
        content=zlib.decompress(base64.b64decode(rec[key],validate=True))
        assert digest(content)==rec[h]
        result=json.loads(content)
        for a in (live,result):
            assert a['source']==pcb.name and a['kicad_version']==p['kicad']=='9.0.2'
            assert not a['schematic_parity'] and len(a['unconnected_items'])==num
            assert all(i['type']=='unconnected_items' and i['severity']=='error' and len(i['items'])==2 for i in a['unconnected_items'])
            assert dict(collections.Counter(i['type'] for i in a['violations']))==rebuild['results'][b]['violations'],a['violations'][:1]
    print(b,num,'native, replay and rebuilt DRC agree')
print('Verified',len(expected_files),'R3 files. Digital baseline only.')
