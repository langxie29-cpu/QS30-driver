#!/usr/bin/env python3
"""Parameterized KiCad 9 pcbnew zone packing generator (placement only).

Usage: python3 -B place.py <output_dir>

Reads  ../zones/zones.json            -> {"boards": {board: {group: [refs]}}}
Loads  ../drv-cad/DRV.kicad_pcb       for board "DRV"
       ../../../../eda/prelayout_issue7/<board>.kicad_pcb  otherwise

Only new in-memory board positions are computed; no drawings, outlines,
tracks or holes are added to the boards.  Dimensions are arbitrary
assumptions for packing - nothing here is a release artefact.
"""
import json
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
R2 = os.path.dirname(HERE)                       # .../r2
WORK = os.path.dirname(R2)                        # .../gh-8-148463a7c
C4 = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))  # .../c4

ZONES_JSON = os.path.join(R2, "zones", "zones.json")
DRV_BOARD = os.path.join(R2, "drv-cad", "DRV.kicad_pcb")
EDA_DIR = os.path.join(C4, "eda", "prelayout_issue7")

# Assumed packing constants (mm).  No release implication.
GAP = 4.0
WIDTH = 155.0
GROUP_GAP = 10.0
CTRL_TOP_BAND = 20.0  # reserved band below U4 on CTRL

# Reference prefixes treated as connectors -> placed first in each group.
CONNECTOR_PREFIXES = ("J", "P", "CN", "CON", "USB", "HDMI", "RJ", "SW", "FPC")

# Boards whose single reference is hoisted to the top before any group.
HOIST = {"CTRL": "U4"}


def is_connector(ref):
    up = ref.upper()
    for pre in CONNECTOR_PREFIXES:
        if up.startswith(pre) and (len(up) == len(pre) or up[len(pre)].isdigit()):
            return True
    return False


def mm(v):
    return pcbnew.FromMM(float(v))


def board_path(board):
    if board == "DRV":
        return DRV_BOARD
    return os.path.join(EDA_DIR, "{}.kicad_pcb".format(board))


def footprint_map(board):
    out = {}
    for fp in board.GetFootprints():
        out[fp.GetReference()] = fp
    return out


def bbox_mm(fp):
    bb = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY()),
            pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()))


def hoist_ref(fp):
    """Move footprint so its bounding-box origin is at the origin of a row."""
    x, y, _w, _h = bbox_mm(fp)
    fp.Move(pcbnew.VECTOR2I(mm(-x), mm(-y)))


def place_board(board_name, names):
    src = board_path(board_name)
    board = pcbnew.LoadBoard(src)
    fps = footprint_map(board)

    cursor_x = 0.0
    cursor_y = 0.0
    row_h = 0.0
    placed = []
    missing = []

    hoisted = HOIST.get(board_name)
    hoisted_ref = None
    if hoisted is not None and hoisted in fps:
        fp = fps[hoisted]
        hoist_ref(fp)
        hx, hy, hw, hh = bbox_mm(fp)
        hoisted_ref = hoisted
        placed.append(hoisted)
        # U4 alone at top; reserve an extra band below before groups.
        cursor_y = hh + CTRL_TOP_BAND
        cursor_x = 0.0
        row_h = 0.0

    for group, refs in names.items():
        # Connectors first inside each group, original order otherwise.
        ordered = [r for r in refs if is_connector(r)] + \
                  [r for r in refs if not is_connector(r)]
        # Start each functional group in a new row.
        if placed:
            cursor_y += row_h + GROUP_GAP if row_h > 0 else 0.0
        else:
            pass
        row_h = 0.0
        cursor_x = 0.0
        for ref in ordered:
            if ref == hoisted_ref:
                continue
            fp = fps.get(ref)
            if fp is None:
                missing.append(ref)
                continue
            _x, _y, w, h = bbox_mm(fp)
            # Wrap before width.
            if cursor_x > 0.0 and cursor_x + w > WIDTH:
                cursor_y += row_h + GAP
                cursor_x = 0.0
                row_h = 0.0
            cur = bbox_mm(fp)
            dx = cursor_x - cur[0]
            dy = cursor_y - cur[1]
            fp.Move(pcbnew.VECTOR2I(mm(dx), mm(dy)))
            cursor_x += w + GAP
            if h > row_h:
                row_h = h
            placed.append(ref)

    extents = board_bbox_mm(board)
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "{}.kicad_pcb".format(board_name))
    if not pcbnew.SaveBoard(out_path, board):
        raise OSError(out_path)

    print("{}: placed {} footprints{} | assumed extents X={:.2f} Y={:.2f} "
          "W={:.2f} H={:.2f} mm".format(
              board_name, len(placed),
              " (hoisted {})".format(hoisted_ref) if hoisted_ref else "",
              extents[0], extents[1], extents[2], extents[3]))
    if missing:
        raise ValueError(missing)
    return out_path


def board_bbox_mm(board):
    bb = board.ComputeBoundingBox(False)
    return (pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY()),
            pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()))


def main():
    with open(ZONES_JSON) as fh:
        zones = json.load(fh)
    boards = zones["boards"]
    for board_name in sorted(boards):
        place_board(board_name, boards[board_name])


if __name__ == "__main__":
    main()
