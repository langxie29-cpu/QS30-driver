#!/usr/bin/env python3
"""T5/3 final geometry audit. Reads start.json (baseline cb5f52b) and final.json
(actual candidate), both produced by tools/measure.py. Writes evidence/audit/.
Geometry only. No network, no git, no background tasks, no model calls."""
import json, sys, csv, math, collections
from pathlib import Path
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union

ROOT = Path("/work")
START = ROOT / "start.json"
FINAL = ROOT / "final.json"
OUT = ROOT / "evidence" / "audit"
OUT.mkdir(parents=True, exist_ok=True)

BOARDS = ("CTRL", "PANEL", "DRV", "PWR")

HV_NETS = {
    "DRV": [
        "/K1_1", "/K1_2", "/K1_3", "/K2_1", "/K2_2", "/K2_3",
        "/K3_1", "/K3_2", "/K3_3",
        "/A1/2/3", "/A1/2/3_MID", "/A2/2/3", "/A2/2/3_MID",
        "/A3/2/3", "/A3/2/3_MID", "/HV",
    ],
    "PWR": [
        "/HV_BUS", "/HV1", "/HV2", "/HV3", "/BOOST_SW",
        "/BLEED_A", "/BLEED_B", "/BOOST_FB_1", "/BOOST_FB_2",
        "/OV_SENSE_1", "/OV_SENSE_2", "/READY_SENSE_1", "/READY_SENSE_2",
    ],
}

# Q2 / C32 / J2 / J5-7 refs
FOCUS_REFS = ["Q2", "C32", "J2", "J5", "J6", "J7"]

# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------
_CORE_CACHE = {}
def core_geom(entry):
    """entry = [id, net, layer, kind, p, r]
    p = [x,y,w/2-rad,h/2-rad] for pad (rect core) or [x1,y1,x2,y2] for line
    or [x,y,0,0] for via. Returns shapely geometry of the copper core
    (before adding radius r)."""
    key = (entry[3], tuple(round(v, 6) for v in entry[4]))
    if key in _CORE_CACHE:
        return _CORE_CACHE[key]
    kind = entry[3]
    p = entry[4]
    if kind == "pad":
        x, y, hw, hh = p
        if hw <= 0 and hh <= 0:
            g = Point(x, y)
        elif hw <= 0:
            g = LineString([(x, y - hh), (x, y + hh)])
        elif hh <= 0:
            g = LineString([(x - hw, y), (x + hw, y)])
        else:
            g = sbox(x - hw, y - hh, x + hw, y + hh)
    elif kind == "line":
        x1, y1, x2, y2 = p
        if abs(x1 - x2) < 1e-12 and abs(y1 - y2) < 1e-12:
            g = Point(x1, y1)
        else:
            g = LineString([(x1, y1), (x2, y2)])
    elif kind == "via":
        g = Point(p[0], p[1])
    else:
        raise ValueError(f"unknown kind {kind}")
    _CORE_CACHE[key] = g
    return g

def copper_distance(a, b):
    """Exact min distance between two copper entries (core distance minus radii)."""
    ga = core_geom(a)
    gb = core_geom(b)
    d = ga.distance(gb)
    return max(0.0, d - a[5] - b[5])

def layers_of(entry):
    return set(entry[2])

def shared_layer(a, b):
    return bool(layers_of(a) & layers_of(b))

def is_hv(net, board):
    return net in HV_NETS.get(board, [])

# ---------------------------------------------------------------------------
# Load
# ---------------------------------------------------------------------------
HV_NETS["DRV"] = [f"/K{i}_{j}" for i in range(1,4) for j in range(10)] + [f"/A{i}{s}" for i in range(1,4) for s in ("","_MID")] + ["/HV"]
start = json.loads(START.read_text())
final = json.loads(FINAL.read_text())

report = []
def log(s):
    report.append(s)
    print(s)

