cat > tools/t5_pwr_route.py <<'PY'
#!/usr/bin/env python3
"""T5 PWR targeted routing: route open nets on PWR board with priority."""
import sys, subprocess, uuid, re, json, os
from pathlib import Path
from collections import defaultdict
import pcbnew as k

ROOT = Path('/work')
BOARD = 'PWR'
base_pcb = ROOT / 'pre' / BOARD / f'NXT-{BOARD}.kicad_pcb'
out_pcb = ROOT / 'cad' / BOARD / f'NXT-{BOARD}.kicad_pcb'
out_pcb.parent.mkdir(parents=True, exist_ok=True)
router = ROOT / 'router'

def mm(v): return v / 1e6
def xy(p): return (mm(p.x), mm(p.y))
def layers_str(p):
    s = ''
    if p.IsOnLayer(k.F_Cu): s += 'F'
    if p.IsOnLayer(k.B_Cu): s += 'B'
    return s

def pad_geom(p):
    w, h = mm(p.GetSize().x), mm(p.GetSize().y)
    x, y = xy(p.GetPosition())
    s = int(p.GetShape())
    a = p.GetOrientationDegrees()
    rad = {0: .5, 1: 0, 2: .5, 4: p.GetRoundRectRadiusRatio()}[s] * min(w, h)
    if round(a / 90) % 2: w, h = h, w
    return (x, y, w / 2 - rad, h / 2 - rad, rad)

def track_geom(t):
    if t.GetClass() == 'PCB_VIA':
        x, y = xy(t.GetPosition())
        r = mm(t.GetWidth(k.F_Cu)) / 2
        return ('via', x, y, r)
    x1, y1 = xy(t.GetStart()); x2, y2 = xy(t.GetEnd())
    r = mm(t.GetWidth()) / 2
    return ('line', x1, y1, x2, y2, r)

class DSU:
    def __init__(self): self.p = {}
    def find(self, x):
        if x not in self.p: self.p[x] = x; return x
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]; x = self.p[x]
        return x
    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb: self.p[ra] = rb; return True
        return False

def is_high_pwr(net):
    if net.startswith('/HV'): return True
    if net == '/BOOST_SW': return True
    if net.startswith('/BLEED_'): return True
    if re.match(r'^/(BOOST_FB|OV_SENSE|READY_SENSE)_[12]$', net): return True
    return False

PWR_PRIORITY = ['/BOOST_SW','/BOOST_IN','/SHUNT_HI','/GATE','/GATE_DRV','/BOOST_CS','/HV_BUS','/BUCK_SW']
PWR_WIDE = {'/BOOST_SW','/VIN_RAW','/VIN_SW','/BOOST_IN','/BUCK_SW','/SHUNT_HI'}
PWR_MED = {'/GATE','/GATE_DRV','/HV_BUS','/HV1','/HV2','/HV3','/BOOST_CS','/BOOST_BIAS','/BOOST_COMP','/BIAS_12V'}

def net_gap(net): return 2.0 if is_high_pwr(net) else 0.2
def net_width(net):
    if net in PWR_WIDE: return 0.45
    if net in PWR_MED: return 0.3
    if net in ('/+5V','/PWR_3V3','/GND'): return 0.3
    return 0.2

def route_priority(net):
    if net in PWR_PRIORITY: return (0, PWR_PRIORITY.index(net), net)
    if net.startswith('/BIT'): return (4, 0, net)
    if net in ('/+5V','/PWR_3V3'): return (5, 0, net)
    if net == '/GND': return (6, 0, net)
    return (1, 0, net)

board = k.LoadBoard(str(base_pcb))
board.BuildConnectivity()
conn = board.GetConnectivity()
W, H = 130.0, 100.0

pads = []
for fp in board.GetFootprints():
    ref = fp.GetReference()
    for p in fp.Pads():
        if not layers_str(p) or p.GetAttribute() == k.PAD_ATTRIB_NPTH: continue
        net = p.GetNetname() or '@none'
        pads.append({'uuid': p.m_Uuid.AsString(), 'net': net, 'ref': ref,
                     'num': p.GetNumber(), 'geom': ('pad',)+pad_geom(p),
                     'layers': layers_str(p), 'obj': p})

tracks = []
for t in board.GetTracks():
    net = t.GetNetname() or '@none'
    tracks.append({'uuid': t.m_Uuid.AsString(), 'net': net, 'geom': track_geom(t),
                   'layers': layers_str(t), 'obj': t})

dsu = DSU()
all_items = pads + tracks
for it in all_items: dsu.find(it['uuid'])
for it in all_items:
    obj = it['obj']
    for peer in list(conn.GetConnectedPads(obj)) + list(conn.GetConnectedTracks(obj)):
        dsu.union(it['uuid'], peer.m_Uuid.AsString())

net_items = defaultdict(list)
for it in all_items: net_items[it['net']].append(it)

next_group = 1
for net in sorted(net_items.keys()):
    roots = {}
    for it in sorted(net_items[net], key=lambda z: z['uuid']):
        r = dsu.find(it['uuid'])
        if r not in roots: roots[r] = next_group; next_group += 1
        it['group'] = roots[r]
