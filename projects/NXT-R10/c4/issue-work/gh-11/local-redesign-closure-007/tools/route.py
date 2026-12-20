#!/usr/bin/env python3
"""Incremental router for NXT boards.

Usage:
    increment.py BOARD /work/router [grid] [--priority-order NET1,NET2,...]

BOARD is DRV or PWR.
Baseline is /work/pre/<BOARD>/NXT-<BOARD>.kicad_pcb (no 'cad' level).
Output goes to /work/cad/<BOARD>/NXT-<BOARD>.kicad_pcb.
All existing copper is preserved; only new segments/vias are appended.
"""
import sys
import subprocess
import uuid
import re
import argparse
from pathlib import Path
from collections import defaultdict

import pcbnew as k

SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[2]          # /work
OUT_ROOT = SCRIPT.parents[1]      # /work


def mm(v):
    return v / 1e6


def nm(v):
    return int(round(v * 1e6))


def xy(p):
    return (mm(p.x), mm(p.y))


def layers_str(p):
    s = ''
    if p.IsOnLayer(k.F_Cu):
        s += 'F'
    if p.IsOnLayer(k.B_Cu):
        s += 'B'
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
    if net.startswith('/K') and re.match(r'^/K[123]_', net):
        return True
    if net.startswith('/A') and re.match(r'^/A[123]', net):
        return True
    if net.startswith(('/HV','/OV2_H')):
        return True
    return False


def is_high_pwr(net):
    if net=='/HV_READY':return False # U14 3.3V logic to CTRL, not a bus node
    if net.startswith(('/HV','/OV2_H')):
        return True
    if net == '/BOOST_SW':
        return True
    if net.startswith('/BLEED_'):
        return True
    if re.match(r'^/(BOOST_FB|OV_SENSE|READY_SENSE)_[12]$', net):
        return True
    return False


# PWR priority order (default)
PWR_PRIORITY = [
    '/BOOST_SW', '/BOOST_IN', '/SHUNT_HI', '/GATE', '/GATE_DRV',
    '/BOOST_CS', '/HV_BUS', '/BUCK_SW',
]

# PWR wide nets (0.45mm)
PWR_WIDE = {
    '/CUT_IN', '/BOOST_SW', '/VIN_RAW', '/VIN_SW', '/BOOST_IN', '/BUCK_SW', '/SHUNT_HI',
}

