#!/usr/bin/env python3
"""PANEL low-voltage placement + routing trees for native KiCad candidate.

Standalone, Python stdlib only, deterministic.

Usage:
    python3 -B solve.py INPUT.json OUTPUT.json

Input JSON keys:
    board : board identifier
    sha256: digest carried through verbatim to the output
    pos   : {movable_ref: [x, y]} centers (mm) of identical resistors
    pins  : {net: {"Ref.pin": [x, y]}} absolute pad coordinates (mm)

We choose a permutation of the existing pos slots, assigned to the movable
refs, globally minimizing the SUM of Euclidean minimum spanning tree lengths
over the supplied nets.  Enumeration is exhaustive for <= 5040 permutations
(7 movable refs -> 7! = 5040); only the nets touched by movable refs
("affected nets") are re-evaluated per permutation, all other nets are
constant and add a fixed offset that cancels in the argmin (reported in the
output anyway, via the final MST pass).

For each candidate permutation every affected pad is translated by
(new center of its ref) - (old center of its ref).  Refs not in `pos` are
fixed.

Output JSON:
    sha256 : copied from input
    slots  : {movable_ref: old_slot_ref} covering every movable ref (strings)
    edges  : {net: [[pinKey1, pinKey2], ...]} for ALL supplied nets, a
             Euclidean minimum spanning tree using the translated coordinates
             of the chosen placement.

No rounding happens before comparisons.  No PCB edits, no electrical
qualification.
"""

import itertools
import json
import math
import sys


def dist(a, b):
    dx = a[0] - b[0]
    dy = a[1] - b[1]
    return math.sqrt(dx * dx + dy * dy)


def euclid_mst(points):
    """points: list of (key, (x, y)).  Returns (total_length, [(key_a, key_b)]).

    Prim's algorithm, deterministic: ties break on the lowest key index, then
    on the lowest candidate key index.  Exact float comparison, no rounding.
    """
    n = len(points)
    if n <= 1:
        return 0.0, []
    keys = [p[0] for p in points]
    coords = [p[1] for p in points]

    in_tree = [False] * n
    best = [float("inf")] * n
    best_from = [-1] * n

    start = 0  # deterministic root: first point (sorted key order by caller)
    in_tree[start] = True
    for j in range(n):
        if j == start:
            continue
        d = dist(coords[start], coords[j])
        best[j] = d
        best_from[j] = start

    total = 0.0
    edges = []
    for _ in range(n - 1):
        pick = -1
        pick_d = float("inf")
        for j in range(n):
            if in_tree[j]:
                continue
            if best[j] < pick_d:
                pick_d = best[j]
                pick = j
        if pick < 0:
            break
        in_tree[pick] = True
        total += pick_d
        edges.append((keys[best_from[pick]], keys[pick]))
        cu = coords[pick]
        for j in range(n):
            if in_tree[j]:
                continue
            d = dist(cu, coords[j])
            if d < best[j]:
                best[j] = d
                best_from[j] = pick
    return total, edges


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("usage: solve.py INPUT.json OUTPUT.json\n")
        return 2
    in_path, out_path = argv[1], argv[2]
    with open(in_path, "r") as fh:
        data = json.load(fh)

    sha256 = data["sha256"]
    pos = data["pos"]
    pins = data["pins"]

    refs = sorted(pos.keys())
    slot_refs = list(refs)
    old_centers = {r: (float(pos[r][0]), float(pos[r][1])) for r in refs}

    # Per-pad static membership: which net(s), which ref, and fixed offsets
    # relative to the ref's center (so translation is a pure center swap).
    pin_ref = {}
    pin_net = {}
    pin_offset = {}
    for net in sorted(pins.keys()):
        for pin_key, xy in pins[net].items():
            ref = pin_key.split(".", 1)[0]
            pin_ref[pin_key] = ref
            pin_offset[pin_key] = (float(xy[0]), float(xy[1]))
            pin_net.setdefault(pin_key, net)

    affected_nets = []
    for net in sorted(pins.keys()):
        if any(pin_ref[k] in old_centers for k in pins[net]):
            affected_nets.append(net)

    # Static coordinates for pads whose ref never moves.
    static_coords = {}
    for net in sorted(pins.keys()):
        for k, xy in pins[net].items():
            if pin_ref[k] not in old_centers:
                static_coords[k] = (float(xy[0]), float(xy[1]))

    def net_points(net, centers):
        pts = []
        for k in sorted(pins[net].keys()):
            r = pin_ref[k]
            x, y = pin_offset[k]
            if r in centers:
                cx, cy = centers[r]
                ox, oy = old_centers[r]
                pts.append((k, (x + (cx - ox), y + (cy - oy))))
            else:
                pts.append((k, (x, y)))
        return pts

    best_total = None
    best_perm = None
    best_centers = None

    for perm in itertools.permutations(slot_refs):
        centers = {}
        for r, s in zip(refs, perm):
            centers[r] = old_centers[s]
        total = 0.0
        for net in affected_nets:
            t, _ = euclid_mst(net_points(net, centers))
            total += t
        if best_total is None or total < best_total:
            best_total = total
            best_perm = perm
            best_centers = centers

    if best_perm is None:  # no movable refs
        best_perm = tuple(refs)
        best_centers = {}

    slots = {r: s for r, s in zip(refs, best_perm)}

    edges = {}
    for net in sorted(pins.keys()):
        pts = net_points(net, best_centers)
        _, mst = euclid_mst(pts)
        # deterministic edge orientation: canonical order as produced, then
        # sorted for a stable serialization.
        edges[net] = [[a, b] for a, b in mst]

    out = {"sha256": sha256, "slots": slots, "edges": edges}
    with open(out_path, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
