#!/usr/bin/env python3
"""Build and verify the NXT-HANDOVER-001 77-pair clearance qualification CSV.

Scope
-----
Read-only on all inputs.  Writes only inside this directory
(``work/deliverables/qualification``): ``all-77-pairs.csv`` and
``verification.json``.  Does not touch the repo, remote host, git, the design
files, rules or BOM.

Evidence basis
--------------
* work/r003/pkg/qualification/DRV-pairs.csv        (60 HOLD rows)
* work/r003/pkg/qualification/PWR-pairs.csv        (17 HOLD rows)
* work/r003/pkg/qualification/R14-sources.json     (55-source inheritance index)
* work/r003/pkg/NON-RELEASE/dfm-02/{DRV,PWR}.json   (land boxes; recompute gaps)
* work/r003/pkg/NON-RELEASE/dfm-02/{DRV,PWR}.review.json
* work/r003/pkg/NON-RELEASE/dfm-02/exposure.csv
* work/repo/projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/{drv-dfm,pwr-dfm}/review.json
* work/repo/projects/NXT-R10/c4/issue-work/gh-8-148463a7c/r3/dfm/screen.csv

The 2.000 mm value is the project screening threshold only.  It is not a
KiCad DRC rule, a datasheet rating or a certified insulation limit.  Nothing
here is a release, waiver or certification.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = HERE.parents[2]  # D:\PROJECTS\NXT
assert (WS / "work").is_dir(), WS

PKG = "work/r003/pkg"
Q = "work/r003/pkg/qualification"
NR = "work/r003/pkg/NON-RELEASE"
IW = "work/repo/projects/NXT-R10/c4/issue-work/gh-10-722e2bf74"
R3 = "work/repo/projects/NXT-R10/c4/issue-work/gh-8-148463a7c/r3"

REQUIRED_COLUMNS = [
    "PCB",
    "Reference",
    "Pad A",
    "Pad B",
    "Net A",
    "Net B",
    "Actual clearance",
    "Required clearance (2.000 mm screening requirement)",
    "Rule source",
    "Footprint source",
    "Datasheet source",
    "Root cause",
    "Proposed correction",
    "Verification result",
    "Decision/Status",
]
EXTRA_COLUMNS = [
    "MPN",
    "Shortfall (mm)",
    "Prior R14.6 ref",
    "Missing evidence",
    "Source row",
    "Evidence refs",
]
HEADER = REQUIRED_COLUMNS + EXTRA_COLUMNS
SCREEN_MM = 2.0


def read_csv(rel: str) -> list[dict[str, str]]:
    with (WS / rel).open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def read_json(rel: str):
    return json.loads((WS / rel).read_text(encoding="utf-8"))


def sha256_file(rel: str) -> str:
    h = hashlib.sha256()
    h.update((WS / rel).read_bytes())
    return h.hexdigest()


def rect_gap(a, b) -> float:
    """Euclidean minimum gap between two top-left land bounding boxes."""
    ax, ay, aw, ah = (float(v) for v in a)
    bx, by, bw, bh = (float(v) for v in b)
    dx = max(bx - (ax + aw), ax - (bx + bw), 0.0)
    dy = max(by - (ay + ah), ay - (by + bh), 0.0)
    return math.hypot(dx, dy)


def ref_of(pad: str) -> str:
    return pad.rsplit(".", 1)[0]


def pin_of(pad: str) -> str:
    return pad.rsplit(".", 1)[1]


def pad_sort_key(pad: str):
    r, p = pad.rsplit(".", 1)
    digits = "".join(ch for ch in r if ch.isdigit())
    return (int(digits), r, int(p))


# ---------------------------------------------------------------------------
# Load inputs
# ---------------------------------------------------------------------------
drv_rows = read_csv(f"{Q}/DRV-pairs.csv")
pwr_rows = read_csv(f"{Q}/PWR-pairs.csv")
exposure = read_csv(f"{NR}/dfm-02/exposure.csv")
drv_doc = read_json(f"{NR}/dfm-02/DRV.json")
pwr_doc = read_json(f"{NR}/dfm-02/PWR.json")
drv_review = read_json(f"{NR}/dfm-02/DRV.review.json")
pwr_review = read_json(f"{NR}/dfm-02/PWR.review.json")
drv_dfm_review = read_json(f"{IW}/drv-dfm/review.json")
pwr_dfm_review = read_json(f"{IW}/pwr-dfm/review.json")
r14 = read_json(f"{Q}/R14-sources.json")
r3_screen = read_csv(f"{R3}/dfm/screen.csv")
boms = {
    "DRV": {r["ref"]: r for r in read_csv(f"{NR}/cad/DRV/BOM.csv")},
    "PWR": {r["ref"]: r for r in read_csv(f"{NR}/cad/PWR/BOM.csv")},
}

exp_by_key = {(r["board"], r["pad1"], r["pad2"]): r for r in exposure}
land_map = {}
for board, doc in (("DRV", drv_doc), ("PWR", pwr_doc)):
    for row in doc["lands"]:
        land_map[(board, row[0])] = row

review_by_board = {
    "DRV": {(p[0], p[1]): (float(p[2]), float(p[3])) for p in drv_review["pairs"]},
    "PWR": {(p[0], p[1]): (float(p[2]), float(p[3])) for p in pwr_review["pairs"]},
}
dfm_review_by_board = {
    "DRV": {(p[0], p[1]): (float(p[2]), float(p[3])) for p in drv_dfm_review["pairs"]},
    "PWR": {(p[0], p[1]): (float(p[2]), float(p[3])) for p in pwr_dfm_review["pairs"]},
}

checks: dict[str, bool] = {}
notes: dict[str, object] = {}


def check(name: str, cond: bool, detail=None) -> None:
    checks[name] = bool(cond)
    if not cond:
        raise AssertionError(f"check failed: {name} {detail!r}")


# ---------------------------------------------------------------------------
# Structural and provenance checks
# ---------------------------------------------------------------------------
check("drv_rows_60", len(drv_rows) == 60, len(drv_rows))
check("pwr_rows_17", len(pwr_rows) == 17, len(pwr_rows))
check("exposure_rows_77", len(exposure) == 77, len(exposure))
check("drv_review_release_false", drv_review["release"] is False)
check("pwr_review_release_false", pwr_review["release"] is False)
check("drv_dfm_review_release_false", drv_dfm_review["release"] is False)
check("pwr_dfm_review_release_false", pwr_dfm_review["release"] is False)
check("r14_manifest_55", len(r14["sources"]) == 55, len(r14["sources"]))
check("r14_manifest_commit", r14["commit"] == "6aa285f6b398858c3dc49c91c3a772c99c8054e1", r14["commit"])

all_pairs = []  # ordered DRV then PWR, natural input order
for board, rows in (("DRV", drv_rows), ("PWR", pwr_rows)):
    for i, r in enumerate(rows, start=2):
        rec = dict(r)
        rec["_board"] = board
        rec["_line"] = i
        all_pairs.append(rec)

pair_keys = [(r["_board"], r["pinA"], r["pinB"]) for r in all_pairs]
check("unique_pair_keys", len(pair_keys) == len(set(pair_keys)) == 77)
check("exposure_pair_sets_equal", set(pair_keys) == set(exp_by_key))

max_gap_abs_diff = 0.0
max_deficit_abs_diff = 0.0
max_review_gap_abs_diff = 0.0
max_dfm_review_gap_abs_diff = 0.0
for r in all_pairs:
    board, a, b, ref = r["_board"], r["pinA"], r["pinB"], r["ref"]
    e = exp_by_key[(board, a, b)]
    check(f"netA_match_{board}_{a}_{b}", r["netA"] == e["net1"] == land_map[(board, a)][1])
    check(f"netB_match_{board}_{a}_{b}", r["netB"] == e["net2"] == land_map[(board, b)][1])
    check(f"distinct_nets_{board}_{a}_{b}", r["netA"] != r["netB"])
    check(f"same_ref_{board}_{a}_{b}", ref_of(a) == ref_of(b) == ref == e["pad1"].rsplit(".", 1)[0])
    check(f"mpn_match_{board}_{a}_{b}", r["mpn"] == e["mpn"] == boms[board][ref]["mpn"])
    check(f"footprint_match_{board}_{a}_{b}", e["footprint"] == boms[board][ref]["footprint"])
    check(f"gate_hold_{board}_{a}_{b}", r["gate"] == e["gate"] == "HOLD")
    check(f"installed_pcb_{board}_{a}_{b}", e["installed_count"] == ("3" if board == "DRV" else "1") and e["pcb_count"] == ("5" if board == "DRV" else "2"))
    gap = rect_gap(land_map[(board, a)][2:6], land_map[(board, b)][2:6])
    g_in = float(r["gap_mm"])
    d_in = float(r["shortfall_mm"])
    max_gap_abs_diff = max(max_gap_abs_diff, abs(gap - g_in))
    max_deficit_abs_diff = max(max_deficit_abs_diff, abs((SCREEN_MM - gap) - d_in))
    check(f"gap_recompute_{board}_{a}_{b}", abs(gap - g_in) < 1e-5, (gap, g_in))
    check(f"deficit_recompute_{board}_{a}_{b}", abs((SCREEN_MM - gap) - d_in) < 1e-5, (SCREEN_MM - gap, d_in))
    check(f"input_review_gap_{board}_{a}_{b}", abs(g_in - review_by_board[board][(a, b)][0]) < 1e-12)
    check(f"input_review_deficit_{board}_{a}_{b}", abs(d_in - review_by_board[board][(a, b)][1]) < 1e-12)
    check(f"dfm_review_gap_{board}_{a}_{b}", abs(g_in - dfm_review_by_board[board][(a, b)][0]) < 1e-12)
    max_review_gap_abs_diff = max(max_review_gap_abs_diff, abs(gap - review_by_board[board][(a, b)][0]))
    max_dfm_review_gap_abs_diff = max(max_dfm_review_gap_abs_diff, abs(gap - dfm_review_by_board[board][(a, b)][0]))

# R3 screen.csv carries the same 77 pairs.
r3_set = {
    (r["board"], f'{r["ref1"]}.{r["pad1"]}', f'{r["ref2"]}.{r["pad2"]}', r["bbox_gap_mm"])
    for r in r3_screen
}
pair_set = {(r["_board"], r["pinA"], r["pinB"], r["gap_mm"]) for r in all_pairs}
check("r3_screen_same_77_pairs", r3_set == pair_set, (len(r3_set), len(pair_set)))

# DRV R14.6 -> current reference mapping recorded in DRV-pairs.csv `prior`.
for r in drv_rows:
    expected_prior = f"Q{int(r['ref'][1:]) - 1}"
    check(f"prior_map_{r['ref']}", r["prior"] == expected_prior, (r["prior"], expected_prior))
# Three banks of ten: K1 Q2-Q11, K2 Q12-Q21, K3 Q22-Q31.
bank_counts = Counter()
for r in drv_rows:
    n = int(r["ref"][1:])
    bank = 1 if 2 <= n <= 11 else 2 if 12 <= n <= 21 else 3 if 22 <= n <= 31 else None
    expected_net = f"/K{bank}_{(n - (2 if bank == 1 else 12 if bank == 2 else 22)):d}"
    check(f"netB_bank_{r['ref']}", r["netB"] == expected_net, (r["netB"], expected_net))
    bank_counts[f"K{bank}"] += 1
check("drv_bank_counts_20_each", dict(bank_counts) == {"K1": 20, "K2": 20, "K3": 20}, dict(bank_counts))

# Installed / planned board weighting recorded in exposure.csv.
installed_weight = sum(int(exp_by_key[k]["installed_count"]) for k in pair_keys)
pcb_weight = sum(int(exp_by_key[k]["pcb_count"]) for k in pair_keys)
check("installed_pairs_197", installed_weight == 197, installed_weight)
check("pcb_pairs_334", pcb_weight == 334, pcb_weight)

# Adjacent Buck qualification (not part of the 77 pair rows).
buck = read_csv(f"{Q}/Buck.csv")
check("buck_4_rows_all_hold", len(buck) == 4 and all(r["gate"] == "HOLD" for r in buck), len(buck))

# Packaged dfm-02 copies are byte-identical to the routing-002/candidate-02 DFM
# evidence (the 77 pads were not changed by the later routing increment).
candidate_dfm = f"{IW}/routing-002/candidate-02/dfm"
dfm_files = ["exposure.csv", "DRV.json", "PWR.json", "DRV.review.json", "PWR.review.json"]
for fname in dfm_files:
    check(
        f"pkg_dfm_equals_candidate02_{fname}",
        sha256_file(f"{NR}/dfm-02/{fname}") == sha256_file(f"{candidate_dfm}/{fname}"),
    )

# KiCad DRC / ERC readback: zero general violations, but unconnected items remain.
readback = {}
for b in ("CTRL", "PANEL", "DRV", "PWR"):
    d = read_json(f"{NR}/evidence/{b}/readback/drc.json")
    e = read_json(f"{NR}/evidence/{b}/readback/erc.json")
    erc_n = sum(len(sheet.get("violations", [])) for sheet in e.get("sheets", []))
    readback[b] = {
        "violations": len(d.get("violations", [])),
        "unconnected_items": len(d.get("unconnected_items", [])),
        "schematic_parity": len(d.get("schematic_parity", [])),
        "erc_violations": erc_n,
        "kicad_version": d.get("kicad_version"),
    }
boards = read_json("work/r003/pkg/boards.json")
board_by = {x["board"]: x for x in boards}
for b in ("CTRL", "PANEL", "DRV", "PWR"):
    check(f"readback_violations_zero_{b}", readback[b]["violations"] == 0)
    check(f"readback_erc_zero_{b}", readback[b]["erc_violations"] == 0)
    check(f"readback_parity_zero_{b}", readback[b]["schematic_parity"] == 0)
    check(f"boards_drc_generic_zero_{b}", board_by[b]["drc_generic"] == 0)
    check(f"boards_erc_zero_{b}", board_by[b]["erc"] == 0)
    check(f"boards_parity_zero_{b}", board_by[b]["parity"] == 0)
    check(f"boards_drc_exit_5_{b}", board_by[b]["drc_exit"] == 5)
    check(f"boards_unconnected_after_match_{b}", readback[b]["unconnected_items"] == board_by[b]["after"])
    check(f"boards_qualification_hold_{b}", board_by[b]["qualification"] == "HOLD" and board_by[b]["release"] is False)
check("unconnected_before_590", sum(x["before"] for x in boards) == 590, sum(x["before"] for x in boards))
check("unconnected_after_564", sum(x["after"] for x in boards) == 564, sum(x["after"] for x in boards))

# Corrected Q2 record (the superseded-q2 directory is explicitly historical).
q2_review_text = (WS / f"{NR}/tasks/q2/review.md").read_text(encoding="utf-8")
check("q2_corrected_pitch_math_present", all(s in q2_review_text for s in ("0.540", "3.905", "1.100")))
check("q2_corrected_has_no_1_505", "1.505" not in q2_review_text)
check("superseded_notice_present", (WS / f"{Q}/superseded-q2/NOTICE.md").stat().st_size > 0)

# ---------------------------------------------------------------------------
# Row text (English; exact local paths; no invented datasheet facts/approvals)
# ---------------------------------------------------------------------------
RULE_DRV = (
    f"{IW}/dfm/REVIEW.md L17 (2 mm screen; threshold not reduced and no waiver added) + "
    f"{IW}/drv-dfm/audit.py SCREEN_MM=2.0 + {PKG}/\u5de5\u7a0b\u51b3\u7b56.md; "
    "2.000 mm is a project screening threshold only - not a KiCad DRC rule, datasheet rating or certified insulation limit"
)
RULE_PWR = (
    f"{IW}/dfm/REVIEW.md L17 (2 mm screen; threshold not reduced and no waiver added) + "
    f"{IW}/pwr-dfm/audit.py THRESHOLD_MM=2.0 + {PKG}/\u5de5\u7a0b\u51b3\u7b56.md; "
    "2.000 mm is a project screening threshold only - not a KiCad DRC rule, datasheet rating or certified insulation limit"
)

DS_DRV = (
    "NOT HELD LOCALLY (no MMBTA42 manufacturer datasheet/drawing PDF in package). "
    f"Inheritance index only: {Q}/R14-sources.json (commit {r14['commit']}, {len(r14['sources'])} sources) -> "
    "projects/NXT-M3/r14_2/MMBTA42_MANUFACTURER_FOOTPRINT_AUDIT.md, projects/NXT-M3/r14_3/TRANSISTOR_THERMAL_SOA.csv, "
    "projects/NXT-M3/r14_6/MMBTA42_INSULATION.csv etc. Local footprint descr: 'Jingdao 2020.12 p.3 nominal metric copper'. "
    "No rating, dimension or approval re-verified."
)
DS_Q2 = (
    "NOT HELD LOCALLY (no STP7NM60N datasheet or TO-220 lead forming/bend drawing in package); "
    f"MPN/footprint only from {NR}/dfm-02/exposure.csv and {NR}/cad/PWR/BOM.csv. "
    "Lead forming dimensions, pin position/drill tolerances, switching-spike and loop evidence absent; no HV rating or approval claimed."
)
DS_CAP = (
    "NOT HELD LOCALLY (no capacitor datasheet in package); "
    f"MPN/footprint only from {NR}/dfm-02/exposure.csv and {NR}/cad/PWR/BOM.csv. "
    "Terminal minimum distance, ripple temperature-rise, surge, cut-off and discharge evidence absent; no rating or approval claimed."
)
DS_R = (
    "NOT HELD LOCALLY (no resistor datasheet in package); "
    f"MPN/footprint only from {NR}/dfm-02/exposure.csv and {NR}/cad/PWR/BOM.csv. "
    "Working voltage, fault power derating, open-circuit voltage, pollution and terminal-distance evidence absent; no rating or approval claimed."
)

MISS_DRV = (
    "Terminal and package-body path; placement and solder envelope; pollution and material; hot-state SOA; "
    "loss-of-supply and leakage; plus ghosting, C-B injection, cut-off time/energy, worst-case tolerances, "
    f"material/environment/process and ECR/approval (DRV-pairs.csv 'missing'; {PKG}/\u590d\u6838\u62a5\u544a.md; {PKG}/\u5de5\u7a0b\u51b3\u7b56.md)"
)
MISS_Q2 = (
    "Terminal, lead forming, annular ring, tolerance, switching spike and loop evidence; STP7NM60N lead/bend dimensions, "
    "ME 3D interference, HV safety sign-off and ECR number absent (PWR-pairs.csv 'missing'; NON-RELEASE/tasks/q2/result.json unresolved)"
)
MISS_CAP = (
    "Terminal minimum distance; ripple temperature rise; surge; cut-off and discharge evidence; "
    "package-spacing ECR/approval absent (PWR-pairs.csv 'missing')"
)
MISS_R = (
    "Working voltage; fault power derating; open-circuit voltage; pollution and terminal distance; "
    "ECR/approval absent (PWR-pairs.csv 'missing')"
)

PROP_DRV = (
    "Retain nominal MMBTA42 pads; reject waiver, pad shrink, solder-mask credit and re-selection. "
    "Close the missing evidence (terminal/case path, placement and solder envelope, pollution/material, hot SOA, "
    "loss-of-supply, leakage/ghosting, C-B injection, cut-off energy, worst-case tolerance); "
    "if compliance cannot be proven, ECR for isolation process or package change. No change approved; HOLD."
)
PROP_Q2 = (
    "Reject in-place acceptance. Refer to mechanical/package change review: evaluate formed/staggered leads or staggered-hole option; "
    "verify terminal, drill/annular ring, thermomechanical, switching-spike and loop impact; register ECR and obtain HV sign-off. "
    "Do not shrink pads (2.540 pitch - 2.000 = 0.540 mm < 1.100 mm drill) or change BOM/rules. HOLD."
)
PROP_CAP = (
    "Refer to package spacing-change review; treat a short as a bus fault. Close terminal minimum-distance, ripple temperature-rise, "
    "surge and cut-off/discharge evidence; obtain ECR/HV sign-off. Do not change BOM/pads/rules without evidence. HOLD."
)
PROP_R_DIV = (
    "Review the divider chain; evaluate series connection or a package change. Close working-voltage, fault-power derating, "
    "open-circuit voltage, pollution and terminal-distance evidence; no rating-based clearance credit; obtain ECR/HV sign-off. HOLD."
)
PROP_R_BLEED = (
    "Independently review both bleed branches; evaluate series connection or a package change. Close working-voltage, fault-power derating, "
    "open-circuit voltage, pollution and terminal-distance evidence; no rating-based clearance credit; obtain ECR/HV sign-off. HOLD."
)


def footprint_text(board: str, ref: str, footprint: str) -> str:
    ids = sorted(
        (pid for (b, pid) in land_map if b == board and ref_of(pid) == ref),
        key=pad_sort_key,
    )
    lands = " ".join(
        f"{pid}=[{land_map[(board, pid)][2]},{land_map[(board, pid)][3]},{land_map[(board, pid)][4]},{land_map[(board, pid)][5]}]"
        for pid in ids
    )
    if board == "DRV":
        return (
            f"{NR}/dfm-02/DRV.json lands {lands} (0.9x0.8 mm pads; local centres pin1 (-1,-0.95), pin2 (-1,+0.95), pin3 (+1,0)); "
            f"{NR}/dfm-02/exposure.csv footprint={footprint}; "
            f"{NR}/cad/DRV/Issue7.pretty/Jingdao_MMBTA42_nominal.kicad_mod; {NR}/cad/DRV/BOM.csv"
        )
    return (
        f"{NR}/dfm-02/PWR.json lands {lands}; "
        f"{NR}/dfm-02/exposure.csv footprint={footprint}; {NR}/cad/PWR/BOM.csv"
    )


def root_cause(board: str, r: dict) -> str:
    if board == "DRV":
        pin = pin_of(r["pinA"])
        centre = "(-1,-0.95)" if pin == "1" else "(-1,+0.95)"
        return (
            f"Intra-footprint MMBTA42 nominal land geometry: pad {pin} {centre} -> pad 3 (+1,0) local centres, "
            "0.9x0.8 mm pads; bbox gap hypot(1.10,0.15)=1.11018 mm; 0.88982 mm below the 2.000 mm screen; "
            "same footprint, not routing or placement; nominal only (no tolerance credit)."
        )
    ref = r["ref"]
    if ref == "Q2":
        return (
            "Intra-footprint TO-220-3_Vertical: 1.905x2.000 mm pads at 2.540 mm centre pitch "
            "(x=99.027501/101.567501/104.107501, y=38.425); 0.635 mm edge gap; 1.365 mm below the 2.000 mm screen; "
            "same footprint, not routing or placement."
        )
    if ref == "C32":
        return (
            "Intra-footprint CP_Radial_D8.0mm_P3.50mm: 1.6x1.6 mm pads at 3.50 mm centre pitch; "
            "1.9 mm edge gap; 0.1 mm below the 2.000 mm screen; same footprint, not routing or placement."
        )
    if ref == "C33":
        return (
            "Intra-footprint C_1206_3216Metric: 1.15x1.8 mm pads at 2.95 mm centre pitch; "
            "1.8 mm edge gap; 0.2 mm below the 2.000 mm screen; same footprint, not routing or placement."
        )
    return (
        "Intra-footprint R_1206_3216Metric: 1.125x1.75 mm pads at 2.925 mm centre pitch; "
        "1.8 mm edge gap; 0.2 mm below the 2.000 mm screen; same footprint, not routing or placement."
    )


def proposed(board: str, r: dict) -> str:
    if board == "DRV":
        return PROP_DRV
    ref = r["ref"]
    if ref == "Q2":
        return PROP_Q2
    if ref in ("C32", "C33"):
        return PROP_CAP
    if ref in ("R45", "R46", "R47", "R48"):
        return PROP_R_BLEED
    return PROP_R_DIV


def missing(board: str, r: dict) -> str:
    if board == "DRV":
        return MISS_DRV
    ref = r["ref"]
    if ref == "Q2":
        return MISS_Q2
    if ref in ("C32", "C33"):
        return MISS_CAP
    return MISS_R


def datasheet(board: str, r: dict) -> str:
    if board == "DRV":
        return DS_DRV
    if r["ref"] == "Q2":
        return DS_Q2
    if r["ref"] in ("C32", "C33"):
        return DS_CAP
    return DS_R


def verification_text(board: str, r: dict, gap: float) -> str:
    shortfall = SCREEN_MM - gap
    count = "60/60 DRV" if board == "DRV" else "17/17 PWR"
    q2_note = ""
    if board == "PWR" and r["ref"] == "Q2":
        q2_note = " Corrected NON-RELEASE/tasks/q2 formula matches; superseded-q2 excluded per NOTICE.md."
    return (
        f"Geometry verified ONLY: bbox gap recomputed {gap:.5f} mm (shortfall {shortfall:.5f}) from {board}.json lands; "
        f"matches input row and review JSON; {count} pairs consistent (77/77 total). "
        f"Qualification evidence INSUFFICIENT (datasheet/approval not held) -> HOLD.{q2_note}"
    )


def evidence_refs(board: str, r: dict) -> str:
    base = (
        f"{Q}/{board}-pairs.csv L{r['_line']}; {NR}/dfm-02/exposure.csv; {NR}/dfm-02/{board}.json; "
        f"{NR}/dfm-02/{board}.review.json; {IW}/{board.lower()}-dfm/review.json; {PKG}/\u590d\u6838\u62a5\u544a.md; {PKG}/\u5de5\u7a0b\u51b3\u7b56.md; "
        f"{IW}/dfm/REVIEW.md"
    )
    if board == "DRV":
        base += f"; {Q}/R14-sources.json; {NR}/cad/DRV/Issue7.pretty/Jingdao_MMBTA42_nominal.kicad_mod; {R3}/dfm/screen.csv"
    elif r["ref"] == "Q2":
        base += (
            f"; {NR}/tasks/q2/review.md; {NR}/tasks/q2/result.json; {Q}/superseded-q2/NOTICE.md; "
            f"{NR}/cad/PWR/NXT-PWR.kicad_pcb; {R3}/dfm/screen.csv"
        )
    else:
        base += f"; {NR}/cad/PWR/NXT-PWR.kicad_pcb; {R3}/dfm/screen.csv"
    return base


out_rows = []
for r in all_pairs:
    board, a, b = r["_board"], r["pinA"], r["pinB"]
    gap = float(r["gap_mm"])
    e = exp_by_key[(board, a, b)]
    row = {
        "PCB": board,
        "Reference": r["ref"],
        "Pad A": a,
        "Pad B": b,
        "Net A": r["netA"],
        "Net B": r["netB"],
        "Actual clearance": r["gap_mm"],
        "Required clearance (2.000 mm screening requirement)": "2.000",
        "Rule source": RULE_DRV if board == "DRV" else RULE_PWR,
        "Footprint source": footprint_text(board, r["ref"], e["footprint"]),
        "Datasheet source": datasheet(board, r),
        "Root cause": root_cause(board, r),
        "Proposed correction": proposed(board, r),
        "Verification result": verification_text(board, r, gap),
        "Decision/Status": "HOLD",
        "MPN": r["mpn"],
        "Shortfall (mm)": r["shortfall_mm"],
        "Prior R14.6 ref": r.get("prior", ""),
        "Missing evidence": missing(board, r),
        "Source row": f"{Q}/{board}-pairs.csv L{r['_line']}",
        "Evidence refs": evidence_refs(board, r),
    }
    out_rows.append(row)

# ---------------------------------------------------------------------------
# Write CSV
# ---------------------------------------------------------------------------
out_csv = HERE / "all-77-pairs.csv"
with out_csv.open("w", encoding="utf-8", newline="") as fh:
    writer = csv.DictWriter(fh, fieldnames=HEADER, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
    writer.writeheader()
    writer.writerows(out_rows)

# ---------------------------------------------------------------------------
# Verify the written CSV by reading it back
# ---------------------------------------------------------------------------
with out_csv.open("r", encoding="utf-8", newline="") as fh:
    back = list(csv.DictReader(fh))
check("written_rows_77", len(back) == 77, len(back))
check("written_header_required", all(c in back[0] for c in REQUIRED_COLUMNS), list(back[0].keys()))
check("written_header_exact", list(back[0].keys()) == HEADER)
check("all_decision_hold", all(row["Decision/Status"] == "HOLD" for row in back))
check("all_required_nonempty", all(all(row[c].strip() for c in REQUIRED_COLUMNS) for row in back))
check("all_required_clearance_2", all(row["Required clearance (2.000 mm screening requirement)"] == "2.000" for row in back))
check("board_counts_60_17", Counter(row["PCB"] for row in back) == Counter({"DRV": 60, "PWR": 17}), Counter(row["PCB"] for row in back))
check("ref_counts_30_16", len({row["Reference"] for row in back if row["PCB"] == "DRV"}) == 30 and len({row["Reference"] for row in back if row["PCB"] == "PWR"}) == 16)
check("gap_distribution", Counter(row["Actual clearance"] for row in back) == Counter({"1.11018": 60, "1.8": 14, "0.635": 2, "1.9": 1}), Counter(row["Actual clearance"] for row in back))
check("shortfall_distribution", Counter(row["Shortfall (mm)"] for row in back) == Counter({"0.88982": 60, "0.2": 14, "1.365": 2, "0.1": 1}))
for row in back:
    check(f"shortfall_math_{row['Pad A']}_{row['Pad B']}", abs((2.0 - float(row["Actual clearance"])) - float(row["Shortfall (mm)"])) < 1e-12)
    check(f"hold_text_{row['Pad A']}_{row['Pad B']}", "HOLD" in row["Verification result"] and "HOLD" in row["Proposed correction"])

# Distinct pads / refs.
pads = set()
for r in all_pairs:
    pads.add((r["_board"], r["pinA"]))
    pads.add((r["_board"], r["pinB"]))
refs = {(r["_board"], r["ref"]) for r in all_pairs}

# Source hashes for the audit trail.
source_paths = [
    f"{Q}/DRV-pairs.csv",
    f"{Q}/PWR-pairs.csv",
    f"{Q}/R14-sources.json",
    f"{Q}/Buck.csv",
    f"{NR}/dfm-02/exposure.csv",
    f"{NR}/dfm-02/DRV.json",
    f"{NR}/dfm-02/PWR.json",
    f"{NR}/dfm-02/DRV.review.json",
    f"{NR}/dfm-02/PWR.review.json",
    f"{NR}/cad/DRV/Issue7.pretty/Jingdao_MMBTA42_nominal.kicad_mod",
    f"{NR}/cad/DRV/BOM.csv",
    f"{NR}/cad/PWR/BOM.csv",
    f"{NR}/tasks/q2/review.md",
    f"{NR}/tasks/q2/result.json",
    f"{Q}/superseded-q2/NOTICE.md",
    f"{PKG}/\u5de5\u7a0b\u51b3\u7b56.md",
    f"{PKG}/\u590d\u6838\u62a5\u544a.md",
    f"{IW}/dfm/REVIEW.md",
    f"{IW}/drv-dfm/audit.py",
    f"{IW}/pwr-dfm/audit.py",
    f"{IW}/drv-dfm/review.json",
    f"{IW}/pwr-dfm/review.json",
    f"{IW}/evidence/geometry.json",
    f"{R3}/dfm/screen.csv",
    f"{R3}/dfm/REVIEW.md",
    f"{NR}/evidence/CTRL/readback/drc.json",
    f"{NR}/evidence/PANEL/readback/drc.json",
    f"{NR}/evidence/DRV/readback/drc.json",
    f"{NR}/evidence/PWR/readback/drc.json",
    "work/r003/pkg/boards.json",
]

verification = {
    "audit": "NXT-HANDOVER-001 / task-1 / 77-pair clearance qualification",
    "generated_utc_note": "local timestamp not used as evidence",
    "release": False,
    "qualification": "HOLD",
    "screen_mm": SCREEN_MM,
    "counts": {
        "pairs_total": len(back),
        "pairs_drv": 60,
        "pairs_pwr": 17,
        "refs_total": len(refs),
        "refs_drv": 30,
        "refs_pwr": 16,
        "distinct_pads": len(pads),
        "distinct_pads_drv": len({p for p in pads if p[0] == "DRV"}),
        "distinct_pads_pwr": len({p for p in pads if p[0] == "PWR"}),
        "hold": 77,
        "pass": 0,
        "waived": 0,
        "approved_ecr": 0,
        "drv_bank_pairs": dict(bank_counts),
        "installed_pair_weight": installed_weight,
        "pcb_pair_weight": pcb_weight,
    },
    "clearance": {
        "distribution_gap_mm": dict(Counter(r["gap_mm"] for r in all_pairs)),
        "distribution_shortfall_mm": dict(Counter(r["shortfall_mm"] for r in all_pairs)),
        "drv_all_equal_1.11018": len({r["gap_mm"] for r in drv_rows}) == 1,
        "min_gap_mm": min(float(r["gap_mm"]) for r in all_pairs),
        "max_gap_mm": max(float(r["gap_mm"]) for r in all_pairs),
        "max_abs_diff_recomputed_vs_input_mm": max_gap_abs_diff,
        "max_abs_diff_shortfall_recomputed_vs_input_mm": max_deficit_abs_diff,
        "max_abs_diff_review_json_mm": max_review_gap_abs_diff,
        "max_abs_diff_dfm_review_json_mm": max_dfm_review_gap_abs_diff,
    },
    "checks": checks,
    "checks_passed": sum(1 for v in checks.values() if v),
    "checks_total": len(checks),
    "source_sha256": {p: sha256_file(p) for p in source_paths},
    "r14_manifest": {
        "commit": r14["commit"],
        "source_count": len(r14["sources"]),
        "sha256": sha256_file(f"{Q}/R14-sources.json"),
        "note": "Inheritance index only; the 55 underlying r14_2..r14_6 files are not present in this local package.",
    },
    "outputs": {
        "all-77-pairs.csv": sha256_file("work/deliverables/qualification/all-77-pairs.csv"),
    },
    "row_count_check": {
        "drv_pairs": len(drv_rows),
        "pwr_pairs": len(pwr_rows),
        "exposure_rows": len(exposure),
        "r3_screen_rows": len(r3_screen),
        "buck_rows": len(buck),
        "distinct_references": len(refs),
    },
    "kicad_drc_readback": {
        "note": "KiCad 9.0.2 readback; zero general DRC violations and zero ERC, but unconnected_items remain and DRC exits 5. The 2.000 mm screen is separate and not a KiCad DRC rule.",
        "boards": {
            b: {
                "violations": readback[b]["violations"],
                "unconnected_items": readback[b]["unconnected_items"],
                "schematic_parity": readback[b]["schematic_parity"],
                "erc_violations": readback[b]["erc_violations"],
                "drc_exit": board_by[b]["drc_exit"],
                "drc_generic": board_by[b]["drc_generic"],
                "before": board_by[b]["before"],
                "after": board_by[b]["after"],
                "qualification": board_by[b]["qualification"],
                "release": board_by[b]["release"],
            }
            for b in ("CTRL", "PANEL", "DRV", "PWR")
        },
        "unconnected_before_total": sum(x["before"] for x in boards),
        "unconnected_after_total": sum(x["after"] for x in boards),
    },
}
(HERE / "verification.json").write_text(json.dumps(verification, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

print(f"wrote {out_csv} rows={len(back)}")
print(f"checks passed: {verification['checks_passed']}/{verification['checks_total']}")
print("counts:", json.dumps(verification["counts"], ensure_ascii=False))
print("clearance:", json.dumps(verification["clearance"], ensure_ascii=False))
print("sha256(all-77-pairs.csv)=", verification["outputs"]["all-77-pairs.csv"])
