#!/usr/bin/env python3
"""Self-test for net.copper (KiCad9 Gerber reader).

Usage: python test_copper.py
"""
import math
import os
import tempfile

from net import copper


def _write_gerber(text):
    fd, path = tempfile.mkstemp(suffix=".gbr", prefix="kicad_copper_")
    with os.fdopen(fd, "w", encoding="ascii") as fh:
        fh.write(text)
    return path


def _read(text):
    path = _write_gerber(text)
    try:
        return copper(path)
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def _as_list(result):
    if result is None:
        return []
    if isinstance(result, (list, tuple)):
        return list(result)
    try:
        return list(result)
    except TypeError:
        return [result]


def _bbox(poly):
    if hasattr(poly, "bounds"):
        return tuple(poly.bounds)
    if hasattr(poly, "GetBounds"):
        xmin, ymin, xmax, ymax = poly.GetBounds()
        return (xmin, ymin, xmax, ymax)
    if hasattr(poly, "area") or hasattr(poly, "geom_type"):
        return tuple(poly.bounds)
    pts = _points(poly)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def _points(poly):
    if hasattr(poly, "exterior") and hasattr(poly, "interiors"):
        rings = [poly.exterior] + list(poly.interiors)
        pts = []
        for ring in rings:
            pts.extend((c[0], c[1]) for c in ring.coords)
        return pts
    if hasattr(poly, "exterior"):
        return [(c[0], c[1]) for c in poly.exterior.coords]
    result = []
    for ring in poly:
        if hasattr(ring, "__iter__"):
            result.extend((p[0], p[1]) for p in ring)
    return result


def _prelude():
    return (
        "G04 KiCad9 copper self-test*\n"
        "%FSLAX46Y46*%\n"
        "%MOMM*%\n"
        "%LPD*%\n"
        "%ADD10C,0.500000*%\n"
    )


def main():
    # Sample 1: two separate flashes, Y uses negative integers -> 2 islands
    s1 = _prelude()
    s1 += "D10*\n"
    s1 += "X1000000Y-1000000D03*\n"
    s1 += "X3000000Y-1000000D03*\n"
    s1 += "M02*\n"
    islands = _as_list(_read(s1))
    assert len(islands) == 2, "expected 2 islands, got %d" % len(islands)

    # Sample 2: bridge with D02 + D01 -> 1 island
    s2 = _prelude()
    s2 += "D10*\n"
    s2 += "X1000000Y-1000000D03*\n"
    s2 += "X3000000Y-1000000D03*\n"
    s2 += "X1000000Y-1000000D02*\n"
    s2 += "X3000000Y-1000000D01*\n"
    s2 += "M02*\n"
    islands = _as_list(_read(s2))
    assert len(islands) == 1, "expected 1 island, got %d" % len(islands)

    # Sample 3: RoundRect flash, verify center and bounding box
    s3 = (
        "G04 KiCad9 copper self-test*\n"
        "%FSLAX46Y46*%\n"
        "%MOMM*%\n"
        "%LPD*%\n"
        "%ADD11RoundRect,0.100000X-0.100000X-0.200000X0.100000X-0.200000X"
        "0.100000X0.200000X-0.100000X0.200000X0*%\n"
        "D11*\n"
        "X3000000Y-2000000D03*\n"
        "M02*\n"
    )
    islands = _as_list(_read(s3))
    assert len(islands) == 1, "expected 1 island, got %d" % len(islands)
    poly = islands[0]
    pts = _points(poly)
    assert pts, "empty polygon geometry"
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    cx = 0.5 * (min(xs) + max(xs))
    cy = 0.5 * (min(ys) + max(ys))
    tol = 1e-6
    assert math.isclose(cx, 3.0, abs_tol=tol), "center x %r" % cx
    assert math.isclose(cy, 2.0, abs_tol=tol), "center y %r" % cy
    bbox = _bbox(poly)
    assert len(bbox) == 4
    assert all(abs(a-b)<tol for a,b in zip(bbox,(2.8,1.7,3.2,2.3)))
    assert all(math.isfinite(v) for v in bbox)

    # Negative polarity (LPC) must raise ValueError
    s4 = _prelude().replace("%LPD*%\n", "%LPC*%\n")
    s4 += "D10*\nX1000000Y-1000000D03*\nM02*\n"
    raised = False
    try:
        _read(s4)
    except ValueError:
        raised = True
    assert raised, "expected ValueError for %LPC*%"

    print("all copper tests passed")


if __name__ == "__main__":
    main()
