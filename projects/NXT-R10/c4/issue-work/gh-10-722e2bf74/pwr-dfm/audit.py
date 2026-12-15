#!/usr/bin/env python3
"""PWR native candidate audit tool (NXT-C011-GH10-722e2bf74-pwr-dfm).

Reads a JSON document whose "lands" key is an array of placeable lands:

    [padID, net, x, y, w, h]

where (x, y) is the TOP-LEFT corner of the land's bounding box and (w, h) are
its width and height, all in millimetres.  The tool emits, for every unordered
pair of rows that sit on DISTINCT nets, at least one of which has a net name
matched by

    re.match(r'^/(K\\d_|A\\d|HV(?:_BUS|[123]|$)|BLEED|BOOST_SW|'
             r'OV_SENSE_[12]|READY_SENSE_[12]|BOOST_FB_[12])', net)

and whose Euclidean minimum rectangle-to-rectangle gap is STRICTLY below
2 mm, a record

    [smaller_padID, larger_padID, round(gap, 5), round(2 - gap, 5)]

where the two padIDs are ordered lexicographically (ascending Python string
comparison).  All qualifying pairs are preserved: no deduplication, no
truncation, no suppression of repeated nets or duplicate padIDs.

Screening limits (NOT a design-rule check, NOT a clearance sign-off)
-------------------------------------------------------------------
* This is a *screening* candidate generator only.  It never waives, blesses or
  clears any pair, and it makes no high-voltage qualification claim of any
  kind: it does not evaluate creepage, clearance, voltage class, coating,
  pollution degree, altitude, insulation coordination or any HV standard.
* The predicate is purely geometric on the axis-aligned land *bounding*
  boxes supplied in the input.  Real land shapes (round/oblong/rounded-rect
  lands, thermal reliefs, pad stacks, plated holes, via barrels, copper pours,
  traces, plane shapes) are not modelled, so gaps here are approximations of
  body-to-body land extent, not of conductor-to-conductor distance.
* Only objects present in "lands" are considered: other nets, traces, planes,
  silkscreen, board edge, mounting holes and any non-land copper are invisible.
* The net whitelist is a literal regex prefix match on the net name string.  It
  assumes the /-rooted hierarchy naming used by the board; a net that is
  renamed, re-parented or absent from the whitelist is simply not screened and
  produces no candidate -- absence of an output row is therefore NOT evidence
  of adequate separation.
* "2 mm" is the screening threshold only; it is not a rule value, and the
  reported 2-gap number is informational for triage, not a margin claim.
* Gap is computed between closed rectangles; a gap of exactly 0 (touching or
  overlapping lands) is included, and the strict "< 2 mm" test excludes pairs
  at exactly 2.00000 mm and above.
* Coordinates are trusted as given (no unit conversion, no snapping, no
  transforms) and floating point rounding to 5 decimals is applied for
  reporting only.
* The "sha256" field of the output is copied verbatim from the input document's
  own "sha256" key; it identifies the reviewed snapshot and is not a digest
  recomputed by this tool.  "release" is always False: this tool never
  produces a released/approved result.

Usage:
    python3 audit.py <input.json> <output.json>
"""

import json
import math
import re
import sys

THRESHOLD_MM = 2.0

NET_PATTERN = re.compile(
    r'^/(K\d_|A\d|HV(?:_BUS|[123]|$)|BLEED|BOOST_SW|'
    r'OV_SENSE_[12]|READY_SENSE_[12]|BOOST_FB_[12])'
)


def rect_gap(a, b):
    """Euclidean minimum gap between two closed axis-aligned rectangles.

    Each rectangle is (x, y, w, h) with (x, y) the top-left corner.
    Returns 0.0 when the rectangles touch or overlap.
    """
    ax, ay, aw, ah = a
    bx, by, bw, bh = b

    # Horizontal and vertical separation between the closed intervals.
    dx = max(bx - (ax + aw), ax - (bx + bw), 0.0)
    dy = max(by - (ay + ah), ay - (by + bh), 0.0)
    return math.hypot(dx, dy)


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("usage: audit.py <input.json> <output.json>\n")
        return 2

    in_path, out_path = argv[1], argv[2]

    with open(in_path, "rb") as fh:
        raw = fh.read()

    doc = json.loads(raw.decode("utf-8"))

    # Copy the input's own snapshot hash; do not recompute it.
    digest = doc.get("sha256")

    lands = doc.get("lands", [])

    rows = []
    for entry in lands:
        pad_id, net, x, y, w, h = entry[0], entry[1], entry[2], entry[3], entry[4], entry[5]
        rows.append((str(pad_id), str(net), (float(x), float(y), float(w), float(h))))

    pairs = []
    n = len(rows)
    for i in range(n):
        id_i, net_i, rect_i = rows[i]
        matched_i = NET_PATTERN.match(net_i) is not None
        for j in range(i + 1, n):
            id_j, net_j, rect_j = rows[j]
            if net_i == net_j:
                continue
            if not (matched_i or NET_PATTERN.match(net_j) is not None):
                continue
            gap = rect_gap(rect_i, rect_j)
            if gap < THRESHOLD_MM:
                lo, hi = (id_i, id_j) if id_i <= id_j else (id_j, id_i)
                pairs.append([lo, hi, round(gap, 5), round(THRESHOLD_MM - gap, 5)])

    out = {
        "sha256": digest,
        "release": False,
        "pairs": pairs,
    }

    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