# ---------------------------------------------------------------------------
# 1. refs and pad numbers/nets unchanged
# ---------------------------------------------------------------------------
log("== 1. refs and pad numbers/nets ==")
for b in BOARDS:
    s_fp = start[b]["fp"]
    f_fp = final[b]["fp"]
    assert set(s_fp.keys()) == set(f_fp.keys()), f"{b}: footprint ref set changed"
    for ref in s_fp:
        sp = s_fp[ref]["pads"]
        fp = f_fp[ref]["pads"]
        assert len(sp) == len(fp), f"{b}/{ref}: pad count changed"
        s_map = collections.Counter((p["num"], p["net"]) for p in sp)
        f_map = collections.Counter((p["num"], p["net"]) for p in fp)
        assert s_map == f_map, f"{b}/{ref}: pad num/net changed"
    log(f"{b}: refs={len(s_fp)} pads unchanged OK")

# ---------------------------------------------------------------------------
# 2. baseline copper geometry fully preserved (Counter on net/layer/kind/xy/r)
# ---------------------------------------------------------------------------
log("== 2. baseline copper preservation ==")
def copper_key(e):
    # ignore UUID (entry[0]); keep net, layer, kind, p, r
    return (e[1], e[2], e[3], tuple(round(v, 6) for v in e[4]), round(e[5], 6))

for b in BOARDS:
    s_cu = [e for e in start[b]["copper"] if not (b=="PWR" and e[3]=="pad" and e[0].split(".")[0] in ("Q2","C32"))]
    f_cu = final[b]["copper"]
    s_counter = collections.Counter(copper_key(e) for e in s_cu)
    f_counter = collections.Counter(copper_key(e) for e in f_cu)
    missing = s_counter - f_counter
    assert not missing, f"{b}: baseline copper missing: {list(missing.items())[:5]}"
    log(f"{b}: baseline copper {len(s_cu)} entries all preserved OK")

# ---------------------------------------------------------------------------
# 3. board outline size and M3 hole positions unchanged
# ---------------------------------------------------------------------------
log("== 3. outline and M3 holes ==")
for b in BOARDS:
    assert start[b]["box"] == final[b]["box"], f"{b}: box changed {start[b]['box']} -> {final[b]['box']}"
    # M3 holes: pads with drill ~3.2mm (M3 clearance) or 3.0
    def m3_holes(data):
        holes = []
        for ref, ft in data["fp"].items():
            for p in ft["pads"]:
                if p["drill"] and abs(p["drill"] - 3.2) < 0.3:
                    holes.append((round(p["xy"][0], 4), round(p["xy"][1], 4)))
        return sorted(holes)
    sh = m3_holes(start[b])
    fh = m3_holes(final[b])
    assert sh == fh, f"{b}: M3 holes changed {sh} -> {fh}"
    log(f"{b}: box={start[b]['box']} M3 holes={len(sh)} unchanged OK")

# ---------------------------------------------------------------------------
# 4. component positions: only PWR C32, Q2 changed
# ---------------------------------------------------------------------------
log("== 4. component position changes ==")
allowed_moves = {("PWR", "C32"), ("PWR", "Q2")}
for b in BOARDS:
    for ref in start[b]["fp"]:
        sp = start[b]["fp"][ref]["pos"]
        fp = final[b]["fp"][ref]["pos"]
        if sp != fp:
            assert (b, ref) in allowed_moves, f"{b}/{ref}: unexpected move {sp} -> {fp}"
            log(f"{b}/{ref}: moved {sp} -> {fp} (allowed)")
log("position check OK")

# ---------------------------------------------------------------------------
# 5. DRV/PWR no zones
# ---------------------------------------------------------------------------
log("== 5. zones ==")
for b in ("DRV", "PWR"):
    assert start[b]["zones"] == [] and final[b]["zones"] == [], f"{b}: zones present"
    log(f"{b}: no zones OK")

# ---------------------------------------------------------------------------
# 6. exact min distance between different-net copper on shared layers
#    (DRV/PWR), including new copper
# ---------------------------------------------------------------------------
log("== 6. DRV/PWR different-net min distances ==")
def new_ids(b):
    s_keys = set(copper_key(e) for e in start[b]["copper"])
    return set(e[0] for e in final[b]["copper"] if copper_key(e) not in s_keys)

