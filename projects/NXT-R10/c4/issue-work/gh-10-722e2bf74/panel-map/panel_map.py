"""Compile distinct lamp/key logical endpoints without double-counting IDC feeds."""
from pathlib import Path
import csv,json,hashlib,collections,xml.etree.ElementTree as ET
d=Path(__file__).resolve().parent
r=d.parents[1]/'gh-8-148463a7c/r3'
def read(f):
    with f.open() as src:return list(csv.DictReader(src))
def write(name,rows):
    with (d/('panel-'+name+'.csv')).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
pins={p.get('ref')+'.'+p.get('pin'):n.get('name') for n in ET.parse(r/'evidence/PANEL.xml').findall('./nets/net') for p in n}
bom={a['ref']:a['mpn'] for a in read(r/'cad/PANEL/BOM.csv') if a['assembly']=='REMOTE'}
idc=[]
by_pin=collections.defaultdict(list)
for row in read(r/'panel/harness.csv'):
    pad=row['connector']+'.'+row['pin']
    assert pins[pad]==row['net']
    idc.append(dict(connector_position=pad,**row))
    for key in row['remote'].split():
        assert pins[key]==row['net']
        by_pin[key].append(pad)
write('idc',idc)
eps=[]
for key,connections in sorted(by_pin.items()):
    ref,pin=key.split('.')
    eps.append(dict(logical_remote_endpoint=key,positions=' '.join(connections),net=pins[key],
                    polarity=('K' if pin=='1' else 'A') if ref[0]=='D' else ('KEY_N' if pin=='1' else 'GND'),
                    mpn=bom[ref]))
write('endpoints',eps)
for letter,name,col in [('D','leds','led_channel'),('S','keys','key_channel')]:
    write(name,[{col:a['remote'].split('.')[0],**a,'common_positions':' '.join(by_pin[a['remote'][:-1]+'2']),
                 'common_net':pins[a['remote'][:-1]+'2'],'mpn':bom[a['remote'][:-2]]}
                for a in idc if a['polarity']==('K' if letter=='D' else 'KEY_N')])
files=['panel/pinout.py','panel/harness.csv','panel/assembly.csv','cad/PANEL/BOM.csv','cad/PANEL/NXT-PANEL.kicad_sch',
       'cad/PANEL/NXT-PANEL.kicad_pcb','evidence/PANEL.xml','mechanical/interface.json','mechanical/socket_wires.csv',
       '../../../../SYSTEM_BOM.csv','../../../evidence/panel-trial.json']
audit=dict(gamma_bit=int(next(a['bit'] for a in idc if a['net']=='/STATUS_GAMMA')),
           independent_av_outputs=all(len({a['peer'] for a in idc if a['net'] in (f'/L{i}_A',f'/L{i}_V')})==2 for i in range(1,4)),
           native_net_or_bom_removals=0,scope='NON-RELEASE; IDC30-V-TBD; mating, polarity keying, ESD, backfeed and cable faults unqualified',
           source_sha256={k:hashlib.sha256((r/k).read_bytes()).hexdigest() for k in files})
(d/'panel-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
