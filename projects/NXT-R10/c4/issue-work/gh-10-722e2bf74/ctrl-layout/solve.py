import json
import math
import sys
from itertools import permutations


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def mst_edges(nodes, cand_edges):
    # Prim's algorithm on given nodes and candidate pair list [(i,j,w)]
    n = len(nodes)
    if n <= 1:
        return [], 0.0
    adj = {i: [] for i in range(n)}
    for i, j, w in cand_edges:
        adj[i].append((j, w))
        adj[j].append((i, w))
    in_tree = [False] * n
    in_tree[0] = True
    used = set()
    edges = []
    total = 0.0
    while len(used) < n - 1:
        best = None
        for i in range(n):
            if not in_tree[i]:
                continue
            for j, w in adj[i]:
                if in_tree[j]:
                    continue
                if best is None or w < best[0] or (w == best[0] and (i, j) < best[1]):
                    best = (w, (i, j))
        if best is None:
            break
        w, (i, j) = best
        in_tree[j] = True
        total += w
        used.add((min(i, j), max(i, j)))
    return sorted(used), total


def main():
    input_path = sys.argv[1]
    output_path = sys.argv[2]
    with open(input_path) as f:
        data = json.load(f)

    pos = data["pos"]
    pins = data["pins"]
    sha256 = data["sha256"]

    refs = sorted(pos.keys())
    movable = refs

    # Determine which nets contain any movable ref.
    net_pin_lists = {}
    for net, pin_map in pins.items():
        net_pin_lists[net] = pin_map

    affected_nets = []
    for net, pin_map in pins.items():
        has_movable = any(key.split(".")[0] in movable for key in pin_map)
        if has_movable:
            affected_nets.append(net)
    affected_nets.sort()

    def build_pin_positions(slot_of_pred):
        # old ref -> new center position
        new_center = {}
        for r in refs:
            new_center[r] = pos[slot_of_pred[r]]
        # compute all pin positions for affected nets
        net_positions = {}
        for net in affected_nets:
            pin_map = pins[net]
            nl = []
            for key in sorted(pin_map.keys()):
                old_x, old_y = pin_map[key]
                ref = key.split(".")[0]
                if ref in new_center:
                    ox, oy = pos[ref]
                    nx, ny = new_center[ref]
                    nl.append((key, (old_x + nx - ox, old_y + ny - oy)))
                else:
                    nl.append((key, (old_x, old_y)))
            net_positions[net] = nl
        return net_positions

    def total_cost(slot_of_pred):
        net_positions = build_pin_positions(slot_of_pred)
        total = 0.0
        for net in affected_nets:
            nl = net_positions[net]
            n = len(nl)
            if n <= 1:
                continue
            cand = []
            for i in range(n):
                for j in range(i + 1, n):
                    cand.append((i, j, dist(nl[i][1], nl[j][1])))
            edges, t = mst_edges(nl, cand)
            total += t
        return total

    best_perm = None
    best = None

    if len(refs) <= 8:
        for perm in permutations(refs):
            slot_of_pred = {refs[i]: perm[i] for i in range(len(refs))}
            c = total_cost(slot_of_pred)
            if best is None or c < best:
                best = c
                best_perm = perm
    else:
        # greedy + 2-opt fallback for large n
        slot_of_pred = {r: r for r in refs}
        best_perm = tuple(refs)
        best = total_cost(slot_of_pred)
        improved = True
        while improved:
            improved = False
            for i in range(len(refs)):
                for j in range(i + 1, len(refs)):
                    cand = list(best_perm)
                    cand[i], cand[j] = cand[j], cand[i]
                    slot_of_pred = {refs[k]: cand[k] for k in range(len(refs))}
                    c = total_cost(slot_of_pred)
                    if c < best:
                        best = c
                        best_perm = tuple(cand)
                        improved = True

    slot_of_pred = {refs[i]: best_perm[i] for i in range(len(refs))}
    net_positions = build_pin_positions(slot_of_pred)

    edges_out = {}
    for net in net_positions:
        nl = net_positions[net]
        n = len(nl)
        cand = []
        for i in range(n):
            for j in range(i + 1, n):
                cand.append((i, j, dist(nl[i][1], nl[j][1])))
        # build deterministic MST: Kruskal to get tie-broken edges
        edge_list = sorted(cand, key=lambda x: (x[2], x[0], x[1]))
        parent = list(range(n))
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        chosen = []
        for i, j, w in edge_list:
            ri, rj = find(i), find(j)
            if ri != rj:
                parent[ri] = rj
                chosen.append((i, j))
                if len(chosen) == n - 1:
                    break
        edges_out[net] = [[nl[i][0], nl[j][0]] for (i, j) in chosen]

    # All supplied nets, even non-affected (fixed).
    for net, pin_map in pins.items():
        if net in edges_out:
            continue
        keys = sorted(pin_map.keys())
        n = len(keys)
        cand = []
        for i in range(n):
            for j in range(i + 1, n):
                cand.append((dist(pin_map[keys[i]], pin_map[keys[j]]), i, j))
        parent = list(range(n))
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        chosen = []
        for w, i, j in sorted(cand):
            ri, rj = find(i), find(j)
            if ri != rj:
                parent[ri] = rj
                chosen.append((i, j))
                if len(chosen) == n - 1:
                    break
        edges_out[net] = [[keys[i], keys[j]] for (i, j) in chosen]

    out = {
        "sha256": sha256,
        "slots": slot_of_pred,
        "edges": edges_out,
    }
    with open(output_path, "w") as f:
        json.dump(out, f, sort_keys=True, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
