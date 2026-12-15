#!/usr/bin/env python3
"""DRV low-voltage placement/routing tree solver (stdlib only, deterministic).

Input JSON keys:
  board, sha256, pos (movable identical resistor ref -> [x,y] center),
  pins  (net -> {'Ref.pin': [abs x, abs y]}).

We assign the movable refs to the existing pos slots (permutation) so as to
globally minimize the sum of Euclidean MST lengths over all supplied nets.
Exhaustive over permutations when count <= 5040; only affected nets are
recomputed. Output: sha256, slots (ref -> old slot ref), edges (net -> list of
[pinA, pinB] in an Euclidean MST after translation).
"""
import sys
import json
import math
import itertools


def euclid(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def mst_edges(points):
    """points: list of (pin_key, (x, y)). Returns (total_len, [(k1, k2), ...]).

    Prim's algorithm; deterministic tie-breaking by pin key then insertion order.
    """
    n = len(points)
    if n <= 1:
        return 0.0, []
    used = [False] * n
    best = [float("inf")] * n
    link = [-1] * n
    used[0] = True
    for i in range(1, n):
        best[i] = euclid(points[0][1], points[i][1])
        link[i] = 0
    total = 0.0
    edges = []
    for _ in range(n - 1):
        pick = -1
        pick_d = float("inf")
        for i in range(n):
            if not used[i] and (best[i] < pick_d or
                                (best[i] == pick_d and pick != -1 and
                                 points[i][0] < points[pick][0])):
                pick_d = best[i]
                pick = i
        used[pick] = True
        total += pick_d
        a = points[pick][0]
        b = points[link[pick]][0]
        edges.append([a, b] if a < b else [b, a])
        for i in range(n):
            if not used[i]:
                d = euclid(points[pick][1], points[i][1])
                if d < best[i] or (d == best[i] and
                                   (link[i] == -1 or
                                    points[pick][0] < points[link[i]][0])):
                    best[i] = d
                    link[i] = pick
    edges.sort()
    return total, edges


def main():
    if len(sys.argv) != 3:
        sys.stderr.write("usage: solve.py INPUT.json OUTPUT.json\n")
        return 2
    inp_path, out_path = sys.argv[1], sys.argv[2]
    with open(inp_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    sha = data["sha256"]
    pos = data["pos"]
    pins = data["pins"]

    refs = sorted(pos.keys())
    slot_refs = list(refs)  # slots keep identity of the old ref
    # original absolute position of each movable ref
    orig = {r: (float(pos[r][0]), float(pos[r][1])) for r in refs}
    # slot coordinates are the old centers of the slot refs
    slot_xy = {r: orig[r] for r in refs}

    # Pre-parse nets: for each net, split pins into movable (with local offset
    # relative to their ref center) and fixed pins.
    parsed = []
    for net in sorted(pins.keys()):
        entries = pins[net]
        movable = []  # (ref, local_dx, local_dy)
        fixed = []    # (pin_key, (x, y))
        for key in sorted(entries.keys()):
            toks = key.split(".")
            ref = toks[0]
            xy = entries[key]
            x, y = float(xy[0]), float(xy[1])
            if ref in orig:
                cx, cy = orig[ref]
                movable.append((ref, x - cx, y - cy, key))
            else:
                fixed.append((key, (x, y)))
        parsed.append((net, movable, fixed))

    # Nets unaffected by movable refs never change.
    unchanged = {}
    for net, movable, fixed in parsed:
        if not movable:
            pts = [(k, xy) for k, xy in sorted(fixed)]
            _, edges = mst_edges(pts)
            unchanged[net] = edges
        else:
            # precompute fixed-only sub-MST? Simpler: full recompute for affected.
            pass

    def eval_perm(perm):
        # perm[i] = slot index assigned to refs[i]
        new_center = {refs[i]: slot_xy[slot_refs[perm[i]]]
                      for i in range(len(refs))}
        total = 0.0
        for net, movable, fixed in parsed:
            if not movable:
                continue
            pts = list(fixed)
            for ref, dx, dy, key in movable:
                cx, cy = new_center[ref]
                pts.append((key, (cx + dx, cy + dy)))
            pts.sort(key=lambda p: p[0])
            t, _ = mst_edges(pts)
            total += t
        return total

    # exhaustive search
    best_total = None
    best_perm = None
    if len(refs) == 0:
        best_total = 0.0
        best_perm = ()
    else:
        for perm in itertools.permutations(range(len(refs))):
            t = eval_perm(perm)
            if best_total is None or t < best_total:
                best_total = t
                best_perm = perm
            elif t == best_total:
                # deterministic tie-break: lexicographically smallest slot names
                cand = tuple(slot_refs[perm[i]] for i in range(len(refs)))
                cur = tuple(slot_refs[best_perm[i]] for i in range(len(refs)))
                if cand < cur:
                    best_perm = perm

    new_center = {refs[i]: slot_xy[slot_refs[best_perm[i]]]
                  for i in range(len(refs))}
    slots = {refs[i]: slot_refs[best_perm[i]] for i in range(len(refs))}

    edges_out = {}
    for net, movable, fixed in parsed:
        if not movable:
            edges_out[net] = unchanged[net]
            continue
        pts = list(fixed)
        for ref, dx, dy, key in movable:
            cx, cy = new_center[ref]
            pts.append((key, (cx + dx, cy + dy)))
        pts.sort(key=lambda p: p[0])
        _, e = mst_edges(pts)
        edges_out[net] = e

    out = {"sha256": sha, "slots": slots, "edges": edges_out}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, sort_keys=True)
        f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