def all_pairs_min(b):
    cu = final[b]["copper"]
    n = len(cu)
    best = {}
    for i in range(n):
        for j in range(i + 1, n):
            a, c = cu[i], cu[j]
            if a[1] == c[1]:
                continue
            if not shared_layer(a, c):
                continue
            d = copper_distance(a, c)
            key = tuple(sorted((a[1], c[1])))
            if key not in best or d < best[key][0]:
                best[key] = (d, a[0], c[0], a[1], c[1], a[2], c[2])
    return best

for b in ("DRV", "PWR"):
    best = all_pairs_min(b)
    log(f"{b}: {len(best)} different-net pairs on shared layers")
    # write CSV
    with open(OUT / f"{b}_diffnet_min.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["net_a", "net_b", "min_dist_mm", "id_a", "id_b", "layer_a", "layer_b"])
        for key, (d, ia, ib, na, nb, la, lb) in sorted(best.items(), key=lambda kv: kv[1][0]):
            w.writerow([na, nb, f"{d:.6f}", ia, ib, la, lb])

# ---------------------------------------------------------------------------
# 7. HV nets: nearest path per HV net, and all <2mm paths CSV
# ---------------------------------------------------------------------------
log("== 7. HV nets ==")
hv_rows = []
for b in ("DRV", "PWR"):
    cu = final[b]["copper"]
    nids = new_ids(b)
    hv_nets = HV_NETS[b]
    # nearest path for each HV net
    for hv in hv_nets:
        hv_entries = [e for e in cu if e[1] == hv]
        if not hv_entries:
            continue
        best = None
        for a in hv_entries:
            for c in cu:
                if c[1] == hv:
                    continue
                if not shared_layer(a, c):
                    continue
                d = copper_distance(a, c)
                if best is None or d < best[0]:
                    best = (d, a, c)
        if best:
            d, a, c = best
            hv_rows.append({
                "board": b, "hv_net": hv, "other_net": c[1],
                "dist_mm": d, "id_hv": a[0], "id_other": c[0],
                "layer_hv": a[2], "layer_other": c[2],
                "hv_new": a[0] in nids, "other_new": c[0] in nids,
                "etch_002": max(0.0, d - 0.02), "solder_010": max(0.0, d - 0.10),
            })
    # all <2mm paths
    for i in range(len(cu)):
        for j in range(i + 1, len(cu)):
            a, c = cu[i], cu[j]
            if a[1] == c[1]:
                continue
            if not shared_layer(a, c):
                continue
            if not (is_hv(a[1], b) or is_hv(c[1], b)):
                continue
            d = copper_distance(a, c)
            if d < 2.0:
                hv_rows.append({
                    "board": b, "hv_net": a[1] if is_hv(a[1], b) else c[1],
                    "other_net": c[1] if is_hv(a[1], b) else a[1],
                    "dist_mm": d, "id_hv": a[0] if is_hv(a[1], b) else c[0],
                    "id_other": c[0] if is_hv(a[1], b) else a[0],
                    "layer_hv": a[2] if is_hv(a[1], b) else c[2],
                    "layer_other": c[2] if is_hv(a[1], b) else a[2],
                    "hv_new": (a[0] if is_hv(a[1], b) else c[0]) in nids,
                    "other_new": (c[0] if is_hv(a[1], b) else a[0]) in nids,
                    "etch_002": max(0.0, d - 0.02), "solder_010": max(0.0, d - 0.10),
                })

with open(OUT / "hv_paths.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["board", "hv_net", "other_net", "dist_mm", "id_hv", "id_other",
                "layer_hv", "layer_other", "hv_new", "other_new",
                "etch_002", "solder_010"])
    for r in hv_rows:
        w.writerow([r["board"], r["hv_net"], r["other_net"], f"{r['dist_mm']:.6f}",
                    r["id_hv"], r["id_other"], r["layer_hv"], r["layer_other"],
                    r["hv_new"], r["other_new"],
                    f"{r['etch_002']:.6f}", f"{r['solder_010']:.6f}"])
