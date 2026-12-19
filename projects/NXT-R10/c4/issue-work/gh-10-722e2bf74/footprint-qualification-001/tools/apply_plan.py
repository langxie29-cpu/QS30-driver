#!/usr/bin/env python3
"""Apply a local route plan JSON to a copy of a KiCad board and refill zones.

Usage: apply_plan.py BOARD input_board output_board plan.json
       [--removed-uuids file]
"""
import sys, json
from pathlib import Path
import pcbnew as k

board_name = sys.argv[1]
in_pcb = Path(sys.argv[2])
out_pcb = Path(sys.argv[3])
plan = json.loads(Path(sys.argv[4]).read_text(encoding="utf-8"))
removed = set()
if "--removed-uuids" in sys.argv:
    removed = set(x.strip() for x in Path(sys.argv[sys.argv.index("--removed-uuids") + 1]).read_text().splitlines() if x.strip())
if "removed_uuids" in plan:
    removed |= set(plan["removed_uuids"])
removed_nets = set(plan.get("removed_nets", []))

b = k.LoadBoard(str(in_pcb))
b.BuildConnectivity()

# Remove selected existing copper objects by UUID (for approved rip-up reroutes).
removed_count = 0
if removed or removed_nets:
    for t in list(b.GetTracks()):
        if t.m_Uuid.AsString() in removed or t.GetNetname() in removed_nets:
            b.RemoveNative(t)
            removed_count += 1

added_tracks = list(plan.get("added_tracks", []))
added_vias = list(plan.get("added_vias", []))
if not added_tracks and not added_vias and plan.get("nets"):
    for r in plan["nets"]:
        if r.get("ok"):
            added_tracks += r.get("tracks", [])
            added_vias += r.get("vias", [])

for tr in added_tracks:
    t = k.PCB_TRACK(b)
    t.SetStart(k.VECTOR2I(k.FromMM(float(tr["a"][0])), k.FromMM(float(tr["a"][1]))))
    t.SetEnd(k.VECTOR2I(k.FromMM(float(tr["b"][0])), k.FromMM(float(tr["b"][1]))))
    t.SetWidth(k.FromMM(float(tr.get("width", 0.2))))
    t.SetLayer(k.F_Cu if tr["layer"] == "F.Cu" else k.B_Cu)
    net = b.FindNet(tr["net"])
    if net is None:
        raise ValueError("unknown net " + str(tr["net"]))
    t.SetNet(net)
    b.Add(t)

for vd in added_vias:
    v = k.PCB_VIA(b)
    v.SetPosition(k.VECTOR2I(k.FromMM(float(vd["pos"][0])), k.FromMM(float(vd["pos"][1]))))
    v.SetWidth(k.FromMM(float(vd.get("width", 0.6))))
    v.SetDrill(k.FromMM(float(vd.get("drill", 0.3))))
    v.SetLayerPair(k.F_Cu, k.B_Cu)
    v.SetViaType(k.VIATYPE_THROUGH)
    net = b.FindNet(vd["net"])
    if net is None:
        raise ValueError("unknown net " + str(vd["net"]))
    v.SetNet(net)
    b.Add(v)

# Optional in-place width corrections for imported (e.g. Freerouting neckdown) tracks.
width_changes = {x["uuid"]: x["width"] for x in plan.get("set_widths", [])}
if width_changes:
    changed = 0
    for t in b.GetTracks():
        if t.GetClass() != "PCB_VIA" and t.m_Uuid.AsString() in width_changes:
            t.SetWidth(k.FromMM(float(width_changes[t.m_Uuid.AsString()])))
            changed += 1
    print(f"width changes applied: {changed}/{len(width_changes)}")

b.BuildConnectivity()
if b.Zones():
    k.ZONE_FILLER(b).Fill(b.Zones())
out_pcb.parent.mkdir(parents=True, exist_ok=True)
if not k.SaveBoard(str(out_pcb), b):
    raise SystemExit("SaveBoard failed")
print(json.dumps({"board": board_name, "in": str(in_pcb), "out": str(out_pcb), "removed": removed_count,
                  "added_tracks": len(added_tracks), "added_vias": len(added_vias), "nets": sorted({t["net"] for t in added_tracks} | {v["net"] for v in added_vias})}, ensure_ascii=False))
