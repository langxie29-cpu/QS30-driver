"""Materialize ED004 from immutable QCA002. No writes to the input tree."""
from pathlib import Path
import shutil, hashlib, difflib, re
ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT.parents[1] / "gh-10-722e2bf74"
Q = BASE / 'qualification-criteria-audit-002'
F = BASE / 'footprint-qualification-001'
C = BASE / 'qualification-closure-003'
CAD = ROOT / 'cad'
OLD = 'Connector_JST:JST_VH_B4P-VH_1x04_P3.96mm_Vertical'
NEW = 'ED004:VH_244'
REFS = {'DRV':['J2'], 'PWR':['J5','J6','J7']}
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def reshape(s):
    assert s.count('(size 2.7 2.7)') == s.count('(drill 1.7)') == 4
    assert s.count('thru_hole circle') == 3
    return s.replace('(size 2.7 2.7)', '(size 2.44 2.7)').replace('thru_hole circle','thru_hole oval').replace('0.092593)', '0.102459)').replace('JST VH series connector,','ED004 candidate 2.44 x 2.70, JST VH series connector,')
def build(target):
    for line in (Q/'evidence/inputs/BASE.sha256').read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        if name.startswith('cad/'):
            assert sha(Q/name)==digest==sha(F/name), name
    shutil.copytree(Q/'cad',target)
    shutil.copytree(ROOT/'tools/ED004.pretty',target/'ED004.pretty')
    delta=[]
    for b,refs in REFS.items():
        d=target/b
        for name in [f'NXT-{b}.kicad_pcb', f'NXT-{b}.kicad_sch','BOM.csv','fp-lib-table']:
            p=d/name
            orig=p.read_bytes().decode()
            if name=='fp-lib-table':
                s=orig.rstrip()[:-1]+' (lib (name "ED004") (type "KiCad") (uri "${KIPRJMOD}/../ED004.pretty") (options "") (descr "ED004 non-release"))\n)\n'
            else:
                assert orig.count(OLD)==len(refs)
                s=orig.replace(OLD,NEW)
                if name.endswith('_pcb'):
                    def change(m):
                        chunk=m.group()
                        assert any(f'"Reference" "{r}"' in chunk for r in refs)
                        return reshape(chunk)
                    s,n=re.subn(r'\(footprint "'+NEW+r'".*?\n\t\)',change,s,flags=re.S)
                    assert n==len(refs)
                    delta.extend(difflib.unified_diff(orig.splitlines(True),s.splitlines(True),f'a/cad/{b}/{name}',f'b/cad/{b}/{name}'))
            p.write_bytes(s.encode())
        rules=['(version 1)']
        for ref in refs:
            rules.append(f"""(rule "ED004-{ref}-pad-gap"
 (condition "A.Type == 'Pad' && B.Type == 'Pad' && A.memberOfFootprint('{ref}') && B.memberOfFootprint('{ref}')")
 (constraint clearance (min 1.50mm)))""")
        for ref in refs:
            rules.append(f"""(rule "ED004-{ref}-external"
 (condition "A.Type == 'Pad' && A.memberOfFootprint('{ref}') && !B.memberOfFootprint('{ref}')")
 (constraint clearance (min 2.00mm)))""")
        (d/f'NXT-{b}.kicad_dru').write_text('\n'.join(rules)+'\n')
    return ''.join(delta)
if __name__=='__main__':
    (ROOT/'PCB.diff').write_text(build(CAD))
