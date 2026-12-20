set -e
cd /work
python3 - <<'PY'
from pathlib import Path
src = Path("tools/audit.py").read_text()

# 1. exclude only Q2/C32 old pads from PWR copper check
old = 's_cu = start[b]["copper"]'
new = 's_cu = [e for e in start[b]["copper"] if not (b=="PWR" and e[3]=="pad" and e[0].split(".")[0] in ("Q2","C32"))]'
assert old in src
src = src.replace(old, new, 1)

# 2. HV_NETS["DRV"] before start = json.loads
anchor = 'start = json.loads(START.read_text())'
assert anchor in src
hv = 'HV_NETS["DRV"] = [f"/K{i}_{j}" for i in range(1,4) for j in range(10)] + [f"/A{i}{s}" for i in range(1,4) for s in ("","_MID")] + ["/HV"]\n'
src = src.replace(anchor, hv + anchor, 1)

# 3. cache core geometry + geometric key for new copper + POWER_NETS PWR fix
old_core = '''def core_geom(entry):
    """entry = [id, net, layer, kind, p, r]
    p = [x,y,w/2-rad,h/2-rad] for pad (rect core) or [x1,y1,x2,y2] for line
    or [x,y,0,0] for via. Returns shapely geometry of the copper core
    (before adding radius r)."""
    kind = entry[3]'''
new_core = '''_CORE_CACHE = {}
def core_geom(entry):
    """entry = [id, net, layer, kind, p, r]
    p = [x,y,w/2-rad,h/2-rad] for pad (rect core) or [x1,y1,x2,y2] for line
    or [x,y,0,0] for via. Returns shapely geometry of the copper core
    (before adding radius r)."""
    key = (entry[3], tuple(round(v, 6) for v in entry[4]))
    if key in _CORE_CACHE:
        return _CORE_CACHE[key]
    kind = entry[3]'''
assert old_core in src
src = src.replace(old_core, new_core, 1)

# cache return values inside core_geom
old_ret = '''    if kind == "pad":
        x, y, hw, hh = p
        if hw <= 0 and hh <= 0:
            return Point(x, y)
        if hw <= 0:
            return LineString([(x, y - hh), (x, y + hh)])
        if hh <= 0:
            return LineString([(x - hw, y), (x + hw, y)])
        return sbox(x - hw, y - hh, x + hw, y + hh)
    elif kind == "line":
        x1, y1, x2, y2 = p
        if abs(x1 - x2) < 1e-12 and abs(y1 - y2) < 1e-12:
            return Point(x1, y1)
        return LineString([(x1, y1), (x2, y2)])
    elif kind == "via":
        return Point(p[0], p[1])
    raise ValueError(f"unknown kind {kind}")'''
new_ret = '''    if kind == "pad":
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
    return g'''
assert old_ret in src
src = src.replace(old_ret, new_ret, 1)

# new copper by geometric key
old_newids = '''def new_ids(b):
    s_ids = set(e[0] for e in start[b]["copper"])
    return set(e[0] for e in final[b]["copper"]) - s_ids'''
new_newids = '''def new_ids(b):
    s_keys = set(copper_key(e) for e in start[b]["copper"])
    return set(e[0] for e in final[b]["copper"] if copper_key(e) not in s_keys)'''
assert old_newids in src
src = src.replace(old_newids, new_newids, 1)

# POWER_NETS PWR fix
old_pwr = '''    "PWR": ["/HV_BUS", "/HV1", "/HV2", "/HV3", "/BOOST_SW", "/BLEED_A", "/BLEED_B",
            "/BOOST_FB_1", "/BOOST_FB_2", "/OV_SENSE_1", "/OV_SENSE_2",
            "/READY_SENSE_1", "/READY_SENSE_2"],'''
new_pwr = '''    "PWR": ["/BOOST_IN", "/BOOST_SW", "/GATE", "/GATE_DRV", "/SHUNT_HI", "/HV_BUS", "/BOOST_CS"],'''
assert old_pwr in src
src = src.replace(old_pwr, new_pwr, 1)

# 4. replace section 10 from "# PWR front copper" to end of section 10
start_marker = '    # PWR front copper, excluding old Q2 pads'
end_marker = '    log(f"coords_trials.csv: {len(trial_rows)} rows")'
i0 = src.index(start_marker)
i1 = src.index(end_marker) + len(end_marker)
new_sec10 = '''    # DRV front copper, excluding old Q2..Q31 pads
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
    log(f"coords_trials.csv: {len(trial_rows)} rows")'''
src = src[:i0] + new_sec10 + src[i1:]

Path("tools/check.py").write_text(src)
print("tools/check.py written")
PY
python3 tools/check.py
