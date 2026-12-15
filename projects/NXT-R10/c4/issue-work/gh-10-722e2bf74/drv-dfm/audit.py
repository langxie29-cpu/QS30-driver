#!/usr/bin/env python3
"""DRV native candidate audit tool -- screening only, not a sign-off.

Input
-----
JSON object (the native board database extract) whose "lands" array holds pad
records [padID, net, x, y, w, h] in millimetres, with (x, y) the top-left corner
and (w, h) the dimensions of the axis-aligned pad bounding box.  The "sha256"
field of that same object is copied into the output; "release" is always false.

Output
------
{"sha256": <copied from input>, "release": false, "pairs": [[lo, hi, gap, slack], ...]}
where every unordered pair of rows on distinct nets with at least one net
matched by

    re.match(r'^/(K\\d_|A\\d|HV(?:_BUS|[123]|$)|BLEED|BOOST_SW|OV_SENSE_[12]'
             r'|READY_SENSE_[12]|BOOST_FB_[12])', net)

and an Euclidean minimum rectangle gap STRICTLY under 2 mm is listed as
[lexicographically smaller padID, larger padID, round(gap,5), round(2-gap,5)].
All such pairs are preserved (the list is a complete screen, never a top-N or
collapse; ties in gap are kept).

Screening limits
----------------
This is a *candidate screen*, not a clearance sign-off, no waiver, and no HV
qualification.  It sees only axis-aligned pad bounding boxes: no merged or
multi-part pad shapes, no rounded/obround/rotated copper, no polygon pours, no
traces, no vias, no silkscreen, no drill data, no net-class or voltage-class
rules, no creepage/clearance tables and no manufacturing tolerance.  The
reported gap is the Euclidean distance between the two bounding boxes (0.0 for
overlapping/touching boxes), a lower bound on the true copper gap, and the
"2-gap" value is only a numeric slack against the fixed 2 mm screen threshold
used here.  Net matching is a plain prefix regex, so nets outside the pattern
(and unnamed or duplicate padIDs) are not screened.  Every hit requires
independent review against the authoritative design rules.
"""

import hashlib
import json
import math
import re
import sys

NET_RE = re.compile(
    r'^/(K\d_|A\d|HV(?:_BUS|[123]|$)|BLEED|BOOST_SW|OV_SENSE_[12]|READY_SENSE_[12]|BOOST_FB_[12])'
)

SCREEN_MM = 2.0


def rect_gap(a, b):
    """Euclidean minimum gap between two axis-aligned rectangles.

    a, b are (x, y, w, h) with (x, y) the top-left corner; 0.0 if they
    overlap or touch.
    """
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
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
    digest = hashlib.sha256(raw).hexdigest()
    data = json.loads(raw.decode("utf-8"))
    sha_in = data.get("sha256", digest)

    lands = []
    for row in data.get("lands", []):
        pad_id, net = row[0], row[1]
        geom = (float(row[2]), float(row[3]), float(row[4]), float(row[5]))
        lands.append((pad_id, net, geom, bool(NET_RE.match(net or ""))))

    pairs = []
    n = len(lands)
    for i in range(n):
        pi, ni, ri, si = lands[i]
        for j in range(i + 1, n):
            pj, nj, rj, sj = lands[j]
            if ni == nj:
                continue
            if not (si or sj):
                continue
            gap = rect_gap(ri, rj)
            if gap < SCREEN_MM:
                lo, hi = (pi, pj) if pi <= pj else (pj, pi)
                pairs.append([lo, hi, round(gap, 5), round(SCREEN_MM - gap, 5)])

    out = {"sha256": sha_in, "release": False, "pairs": pairs}
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
