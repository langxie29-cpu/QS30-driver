#!/usr/bin/env python3
"""Emit mounting-hole table for NXT-C010-GH8-R3.

Units: millimetres. Geometry is given in a top view with the origin at the
upper-left corner, X increasing to the right and Y increasing downward.
Output: holes.csv with header board,ref,x,y,diameter,width,height,installed,plating
"""
import csv
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "holes.csv")

# board -> (width, height, installed flag)
BOARDS = {
    "CTRL":  (80, 60, 1),
    "DRV":   (100, 80, 3),
    "PANEL": (100, 70, 1),
    "PWR":   (130, 100, 1),
}

INSET = 5.0          # inset on both axes
DIAMETER = 3.2       # mm
PLATING = "NPTH"     # candidate
REF_PREFIX = "H"


def holes_for_board(board, width, height):
    """H1..H4 clockwise from the upper-left corner, inset 5 mm on both axes."""
    inset = INSET
    # upper-left, upper-right, lower-right, lower-left (Y grows downward)
    return [
        (f"{REF_PREFIX}1", inset, inset),
        (f"{REF_PREFIX}2", width - inset, inset),
        (f"{REF_PREFIX}3", width - inset, height - inset),
        (f"{REF_PREFIX}4", inset, height - inset),
    ]


def validate():
    # Board areas must be positive and consistent with the spec width/height.
    expected = {"CTRL": 80 * 60, "DRV": 100 * 80, "PANEL": 100 * 70, "PWR": 130 * 100}
    for board, (w, h, _inst) in BOARDS.items():
        assert w > 0 and h > 0, f"{board}: non-positive dimension"
        assert w * h == expected[board], f"{board}: area mismatch"
    # Installed board count (CTRL 1, DRV 3, PANEL 1, PWR 1).
    installed = [b for b, (_w, _h, n) in BOARDS.items() if n > 0]
    assert len(installed) == 4, "expected 4 installed boards"
    assert sum(n for (_w, _h, n) in BOARDS.values()) == 6, "expected 6 installed panels"

    # Hole margins: every hole must sit inside its board with a positive margin.
    for board, (w, h, _n) in BOARDS.items():
        for ref, x, y in holes_for_board(board, w, h):
            r = DIAMETER / 2.0
            margin_left = x - r
            margin_right = w - (x + r)
            margin_top = y - r
            margin_bottom = h - (y + r)
            assert margin_left > 0, f"{board}/{ref}: left margin {margin_left} <= 0"
            assert margin_right > 0, f"{board}/{ref}: right margin {margin_right} <= 0"
            assert margin_top > 0, f"{board}/{ref}: top margin {margin_top} <= 0"
            assert margin_bottom > 0, f"{board}/{ref}: bottom margin {margin_bottom} <= 0"
            assert x >= 0 and x <= w and y >= 0 and y <= h, f"{board}/{ref}: outside board"


def rows():
    out = []
    for board in ("CTRL", "DRV", "PANEL", "PWR"):
        w, h, installed = BOARDS[board]
        for ref, x, y in holes_for_board(board, w, h):
            out.append([board, ref, x, y, DIAMETER, w, h, installed, PLATING])
    return out


def main():
    validate()
    data = rows()
    with open(OUT, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            ["board", "ref", "x", "y", "diameter", "width", "height", "installed", "plating"]
        )
        for row in data:
            writer.writerow(row)


if __name__ == "__main__":
    main()
