#!/usr/bin/env python3
"""Derive bench-level assembly decisions from the PWR assembly evidence CSV.

Reads ../../../../evidence/pwr_assembly_issue7.csv and writes decisions.csv.
Every MANUAL row is RETAINed (no speculative substitution); the three top-side
exposed-pad ICs U1, U3, U12 are promoted to REFLOW with a PowerPAD inspection
and X-ray void quote gap retained.
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "..", "..", "evidence", "pwr_assembly_issue7.csv")
OUT = os.path.join(HERE, "decisions.csv")

# Concrete qualification / quote gap per category. The 'alternative' column names
# the specific SMT package class that would be characterized if a build needed an
# alternative; it is a qualification target, NOT a substitution.
CATEGORY = {
    "Q2 MOSFET": (
        "SMT power MOSFET class (e.g. high-voltage surface-mount power package with validated creepage) is a "
        "candidate class requiring a full qualification",
        "Q2 is a through-hole MOSFET: needs thermal + Rds(on) derating "
        "qualification and a quote for the SMT power MOSFET class before any "
        "board change; no substitution permitted on this assembly",
    ),
    "U11 regulator": (
        "SMT regulator class (e.g. TO-263/D2PAK or SOT-223 class) is a "
        "candidate class requiring thermal + load-step qualification",
        "U11 is a through-hole regulator: needs thermal/load-step qualification "
        "and a quote for the SMT regulator class; drop-in SMT alternative not "
        "qualified on this assembly",
    ),
    "C101 C32 electrolytics": (
        "SMT aluminum electrolytic class (e.g. voltage-rated SMD can) is a "
        "candidate class requiring ESR/ripple + life qualification",
        "C101/C32 are radial through-hole electrolytics: need ESR/ripple and "
        "endurance qualification plus a quote for the SMT electrolytic class; "
        "no substitution permitted",
    ),
    "C41 film": (
        "SMT film capacitor class (e.g. 1206/1812 or radial SMD film) is a "
        "candidate class requiring dV/dt + pulse-current qualification",
        "C41 is a through-hole film capacitor: needs dV/dt and pulse-current "
        "qualification and a quote for the SMT film class; no substitution "
        "permitted on this assembly",
    ),
    "R49..51 axial": (
        "SMT chip resistor class (e.g. 2512/2010 wide-terminal) is a candidate "
        "class requiring pulse-power + surge qualification",
        "R49-R51 are axial through-hole resistors: need pulse-power/surge "
        "qualification (safety-critical if fusible) and a quote for the SMT "
        "chip resistor class; no substitution permitted",
    ),
    "J* mating": (
        "SMT connector/header class (e.g. matching-pitch SMT header) is a "
        "candidate class requiring mating-cycle + current-rating qualification",
        "J* are through-hole mating connectors: need mating-cycle, current-"
        "rating and keep-out qualification plus a quote for the SMT connector "
        "class; no substitution permitted",
    ),
}

ELECTROLYTIC_REFS = {"C101", "C32"}
AXIAL_RES_REFS = {"R49", "R50", "R51"}


def category_of(row):
    """Map a source row to one of the six manual categories."""
    ref = row["ref"].strip()
    cls = row["class"].strip()
    if cls != "MANUAL":
        return None
    if ref == "Q2":
        return "Q2 MOSFET"
    if ref == "U11":
        return "U11 regulator"
    if ref in ELECTROLYTIC_REFS:
        return "C101 C32 electrolytics"
    if ref == "C41":
        return "C41 film"
    if ref in AXIAL_RES_REFS:
        return "R49..51 axial"
    if ref.startswith("J"):
        return "J* mating"
    return None


def main():
    with open(SRC, newline="") as fh:
        rows = list(csv.DictReader(fh))

    src_total = len(rows)
    front_paste = sum(int(r["front_numbered_paste_pads"]) for r in rows)
    back_paste = sum(int(r["back_numbered_paste_pads"]) for r in rows)
    apertures = sum(int(r["front_stencil_apertures"]) for r in rows)

    decisions = []
    for row in rows:
        ref = row["ref"].strip()
        mpn = row["mpn"].strip()
        cls = row["class"].strip()
        proc = row["process"]
        if cls == "MANUAL":
            cat = category_of(row)
            assert cat is not None, "unclassified MANUAL row %s" % ref
            alt, blk = CATEGORY[cat]
            decisions.append({
                "ref": ref,
                "mpn": mpn,
                "decision": "RETAIN",
                "alternative": alt,
                "blocker": blk,
                "process": proc,
            })
        elif ref in ("U1", "U3", "U12"):
            decisions.append({
                "ref": ref,
                "mpn": mpn,
                "decision": "REFLOW",
                "alternative": (
                    "keep the audited exposed-pad footprint as-is; no package change "
                    "is proposed, only the reflow + inspection path"
                ),
                "blocker": (
                    "PowerPAD requires professional inspection plus an X-ray "
                    "void-percentage quote gap; reflow profile, paste volume and "
                    "void acceptance criteria must be quoted and signed off before "
                    "build"
                ),
                "process": proc,
            })

    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=[
            "ref", "mpn", "decision", "alternative", "blocker", "process"
        ])
        w.writeheader()
        w.writerows(decisions)

    manual_rows = [r for r in rows if r["class"] == "MANUAL"]
    top_smt = [r for r in rows if r["class"] == "TOP_SMT"]

    print("source rows: %d" % src_total)
    print("MANUAL rows: %d" % len(manual_rows))
    print("TOP_SMT rows: %d (distinct MPN: %d)" % (len(top_smt), len({r["mpn"] for r in top_smt})))
    print("decisions written: %d (%d RETAIN, %d REFLOW)" % (
        len(decisions),
        sum(1 for d in decisions if d["decision"] == "RETAIN"),
        sum(1 for d in decisions if d["decision"] == "REFLOW"),
    ))
    print("front_numbered_paste_pads total: %d" % front_paste)
    print("back_numbered_paste_pads total: %d" % back_paste)
    print("front_stencil_apertures total: %d" % apertures)


if __name__ == "__main__":
    main()