log(f"hv_paths.csv: {len(hv_rows)} rows")

# ---------------------------------------------------------------------------
# 8. Q2 C32 J2 J5-7 internal and external nearest different-net distance
# ---------------------------------------------------------------------------
log("== 8. focus refs nearest different-net ==")
focus_rows = []
for b in BOARDS:
    cu = final[b]["copper"]
    for ref in FOCUS_REFS:
        if ref not in final[b]["fp"]:
            continue
        ref_entries = [e for e in cu if e[0].startswith(ref + ".")]
        if not ref_entries:
            continue
        # internal: between pads of same ref
        internal = None
        for i in range(len(ref_entries)):
            for j in range(i + 1, len(ref_entries)):
                a, c = ref_entries[i], ref_entries[j]
                if a[1] == c[1]:
                    continue
                if not shared_layer(a, c):
                    continue
                d = copper_distance(a, c)
                if internal is None or d < internal[0]:
                    internal = (d, a, c)
        # external: to any other-net copper not in this ref
        external = None
        for a in ref_entries:
            for c in cu:
                if c[0].startswith(ref + "."):
                    continue
                if a[1] == c[1]:
                    continue
                if not shared_layer(a, c):
                    continue
                d = copper_distance(a, c)
                if external is None or d < external[0]:
                    external = (d, a, c)
        focus_rows.append({
            "board": b, "ref": ref,
            "internal_dist": internal[0] if internal else None,
            "internal_nets": f"{internal[1][1]}|{internal[2][1]}" if internal else "",
            "external_dist": external[0] if external else None,
            "external_net": external[2][1] if external else "",
        })
with open(OUT / "focus_refs.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["board", "ref", "internal_dist_mm", "internal_nets",
                "external_dist_mm", "external_net"])
    for r in focus_rows:
        w.writerow([r["board"], r["ref"],
                    f"{r['internal_dist']:.6f}" if r["internal_dist"] is not None else "",
                    r["internal_nets"],
                    f"{r['external_dist']:.6f}" if r["external_dist"] is not None else "",
                    r["external_net"]])
log(f"focus_refs.csv: {len(focus_rows)} rows")

# ---------------------------------------------------------------------------
# 9. power loop net track lengths and via counts
# ---------------------------------------------------------------------------
log("== 9. power loop lengths and vias ==")
POWER_NETS = {
    "PWR": ["/BOOST_IN", "/BOOST_SW", "/GATE", "/GATE_DRV", "/SHUNT_HI", "/HV_BUS", "/BOOST_CS"],
    "DRV": ["/K1_1", "/K1_2", "/K1_3", "/K2_1", "/K2_2", "/K2_3",
            "/K3_1", "/K3_2", "/K3_3", "/A1/2/3", "/A1/2/3_MID",
            "/A2/2/3", "/A2/2/3_MID", "/A3/2/3", "/A3/2/3_MID", "/HV"],
}
power_rows = []
for b, nets in POWER_NETS.items():
    cu = final[b]["copper"]
    for net in nets:
        entries = [e for e in cu if e[1] == net]
        length = 0.0
        vias = 0
        for e in entries:
            if e[3] == "line":
                x1, y1, x2, y2 = e[4]
                length += math.hypot(x2 - x1, y2 - y1)
            elif e[3] == "via":
                vias += 1
        power_rows.append({"board": b, "net": net, "length_mm": length, "vias": vias})
