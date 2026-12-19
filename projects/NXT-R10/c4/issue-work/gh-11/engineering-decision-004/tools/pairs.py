"""Trace QCA003 IDs to actual KiCad primitives. Engineering sensitivities only."""
from layout import ROOT, CAD, C, F, Q
from math import hypot
import csv, json, itertools, collections

VHI=1.01*(1+1728*1.001/(10*.999))
def read(p):
    with p.open(encoding='utf-8-sig') as f: return list(csv.DictReader(f))
def write(name,rows):
    with (ROOT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def resistor(ref):
    for start,R,n,t in [(29,576,3,.001),(33,499,3,.001),(37,442,3,.01),(45,220,2,.01),(47,220,2,.01)]:
        if start<=int(ref[1:])<start+n: break
    else: raise ValueError(ref)
    values=[R]*n+([10] if n==3 else [])
    i=int(ref[1:])-start
    nominal=173.8*R/sum(values)
    normal=short=power=0
    for signs in itertools.product([-1,1],repeat=len(values)):
        v=[a*(1+t*s) for a,s in zip(values,signs)]
        normal=max(normal,VHI*v[i]/sum(v))
        for j in range(len(v)):
            if i==j: continue
            ratio=v[i]/(sum(v)-v[j])
            short=max(short,VHI*ratio)
            power=max(power,(250*ratio)**2/v[i])
    return nominal,normal,short,power

def gap(a,b):
    # axis-aligned rounded rectangles, including circles/ovals
    assert a[2] and set(a[2])&set(b[2]) and a[3]==b[3]=='pad'
    x,y,w,h=a[4]
    u,v,r,s=b[4]
    return round(hypot(max(abs(x-u)-w-r,0),max(abs(y-v)-h-s,0))-a[5]-b[5],5)
def analyze(geo):
    items=json.loads((C/'reconciliation.json').read_text())
    legacy={x['id']:x for x in read(F/'CLEARANCE-MATRIX.csv')}
    extended={(x['pcb'],x['pin1'],x['pin2']):x for x in read(F/'CONNECTOR-EXTENSION.csv')}
    previous={x['id']:x for x in read(Q/'VOLTAGE-STRESS-MATRIX.csv')}
    assert len(legacy)==77 and len(extended)==12 and len(previous)==89
    assert len(items)==len({x['id'] for x in items})==89 and {x['id'] for x in items}==set(previous)
    rows=[]
    for x in items:
        key,b,ref,mpn=x['id'],x['pcb'],x['ref'],x['mpn']
        a,z=x['pin_a'],x['pin_b']
        pads={p[0]:p for p in geo[b]['copper'] if p[3]=='pad'}
        pa,pb=pads[a],pads[z]
        edge=gap(pa,pb)
        before=float(x['edge_nominal_mm'])
        vh=ref.startswith('J')
        if vh:
            src=extended.pop((b,a,z))
            assert (src['net1'],src['net2'])==(pa[1],pb[1]) and before==1.26 and edge==1.52
        else:
            src=legacy.pop(key)
            assert (src['net_a'],src['net_b'])==(pa[1],pb[1]) and before==edge
        nominal,normal,short,power=173.8,VHI,'NA','NA'
        decision='KEEP-CONDITIONAL'
        process='factory reflow'
        coat='T1 pending / PD2 fallback'
        if vh:
            decision='MODIFY'
            group='VH'
            process='factory PTH'
            coat='bare PD2 / no contact credit'
            model='floating segment, full span sensitivity'
            lead='contact unknown; confined tails 2.060'
            alt='锁成品孔和焊料包络，核配对端子和胶壳。失败换原厂跳针大节距连接器'
        elif b=='DRV':
            group='K'
            model='off K at bus, B/E at 0'
            lead='unknown C-B/C-E heel; S8'
            alt='锁晶导受控图，底部与根部验证 Type 1。失败改宽脚距高压 NPN 并复核驱动和散热'
        elif ref=='Q2':
            group='SW'
            decision='BLOCKED'
            process='factory PTH'
            model='off SW=bus+0.85, gate/source at 0'
            nominal+=.85
            normal+=.85
            lead='straight parallel 1.520; no forming credit'
            alt='原厂受控错列成形并重做三孔或换宽脚距 MOS，复核散热片/栅驱/SOA/寄生'
        elif ref.startswith('R'):
            group='BLEED' if int(ref[1:])>=45 else 'DIV'
            model='intact / other element short at fixed bus'
            nominal,normal,short,power=resistor(ref)
            assert abs(normal-float(previous[key]['normal_static_screen_V']))<.0001
            lead='unknown end caps; S11-S13'
            alt='取得料号级端头与钢网图。失败换更长高压封装或增串数并重算分压、泄放与热降额'
        else:
            group=ref
            model='bus to GND'
            if ref=='C32': process='factory PTH'
            lead='confined tails 2.420; body unknown' if ref=='C32' else 'unknown end caps; S15'
            alt=('锁脚型、孔径和防爆口，失败换更高耐压大脚距电解' if ref=='C32' else '核实专用高压焊盘和偏压，失败换大尺寸高压 MLCC')
        # Budget illustrations are not guaranteed minima. See design basis.
        rows.append(dict(id=key,board=b,ref=ref,mpn=mpn,pair=a+' / '+z,net_a=pa[1],net_b=pb[1],
            rule=group,decision=decision,process=process,model=model,
            nominal_V=round(nominal,5),static_scenario_V=round(normal,5),
            other_short_fixed_bus_V=round(short,5) if isinstance(short,float) else short,
            other_short_at250_mW=round(power,4) if isinstance(power,float) else power,
            repetitive_peak_V='UNKNOWN',transient_V='UNKNOWN',single_fault_max_V='UNKNOWN',
            original_mm=before,copper_mm=edge,delta_mm=round(edge-before,5),
            copper_minus_2x020um_mm=round(edge-.04,5),solder_minus_2x120um_mm=round(edge-.24,5),
            lead_model_mm=lead,surface_flat_proxy_mm=edge,finished_air_mm='UNKNOWN',
            finished_creepage_mm='UNKNOWN',coating=coat,bare_copper_target_margin_mm=round(edge-1.5,5),
            coated_copper_target_margin_mm='NA' if vh else round(edge-.6,5),
            approved_min_mm='UNSET',route_unlocked='NO',condition_or_alternative=alt))
    assert not legacy and not extended
    assert collections.Counter(r['decision'] for r in rows)=={'BLOCKED':2,'MODIFY':12,'KEEP-CONDITIONAL':75}
    write('COMPONENT-DISPOSITION.csv',rows)
