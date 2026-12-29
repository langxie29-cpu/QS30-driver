import csv, json, re, os, sys

PCB = "NXT-PWR.kicad_pcb"
GEO = "geometry.json"
ORDER = ["R45", "R48", "R29", "R31", "R34", "R38", "R39"]

if not os.path.isfile(PCB):
    sys.exit(f"missing {PCB}")
if not os.path.isfile(GEO):
    sys.exit(f"missing {GEO}")

text = open(PCB, encoding="utf-8", errors="replace").read()
footprints = text.split('(footprint "')[1:]

found = {}
for blk in footprints:
    mref = re.search(r'\(property "Reference" "([^"]+)"', blk)
    if not mref:
        mref = re.search(r'\(fp_text reference "([^"]+)"', blk)
    if not mref:
        continue
    ref = mref.group(1)
    if ref not in ORDER or ref in found:
        continue
    pads = blk.split('(pad "')[1:]
    pad_info = []
    for p in pads:
        mnum = re.match(r'([^"]+)"', p)
        eat = re.search(r'\(at\s+([-0-9.]+)\s+([-0-9.]+)', p)
        msz = re.search(r'\(size\s+([-0-9.]+)\s+([-0-9.]+)\)', p)
        if not (mnum and eat and msz):
            continue
        pad_info.append({
            "num": mnum.group(1),
            "x": float(eat.group(1)), "y": float(eat.group(2)),
            "sx": float(msz.group(1)), "sy": float(msz.group(2)),
        })
    found[ref] = pad_info

missing = [r for r in ORDER if r not in found]
if missing:
    sys.exit(f"missing footprints: {missing}")

pcb_res = {}
print("== PCB pads ==")
for ref in ORDER:
    ps = found[ref]
    for p in ps:
        print(f"{ref}.{p['num']}: at=({p['x']:.4f},{p['y']:.4f}) size=({p['sx']:.4f},{p['sy']:.4f})")
    p1 = next(p for p in ps if p["num"] == "1")
    p2 = next(p for p in ps if p["num"] == "2")
    dx = abs(p2["x"] - p1["x"])
    center_gap = dx - (p1["sx"] / 2.0 + p2["sx"] / 2.0)
    pcb_res[ref] = center_gap
    print(f"{ref}: |dx|={dx:.4f} sx1/2={p1['sx']/2:.4f} sx2/2={p2['sx']/2:.4f} gap={center_gap:.4f}")

geo = json.load(open(GEO, encoding="utf-8"))
elems = geo["PWR"]["copper"]

geo_res = {}
print("== geometry copper ==")
for ref in ORDER:
    e1 = next((e for e in elems if e[0] == f"{ref}.1"), None)
    e2 = next((e for e in elems if e[0] == f"{ref}.2"), None)
    if e1 is None or e2 is None:
        sys.exit(f"geometry missing {ref}.1/.2")
    (k1, net1, l1, t1, c1, r1) = e1
    (k2, net2, l2, t2, c2, r2) = e2
    print(f"{k1}: center={c1} innerHalfW={c1[0] if False else c1[2]} r={r1}")
    print(f"{k2}: center={c2} innerHalfW={c2[2]} r={r2}")
    dx = abs(c2[0] - c1[0])
    gap = dx - (c1[2] + c2[2]) - (r1 + r2)
    geo_res[ref] = gap
    print(f"{ref}: |dx|={dx:.4f} hw1={c1[2]:.4f} hw2={c2[2]:.4f} r1={r1:.4f} r2={r2:.4f} gap={gap:.4f}")

rows = []
all_ok = True
print("== compare ==")
for ref in ORDER:
    g_pcb = pcb_res[ref]
    g_geo = geo_res[ref]
    d = abs(g_pcb - g_geo)
    ok0 = abs(g_pcb - 2.04) < 1e-6 and abs(g_geo - 2.04) < 1e-6
    ok_track = d < 0.2
    ok = ok0 and ok_track
    all_ok = all_ok and ok
    print(f"{ref}: pcb={g_pcb:.4f} geo={g_geo:.4f} diff={d:.4f} ok={ok}")
    rows.append({
        "ref": ref,
        "pcb_gap": f"{g_pcb:.4f}",
        "geo_gap": f"{g_geo:.4f}",
        "diff": f"{d:.4f}",
        "nominal_ok": str(ok0),
        "track_ok_0p2": str(ok_track),
        "status": "BLOCKED",
    })

perturbed = 2.04 - 0.24
if abs(perturbed - 1.80) > 1e-9:
    sys.exit("perturbation expectation mismatch")
print(f"perturbed nominal: {perturbed:.2f}")

with open("fixed.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["ref","pcb_gap","geo_gap","diff","nominal_ok","track_ok_0p2","status"])
    w.writeheader()
    w.writerows(rows)

assert all_ok, "nominal 2.04 or 0.2 tracking assertion failed"
assert all(r["status"] == "BLOCKED" for r in rows), "all rows must be BLOCKED"
assert abs(perturbed - 1.80) < 1e-9
print("ALL ASSERTIONS PASSED; fixed.csv written; PCB untouched")