# PWR medium nets (0.3mm)
PWR_MED = {
    '/GATE', '/GATE_DRV', '/HV_BUS', '/HV1', '/HV2', '/HV3',
    '/BOOST_CS', '/BOOST_BIAS', '/BOOST_COMP', '/BIAS_12V',
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('board', choices=['DRV', 'PWR'])
    ap.add_argument('router')
    ap.add_argument('grid', nargs='?', type=float, default=0.1)
    ap.add_argument('--priority-order', default='',
                    help='comma-separated net names to prioritize first')
    args = ap.parse_args()

    board_name = args.board
    router_path = args.router
    grid = args.grid

    # Baseline: /work/pre/<BOARD>/NXT-<BOARD>.kicad_pcb  (no 'cad' level)
    base_pcb = OUT_ROOT / 'cad' / board_name / f'NXT-{board_name}.kicad_pcb'
    out_dir = OUT_ROOT / 'cad' / board_name
    out_pcb = out_dir / f'NXT-{board_name}.kicad_pcb'
    out_dir.mkdir(parents=True, exist_ok=True)

    if not base_pcb.exists():
        print(f"Baseline not found: {base_pcb}", file=sys.stderr)
        sys.exit(1)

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
        if board_name == 'DRV' and net.startswith('/K'):
            return 2.0
        if board_name == 'DRV':
            if is_high_drv(net):
                return 2.0
            return 0.2
        else:
            if is_high_pwr(net):
                return 2.0
            return 0.2

    def net_width(net):
        if board_name == 'PWR':
            if net in PWR_WIDE:
                return 0.45
            if net in PWR_MED:
                return 0.3
            if net in ('/+5V', '/PWR_3V3', '/GND'):
                return 0.3
            return 0.2
        else:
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
            if net.startswith(('/HV','/OV2_H')):
                return (2, net)
            if re.match(r'^/B[123]_', net):
                return (3, net)
            if net.startswith('/BIT'):
                return (5, net)
            if net in ('/+5V', '/DRV_3V3', '/DRV_5V_ISO'):
                return (6, net)
            if net == '/GND':
                return (7, net)
            return (4, net)
        else:
            # PWR: priority list first
            if net in PWR_PRIORITY:
                return (0, PWR_PRIORITY.index(net), net)
            if net.startswith('/BIT'):
                return (4, 0, net)
            if net in ('/+5V', '/PWR_3V3'):
                return (5, 0, net)
            if net == '/GND':
                return (6, 0, net)
            return (1, 0, net)

    def should_route(net):
        if net == '@none':
            return False
        if net == '':
            return False
        if net.startswith('unconnected-'):
            return False
        if board_name == 'PWR':
            # PWR: open all nets including power and high voltage
            return True
        return True

    # Build obstacle list for C++ input
    # Format: net group layers type x y a b r gap width ownGap
    # type: 0 pad, 1 track, 2 via, 3 keepout
    obstacles = []

    for fp in board.GetFootprints():
        if fp.GetReference() in ('H1', 'H2', 'H3', 'H4'):
            obstacles.append(('@keepout', 0, 3, 3, *xy(fp.GetPosition()), 0, 0, 4.7, 0, 0, 0))

    if board_name == 'PWR':
        # Q2 C32 already replaced: remove old temporary keepouts at 102.52 and 39.47
        # (previously added here; now intentionally omitted)
        pass

    necks=[]
    # Add pads
    for it in sorted(pads, key=lambda z: z['uuid']):
        net = it['net']
        g = it['geom']
        _, x, y, hw, hh, rad = g
        layers = it['layers']
        lcode = 3 if ('F' in layers and 'B' in layers) else (1 if 'F' in layers else 2)
        gap = net_gap(net) if net != '@none' else 0.2
        if board_name == 'DRV' and net.startswith('/K'):
            gap = net_own_gap(net)
        if board_name == 'DRV' and it['ref'] == 'J2':
            gap = 2.0
        if board_name == 'PWR' and it['ref'] in ('J5', 'J6', 'J7'):
            gap = 2.0
        if board_name=='PWR' and it['ref'] in ('U1','U12') and it['num'] and not net.startswith('unconnected-') and abs(x-(64.5 if it['ref']=='U1' else 88))>.6:
            sign=1 if x>(64.5 if it['ref']=='U1' else 88) else -1
            length=hw+rad+.48+(.56 if net=="/BUCK_SW" else 0)
            if net_width(net)>.21:
                necks.append((net,1,x,y,x+sign*length,y,.25))
                hw+=length/2-(rad+hw-.125)/2
                x+=sign*(length-hw-rad+.125)
                hh=.125-rad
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

    # Optional priority override
    if args.priority_order:
        prio_list = [n.strip() for n in args.priority_order.split(',') if n.strip()]
        def prio_key(net):
            if net in prio_list:
                return (0, prio_list.index(net), net)
            return route_priority(net)
        route_nets.sort(key=prio_key)
    else:
        route_nets.sort(key=route_priority)

    # Build stdin for C++
    lines = []
    lines.append(f"{W} {H} {grid}")
    for obs in obstacles:
        net, group, layers, typ, x, y, a, b, r, gap, width, own_gap = obs
        lines.append(
            f"{net} {group} {layers} {typ} {x:.6f} {y:.6f} {a:.6f} {b:.6f} "
            f"{r:.6f} {gap:.6f} {width:.6f} {own_gap:.6f}"
        )

    for net in route_nets:
        w = net_width(net)
        og = net_own_gap(net)
        lines.append(f"{net} 0 0 4 0 0 0 0 0 0 {w:.6f} {og:.6f}")

    stdin_data = '\n'.join(lines) + '\n'

    # Call C++ router
    Path(board_name+'.in').write_text(stdin_data)
    if router_path=='input':return
    result = subprocess.run(['cat',board_name+'.out'] if router_path=='apply' else [router_path], input=stdin_data, capture_output=True, text=True)
    print(result.stderr,flush=True)
    if result.returncode != 0:
        print(f"Router failed: {result.stderr}", file=sys.stderr)
        sys.exit(1)

    # Parse output: net layer x1 y1 x2 y2 width
    new_segments = necks
    new_vias = []
    for line in result.stdout.strip().split('\n'):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 7:
            continue
        if parts[0] not in route_nets:
            continue
        net = parts[0]
        layer = int(parts[1])
        x1, y1, x2, y2 = float(parts[2]), float(parts[3]), float(parts[4]), float(parts[5])
        width = float(parts[6])
        if layer == 3:
            new_vias.append((net, x1, y1, width))
        else:
            new_segments.append((net, layer, x1, y1, x2, y2, width))

    # Read original PCB file
    with open(base_pcb, 'r') as f:
        pcb_text = f.read()

    # Find net codes
    net_codes = {i['net']: i['obj'].GetNetCode() for i in all_items}

    # Generate S-expressions
    insert_lines = []
    for net, layer, x1, y1, x2, y2, width in new_segments:
        nc = net_codes[net]
        u = str(uuid.uuid5(
            uuid.NAMESPACE_DNS,
            f"seg-{net}-{layer}-{x1:.6f}-{y1:.6f}-{x2:.6f}-{y2:.6f}"
        ))
        lname = 'F.Cu' if layer == 1 else 'B.Cu'
        insert_lines.append(
            f'  (segment (start {x1:.6f} {y1:.6f}) (end {x2:.6f} {y2:.6f}) '
            f'(width {width:.6f}) (layer "{lname}") (net {nc}) (uuid "{u}"))'
        )
    for net, x, y, width in new_vias:
        nc = net_codes[net]
        u = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"via-{net}-{x:.6f}-{y:.6f}"))
        insert_lines.append(
            f'  (via (at {x:.6f} {y:.6f}) (size 0.6) (drill 0.3) '
            f'(layers "F.Cu" "B.Cu") (net {nc}) (uuid "{u}"))'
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
