"""Deterministic A* one-layer grid pathfinder for isolated LV digital PCB test traces.

Public API: find(start, end, blocked, w, h) -> list[tuple[int, int]]
"""

from heapq import heappush, heappop

__all__ = ["find"]

# 8-connected moves: (dx, dy, step_cost)
_CARDINAL_COST = 10
_DIAGONAL_COST = 14
_MOVES = (
    (1, 0, _CARDINAL_COST),
    (-1, 0, _CARDINAL_COST),
    (0, 1, _CARDINAL_COST),
    (0, -1, _CARDINAL_COST),
    (1, 1, _DIAGONAL_COST),
    (1, -1, _DIAGONAL_COST),
    (-1, 1, _DIAGONAL_COST),
    (-1, -1, _DIAGONAL_COST),
)


def _octile(dx, dy):
    """Octile heuristic scaled to 10/14 move costs."""
    ax = dx if dx >= 0 else -dx
    ay = dy if dy >= 0 else -dy
    if ax < ay:
        ax, ay = ay, ax
    return _CARDINAL_COST * (ax - ay) + _DIAGONAL_COST * ay


def find(start, end, blocked, w, h):
    """Find a cheapest 8-connected path on a w x h grid avoiding blocked cells.

    Returns the inclusive list of (x, y) points from start to end, or [] when no
    path exists. Ties are broken toward the goal, then by fewer bends.
    """
    sx, sy = start
    ex, ey = end

    # Bounds check
    if not (0 <= sx < w and 0 <= sy < h):
        return []
    if not (0 <= ex < w and 0 <= ey < h):
        return []

    blocked = blocked or set()
    start_pt = (sx, sy)
    end_pt = (ex, ey)
    if start_pt in blocked or end_pt in blocked:
        return []
    if start_pt == end_pt:
        return [start_pt]

    # State: (x, y, direction_index) where direction_index indexes _MOVES,
    # or -1 for the start state (no incoming direction, hence no bend count).
    # Cost tuple used in heap: (f, h, bends, g, counter, state)
    #   f      = g + h  (primary optimality criterion)
    #   h      = heuristic, smaller is closer to the goal (tie-break toward goal)
    #   bends  = number of direction changes so far (prefer fewer bends)
    #   g      = path cost so far
    #   counter= insertion order for full determinism on remaining ties
    NO_DIR = -1

    def key(x, y, d):
        return (x, y, d)

    start_state = (sx, sy, NO_DIR)
    g_cost = {start_state: 0}
    bends_of = {start_state: 0}
    parent = {start_state: None}
    closed = set()

    h0 = _octile(ex - sx, ey - sy)
    heap = [(h0, h0, 0, 0, 0, start_state)]
    counter = 1

    while heap:
        f, hval, bends, g, _, state = heappop(heap)
        if state in closed:
            continue
        closed.add(state)
        x, y, d = state
        if x == ex and y == ey:
            # Reconstruct path
            path = []
            cur = state
            while cur is not None:
                path.append((cur[0], cur[1]))
                cur = parent[cur]
            path.reverse()
            return path

        for nd, (dx, dy, step) in enumerate(_MOVES):
            nx = x + dx
            ny = y + dy
            if not (0 <= nx < w and 0 <= ny < h):
                continue
            if (nx, ny) in blocked:
                continue
            # No cutting corners: both cardinal neighbours of a diagonal move
            # must be free.
            if dx and dy:
                if (x + dx, y) in blocked or (x, y + dy) in blocked:
                    continue
                if not (0 <= x + dx < w and 0 <= y + dy < h):
                    continue
            nb = bends + (1 if (d != NO_DIR and d != nd) else 0)
            ng = g + step
            nstate = (nx, ny, nd)
            prev_g = g_cost.get(nstate)
            if prev_g is not None and ng > prev_g:
                continue
            prev_b = bends_of.get(nstate)
            if prev_g == ng and prev_b is not None and nb >= prev_b:
                continue
            g_cost[nstate] = ng
            bends_of[nstate] = nb
            parent[nstate] = state
            nh = _octile(ex - nx, ey - ny)
            heappush(heap, (ng + nh, nh, nb, ng, counter, nstate))
            counter += 1

    return []
