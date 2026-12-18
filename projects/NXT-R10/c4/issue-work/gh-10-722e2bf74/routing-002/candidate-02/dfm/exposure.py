#!/usr/bin/env python3
"""Assembly exposure inventory from verified DFM spacing pair data.

Population and pin traceability only. Reads BASE/LOWER-dfm/review.json
pairs (rows: [padID1, padID2, gap_mm, deficit_mm]), joins padIDs to
BASE/dfm/BOARD.json lands (rows: [padID, net, x, y, w, h]) and refs to
BASE/cad/BOARD/BOM.csv (ref, mpn, footprint). Emits CSV on stdout only.
Counts are bare-board procurement planning basis, not assembled or
purchased quantities, and make no claim about insulation.
"""
import csv
import json
import os
import sys

BOARDS = (("DRV", "drv-dfm", 3, 5), ("PWR", "pwr-dfm", 1, 2))
HEADER = [
    "board", "pad1", "net1", "pad2", "net2", "mpn", "footprint",
    "gap_mm", "deficit_mm", "installed_count", "pcb_count", "gate",
]
GATE = "HOLD"


def load(base, board, review_dir):
    with open(os.path.join(base, review_dir, "review.json")) as fh:
        review = json.load(fh)
    with open(os.path.join(base, "dfm", board + ".json")) as fh:
        lands = json.load(fh)["lands"]
    with open(os.path.join(base, "cad", board, "BOM.csv")) as fh:
        bom = {row["ref"]: row for row in csv.DictReader(fh)}
    return review, {row[0]: row for row in lands}, bom


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("usage: exposure.py BASE\n")
        return 2
    base = argv[1]
    out = []
    for board, review_dir, installed, pcb in BOARDS:
        review, land, bom = load(base, board, review_dir)
        for pair in review["pairs"]:
            pad1, pad2, gap_mm, deficit_mm = pair
            ref1 = pad1.rsplit(".", 1)[0]
            ref2 = pad2.rsplit(".", 1)[0]
            assert ref1 == ref2, (board, pad1, pad2, "pair spans parts")
            net1 = land[pad1][1]
            net2 = land[pad2][1]
            assert net1 != net2, (board, pad1, pad2, "same net", net1)
            part = bom[ref1]
            assert part["mpn"], (board, ref1, "empty mpn")
            out.append({
                "board": board, "pad1": pad1, "net1": net1,
                "pad2": pad2, "net2": net2, "mpn": part["mpn"],
                "footprint": part["footprint"],
                "gap_mm": repr(float(gap_mm)) if isinstance(gap_mm, float) else gap_mm,
                "deficit_mm": repr(float(deficit_mm)) if isinstance(deficit_mm, float) else deficit_mm,
                "installed_count": installed, "pcb_count": pcb, "gate": GATE,
            })
    assert len(out) == 77, len(out)
    assert sum(r["installed_count"] for r in out) == 197
    assert sum(r["pcb_count"] for r in out) == 334
    writer = csv.DictWriter(sys.stdout, fieldnames=HEADER, lineterminator="\n")
    writer.writeheader()
    writer.writerows(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