with open(OUT / "power_loop.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["board", "net", "length_mm", "vias"])
    for r in power_rows:
        w.writerow([r["board"], r["net"], f"{r['length_mm']:.6f}", r["vias"]])
log(f"power_loop.csv: {len(power_rows)} rows")

# ---------------------------------------------------------------------------
# 10. coords.csv 120 trial placements: front copper only (incl. through-hole)
#     compare new pads vs untouched copper and other new pads, NOT old Q2-31 pad
# ---------------------------------------------------------------------------
log("== 10. coords.csv trial placements ==")
coords_path = ROOT / "evidence" / "array" / "coords.csv"
if coords_path.exists():
    # Load candidate pad definitions from the embedded CANDIDATES block
    CANDIDATES = {
        "SOT223": {
            "pads": [
                ("1", "B", -2.3, 3.0, 1.10, 1.8),
                ("2", "C",  0.0, 3.0, 1.10, 1.8),
                ("3", "E",  2.3, 3.0, 1.10, 1.8),
                ("2", "TAB", 0.0, -3.0, 3.5, 1.8),
            ],
        },
        "MJD340-13": {
            "pads": [
                ("1", "B", -2.286, 4.05, 1.060, 2.6),
                ("3", "E",  2.286, 4.05, 1.060, 2.6),
                ("2", "TAB", 0.0, -2.50, 5.632, 5.7),
            ],
        },
    }
    # DRV front copper, excluding old Q2..Q31 pads
    pwr_cu = final["DRV"]["copper"]
    def is_old_q2_31(e):
        if not e[0].startswith("Q"):
            return False
        try:
            num = int(e[0].split(".")[0][1:])
            return 2 <= num <= 31
        except ValueError:
            return False
    front_cu = [e for e in pwr_cu if "F" in e[2] and not is_old_q2_31(e)]

    # old pads per ref: num1=B, num2=E, num3=C=TAB real net
    old_pads = {}
    for ref, ft in final["DRV"]["fp"].items():
        if not is_old_q2_31([ref + ".x"]):
            continue
        for p in ft["pads"]:
            old_pads.setdefault(ref, {})[p["num"]] = p["net"]

    trial_rows = []
    with open(coords_path, newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            cand = row["candidate"]
            x = float(row["x"])
            y = float(row["y"])
            ref = row.get("ref", "")
            pads = CANDIDATES[cand]["pads"]
            new_entries = []
            for (num, role, dx, dy, w, h) in pads:
                px = x + dx
                py = y + dy
                net = old_pads.get(ref, {}).get({"B":"1","E":"2","C":"3","TAB":"3"}[role], f"/NEW_{role}")
                new_entries.append([f"NEW.{num}.{role}", net, "F", "pad",
                                    [px, py, w / 2.0, h / 2.0], 0.0])
            overlaps = 0
            min_internal = None
            min_external = None
            for i, a in enumerate(new_entries):
                for c in front_cu:
                    if a[1] == c[1]:
                        continue
                    if not shared_layer(a, c):
                        continue
                    d = copper_distance(a, c)
                    if d <= 0.0:
                        overlaps += 1
                    if min_external is None or d < min_external:
                        min_external = d
                for j in range(i + 1, len(new_entries)):
                    c = new_entries[j]
                    if a[1] == c[1]:
                        continue
                    d = copper_distance(a, c)
                    if d <= 0.0:
                        overlaps += 1
                    if min_internal is None or d < min_internal:
                        min_internal = d
            trial_rows.append({
                "candidate": cand, "x": x, "y": y,
                "overlaps": overlaps,
                "internal_min": min_internal,
                "external_min": min_external,
            })
    with open(OUT / "coords_trials.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["candidate", "x", "y", "overlaps", "internal_min_mm", "external_min_mm"])
        for r in trial_rows:
            w.writerow([r["candidate"], r["x"], r["y"], r["overlaps"],
                        f"{r['internal_min']:.6f}" if r["internal_min"] is not None else "",
                        f"{r['external_min']:.6f}" if r["external_min"] is not None else ""])
    log(f"coords_trials.csv: {len(trial_rows)} rows")
else:
    log("coords.csv not found, skipping trial placements")

# ---------------------------------------------------------------------------
# 11. safety qualification still BLOCKED
# ---------------------------------------------------------------------------
log("== 11. safety qualification ==")
log("SAFETY QUALIFICATION: BLOCKED (2mm is layout target only, not safety clearance)")

# write report
(OUT / "audit_report.txt").write_text("\n".join(report) + "\n")
print("AUDIT COMPLETE")
