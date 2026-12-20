#!/usr/bin/env python3
import os, sys, json, math, shutil
from pathlib import Path

import pcbnew
from shapely.geometry import box, LineString, Point
from shapely.strtree import STRtree

WORK = Path("/work")
CAD = WORK / "cad"
BASE = WORK / "baseline"
EVID = WORK / "evidence"
EVID.mkdir(exist_ok=True)

PWR = CAD / "PWR"
PWR.mkdir(parents=True, exist_ok=True)

# ---------- 1. Fix local footprint file ----------
fp_dir = PWR / "NXT_Local.pretty"
fp_file = fp_dir / "STW25N60M2-EP.kicad_mod"
assert fp_file.exists(), f"missing {fp_file}"
txt = fp_file.read_text()
txt = txt.replace("(size 2.250 2.250) (drill 3.100)", "(size 3.100 3.100) (drill 2.250)").replace("drill 3.10, pad 2.25","drill 2.25, pad 3.10").replace("TO-220","TO-247")
assert txt.count("(size 3.100 3.100) (drill 2.250)")==3
fp_file.write_text(txt)
print("fixed footprint:", fp_file)

# ---------- 2. Load board from baseline ----------
src_pcb = BASE / "PWR" / "NXT-PWR.kicad_pcb"
dst_pcb = PWR / "NXT-PWR.kicad_pcb"
assert src_pcb.exists(), f"missing {src_pcb}"
shutil.copy2(src_pcb, dst_pcb)

io = pcbnew.PCB_IO_KICAD_SEXPR()
board = pcbnew.LoadBoard(str(dst_pcb))
assert board is not None

# ---------- 3. Find old footprints ----------
old_q2 = None
old_c32 = None
for fp in board.GetFootprints():
    ref = fp.GetReference()
    if ref == "Q2":
        old_q2 = fp
    elif ref == "C32":
        old_c32 = fp
assert old_q2 is not None, "Q2 not found"
assert old_c32 is not None, "C32 not found"

# save old pad net map
def pad_net_map(fp):
    d = {}
    for pad in fp.Pads():
        d[pad.GetNumber()] = pad.GetNet()
    return d

q2_nets = pad_net_map(old_q2)
c32_nets = pad_net_map(old_c32)
q2_path = old_q2.GetPath()
q2_uuid = old_q2.m_Uuid
c32_path = old_c32.GetPath()
c32_uuid = old_c32.m_Uuid

# ---------- 4. Load new footprints ----------
lib_local = str(fp_dir.resolve())
lib_cap = os.environ["KICAD9_FOOTPRINT_DIR"] + "/Capacitor_THT.pretty"

new_q2 = io.FootprintLoad(lib_local, "STW25N60M2-EP")
assert new_q2 is not None, "FootprintLoad Q2 failed"
new_c32 = io.FootprintLoad(lib_cap, "CP_Radial_D10.0mm_P5.00mm")
assert new_c32 is not None, "FootprintLoad C32 failed"

def setup_new(fp, ref, value, lib, name, path, uuid):
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    try:
        fp.SetPath(path)
    except Exception:
        pass
    try:
        fp.m_Uuid = uuid
    except Exception:
        pass

setup_new(new_q2, "Q2", "STW25N60M2-EP", "NXT_Local", "STW25N60M2-EP", q2_path, q2_uuid)
setup_new(new_c32, "C32", "4.7u/400V", "Capacitor_THT", "CP_Radial_D10.0mm_P5.00mm", c32_path, c32_uuid)

# ---------- 5. Build obstacle geometry ----------
# component keepouts from remaining footprints
keepouts = []
for fp in board.GetFootprints():
    if fp.GetReference() in ("Q2", "C32"):
        continue
    bb = fp.GetBoundingBox(False, False)
    x0 = bb.GetX() / 1e6
    y0 = bb.GetY() / 1e6
    x1 = (bb.GetX() + bb.GetWidth()) / 1e6
    y1 = (bb.GetY() + bb.GetHeight()) / 1e6
    keepouts.append(box(x0, y0, x1, y1))

