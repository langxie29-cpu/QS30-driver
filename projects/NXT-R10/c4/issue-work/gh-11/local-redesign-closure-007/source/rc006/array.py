#!/usr/bin/env python3
"""
T3 bounded trial placement for DRV Q2..Q31 (30 x high-voltage NPN).

Hard constraints:
  - Two candidates only, both fixed at the original Q2..Q31 positions.
  - One 10-column x 3-row grid: center x = 6 + 9.5*col, y = 40 + 12*row.
  - No unbounded search.
  - Read-only on cad/. Writes only evidence/array/.
  - No network, no git, no background jobs, no model calls, no installs.

Footprint pad geometry:
  SOT223 (ASSUMPTION, not vendor-confirmed):
    1 B (-2.3, 3) 1.10 x 1.8
    2 C ( 0.0, 3) 1.10 x 1.8
    3 E ( 2.3, 3) 1.10 x 1.8
    2 C tab (0, -3) 3.5 x 1.8
  MJD340-13 (Diodes Inc. datasheet DS31609 Rev.3-2, TO252/DPAK):
    1 B (-2.286, 4.05) 1.060 x 2.6
    3 E ( 2.286, 4.05) 1.060 x 2.6
    2 C tab (0, -2.50) 5.632 x 5.7

Clearance rules (ED004):
  ED004-REF-pad-gap  : 1.50 mm different-net pads in same listed VH footprint
  ED004-REF-external : 2.00 mm listed pads vs other-footprint / free copper
                       of different nets
"""

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, Point, box, LineString
from shapely.strtree import STRtree
from shapely.ops import unary_union

ROOT = Path("/work")
EVID = ROOT / "evidence" / "array"
EVID.mkdir(parents=True, exist_ok=True)

START = json.loads((ROOT / "start.json").read_text())
DRV = START["DRV"]
FP = DRV["fp"]
COPPER = DRV["copper"]

BOARD_W, BOARD_H = 100.0, 80.0
BOARD = box(0.0, 0.0, BOARD_W, BOARD_H)

TARGET_REFS = [f"Q{i}" for i in range(2, 32)]  # Q2..Q31

# ---------------------------------------------------------------------------
# Candidate footprint definitions (local pad geometry, origin at package center)
# ---------------------------------------------------------------------------
# Each pad: (num, net_role, dx, dy, w, h)
# net_role: 'B' base, 'C' collector, 'E' emitter, 'TAB' collector tab
CANDIDATES = {
    "SOT223": {
        "source": "ASSUMPTION (not vendor-confirmed)",
        "pads": [
            ("1", "B", -2.3, 3.0, 1.10, 1.8),
            ("2", "C",  0.0, 3.0, 1.10, 1.8),
            ("3", "E",  2.3, 3.0, 1.10, 1.8),
            ("2", "TAB", 0.0, -3.0, 3.5, 1.8),
        ],
    },
    "MJD340-13": {
        "source": "Diodes Inc. DS31609 Rev.3-2 (TO252/DPAK)",
        "pads": [
            ("1", "B", -2.286, 4.05, 1.060, 2.6),
            ("3", "E",  2.286, 4.05, 1.060, 2.6),
            ("2", "TAB", 0.0, -2.50, 5.632, 5.7),
        ],
    },
}

# ---------------------------------------------------------------------------
# Original Q2..Q31 positions (fixed trial positions)
# ---------------------------------------------------------------------------
ORIG_POS = {}
for r in TARGET_REFS:
    if r not in FP:
        raise SystemExit(f"missing footprint {r} in start.json")
    ORIG_POS[r] = tuple(FP[r]["pos"])

# ---------------------------------------------------------------------------
# Grid candidate: 10 columns x 3 rows
# ---------------------------------------------------------------------------
GRID_POS = {}
idx = 0
for row in range(3):
    for col in range(10):
        ref = TARGET_REFS[idx]
        x = 6.0 + 9.5 * col
        y = 40.0 + 12.0 * row
        GRID_POS[ref] = (x, y)
        idx += 1

# ---------------------------------------------------------------------------
# Build obstacle geometry from start.json (everything except target pads)
# ---------------------------------------------------------------------------
target_pad_ids = set()
for r in TARGET_REFS:
    for p in FP[r]["pads"]:
        target_pad_ids.add(f"{r}.{p.get('num','')}")

obstacles = []  # (id, net, polygon)
for r, info in FP.items():
    if r in TARGET_REFS:
        continue
    for p in info["pads"]:
        x, y = p["xy"]
        w, h = p["wh"]
        net = p.get("net", "")
        g = box(x - w / 2.0, y - h / 2.0, x + w / 2.0, y + h / 2.0)
        obstacles.append((f"fp:{r}.{p.get('num','')}", net, g))

