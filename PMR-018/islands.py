#!/usr/bin/env python3
"""offline gerber copper connectivity check"""
import sys, json, glob, os
from collections import defaultdict
from net import copper
from shapely.geometry import Point
from shapely.strtree import STRtree
from shapely.ops import unary_union

GEOM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../PMR-016/regression/geometry.json")
OUT = "islands.json"


class DSU:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


def layer_islands(root, brd):
    gdir = os.path.join(root, brd, "gerber")
    out = {}
    for lyr, pat in (("F", "*.gtl"), ("B", "*.gbl")):
        polys = []
        for f in sorted(glob.glob(os.path.join(gdir, pat))):
            polys.extend(copper(f))
        merged = unary_union(polys) if polys else None
        pts = list(merged.geoms) if merged is not None and merged.geom_type == "MultiPolygon" else \
              ([merged] if merged is not None else [])
        tree = STRtree(pts) if pts else None
        out[lyr] = (pts, tree)
    return out


def locate(pts, tree, x, y):
    if tree is None:
        return None
    p = Point(x, y)
    assert len(tree.query(p,predicate="intersects"))<=1
    for i in tree.query(p, predicate="within"):
        return i
    # boundary points
    for i in tree.query(p):
        if pts[i].covers(p):
            return i
    return None


def main():
    root = sys.argv[1]
    ref = json.load(open(GEOM))
    dsu, island_meta, report = DSU(), {}, {}
    desc = []  # (brd, [label, net, layer, kind])

    for brd, data in ref.items():
        isl = layer_islands(root, brd)
        cnt = {}
        for lyr, (pts, _) in isl.items():
            cnt[lyr] = len(pts)
            for i in range(len(pts)):
                island_meta[(brd, lyr, i)] = (lyr, i)
        cnt["FB"] = 0
        report[brd] = {"islands": cnt, "diffs": []}

        # pad/via points -> islands
        for ent in data.get("copper", []):
            label, net, layer, kind, coords, radius = ent[0], ent[1], ent[2], ent[3], ent[4], ent[5]
            if kind not in ("pad", "via"):
                continue
            x, y = coords[0], coords[1]
            layers = ["F", "B"] if layer == "FB" else [layer]
            ids = []
            for lyr in layers:
                pts, tree = isl[lyr]
                idx = locate(pts, tree, x, y)
                if idx is None:
                    report[brd]["diffs"].append({"type": "unlocated", "label": label, "net": net, "layer": lyr})
                else:
                    ids.append((brd, lyr, idx))
            if len(ids) == 2:
                dsu.union(ids[0], ids[1])
            if ids:
                desc.append((brd, [label, net, layer, kind, ids]))

        # empty nets
        nets_by_pt = defaultdict(set)
        for brd2, d in desc:
            if brd2 == brd:
                nets_by_pt[d[0]].add(d[1])
        all_nets = set(e[1] for e in data.get("copper", []) if e[1])
        for n in all_nets:
            if not any(n in v for v in nets_by_pt.values()):
                report[brd]["diffs"].append({"type": "empty_net", "net": n})

    # group pads by geometric island
    groups = defaultdict(list)

    def root_of(ids):
        return dsu.find(ids[0]) if ids else None

    for brd, d in desc:
        if d[3] != "pad":
            continue
        r = root_of(d[4])
        if r is not None:
            groups[r].append((brd, d[0], d[1]))

    # compare
    pad_nets = defaultdict(set)      # label -> nets
    net_pads = defaultdict(set)      # net -> labels
    for brd, d in desc:
        if d[3] == "pad":
            pad_nets[d[0]].add(d[1])
            net_pads[(brd,d[1])].add(d[0])

    for r, members in groups.items():
        nets = set(m[2] for m in members)
        if len(nets) > 1:
            brds = sorted(set(m[0] for m in members))
            for b in brds:
                report[b]["diffs"].append({
                    "type": "short", "nets": sorted(nets),
                    "pads": sorted(m[1] for m in members if m[0] == b)})

    # open: same net split across multiple islands
    for (board,net), labels in net_pads.items():
        roots = set()
        for brd, d in desc:
            if board==brd and d[3] == "pad" and d[1] == net and d[4]:
                roots.add(root_of(d[4]))
        if len(roots) > 1:
            for brd, d in desc:
                if board==brd and d[3] == "pad" and d[1] == net:
                    report[brd]["diffs"].append({"type": "open", "net": net, "label": d[0]})

    # missing pads: reference pad labels that were not located
    for brd, data in ref.items():
        for ent in data.get("copper", []):
            if ent[3] != "pad":
                continue
            label = ent[0]
            ok = any(d[0] == label and d[3] == "pad" and (not d[4] or len(d[4]) > 0)
                     for b2, d in desc if b2 == brd)
            if not ok:
                report[brd]["diffs"].append({"type": "missing", "label": label, "net": ent[1]})

    is_ok = True
    out = {}
    for brd, r in report.items():
        r["diffs"] = [dict(t) for t in r["diffs"]]
        out[brd] = r
        if r["diffs"]:
            is_ok = False
        if "islands" in r:
            r["islands"]["FB"] = len(set(dsu.find(k) for k in island_meta
                                         if k[0] == brd))
    json.dump(out, open(OUT, "w"), indent=2, default=str)
    sys.exit(0 if is_ok else 1)


if __name__ == "__main__":
    main()