# copper from start.json
start = json.load(open(WORK / "start.json"))
copper = start["PWR"]["copper"]
copper_geoms = []
for item in copper:
    cid, net, layers, kind, p, r = item
    if cid.startswith("Q2.") or cid.startswith("C32."):
        continue
    if kind == "line":
        x1, y1, x2, y2 = p
        g = LineString([(x1, y1), (x2, y2)])
    else:
        x, y, hw, hh = p
        g = box(x - hw, y - hh, x + hw, y + hh)
    g = g.buffer(r + 0.01)
    copper_geoms.append(g)

tree_keep = STRtree(keepouts) if keepouts else None
tree_cu = STRtree(copper_geoms) if copper_geoms else None

def hits_keepout(poly):
    if tree_keep is None:
        return False
    for idx in tree_keep.query(poly):
        if keepouts[idx].intersects(poly):
            return True
    return False

def min_dist_cu(poly):
    if tree_cu is None:
        return 1e9
    best = 1e9
    for idx in tree_cu.query(poly.buffer(5.0)):
        d = copper_geoms[idx].distance(poly)
        if d < best:
            best = d
    return best

# ---------- 6. Placement ----------
def q2_pads(cx, cy):
    return [Point(cx + dx, cy) for dx in (-5.45, 0.0, 5.45)]

def q2_envelope(cx, cy):
    return box(cx - 8.5, cy - 3.5, cx + 8.5, cy + 3.5)

def c32_pads(x, y):
    return [Point(x, y), Point(x + 5.0, y)]

def c32_envelope(x, y):
    return box(x - 3, y - 5.5, x + 8, y + 5.5)

def valid_q2(cx, cy, c32_env=None):
    env = q2_envelope(cx, cy)
    if hits_keepout(env):
        return False
    if c32_env is not None and env.intersects(c32_env):
        return False
    for p in q2_pads(cx, cy):
        if min_dist_cu(p) < 3.56:
            return False
    return True

def valid_c32(x, y, q2_env=None):
    env = c32_envelope(x, y)
    if hits_keepout(env):
        return False
    if q2_env is not None and env.intersects(q2_env):
        return False
    for p in c32_pads(x, y):
        if min_dist_cu(p) < 3.43:
            return False
    return True

# targets
q2_target = (96.525, 52.515)
c32_target = (88.905, 46.005)

grid = []
for x in range(10, 121):
    for y in range(9, 92):
        grid.append((x, y))

# Q2 first
q2_candidates = sorted(grid, key=lambda g: (g[0] - q2_target[0])**2 + (g[1] - q2_target[1])**2)
q2_pos = None
for (x, y) in q2_candidates:
    if valid_q2(x, y):
        q2_pos = (x, y)
        break
if q2_pos is None:
    print("DIAG: no Q2 position found")
    sys.exit(1)
print("Q2 pos:", q2_pos)

q2_env = q2_envelope(*q2_pos)

# C32
c32_candidates = sorted(grid, key=lambda g: (g[0] - c32_target[0])**2 + (g[1] - c32_target[1])**2)
c32_pos = None
for (x, y) in c32_candidates:
    if valid_c32(x, y, q2_env):
        c32_pos = (x, y)
        break
if c32_pos is None:
    print("DIAG: no C32 position found")
    sys.exit(1)
print("C32 pos:", c32_pos)

# ---------- 7. Remove old, add new, set nets ----------
board.Remove(old_q2)
board.Remove(old_c32)

new_q2.SetPosition(pcbnew.VECTOR2I(int(q2_pos[0] * 1e6), int(q2_pos[1] * 1e6)))
new_c32.SetPosition(pcbnew.VECTOR2I(int(c32_pos[0] * 1e6), int(c32_pos[1] * 1e6)))

board.Add(new_q2)
board.Add(new_c32)

for pad in new_q2.Pads():
    n = pad.GetNumber()
    if n in q2_nets:
        pad.SetNet(q2_nets[n])
for pad in new_c32.Pads():
    n = pad.GetNumber()
    if n in c32_nets:
        pad.SetNet(c32_nets[n])