for item in COPPER:
    ident, net, layer, typ, p, r = item
    if ident in target_pad_ids:
        continue
    if typ in ("pad", "via"):
        x, y, hw, hh = p
        g = box(x - hw - r, y - hh - r, x + hw + r, y + hh + r)
    elif typ == "line":
        x1, y1, x2, y2 = p
        g = LineString([(x1, y1), (x2, y2)]).buffer(r, resolution=8)
    else:
        continue
    obstacles.append((f"cu:{ident}", net, g))

# Board boundary as obstacle (different-net concept: outside board)
obstacles.append(("board:edge", "__BOARD__", BOARD.boundary.buffer(0.0)))

obs_geoms = [o[2] for o in obstacles]
obs_nets = [o[1] for o in obstacles]
obs_ids = [o[0] for o in obstacles]
tree = STRtree(obs_geoms)

# ---------------------------------------------------------------------------
# Net assignment for target pads
# ---------------------------------------------------------------------------
# From start.json: Q2..Q31 have nets /B*_*, /GND, /K*_*.
# We map role -> net using the original footprint's pad nets.
def target_nets(ref):
    """Return dict role->net from original footprint pads."""
    info = FP[ref]
    nets = {}
    for p in info["pads"]:
        num = p.get("num", "")
        net = p.get("net", "")
        # Original MMBTA42: 1=B, 2=GND (emitter), 3=K (collector)
        if num == "1":
            nets["B"] = net
        elif num == "2":
            nets["E"] = net
        elif num == "3":
            nets["C"] = net
    # Tab is collector
    nets["TAB"] = nets.get("C", "")
    return nets

# ---------------------------------------------------------------------------
# Placement evaluation
# ---------------------------------------------------------------------------
PAD_GAP_MIN = 1.50
EXTERNAL_MIN = 2.00

def pad_polygon(cx, cy, dx, dy, w, h):
    x = cx + dx
    y = cy + dy
    return box(x - w / 2.0, y - h / 2.0, x + w / 2.0, y + h / 2.0)

def evaluate(cand_name, positions):
    """Evaluate a candidate at given positions. Returns list of rows."""
    cand = CANDIDATES[cand_name]
    rows = []
    # Build all target pad polygons
    target_pads = []  # (ref, num, role, net, poly)
    for ref in TARGET_REFS:
        cx, cy = positions[ref]
        nets = target_nets(ref)
        for num, role, dx, dy, w, h in cand["pads"]:
            net = nets.get(role, "")
            poly = pad_polygon(cx, cy, dx, dy, w, h)
            target_pads.append((ref, num, role, net, poly))

    # Check each target pad against obstacles
    for ref, num, role, net, poly in target_pads:
        # Board boundary check
        if not BOARD.contains(poly):
            rows.append({
                "candidate": cand_name, "ref": ref, "pad": num, "role": role,
                "net": net, "kind": "board", "other": "board:edge",
                "other_net": "__BOARD__", "distance": 0.0,
                "required": 0.0, "ok": False,
            })
        # External obstacles
        idxs = tree.query(poly.buffer(EXTERNAL_MIN + 0.01))
        for i in idxs:
            og = obs_geoms[i]
            onet = obs_nets[i]
            oid = obs_ids[i]
            if onet == net:
                continue
            d = poly.distance(og)
            ok = d >= EXTERNAL_MIN - 1e-9
            rows.append({
                "candidate": cand_name, "ref": ref, "pad": num, "role": role,
                "net": net, "kind": "external", "other": oid,
                "other_net": onet, "distance": round(d, 4),
                "required": EXTERNAL_MIN, "ok": ok,
            })

    # Intra-footprint pad gap (different nets in same footprint)
    by_ref = {}
    for ref, num, role, net, poly in target_pads:
        by_ref.setdefault(ref, []).append((num, role, net, poly))
    for ref, pads in by_ref.items():
        for i in range(len(pads)):
            for j in range(i + 1, len(pads)):
                n1, r1, net1, p1 = pads[i]
                n2, r2, net2, p2 = pads[j]
                if net1 == net2:
                    continue
                d = p1.distance(p2)
                ok = d >= PAD_GAP_MIN - 1e-9
                rows.append({
                    "candidate": cand_name, "ref": ref,
                    "pad": f"{n1}/{n2}", "role": f"{r1}/{r2}",
                    "net": f"{net1}|{net2}", "kind": "pad-gap",
                    "other": f"{ref}.{n1}-{ref}.{n2}",
                    "other_net": f"{net1}|{net2}",
                    "distance": round(d, 4),
                    "required": PAD_GAP_MIN, "ok": ok,
                })

    # Inter-footprint target pad gap (different nets, different refs)
    for i in range(len(target_pads)):
        for j in range(i + 1, len(target_pads)):
            ref1, n1, r1, net1, p1 = target_pads[i]
            ref2, n2, r2, net2, p2 = target_pads[j]
            if ref1 == ref2:
                continue
            if net1 == net2:
                continue
            d = p1.distance(p2)
            ok = d >= EXTERNAL_MIN - 1e-9
            rows.append({
                "candidate": cand_name, "ref": f"{ref1}/{ref2}",
                "pad": f"{n1}/{n2}", "role": f"{r1}/{r2}",
                "net": f"{net1}|{net2}", "kind": "inter-fp",
                "other": f"{ref1}.{n1}-{ref2}.{n2}",
                "other_net": f"{net1}|{net2}",
                "distance": round(d, 4),
                "required": EXTERNAL_MIN, "ok": ok,
            })

    return rows

