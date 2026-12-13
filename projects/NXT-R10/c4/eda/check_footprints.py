"""Inventory native KiCad lands/connectivity and the DRV single-face SMT scope."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import pcbnew

ROOT = Path(__file__).resolve().parents[2]


def inspect_lands(library_root, footprint_id):
    library, name = footprint_id.split(":")
    path = ROOT / "R10_Review.pretty" if library == "R10_Review" else library_root / f"{library}.pretty"
    footprint = pcbnew.FootprintLoad(str(path), name)
    if footprint is None:
        raise ValueError(f"KiCad could not load {footprint_id} from {path}")
    rect = footprint.GetCourtyard(pcbnew.F_CrtYd)
    courtyard = rect.BBox() if not rect.IsEmpty() else None
    mm = pcbnew.ToMM
    return {
        "courtyard_mm": [round(mm(courtyard.GetWidth()), 4),
                         round(mm(courtyard.GetHeight()), 4)] if courtyard else None,
        "pads": [{"number": pad.GetNumber(), "type": int(pad.GetAttribute()),
                  "x_mm": round(mm(pad.GetPosition().x), 4), "y_mm": round(mm(pad.GetPosition().y), 4),
                  "width_mm": round(mm(pad.GetSize().x), 4), "height_mm": round(mm(pad.GetSize().y), 4),
                  "drill_x_mm": round(mm(pad.GetDrillSize().x), 4),
                  "drill_y_mm": round(mm(pad.GetDrillSize().y), 4),
                  "front_paste": pad.IsOnLayer(pcbnew.F_Paste),
                  "back_paste": pad.IsOnLayer(pcbnew.B_Paste)} for pad in footprint.Pads()],
    }


def audit(libraries):
    with (ROOT / "PCB_BOM.csv").open(newline="") as stream:
        bom = list(csv.DictReader(stream))
    land_patterns = {name: inspect_lands(libraries, name)
                     for name in sorted({row["footprint"] for row in bom})}
    results = {}
    for board in ("PWR", "CTRL", "DRV", "PANEL"):
        native = ET.parse(ROOT / "evidence" / f"{board}.xml")
        rows = {row["ref"]: row for row in bom if row["board"] == board}
        for net in native.findall("./nets/net"):
            if net.attrib["name"].startswith("unconnected-"):
                continue
            for node in net.findall("node"):
                row = rows.get(node.attrib["ref"])
                if row is not None:
                    pads = land_patterns[row["footprint"]]["pads"]
                    assert node.attrib["pin"] in {pad["number"] for pad in pads}, (board, node.attrib)

        front = Counter()
        front_pads = back_pads = 0
        for row in rows.values():
            if row["dnp"] == "True":
                continue
            pads = land_patterns[row["footprint"]]["pads"]
            front_count = sum(pad["front_paste"] and bool(pad["number"]) for pad in pads)
            if front_count:
                front[row["mpn"]] += 1
            front_pads += front_count
            back_pads += sum(pad["back_paste"] and bool(pad["number"]) for pad in pads)
        results[board] = {"bom_rows": len(rows), "numbered_front_paste_pads": front_pads,
                          "numbered_back_paste_pads": back_pads, "front_smt_counts": dict(sorted(front.items()))}
    return {"scope": "Native KiCad pad numeration and dimensional inventory; manufacturer comparison pending",
            "version": pcbnew.Version(), "boards": results, "land_patterns": land_patterns}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("footprint_libraries", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(audit(args.footprint_libraries), indent=2) + "\n")
