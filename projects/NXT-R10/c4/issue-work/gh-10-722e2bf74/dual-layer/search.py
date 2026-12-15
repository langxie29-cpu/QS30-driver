"""Reusable two layer A* router for CTRL/PANEL digital test paths.

Pure python, no dependencies.  Grid is w x h, two layers (z = 0 / 1).
8-neighbour moves, cardinal cost 10, diagonal cost 14, via cost 260.
Diagonal moves are refused when either adjacent cardinal cell is blocked on
the layer the diagonal happens on (no corner cutting).
A via switches layer in place, requires both layers free at (x, y) and the
position to be absent from the no_via set.

route(start, end, blocked, no_via, w, h, limit) -> inclusive list of
(x, y, z) tuples from start to end, or [] when no path exists / budget spent.
"""

import heapq

CARDINAL = 10
DIAGONAL = 14
VIA = 260
Z0_PREFERENCE = 1   # tiny tie-break cost for being on layer 1
BEND_PENALTY = 2    # mild penalty for changing direction

_INF = float("inf")


def _octile(dx, dy):
    dx = -dx if dx < 0 else dx
    dy = -dy if dy < 0 else dy
    if dx < dy:
        dx, dy = dy, dx
    return DIAGONAL * dy + CARDINAL * (dx - dy)


def _norm_blocked(blocked):
    """Accept the two-sets-of-(x, y) contract, tolerate missing layers."""
    if blocked is None:
        return (frozenset(), frozenset())
    try:
        layers = list(blocked)
    except TypeError:
        return (frozenset(), frozenset())
    out = []
    for i in range(2):
        if i < len(layers) and layers[i]:
            out.append(frozenset(tuple(p) for p in layers[i]))
        else:
            out.append(frozenset())
    return tuple(out)


def _norm_no_via(no_via):
    if not no_via:
        return frozenset()
    return frozenset(tuple(p) for p in no_via)


def route(start, end, blocked, no_via, w, h, limit):
    # --- argument validation -------------------------------------------------
    try:
        sx, sy, sz = (int(start[0]), int(start[1]), int(start[2]))
        ex, ey, ez = (int(end[0]), int(end[1]), int(end[2]))
        w = int(w)
        h = int(h)
    except Exception:
        return []
    if w <= 0 or h <= 0:
        return []
    if not (0 <= sx < w and 0 <= sy < h):
        return []
    if not (0 <= ex < w and 0 <= ey < h):
        return []
    if sz not in (0, 1) or ez not in (0, 1):
        return []

    blk = _norm_blocked(blocked)
    novia = _norm_no_via(no_via)

    if (sx, sy) in blk[sz] or (ex, ey) in blk[ez]:
        return []
    if (sx, sy, sz) == (ex, ey, ez):
        return [(sx, sy, sz)]

    # limit: bounded expansion budget.  None / negative -> sane default.
    try:
        budget = int(limit)
    except Exception:
        budget = 0
    if budget <= 0:
        budget = 8 * w * h + 64

    # --- state: (x, y, z, incoming direction) --------------------------------
    # direction index 0..7 for the 8 moves, 8 sentinel for "no direction yet"
    # (used only at the start state so the first move carries no bend cost).
    NDIR = 8
    NONE = 8

    def hcost(x, y):
        return _octile(x - ex, y - ey)

    start_state = (sx, sy, sz, NONE)
    best = {start_state: 0}
    came = {}
    pq = [(hcost(sx, sy) + (Z0_PREFERENCE if sz else 0), 0, sx, sy, sz, NONE)]
    expansions = 0
    goal_xy = (ex, ey)

    while pq:
        f, g, x, y, z, d = heapq.heappop(pq)
        state = (x, y, z, d)
        if g > best.get(state, _INF):
            continue
        expansions += 1
        if expansions > budget:
            return []

        if (x, y) == goal_xy and z == ez:
            path = [(x, y, z)]
            cur = state
            while cur in came:
                cur = came[cur]
                path.append((cur[0], cur[1], cur[2]))
            path.reverse()
            return path

        layer_blk = blk[z]
        other = blk[1 - z]

        # --- cardinal + diagonal moves on the current layer ------------------
        for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                         (1, 1), (1, -1), (-1, 1), (-1, -1)):
            nx = x + ddx
            ny = y + ddy
            if not (0 <= nx < w and 0 <= ny < h):
                continue
            if (nx, ny) in layer_blk:
                continue
            if ddx and ddy:  # diagonal: both adjacent cardinals must be free
                if (x + ddx, y) in layer_blk or (x, y + ddy) in layer_blk:
                    continue
                ndir = (0 if ddx > 0 else 1) * 2 + (0 if ddy > 0 else 1) + 4
                step = DIAGONAL
            else:
                if ddx == 1:
                    ndir = 0
                elif ddx == -1:
                    ndir = 1
                elif ddy == 1:
                    ndir = 2
                else:
                    ndir = 3
                step = CARDINAL

            cost = g + step
            if d != NONE and d != ndir:
                cost += BEND_PENALTY
            if z:
                cost += Z0_PREFERENCE
            ns = (nx, ny, z, ndir)
            if cost < best.get(ns, _INF):
                best[ns] = cost
                came[ns] = state
                heapq.heappush(
                    pq, (cost + hcost(nx, ny) + (Z0_PREFERENCE if z else 0),
                         cost, nx, ny, z, ndir))

        # --- via in place ----------------------------------------------------
        if (x, y) not in novia and (x, y) not in other:
            nz = 1 - z
            cost = g + VIA
            if nz:
                cost += Z0_PREFERENCE
            # a via breaks the travel direction; carry "no direction" so the
            # next move is not charged a bend for something it did not do.
            ns = (x, y, nz, NONE)
            if cost < best.get(ns, _INF):
                best[ns] = cost
                came[ns] = state
                heapq.heappush(
                    pq, (cost + hcost(x, y) + (Z0_PREFERENCE if nz else 0),
                         cost, x, y, nz, NONE))

    return []