# ---------------------------------------------------------------------------
# Run both candidates at original positions and at grid positions
# ---------------------------------------------------------------------------
all_rows = []
for cand_name in ("SOT223", "MJD340-13"):
    all_rows.extend(evaluate(cand_name, ORIG_POS))
    all_rows.extend(evaluate(cand_name, GRID_POS))

# ---------------------------------------------------------------------------
# Write CSV
# ---------------------------------------------------------------------------
csv_path = EVID / "clearance.csv"
fieldnames = ["candidate", "ref", "pad", "role", "net", "kind",
              "other", "other_net", "distance", "required", "ok"]
with csv_path.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    for row in all_rows:
        w.writerow(row)

# ---------------------------------------------------------------------------
# Write 120-row coordinate CSV (30 refs x 2 candidates x 2 placements = 120)
# ---------------------------------------------------------------------------
coord_path = EVID / "coords.csv"
with coord_path.open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["candidate", "placement", "ref", "x", "y"])
    for cand_name in ("SOT223", "MJD340-13"):
        for placement, pos in (("orig", ORIG_POS), ("grid", GRID_POS)):
            for ref in TARGET_REFS:
                x, y = pos[ref]
                w.writerow([cand_name, placement, ref, f"{x:.4f}", f"{y:.4f}"])

# ---------------------------------------------------------------------------
# Write .kicad_mod files
# ---------------------------------------------------------------------------
def write_kicad_mod(cand_name, path):
    cand = CANDIDATES[cand_name]
    lines = []
    lines.append(f'(footprint "{cand_name}" (version 20240108) (generator "array.py")')
    lines.append('  (layer "F.Cu")')
    lines.append('  (descr "T3 trial footprint; pad geometry source: ' + cand["source"] + '")')
    lines.append('  (tags "T3 trial")')
    lines.append('  (attr smd)')
    for num, role, dx, dy, w, h in cand["pads"]:
        lines.append(f'  (pad "{num}" smd rect (at {dx:.3f} {dy:.3f}) (size {w:.3f} {h:.3f})')
        lines.append('    (layers "F.Cu" "F.Paste" "F.Mask")')
        lines.append('  )')
    lines.append(')')
    path.write_text("\n".join(lines) + "\n")

write_kicad_mod("SOT223", EVID / "SOT223.kicad_mod")
write_kicad_mod("MJD340-13", EVID / "MJD340-13.kicad_mod")

# ---------------------------------------------------------------------------
# Summary JSON
# ---------------------------------------------------------------------------
summary = {
    "candidates": list(CANDIDATES.keys()),
    "candidate_sources": {k: v["source"] for k, v in CANDIDATES.items()},
    "target_refs": TARGET_REFS,
    "placements": ["orig", "grid"],
    "grid_formula": "x = 6 + 9.5*col, y = 40 + 12*row (10 cols x 3 rows)",
    "rules": {
        "ED004-REF-pad-gap": PAD_GAP_MIN,
        "ED004-REF-external": EXTERNAL_MIN,
    },
    "total_rows": len(all_rows),
    "fail_count": sum(1 for r in all_rows if not r["ok"]),
    "by_candidate": {},
}
for cand_name in CANDIDATES:
    sub = [r for r in all_rows if r["candidate"] == cand_name]
    summary["by_candidate"][cand_name] = {
        "rows": len(sub),
        "fail": sum(1 for r in sub if not r["ok"]),
    }
(EVID / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

print(f"rows={len(all_rows)} fails={summary['fail_count']}")
print(f"wrote {csv_path}")
print(f"wrote {coord_path}")
print(f"wrote {EVID / 'SOT223.kicad_mod'}")
print(f"wrote {EVID / 'MJD340-13.kicad_mod'}")
print(f"wrote {EVID / 'summary.json'}")