for it in all_items:
    if 'group' not in it: it['group'] = 0

obstacles = []
for fp in board.GetFootprints():
    if fp.GetReference() in ('H1','H2','H3','H4'):
        obstacles.append(('@keepout', 0, 3, 3, *xy(fp.GetPosition()), 0, 0, 4.7, 0, 0, 0))

for it in sorted(pads, key=lambda z: z['uuid']):
    net = it['net']; _, x, y, hw, hh, rad = it['geom']
    layers = it['layers']
    lcode = 3 if ('F' in layers and 'B' in layers) else (1 if 'F' in layers else 2)
    gap = net_gap(net) if net != '@none' else 0.2
    if it['ref'] in ('J5','J6','J7'): gap = 2.0
    obstacles.append((net, it['group'], lcode, 0, x, y, hw, hh, rad, gap, 0.0, 0.0))

for it in sorted(tracks, key=lambda z: z['uuid']):
    net = it['net']; g = it['geom']; layers = it['layers']
    lcode = 3 if ('F' in layers and 'B' in layers) else (1 if 'F' in layers else 2)
    gap = net_gap(net) if net != '@none' else 0.2
    if g[0] == 'via':
        _, x, y, r = g
        obstacles.append((net, it['group'], 3, 2, x, y, 0.0, 0.0, r, gap, 0.0, 0.0))
    else:
        _, x1, y1, x2, y2, r = g
        obstacles.append((net, it['group'], lcode, 1, x1, y1, x2-x1, y2-y1, r, gap, 0.0, 0.0))

route_nets = []
for net in net_items.keys():
    if net in ('@none','') or net.startswith('unconnected-'): continue
    if len({i['group'] for i in net_items[net]}) > 1:
        route_nets.append(net)
route_nets.sort(key=route_priority)

lines = [f"{W} {H} 0.1"]
for obs in obstacles:
    net, group, layers, typ, x, y, a, b, r, gap, width, own_gap = obs
    lines.append(f"{net} {group} {layers} {typ} {x:.6f} {y:.6f} {a:.6f} {b:.6f} {r:.6f} {gap:.6f} {width:.6f} {own_gap:.6f}")
for net in route_nets:
    lines.append(f"{net} 0 0 4 0 0 0 0 0 0 {net_width(net):.6f} 0.000000")
stdin_data = '\n'.join(lines) + '\n'

res = subprocess.run([str(router)], input=stdin_data, capture_output=True, text=True)
if res.returncode != 0:
    print("Router failed:", res.stderr, file=sys.stderr); sys.exit(1)

new_segments, new_vias = [], []
for line in res.stdout.strip().split('\n'):
    if not line.strip(): continue
    parts = line.split()
    if len(parts) != 7: continue
    if parts[0] not in route_nets: continue
    net = parts[0]; layer = int(parts[1])
    x1,y1,x2,y2 = map(float, parts[2:6]); width = float(parts[6])
    if layer == 3: new_vias.append((net,x1,y1,width))
    else: new_segments.append((net,layer,x1,y1,x2,y2,width))

with open(base_pcb) as f: pcb_text = f.read()
net_codes = {i['net']: i['obj'].GetNetCode() for i in all_items}
insert_lines = []
for net, layer, x1, y1, x2, y2, width in new_segments:
    nc = net_codes[net]
    u = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"seg-{net}-{layer}-{x1:.6f}-{y1:.6f}-{x2:.6f}-{y2:.6f}"))
    lname = 'F.Cu' if layer == 1 else 'B.Cu'
    insert_lines.append(f'  (segment (start {x1:.6f} {y1:.6f}) (end {x2:.6f} {y2:.6f}) (width {width:.6f}) (layer "{lname}") (net {nc}) (uuid "{u}"))')
for net, x, y, width in new_vias:
    nc = net_codes[net]
    u = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"via-{net}-{x:.6f}-{y:.6f}"))
    insert_lines.append(f'  (via (at {x:.6f} {y:.6f}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net {nc}) (uuid "{u}"))')

idx = pcb_text.rfind(')')
new_text = pcb_text[:idx] + '\n'.join(insert_lines) + '\n' + pcb_text[idx:]
with open(out_pcb, 'w') as f: f.write(new_text)
print(f"Routed {len(new_segments)} segments, {len(new_vias)} vias for PWR")
print(f"Output: {out_pcb}")
PY
mkdir -p evidence/T5
python3 tools/t5_pwr_route.py 2>&1 | tee evidence/T5/route.log
echo "=== open check ==="
python3 - <<'PY'
import pcbnew as k
b = k.LoadBoard('/work/cad/PWR/NXT-PWR.kicad_pcb')
b.BuildConnectivity()
c = b.GetConnectivity()
open_nets = {}
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetAttribute() == k.PAD_ATTRIB_NPTH: continue
        net = p.GetNetname()
        if not net: continue
        if c.GetConnectedPads(p) is not None:
            pass
# count unconnected via ratsnest
print("unconnected count:", c.GetUnconnectedCount() if hasattr(c,'GetUnconnectedCount') else 'n/a')
PY
</｜DSML｜parameter>