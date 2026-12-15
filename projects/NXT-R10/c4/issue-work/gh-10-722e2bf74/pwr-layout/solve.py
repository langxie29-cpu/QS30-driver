#!/usr/bin/env python3
"""PWR low-voltage placement and routing trees (standalone, stdlib only).

Usage: python3 -B solve.py INPUT.json OUTPUT.json

Reads input JSON with keys:
  board  : board identifier (echoed metadata, not needed for solving)
  sha256 : hash copied verbatim to output
  pos    : {ref: [x, y]} movable identical resistors, center coordinates (mm)
  pins   : {net: {"Ref.pin": [abs_x, abs_y]}} absolute pad coordinates (mm)

Chooses a permutation of the existing pos slots (all movable refs assigned to
all old slots, globally) minimizing the SUM over supplied nets of the Euclidean
minimum spanning tree length of the net's pins, where each affected pad is
translated by (new slot center - old ref center). Other refs are fixed.

Output JSON:
  sha256 : copied from input
  slots  : {ref: old_slot_ref} for every movable ref
  edges  : {net: [[pinKey1, pinKey2], ...]} Euclidean MST edges per supplied
           net AFTER translation. All supplied net names are included.
No rounding before comparisons; fully deterministic.
"""

import itertools
import json
import math
import sys


def mst_edges(points):
    """Euclidean MST over a list of (key, (x, y)) points.

    Returns list of [keyA, keyB] edges (deterministic Prim, O(n^2)).
    """
    n = len(points)
    if n < 2:
        return []
    keys = [p[0] for p in points]
    xs = [p[1][0] for p in points]
    ys = [p[1][1] for p in points]

    in_tree = [False] * n
    dist = [float("inf")] * n
    parent = [-1] * n
    dist[0] = 0.0
    edges = []

    for _ in range(n):
        best = -1
        best_d = float("inf")
        for i in range(n):
            if not in_tree[i] and dist[i] < best_d:
                best_d = dist[i]
                best = i
        if best < 0:
            break
        in_tree[best] = True
        if parent[best] != -1:
            a, b = parent[best], best
            # Deterministic edge orientation: order by index (which follows
            # the input key order), keep the keys in a stable order.
            if keys[a] <= keys[b]:
                edges.append([keys[a], keys[b]])
            else:
                edges.append([keys[b], keys[a]])
        bx, by = xs[best], ys[best]
        for i in range(n):
            if not in_tree[i]:
                dx = xs[i] - bx
                dy = ys[i] - by
                d = math.hypot(dx, dy)
                if d < dist[i]:
                    dist[i] = d
                    parent[i] = best
    return edges


def net_length(points):
    """Sum of MST edge lengths for points [(key, (x,y)), ...]."""
    n = len(points)
    if n < 2:
        return 0.0
    xs = [p[1][0] for p in points]
    ys = [p[1][1] for p in points]
    in_tree = [False] * n
    dist = [float("inf")] * n
    dist[0] = 0.0
    total = 0.0
    for _ in range(n):
        best = -1
        best_d = float("inf")
        for i in range(n):
            if not in_tree[i] and dist[i] < best_d:
                best_d = dist[i]
                best = i
        if best < 0:
            break
        in_tree[best] = True
        if dist[best] != float("inf"):
            total += dist[best]
        bx, by = xs[best], ys[best]
        for i in range(n):
            if not in_tree[i]:
                d = math.hypot(xs[i] - bx, ys[i] - by)
                if d < dist[i]:
                    dist[i] = d
    return total


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("usage: solve.py INPUT.json OUTPUT.json\n")
        return 2
    in_path, out_path = argv[1], argv[2]
    with open(in_path, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    sha256 = data["sha256"]
    pos = data["pos"]
    pins = data["pins"]

    refs = list(pos.keys())  # deterministic insertion order from JSON
    slots = {r: (float(pos[r][0]), float(pos[r][1])) for r in refs}

    # Split pin keys into (ref, key) and find which movable refs are touched.
    movable = set(refs)
    pin_refs = {}
    for net, pmap in pins.items():
        for key in pmap:
            if "." in key:
                ref, _ = key.split(".", 1)
            else:
                ref = key
            pin_refs[key] = ref

    affected_nets = []
    for net, pmap in pins.items():
        touched = any(pin_refs[k] in movable for k in pmap)
        if touched:
            affected_nets.append(net)

    # Precompute per-net fixed-point and per-movable contributions.
    # For a candidate slot assignment, want to avoid recomputing MST from
    # scratch.  With <=5040 permutations and small nets, direct evaluation of
    # affected nets is well within budget.
    def evaluate(assignment):
        total = 0.0
        for net in affected_nets:
            pmap = pins[net]
            pts = []
            for key, xy in pmap.items():
                ref = pin_refs[key]
                if ref in movable:
                    ox, oy = slots[ref]
                    nx, ny = slots[assignment[ref]]
                    x = float(xy[0]) + (nx - ox)
                    y = float(xy[1]) + (ny - oy)
                else:
                    x = float(xy[0])
                    y = float(xy[1])
                pts.append((key, (x, y)))
            total += net_length(pts)
        return total

    best_total = None
    best_assignment = None
    for perm in itertools.permutations(refs):
        assignment = dict(zip(refs, perm))
        total = evaluate(assignment)
        if best_total is None or total < best_total:
            best_total = total
            best_assignment = assignment

    if best_assignment is None:
        best_assignment = {r: r for r in refs}

    # Build MST edges for ALL supplied nets after translation.
    edges = {}
    for net, pmap in pins.items():
        pts = []
        for key, xy in pmap.items():
            ref = pin_refs[key]
            if ref in movable:
                ox, oy = slots[ref]
                nx, ny = slots[best_assignment[ref]]
                x = float(xy[0]) + (nx - ox)
                y = float(xy[1]) + (ny - oy)
            else:
                x = float(xy[0])
                y = float(xy[1])
            pts.append((key, (x, y)))
        edges[net] = mst_edges(pts)

    out = {
        "sha256": sha256,
        "slots": {r: best_assignment[r] for r in refs},
        "edges": edges,
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, sort_keys=False)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
