#!/usr/bin/env python3
"""Dump physical geometry of one KiCad board to JSON for analysis."""
import sys, json, math, re
from pathlib import Path
import pcbnew as k

src = Path(sys.argv[1])
out = Path(sys.argv[2])
b = k.LoadBoard(str(src))

def mm(v):
    return round(k.ToMM(v), 6)

def xy(v):
    return [mm(v.x), mm(v.y)]

def bb(rect):
    return [mm(rect.GetLeft()), mm(rect.GetTop()), mm(rect.GetRight()), mm(rect.GetBottom())]

def layer_name(lid):
    return b.GetLayerName(lid)

def layers_of(item):
    ls = item.GetLayerSet()
    out = []
    for lid in range(k.PCB_LAYER_ID_COUNT):
        try:
            if ls.Contains(lid):
                out.append(layer_name(lid))
        except Exception:
            pass
    return out

data = {
    "file": str(src),
    "board_bbox": bb(b.GetBoardEdgesBoundingBox()),
    "copper_layers": [layer_name(i) for i in (k.F_Cu, k.B_Cu)],
    "footprints": [],
    "pads": [],
    "tracks": [],
    "vias": [],
    "zones": [],
    "drawings": [],
    "netclasses": {},
}
for fp in b.GetFootprints():
    data["footprints"].append({
        "ref": fp.GetReference(), "value": fp.GetValue(),
        "fpid": fp.GetFPIDAsString(), "pos": xy(fp.GetPosition()),
        "rot": fp.GetOrientationDegrees(), "layer": layer_name(fp.GetLayer()),
        "attr": fp.GetAttributes(), "bbox": bb(fp.GetBoundingBox()),
    })
    for p in fp.Pads():
        data["pads"].append({
            "uuid": p.m_Uuid.AsString(),
            "ref": fp.GetReference(), "pad": p.GetNumber(), "net": p.GetNetname(),
            "pos": xy(p.GetPosition()), "size": xy(p.GetSize()),
            "drill": xy(p.GetDrillSize()), "shape": int(p.GetShape()),
            "attr": int(p.GetAttribute()), "orient": p.GetOrientationDegrees(),
            "layers": layers_of(p), "bbox": bb(p.GetBoundingBox()),
            "roundrect": getattr(p, 'GetRoundRectRadiusRatio', lambda: None)(),
        })
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        data["vias"].append({
            "uuid": t.m_Uuid.AsString(),
            "net": t.GetNetname(), "pos": xy(t.GetPosition()),
            "width": mm(t.GetWidth(k.F_Cu)), "drill": mm(t.GetDrillValue()),
            "locked": bool(t.IsLocked()),
            "top": layer_name(t.TopLayer()), "bottom": layer_name(t.BottomLayer()),
        })
    else:
        z = t.GetClass()
        data["tracks"].append({
            "uuid": t.m_Uuid.AsString(),
            "net": t.GetNetname(), "layer": layer_name(t.GetLayer()),
            "a": xy(t.GetStart()), "b": xy(t.GetEnd()),
            "width": mm(t.GetWidth()), "locked": bool(t.IsLocked()),
        })
for i, z in enumerate(b.Zones()):
    outline = []
    o = z.Outline()
    for oi in range(o.OutlineCount()):
        outline.append([[mm(o.COutline(oi).CPoint(j).x), mm(o.COutline(oi).CPoint(j).y)] for j in range(o.COutline(oi).PointCount())])
    holes = []
    for oi in range(o.OutlineCount()):
        for hi in range(o.HoleCount(oi)):
            holes.append([[mm(o.CHole(oi, hi).CPoint(j).x), mm(o.CHole(oi, hi).CPoint(j).y)] for j in range(o.CHole(oi, hi).PointCount())])
    fill = {}
    zlayers = layers_of(z)
    for layer in (k.F_Cu, k.B_Cu):
        if layer_name(layer) not in zlayers:
            continue
        try:
            ps = z.GetFilledPolysList(layer)
            cnt = ps.OutlineCount()
            polys = []
            for pi in range(cnt):
                poly = ps.COutline(pi)
                polys.append([[mm(poly.CPoint(j).x), mm(poly.CPoint(j).y)] for j in range(poly.PointCount())])
            fill[layer_name(layer)] = {"count": cnt, "polys": polys}
        except Exception as e:
            fill[layer_name(layer)] = {"error": str(e)}
    data["zones"].append({
        "index": i, "net": z.GetNetname(), "rule_area": bool(z.GetIsRuleArea()),
        "layers": [layer_name(l) for l in z.GetLayerSet().Seq()],
        "filled": bool(z.IsFilled()), "outline": outline, "holes": holes,
        "bbox": bb(z.GetBoundingBox()), "fill": fill,
        "min_thickness": mm(z.GetMinThickness()),
        "clearance": mm(z.GetLocalClearance()),
        "priority": z.GetAssignedPriority(),
        "do_not_allow_tracks": bool(z.GetDoNotAllowTracks()),
        "do_not_allow_vias": bool(z.GetDoNotAllowVias()),
        "do_not_allow_pour": bool(z.GetDoNotAllowCopperPour()),
        "do_not_allow_pads": bool(z.GetDoNotAllowPads()),
    })
for d in b.GetDrawings():
    data["drawings"].append({
        "class": d.GetClass(), "layer": layer_name(d.GetLayer()),
        "bbox": bb(d.GetBoundingBox()),
    })
# Footprint-local zones are not returned by BOARD.Zones(); include them for
# keepout/clearance analysis (e.g. the ESP32 antenna area under U4).
for fp in b.GetFootprints():
    for z in fp.Zones():
        o = z.Outline()
        outline = []
        for oi in range(o.OutlineCount()):
            outline.append([[mm(o.COutline(oi).CPoint(j).x), mm(o.COutline(oi).CPoint(j).y)] for j in range(o.COutline(oi).PointCount())])
        data["zones"].append({
            "index": len(data["zones"]), "net": z.GetNetname(), "rule_area": bool(z.GetIsRuleArea()),
            "layers": [layer_name(l) for l in z.GetLayerSet().Seq()],
            "filled": False, "outline": outline, "holes": [],
            "bbox": bb(z.GetBoundingBox()), "fill": {},
            "min_thickness": mm(z.GetMinThickness()), "clearance": mm(z.GetLocalClearance()),
            "priority": z.GetAssignedPriority(),
            "do_not_allow_tracks": bool(z.GetDoNotAllowTracks()),
            "do_not_allow_vias": bool(z.GetDoNotAllowVias()),
            "do_not_allow_pour": bool(z.GetDoNotAllowCopperPour()),
            "do_not_allow_pads": bool(z.GetDoNotAllowPads()),
            "owner_footprint": fp.GetReference(),
        })

out.write_text(json.dumps(data, ensure_ascii=False, indent=1))
print(json.dumps({
    "file": str(src), "board_bbox": data["board_bbox"],
    "footprints": len(data["footprints"]), "pads": len(data["pads"]),
    "tracks": len(data["tracks"]), "vias": len(data["vias"]), "zones": len(data["zones"]),
}, ensure_ascii=False))
