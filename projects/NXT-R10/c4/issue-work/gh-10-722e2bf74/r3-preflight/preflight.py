"""Run in a checkout with KiCad 9.0.2 and the R3 toolchain. Only writes adjacent JSON."""
from pathlib import Path
import base64, zlib, hashlib, json, os, shutil, subprocess, tempfile, sys
out=Path(__file__).resolve().parent
root=out.parents[5]
review='fac5a8cd1775744d632bb31b4a5ea84ffcda29b1'
eng='3b276ec8b833427f59e3ae4078f42f5be28c5b66'
r=Path('projects/NXT-R10/c4/issue-work/gh-8-148463a7c/r3')
def git(*args):
    return subprocess.check_output(['git',*args],cwd=root,timeout=30)
def sha(x):
    return hashlib.sha256(x).hexdigest()
def hashes():
    return {str(f.relative_to(root)):sha(f.read_bytes()) for f in sorted((root/r).rglob('*')) if f.is_file()}
def put(name,data):
    raw=(json.dumps(data,ensure_ascii=False,sort_keys=True,indent=1)+'\n').encode()
    (out/name).write_bytes(raw)
    return sha(raw)
def main():
    assert git('rev-parse',review+'^').decode().strip()==eng
    assert not git('diff',eng,review,'--',str(r/'cad'))
    before=hashes()
    assert set(before)==set(git('ls-tree','-r','--name-only',review,str(r)).decode().splitlines())
    proof={}
    for rev in (review,eng):
        for path in [None,'',*[str(p) for p in r.parents if str(p)!='.'],str(r),str(r/'cad'),*git('ls-tree','-dr','--name-only',rev,str(r)).decode().splitlines()]:
            key=rev if path is None else rev+':'+path
            typ='commit' if path is None else 'tree'
            proof[key]=base64.b64encode(git('cat-file',typ,key)).decode()
    version=subprocess.check_output(['kicad-cli','version'],timeout=8).decode().strip()
    assert version=='9.0.2'
    meta=dict(review_commit=review,engineering_commit=eng,git_objects=proof,before=before,
              python=sys.version.split()[0],kicad=version,runtime='5fdfcfe241ffadc9b886e6be01787d4480082222',
              intake_runtime='a584f92357d6224ca0622fa00cac4ca164452287',
              scope='R3 reproduction only. #9 compiler/dashboard not generic. Supervised #10. NON-RELEASE',
              holds='SCHEMATIC_FREEZE PCB_ROUTING FAB_READY PROCUREMENT MANUFACTURING FAB EVT HV_POWER_ON',
              checkpoints=[a for a in json.loads((root/r/'evidence/dashboard/artifacts.json').read_bytes())['data']
                           if a['task'].split('-')[-1] in ('route','pack','pinout')])
    raw={}
    with tempfile.TemporaryDirectory() as td:
        copy=Path(td)/'snapshot'
        shutil.copytree(root/'projects/NXT-R10',copy/'projects/NXT-R10')
        shutil.copytree(root/'docs/source_scans',copy/'docs/source_scans')
        work=copy/r
        for n in ('CTRL','DRV','PANEL','PWR'):
            pcb=f'cad/{n}/NXT-{n}.kicad_pcb'
            cmd=['kicad-cli','pcb','drc','--format','json','--all-track-errors','--schematic-parity',
                 '--exit-code-violations','-o',n+'.json',pcb]
            res=subprocess.run(cmd,cwd=work,timeout=25)
            data=(work/(n+'.json')).read_bytes()
            settings=json.loads((work/pcb).with_suffix('.kicad_pro').read_bytes())
            ds=settings['board']['design_settings']
            raw[n]=dict(argv=cmd,exit=res.returncode,sha256=sha(data),raw_zlib_b64=base64.b64encode(zlib.compress(data,9)).decode(),
                        rules=ds['rules'],severity=ds['rule_severities'],net_settings=settings['net_settings'])
            drc=json.loads(data)
            assert res.returncode==5 and not drc['schematic_parity']
            meta[n.lower()+'_unconnected']=len(drc['unconnected_items'])
        cmd=['bash','-x','evidence/rebuild.sh']
        proc=subprocess.run(cmd,cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=160)
        log=proc.stdout.replace(str(work).encode(),b'$R3')
        if proc.returncode:
            sys.stderr.buffer.write(log[-1800:])
            raise RuntimeError('rebuild failed')
        results=(work/'evidence/results.json').read_bytes()
        assert json.loads(results)==json.loads((root/r/'evidence/results.json').read_bytes())
        meta['rebuild']=dict(argv=cmd,exit=proc.returncode,results=json.loads(results),results_sha256=sha(results),
                             log_b64=base64.b64encode(log).decode(),log_sha256=sha(log))
        for n,a in raw.items():
            rebuilt=(work/'evidence'/f'{n}.drc.json').read_bytes()
            a['rebuilt_sha256']=sha(rebuilt)
            a['rebuilt_zlib_b64']=base64.b64encode(zlib.compress(rebuilt,9)).decode()
            a['pcb_rebuilt_sha256']=sha((work/'cad'/n/f'NXT-{n}.kicad_pcb').read_bytes())
    meta['after']=hashes()
    assert before==meta['after']
    meta['r3_source_changes']=len(set(before.items())^set(meta['after'].items()))
    meta['report_sha256']=put('drc-baseline.json',raw)
    put('preflight.json',meta)
if __name__=='__main__':
    main()