# ---------- 8. Save board ----------
io.SaveBoard(str(dst_pcb), board)
print("saved board:", dst_pcb)

# ---------- 9. BOM and schematic replacements ----------
bom_src = BASE / "PWR" / "BOM.csv"
bom_dst = PWR / "BOM.csv"
bom_txt = bom_src.read_text()
bom_txt = bom_txt.replace(
    "PWR,Q2,STP7NM60N,STP7NM60N,Package_TO_SOT_THT:TO-220-3_Vertical,173.8 V boost and feedback,1,mos,False",
    "PWR,Q2,STW25N60M2-EP,STW25N60M2-EP,NXT_Local:STW25N60M2-EP,173.8 V boost and feedback,1,mos,False")
bom_txt = bom_txt.replace(
    "PWR,C32,4.7u/250V,250BXC4R7M8X11.5,Capacitor_THT:CP_Radial_D8.0mm_P3.50mm,\"HV sense, discharge and branch feeds\",1,electrolytic,False",
    "PWR,C32,4.7u/400V,400BXC4R7MEFCCR10X16,Capacitor_THT:CP_Radial_D10.0mm_P5.00mm,\"HV sense, discharge and branch feeds\",1,electrolytic,False")
bom_dst.write_text(bom_txt)
print("saved BOM:", bom_dst)

sch_src = BASE / "PWR" / "NXT-PWR.kicad_sch"
sch_dst = PWR / "NXT-PWR.kicad_sch"
sch_txt = sch_src.read_text()
repls = [
    ('(property "Value" "STP7NM60N" (at 723.90 314.96 0) (effects (font (size 1.02 1.02))))',
     '(property "Value" "STW25N60M2-EP" (at 723.90 314.96 0) (effects (font (size 1.02 1.02))))'),
    ('(property "Footprint" "Package_TO_SOT_THT:TO-220-3_Vertical" (at 723.90 317.50 0) (effects (font (size 1.02 1.02)) (hide yes)))',
     '(property "Footprint" "NXT_Local:STW25N60M2-EP" (at 723.90 317.50 0) (effects (font (size 1.02 1.02)) (hide yes)))'),
    ('(property "MPN" "STP7NM60N" (at 723.90 317.50 0) (effects (font (size 1.02 1.02)) (hide yes)))',
     '(property "MPN" "STW25N60M2-EP" (at 723.90 317.50 0) (effects (font (size 1.02 1.02)) (hide yes)))'),
    ('(property "Value" "4.7u/250V" (at 208.28 393.70 0) (effects (font (size 1.02 1.02))))',
     '(property "Value" "4.7u/400V" (at 208.28 393.70 0) (effects (font (size 1.02 1.02))))'),
    ('(property "Footprint" "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm" (at 208.28 396.24 0) (effects (font (size 1.02 1.02)) (hide yes)))',
     '(property "Footprint" "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm" (at 208.28 396.24 0) (effects (font (size 1.02 1.02)) (hide yes)))'),
    ('(property "MPN" "250BXC4R7M8X11.5" (at 208.28 396.24 0) (effects (font (size 1.02 1.02)) (hide yes)))',
     '(property "MPN" "400BXC4R7MEFCCR10X16" (at 208.28 396.24 0) (effects (font (size 1.02 1.02)) (hide yes)))'),
]
for a, b in repls:
    sch_txt = sch_txt.replace(a, b)
sch_dst.write_text(sch_txt)
print("saved sch:", sch_dst)

# ---------- 10. Evidence ----------
ev = {
    "q2_pos": q2_pos,
    "c32_pos": c32_pos,
    "q2_pads": [[q2_pos[0] + dx, q2_pos[1]] for dx in (-5.45, 0.0, 5.45)],
    "c32_pads": [[c32_pos[0], c32_pos[1]], [c32_pos[0] + 5.0, c32_pos[1]]],
    "q2_nets": {k: str(v.GetNetname()) for k, v in q2_nets.items()},
    "c32_nets": {k: str(v.GetNetname()) for k, v in c32_nets.items()},
}
(EVID / "native_placement.json").write_text(json.dumps(ev, indent=2))
print("evidence written")