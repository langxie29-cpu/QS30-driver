import csv, re, os
base='../PMR-017'
rows=[r for r in csv.DictReader(open(f'{base}/positions.csv',encoding='utf-8-sig')) if (r.get('kind') or '').strip().upper()=='PLACEHOLDER']
pat_mpn=re.compile(r'\(property "MPN" "([^"]*)"'); pat_fp=re.compile(r'\(property "Footprint" "([^"]*)"')
out=[]
for r in rows:
    b,ref,mpn=r['board'].strip(),r['ref'].strip(),(r.get('mpn') or '').strip()
    bom={(x['ref'].strip(),x['mpn'].strip(),x['footprint'].strip()) for x in csv.DictReader(open(f'{base}/cad/{b}/BOM.csv',encoding='utf-8-sig'))}
    sch=open(f'{base}/cad/{b}/NXT-{b}.kicad_sch',encoding='utf-8-sig').read()
    parts={}
    # 逐段解析: Reference后属性块, 取MPN/Footprint
    for seg in sch.split('(property "Reference" "')[1:]:
        rn=seg[:seg.index('"')].strip()
        m=pat_mpn.search(seg); f=pat_fp.search(seg)
        parts.setdefault(rn,(m.group(1) if m else '', f.group(1) if f else ''))
    pcb=open(f'{base}/cad/{b}/NXT-{b}.kicad_pcb',encoding='utf-8-sig').read()
    pcbmap={}
    for seg in pcb.split('(footprint "')[1:]:
        fp=seg[:seg.index('"')]
        for m in re.finditer(r'\(property "Reference" "([^"]*)"',seg):
            pcbmap.setdefault(m.group(1),fp)
    sm=parts.get(ref,('','')); pf=pcbmap.get(ref,'')
    ok_bom=[x for x in bom if x[0]==ref]
    e1=bool(ok_bom) and all(x[1]==mpn for x in ok_bom)
    e2=bool(sm[0]) and sm[0]==mpn
    e3=bool(sm[1]) and bool(pf) and pf in {x[2] for x in ok_bom if x[1]==mpn} and pf==sm[1]
    if e1 and e2 and e3: status='MATCH_ONLY_HOLD'; ev=f'BOM:{mpn}|SCH:MPN={sm[0]},FP={sm[1]}|PCB:FP={pf}'
    else: status='REJECT'; ev=f'BOM:{ok_bom}|SCH:MPN={sm[0]},FP={sm[1]}|PCB:FP={pf}'
    out.append({'board':b,'ref':ref,'mpn':mpn,'status':status,'evidence':ev})
w=csv.DictWriter(open('constraints.csv','w',newline='',encoding='utf-8'),fieldnames=['board','ref','mpn','status','evidence']); w.writeheader(); w.writerows(out)
print('\n'.join(f"{o['ref']}:{o['status']}" for o in out))
assert len(out)==7 and all(o["status"]=="MATCH_ONLY_HOLD" for o in out)
assert {(o["board"],o["ref"]) for o in out}=={("PWR",f"R{i}") for i in range(56,60)}|{("PANEL",f"J{i}") for i in range(2,5)}
