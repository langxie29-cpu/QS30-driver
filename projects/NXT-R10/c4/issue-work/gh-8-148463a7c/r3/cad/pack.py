"""Deterministic MaxRects rectangle packing (no rotation, pure stdlib)."""

EPS = 1e-9


def _contains(a, b):
    """True if rectangle a fully contains rectangle b (within epsilon)."""
    return (b[0] >= a[0] - EPS and b[1] >= a[1] - EPS
            and b[0] + b[2] <= a[0] + a[2] + EPS
            and b[1] + b[3] <= a[1] + a[3] + EPS)


def _intersects(a, b):
    """True if rectangles a and b overlap (positive area, within epsilon)."""
    return not (a[0] + a[2] <= b[0] + EPS or b[0] + b[2] <= a[0] + EPS
                or a[1] + a[3] <= b[1] + EPS or b[1] + b[3] <= a[1] + EPS)


def _split_free(free, placed):
    """Split every free space intersecting `placed`, drop contained spaces."""
    px, py, pw, ph = placed
    px2, py2 = px + pw, py + ph
    out = []
    for fx, fy, fw, fh in free:
        fx2, fy2 = fx + fw, fy + fh
        if not _intersects((fx, fy, fw, fh), placed):
            out.append((fx, fy, fw, fh))
            continue
        # left strip
        if px > fx + EPS:
            out.append((fx, fy, px - fx, fh))
        # right strip
        if px2 < fx2 - EPS:
            out.append((px2, fy, fx2 - px2, fh))
        # top strip (intersecting the placed rect's x-span)
        if py > fy + EPS:
            out.append((fx, fy, fw, py - fy))
        # bottom strip
        if py2 < fy2 - EPS:
            out.append((fx, py2, fw, fy2 - py2))
    # prune contained / empty spaces
    kept = []
    for i, r in enumerate(out):
        if r[2] <= EPS or r[3] <= EPS:
            continue
        if any((i != j and _contains(o, r)) for j, o in enumerate(out)):
            continue
        if any(_contains(k, r) for k in kept):
            continue
        kept.append(r)
    # stable, deduplicated
    seen = set()
    final = []
    for r in kept:
        key = tuple(round(v, 9) for v in r)
        if key in seen:
            continue
        seen.add(key)
        final.append(r)
    return final


def pack(w, h, items, blocked):
    """Pack ordered items into (w, h) avoiding fixed blocked rectangles.

    Returns {ref: (top_left_x, top_left_y)}. Raises ValueError if impossible.
    """
    free = [(0.0, 0.0, float(w), float(h))]
    for bx, by, bw, bh in blocked:
        free = _split_free(free, (float(bx), float(by), float(bw), float(bh)))

    result = {}
    placed_rects = []
    for ref, iw, ih in items:
        iw, ih = float(iw), float(ih)
        if iw <= EPS or ih <= EPS or iw > w + EPS or ih > h + EPS:
            raise ValueError("item %r does not fit in sheet: %r" % (ref, (iw, ih)))
        best = None
        for fx, fy, fw, fh in free:
            if fw + EPS < iw or fh + EPS < ih:
                continue
            cand = (fx, fy, iw, ih)
            if any(_intersects(cand, p) for p in placed_rects):
                continue
            key = (fy, fx, fh - ih, fw - iw)
            if best is None or key < best[0]:
                best = (key, cand)
        if best is None:
            raise ValueError("cannot place item %r (%r x %r)" % (ref, iw, ih))
        rect = best[1]
        result[ref] = (round(rect[0], 9), round(rect[1], 9))
        placed_rects.append(rect)
        free = _split_free(free, rect)
    return result
