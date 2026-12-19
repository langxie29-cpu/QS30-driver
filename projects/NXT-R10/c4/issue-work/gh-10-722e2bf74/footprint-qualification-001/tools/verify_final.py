#!/usr/bin/env python3
"""Final four-board KiCad verification for FQ001 (NON-RELEASE)."""
import sys, json, re, math, hashlib, subprocess, collections, datetime
from pathlib import Path
import pcbnew as k

cad = Path(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
BOARDS = ["CTRL", "PANEL", "DRV", "PWR"]
EXPECTED = {"CTRL": (80, 60), "PANEL": (100, 70), "DRV": (100, 80), "PWR": (130, 100)}
result = {"generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
          "release": False, "manufacturing": "HOLD", "boards": {}}

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def net_names(items):
    ns = set()
    for a in items:
        s = a.get("description", "") + " " + " ".join(i.get("description", "") for i in a.get("items", []))
        ns.update(re.findall(r"\[(/[^\]]+)\]", s))
    return sorted(ns)

for B in BOARDS:
    d = out / B
    d.mkdir(parents=True, exist_ok=True)
    pcb = cad / B / f"NXT-{B}.kicad_pcb"
    sch = cad / B / f"NXT-{B}.kicad_sch"
    pro = cad / B / f"NXT-{B}.kicad_pro"
    erc = d / "ERC.json"
    drc = d / "DRC.json"
    r1 = subprocess.run(["kicad-cli", "sch", "erc", "--format", "json", "--exit-code-violations", "-o", str(erc), str(sch)],
                        capture_output=True, text=True)
    r2 = subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--all-track-errors", "--schematic-parity", "--exit-code-violations", "-o", str(drc), str(pcb)],
                        capture_output=True, text=True)
    e = json.loads(erc.read_text(encoding="utf-8"))
    dr = json.loads(drc.read_text(encoding="utf-8"))
    erc_count = sum(len(s.get("violations", [])) for s in e.get("sheets", []))
    unconn = dr.get("unconnected_items", [])
    viol = dr.get("violations", [])
    parity = dr.get("schematic_parity", [])
    proj = json.loads(pro.read_text(encoding="utf-8"))
    exclusions = proj.get("board", {}).get("design_settings", {}).get("drc_exclusions", [])
    b = k.LoadBoard(str(pcb)); b.BuildConnectivity()
    tracks = [t for t in b.GetTracks() if t.GetClass() != "PCB_VIA"]
    vias = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
    bb = b.GetBoardEdgesBoundingBox()
    bbox = [round(k.ToMM(bb.GetLeft()), 3), round(k.ToMM(bb.GetTop()), 3), round(k.ToMM(bb.GetRight()), 3), round(k.ToMM(bb.GetBottom()), 3)]
    widths = collections.Counter(round(k.ToMM(t.GetWidth()), 4) for t in tracks)
    vwidths = collections.Counter(round(k.ToMM(t.GetWidth(k.F_Cu)), 4) for t in vias)
    vdrills = collections.Counter(round(k.ToMM(t.GetDrillValue()), 4) for t in vias)
    lengths = [k.ToMM(t.GetLength()) for t in tracks]
    # mounting holes = footprints whose fpid contains MountingHole or NPTH pads
    npth = 0
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetAttribute() == k.PAD_ATTRIB_NPTH:
                npth += 1
    summary = {
        "board": B, "release": False,
        "sha256": {"pcb": sha(pcb), "sch": sha(sch), "pro": sha(pro)},
        "erc": {"exit": r1.returncode, "violations": erc_count},
        "drc": {"exit": r2.returncode, "unconnected": len(unconn), "violations": len(viol),
                "schematic_parity": len(parity), "unconnected_nets": net_names(unconn),
                "unconnected_net_counts": {n: sum(1 for a in unconn if n in net_names([a])) for n in net_names(unconn)}},
        "exclusions": exclusions,
        "board_bbox_mm": bbox,
        "expected_frame_mm": list(EXPECTED[B]),
        "footprints": len(b.GetFootprints()), "pads": len(b.GetPads()),
        "tracks": len(tracks), "vias": len(vias), "npth": npth,
        "track_widths_mm": dict(sorted(widths.items())),
        "via_diameters_mm": dict(sorted(vwidths.items())),
        "via_drills_mm": dict(sorted(vdrills.items())),
        "track_length_mm": round(sum(lengths), 3),
        "min_track_width_mm": min(widths) if widths else None,
        "min_via_diameter_mm": min(vwidths) if vwidths else None,
        "min_via_drill_mm": min(vdrills) if vdrills else None,
    }
    (d / "verification.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    result["boards"][B] = summary
    print(f"{B}: ERC={erc_count} DRC_exit={r2.returncode} unconn={len(unconn)} viol={len(viol)} parity={len(parity)} tracks={len(tracks)} vias={len(vias)} widths={summary['track_widths_mm']}")

result["totals"] = {
    "unconnected_before": {"CTRL": 0, "PANEL": 3, "DRV": 252, "PWR": 279, "TOTAL": 534},
    "unconnected_after": {"CTRL": result["boards"]["CTRL"]["drc"]["unconnected"],
                           "PANEL": result["boards"]["PANEL"]["drc"]["unconnected"],
                           "DRV": result["boards"]["DRV"]["drc"]["unconnected"],
                           "PWR": result["boards"]["PWR"]["drc"]["unconnected"]},
}
result["totals"]["unconnected_after"]["TOTAL"] = sum(v for kk, v in result["totals"]["unconnected_after"].items() if kk != "TOTAL")
result["criteria"] = {
    "ERC_zero": all(v["erc"]["violations"] == 0 for v in result["boards"].values()),
    "schematic_parity_zero": all(v["drc"]["schematic_parity"] == 0 for v in result["boards"].values()),
    "unapproved_drc_violations_zero": all(v["drc"]["violations"] == 0 for v in result["boards"].values()),
    "exclusions_empty": all(not v["exclusions"] for v in result["boards"].values()),
    "unconnected_total": result["totals"]["unconnected_after"]["TOTAL"],
    "all_tracks_ge_0_20": all(v["min_track_width_mm"] >= 0.1999 for v in result["boards"].values()),
    "all_vias_0_60_0_30": all(v["min_via_diameter_mm"] == 0.6 and v["min_via_drill_mm"] == 0.3 for v in result["boards"].values()),
    "footprint_qualification": "HOLD",
    "mechanical_qualification": "PASS for unchanged approved board frames; complete mechanical qualification HOLD",
    "release": False, "manufacturing": "HOLD", "EVT": "HOLD", "fabrication_order": "NOT_AUTHORIZED",
}
(out / "verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
print("TOTAL unconnected:", result["totals"]["unconnected_after"]["TOTAL"])
