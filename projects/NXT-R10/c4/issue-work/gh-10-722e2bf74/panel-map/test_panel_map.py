"""Regenerate KiCad XML and independently verify every conductor, endpoint and channel."""
import csv,json,sys,hashlib,tempfile,subprocess,collections,xml.etree.ElementTree as ET
from pathlib import Path
d=Path(__file__).resolve().parent
r=d.parents[1]/'gh-8-148463a7c/r3'
sys.path.insert(0,str(r/'panel'))
from pinout import assign
def rows(f):
    with f.open() as a:return list(csv.DictReader(a))
def table(name,key,count):
    records=rows(d/f'panel-{name}.csv')
    result={a[key]:a for a in records}
    assert len(result)==len(records)==count
    return result
a=json.loads((d/'panel-audit.json').read_bytes())
for k,h in a['source_sha256'].items():assert hashlib.sha256((r/k).read_bytes()).hexdigest()==h
assert len(rows(r/'mechanical/socket_wires.csv'))==99
assert any(q['ref']=='X11' for q in rows(r/'../../../../SYSTEM_BOM.csv'))
assert json.loads((r/'../../../evidence/panel-trial.json').read_bytes())['load_blanked_a']==0
assert len(json.loads((r/'mechanical/interface.json').read_bytes())['boards']['PANEL']['parts'])==75
with tempfile.TemporaryDirectory() as td:
    out=Path(td)/'fresh.xml'
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(out),str(r/'cad/PANEL/NXT-PANEL.kicad_sch')],check=True,timeout=20)
    x=ET.parse(out)
def nets(xml):
    return {p.get('ref')+'.'+p.get('pin'):n.get('name') for n in xml.findall('./nets/net') for p in n}
pins=nets(x)
assert pins==nets(ET.parse(r/'evidence/PANEL.xml'))
bom=rows(r/'panel/assembly.csv')
assert bom==rows(r/'cad/PANEL/BOM.csv')
parts={q['ref']:q for q in bom}
assert len(parts)==len(bom)==156
for c in x.findall('./components/comp'):
    ref=c.get('ref')
    q=parts[ref]
    assert c.findtext('./fields/field[@name="MPN"]')==q['mpn'],ref
    assert (c.findtext('footprint') or '')==q['footprint'] and q['qty']=='1'
    assert (q['assembly']=='REMOTE')==(c.find('property[@name="exclude_from_board"]') is not None)
idc=table('idc','connector_position',90)
eps=table('endpoints','logical_remote_endpoint',162)
led=table('leds','led_channel',72)
keys=table('keys','key_channel',9)
bit={'/'+q['net']:(q['bit_0_nearest'],q['clock_index_0']) for q in rows(r/'../../../../evidence/PANEL_LED_MAP.csv')}
links=collections.defaultdict(list)
for i in range(3):
    for pos,contacts in assign(i).items():
        j=f'J{i+2}'
        key=f'{j}.{pos}'
        entry=idc[key]
        net=pins[key]
        polarity='K' if pos<25 else 'A' if pos<27 else 'GND' if pos==27 else 'KEY_N'
        ends=[f'{ref}.{pin}' for ref,pin in contacts]
        assert entry['connector']==j and int(entry['pin'])==pos and entry['remote'].split()==ends
        assert entry['net']==net and entry['polarity']==polarity
        assert sorted(entry['peer'].split())==sorted(k for k,v in pins.items() if v==net and k.startswith('U'))
        assert (entry['bit'],entry['clock'])==bit.get(net,('',''))
        for k in ends:
            links[k].append(key)
            ref=k.split('.')[0]
            assert pins[k]==net==eps[k]['net'] and eps[k]['polarity']==polarity
            assert eps[k]['mpn']==parts[ref]['mpn'] and parts[ref]['assembly']=='REMOTE'
        if polarity in ('K','KEY_N'):
            channel=(led if polarity=='K' else keys)[ref]
            assert all(channel[k]==v for k,v in entry.items()) and channel['mpn']==parts[ref]['mpn']
            assert channel['common_net']==pins[ref+'.2'] and channel['common_positions']==eps[ref+'.2']['positions']
            if polarity=='K':
                b=int(entry['bit'])
                assert ref==f'D{b+1}' and entry['peer']==f'U{9+b//16}.{5+b%16}'
for k,v in links.items():assert eps[k]['positions'].split()==v
assert links.keys()==eps.keys()
for i in range(1,4):
    assert len({q['peer'] for q in led.values() if q['net'] in {f'/L{i}_A',f'/L{i}_V'}})==2
assert led['D72']['net']=='/STATUS_GAMMA' and led['D72']['bit']=='71'
print('90 positions / 162 logical endpoints / 72 LED and 9 key identities verified')
