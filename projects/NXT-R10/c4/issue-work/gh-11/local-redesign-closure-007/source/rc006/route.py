#!/usr/bin/env python3
import sys, subprocess, uuid, re
from pathlib import Path
from collections import defaultdict

import pcbnew as k

SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[2]
OUT_ROOT = SCRIPT.parents[1]

def mm(v): return v / 1e6
def nm(v): return int(round(v * 1e6))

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
    if round(a / 90) % 2:
        w, h = h, w
    return (x, y, w / 2 - rad, h / 2 - rad, rad)

def track_geom(t):
    if t.GetClass() == 'PCB_VIA':
        x, y = xy(t.GetPosition())
        r = mm(t.GetWidth(k.F_Cu)) / 2
        return ('via', x, y, r)
    x1, y1 = xy(t.GetStart())
    x2, y2 = xy(t.GetEnd())
    r = mm(t.GetWidth()) / 2
    return ('line', x1, y1, x2, y2, r)

class DSU:
    def __init__(self):
        self.p = {}
    def find(self, x):
        if x not in self.p:
            self.p[x] = x
            return x
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x
    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[ra] = rb
            return True
        return False

def is_high_drv(net):
    if net.startswith('/K') and re.match(r'^/K[123]_', net): return True
    if net.startswith('/A') and re.match(r'^/A[123]', net): return True
    if net.startswith('/HV'): return True
    return False

def is_high_pwr(net):
    if net.startswith('/HV'): return True
    if net == '/BOOST_SW': return True
    if net.startswith('/BLEED_'): return True
    if re.match(r'^/(BOOST_FB|OV_SENSE|READY_SENSE)_[12]$', net): return True
    return False

