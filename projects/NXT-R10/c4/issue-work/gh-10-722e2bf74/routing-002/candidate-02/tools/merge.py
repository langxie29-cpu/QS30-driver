#!/usr/bin/env python3
"""Safe KiCad 9 SES merge + surgical repair (not a router).

Usage: merge.py original_board.kicad_pcb session.ses output.kicad_pcb

1. Lock every pre-existing track/via of the board before import.
2. Import the Specctra SES session.
3. Assert that every pre-existing track/via survived unchanged
   (geometry, net, layer/span, width, drill) by Counter comparison.
4. Report the number of protected (locked) items: must be exactly 235
   (CTRL) or 420 (PANEL).
5. CTRL only: the SES import leaves a dangling via at (19.6753, 28.0760) mm
   on /GND. Remove exactly one NEW (unlocked) via at that position.
   PANEL: remove nothing.
6. Rebuild connectivity, refill zones, save the output board.

No placements, rules or other board content are touched. Non-release.
"""
import sys
from collections import Counter

import pcbnew as k

# ---- constants -------------------------------------------------------------
ALLOWED_PROTECTED = {235, 420}  # CTRL, PANEL
CTRL_PROTECTED = 235
DANGLING_VIA_POS_MM = (19.6753, 28.0760)  # CTRL-only, /GND
DANGLING_VIA_NET = "/GND"
POS_TOL_MM = 0.00005  # 50 nm


# ---- geometry / item fingerprints -----------------------------------------
def _via_top_bottom(v):
    """Return the via layer span as (top, bottom) via its layer pair."""
    try:
        pair = v.LayerPair()
        if isinstance(pair, (tuple, list)) and len(pair) == 2:
            return int(pair[0]), int(pair[1])
    except Exception:
        pass
    return int(v.TopLayer()), int(v.BottomLayer())


def fingerprint(t):
    """Canonical, hashable fingerprint of a TRACK or VIA."""
    cls = t.GetClass()
    net = t.GetNetname()
    if cls == "PCB_VIA":
        top, bottom = _via_top_bottom(t)
        return (
            cls,
            net,
            "via",
            top,
            bottom,
            int(t.GetWidth(k.F_Cu)),
            int(t.GetDrillValue()),
            int(t.GetPosition().x),
            int(t.GetPosition().y),
        )
    return (
        cls,
        net,
        "track",
        int(t.GetLayer()),
        int(t.GetWidth()),
        int(t.GetStart().x),
        int(t.GetStart().y),
        int(t.GetEnd().x),
        int(t.GetEnd().y),
    )


def protected_counter(tracks):
    return Counter(fingerprint(t) for t in tracks if t.IsLocked())


def track_counter(tracks):
    return Counter(fingerprint(t) for t in tracks)


def mm(pos):
    return k.ToMM(pos.x), k.ToMM(pos.y)


# ---- main ------------------------------------------------------------------
def main(argv):
    if len(argv) != 4:
        raise SystemExit("usage: merge.py original_board.kicad_pcb session.ses output.kicad_pcb")
    original_path, session_path, output_path = argv[1], argv[2], argv[3]

    b = k.LoadBoard(original_path)
    if b is None:
        raise AssertionError("failed to load %s" % original_path)

    orig_tracks = list(b.GetTracks())
    before_counter = track_counter(orig_tracks)
    before_locked = iter([t for t in orig_tracks if t.IsLocked()])
    # Lock ALL existing tracks/vias BEFORE importing the session.
    for t in orig_tracks:
        t.SetLocked(True)
    if any(not t.IsLocked() for t in orig_tracks):
        raise AssertionError("failed to lock all pre-existing tracks/vias")

    if not k.ImportSpecctraSES(b, session_path):
        raise AssertionError("ImportSpecctraSES failed for %s" % session_path)

    after_tracks = list(b.GetTracks())
    after_counter = track_counter(after_tracks)

    # 1. Original track/via geometry must be preserved exactly.
    missing = before_counter - after_counter
    if missing:
        raise AssertionError("pre-existing track/via geometry lost: %r" % (list(missing)[:5],))
    # 2. The locked/protected set must be exactly the original set.
    if protected_counter(after_tracks) != before_counter:
        raise AssertionError("protected (locked) item set changed after import")

    n_protected = sum(1 for t in after_tracks if t.IsLocked())
    if n_protected not in ALLOWED_PROTECTED:
        raise AssertionError("unexpected protected item count: %d" % n_protected)

    # 3. Surgical CTRL-only repair of the dangling /GND via left by the SES.
    if n_protected == CTRL_PROTECTED:
        target_x, target_y = DANGLING_VIA_POS_MM
        tol_nm = POS_TOL_MM * 1e6
        hits = []
        for t in after_tracks:
            if t.GetClass() != "PCB_VIA" or t.IsLocked():
                continue
            if t.GetNetname() != DANGLING_VIA_NET:
                continue
            x, y = mm(t.GetPosition())
            if abs(x - target_x) <= POS_TOL_MM and abs(y - target_y) <= POS_TOL_MM:
                hits.append(t)
        if len(hits) != 1:
            raise AssertionError(
                "expected exactly one new unlocked via on %s at (%.4f, %.4f) mm, found %d"
                % (DANGLING_VIA_NET, target_x, target_y, len(hits))
            )
        victim = hits[0]
        if victim.IsLocked():
            raise AssertionError("refusing to remove a locked (original) via")
        b.Remove(victim)

    # 4. Rebuild connectivity, refill zones, save.
    b.BuildConnectivity()
    k.ZONE_FILLER(b).Fill(b.Zones())
    if not k.SaveBoard(output_path, b):
        raise AssertionError("SaveBoard failed for %s" % output_path)

    print("merged %s -> %s (%d tracks, %d protected)"
          % (session_path, output_path, len(list(b.GetTracks())),
             sum(1 for t in b.GetTracks() if t.IsLocked())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