def main():
    if len(sys.argv) < 3:
        print("usage: route.py DRV|PWR router_path [grid=0.1]")
        sys.exit(1)
    board_name = sys.argv[1]
    assert board_name in ('DRV', 'PWR')
    router_path = sys.argv[2]
    grid = float(sys.argv[3]) if len(sys.argv) > 3 else 0.1

    base_pcb = ROOT / 'engineering-decision-004' / 'cad' / board_name / f'NXT-{board_name}.kicad_pcb'
    out_dir = OUT_ROOT / 'cad' / board_name
    out_pcb = out_dir / f'NXT-{board_name}.kicad_pcb'
    out_dir.mkdir(parents=True, exist_ok=True)

    board = k.LoadBoard(str(base_pcb))
    board.BuildConnectivity()
    conn = board.GetConnectivity()

    if board_name == 'DRV':
        W, H = 100.0, 80.0
    else:
        W, H = 130.0, 100.0

    # Collect all copper items
    pads = []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for p in fp.Pads():
            if not layers_str(p) or p.GetAttribute() == k.PAD_ATTRIB_NPTH:
                continue
            net = p.GetNetname() or '@none'
            g = pad_geom(p)
            pads.append({
                'uuid': p.m_Uuid.AsString(),
                'net': net,
                'ref': ref,
                'num': p.GetNumber(),
                'geom': ('pad',) + g,
                'layers': layers_str(p),
                'obj': p,
            })

    tracks = []
    for t in board.GetTracks():
        net = t.GetNetname() or '@none'
        g = track_geom(t)
        tracks.append({
            'uuid': t.m_Uuid.AsString(),
            'net': net,
            'geom': g,
            'layers': layers_str(t),
            'obj': t,
        })

    # Build islands via DSU using connectivity
    dsu = DSU()
    all_items = pads + tracks
    for it in all_items:
        dsu.find(it['uuid'])

    for it in all_items:
        obj = it['obj']
        for peer in list(conn.GetConnectedPads(obj)) + list(conn.GetConnectedTracks(obj)):
            dsu.union(it['uuid'], peer.m_Uuid.AsString())

    # Group by net
    net_items = defaultdict(list)
    for it in all_items:
        net_items[it['net']].append(it)

    # Assign global unique positive group ids per (net, island)
    group_map = {}
    next_group = 1
    for net in sorted(net_items.keys()):
        roots = {}
        for it in sorted(net_items[net], key=lambda z: z['uuid']):
            r = dsu.find(it['uuid'])
            if r not in roots:
                roots[r] = next_group
                next_group += 1
            it['group'] = roots[r]
    for it in all_items:
        if 'group' not in it:
            it['group'] = 0

    # Determine high-voltage nets and special rules
    def net_gap(net):
        if board_name == 'DRV':
            if is_high_drv(net):
                return 2.0
            return 0.2
        else:
            if is_high_pwr(net):
                return 2.0
            return 0.2

    def net_own_gap(net):
        if board_name=='DRV' and net.startswith('/K'):
            return 1.50

        if board_name == 'DRV':
            if is_high_drv(net):
                return 2.0
            return 0.2
        else:
            if is_high_pwr(net):
                return 2.0
            return 0.2

    def net_width(net):
        if net in ('/+5V', '/DRV_3V3', '/DRV_5V_ISO', '/PWR_3V3', '/GND'):
            return 0.3
        return 0.2

    # Determine which nets to route and priority
    def route_priority(net):
        if board_name == 'DRV':
            if net.startswith('/K') and re.match(r'^/K[123]_', net):
                return (0, net)
            if net.startswith('/A') and re.match(r'^/A[123]', net):
                return (1, net)
            if net.startswith('/HV'):
                return (2, net)
            if re.match(r'^/B[123]_',net):
                return (3, net)
            if net.startswith('/BIT'):
                return (5, net)
            if net in ('/+5V', '/DRV_3V3', '/DRV_5V_ISO'):
                return (6, net)
            if net == '/GND':
                return (7, net)
            return (4, net)
        else:
            if net.startswith('/BIT'):
                return (4, net)
            if net in ('/+5V', '/PWR_3V3'):
                return (5, net)
            if net == '/GND':
                return (6, net)
            return (0, net)

    def should_route(net):
        if net == '@none':
            return False
        if board_name == 'PWR':
            if is_high_pwr(net):
                return False
            if net.startswith('/BOOST'):
                return False
            if net.startswith('/GATE'):
                return False
            if net in ('/SHUNT_HI', '/BIAS_12V', '/BUCK_SW', '/BUCK_BOOT'):
                return False
            if net.startswith('/VIN'):
                return False
        return True

    # Build obstacle list for C++ input
    # Format: net group layers type x y a b r gap width ownGap
    # type: 0 pad, 1 track, 2 via, 3 keepout
    # For type1: x y = start, a b = end-start, r = half width
    # For others: x y = center, a b = half extents, r = corner radius
    obstacles = []

    for fp in board.GetFootprints():
        if fp.GetReference() in ('H1','H2','H3','H4'):
            obstacles.append(('@keepout',0,3,3,*xy(fp.GetPosition()),0,0,4.7,0,0,0))
    if board_name == 'PWR':
        # PWR keepout zones
        obstacles.append(('@keepout', 0, 3, 3, 102.52, 39.425, 11.0, 7.0, 0.0, 0.0, 0.0, 0.0))
        obstacles.append(('@keepout', 0, 3, 3, 39.47, 43.275, 7.0, 7.0, 0.0, 0.0, 0.0, 0.0))

    # Add pads
    for it in sorted(pads, key=lambda z: z['uuid']):
        net = it['net']
        g = it['geom']
        # g = ('pad', x, y, hw, hh, rad)
        _, x, y, hw, hh, rad = g
        layers = it['layers']
        lcode = 3 if ('F' in layers and 'B' in layers) else (1 if 'F' in layers else 2)
        gap = net_gap(net) if net != '@none' else 0.2
        # Functional cathode routing inside the transistor / lamp array only.
        if board_name=='DRV' and net.startswith('/K'):
            gap = net_own_gap(net)
        # Special: Q2..31 collector pad3 allows 1.12mm for low voltage
        if board_name == 'DRV' and it['ref'].startswith('Q'):
            try:
                qnum = int(it['ref'][1:])
                if 2 <= qnum <= 31 and it['num'] == '3':
                    gap = 1.12
            except ValueError:
                pass
        # Special: VH J2 all pads 2mm
        if board_name == 'DRV' and it['ref'] == 'J2':
            gap = 2.0
        # Special: PWR J5..7 all pads 2mm
        if board_name == 'PWR' and it['ref'] in ('J5', 'J6', 'J7'):
            gap = 2.0
        obstacles.append((net, it['group'], lcode, 0, x, y, hw, hh, rad, gap, 0.0, 0.0))

    # Add tracks and vias
    for it in sorted(tracks, key=lambda z: z['uuid']):
        net = it['net']
        g = it['geom']
        layers = it['layers']
        lcode = 3 if ('F' in layers and 'B' in layers) else (1 if 'F' in layers else 2)
        gap = net_gap(net) if net != '@none' else 0.2
        if g[0] == 'via':
            _, x, y, r = g
            obstacles.append((net, it['group'], 3, 2, x, y, 0.0, 0.0, r, gap, 0.0, 0.0))
        else:
            _, x1, y1, x2, y2, r = g
            obstacles.append((net, it['group'], lcode, 1, x1, y1, x2 - x1, y2 - y1, r, gap, 0.0, 0.0))

    # Determine nets to route
    route_nets = []
    for net in net_items.keys():
        if should_route(net) and len({i['group'] for i in net_items[net]}) > 1:
            route_nets.append(net)
    route_nets.sort(key=route_priority)

    # Build stdin for C++
    lines = []
    lines.append(f"{W} {H} {grid}")
    for obs in obstacles:
        net, group, layers, typ, x, y, a, b, r, gap, width, own_gap = obs
        lines.append(f"{net} {group} {layers} {typ} {x:.6f} {y:.6f} {a:.6f} {b:.6f} {r:.6f} {gap:.6f} {width:.6f} {own_gap:.6f}")

    # Add target nets to route (width, ownGap)
    for net in route_nets:
        w = net_width(net)
        og = net_own_gap(net)
        # Use special marker: group=0, layers=0, type=4 means "route this net"
        lines.append(f"{net} 0 0 4 0 0 0 0 0 0 {w:.6f} {og:.6f}")

    stdin_data = '\n'.join(lines) + '\n'

    # Call C++ router
    result = subprocess.run([router_path], input=stdin_data, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Router failed: {result.stderr}", file=sys.stderr)
        sys.exit(1)

    # Parse output: net layer x1 y1 x2 y2 width
    new_segments = []
    new_vias = []
    for line in result.stdout.strip().split('\n'):
        if not line.strip():
            continue
        parts = line.split()
        assert len(parts) == 7 and parts[0] in route_nets
        net = parts[0]
        layer = int(parts[1])
        x1, y1, x2, y2 = float(parts[2]), float(parts[3]), float(parts[4]), float(parts[5])
        width = float(parts[6])
        if layer == 3:
            # Via
            new_vias.append((net, x1, y1, width))
        else:
            new_segments.append((net, layer, x1, y1, x2, y2, width))

    # Read original PCB file
    with open(base_pcb, 'r') as f:
        pcb_text = f.read()

    # Find net codes
    net_codes = {i['net']:i['obj'].GetNetCode() for i in all_items}
    # Generate S-expressions
    insert_lines = []
    for net, layer, x1, y1, x2, y2, width in new_segments:
        nc = net_codes[net]
        u = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"seg-{net}-{layer}-{x1:.6f}-{y1:.6f}-{x2:.6f}-{y2:.6f}"))
        lname = 'F.Cu' if layer == 1 else 'B.Cu'
        insert_lines.append(
            f'  (segment (start {x1:.6f} {y1:.6f}) (end {x2:.6f} {y2:.6f}) (width {width:.6f}) (layer "{lname}") (net {nc}) (uuid "{u}"))'
        )
    for net, x, y, width in new_vias:
        nc = net_codes[net]
        u = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"via-{net}-{x:.6f}-{y:.6f}"))
        insert_lines.append(
            f'  (via (at {x:.6f} {y:.6f}) (size 0.6) (drill 0.3) (layers "F.Cu" "B.Cu") (net {nc}) (uuid "{u}"))'
        )

    # Insert before last closing paren
    idx = pcb_text.rfind(')')
    if idx == -1:
        print("Invalid PCB file", file=sys.stderr)
        sys.exit(1)
    new_text = pcb_text[:idx] + '\n'.join(insert_lines) + '\n' + pcb_text[idx:]

    with open(out_pcb, 'w') as f:
        f.write(new_text)

    print(f"Routed {len(new_segments)} segments, {len(new_vias)} vias for {board_name}")
    print(f"Output: {out_pcb}")

if __name__ == '__main__':
    main()
