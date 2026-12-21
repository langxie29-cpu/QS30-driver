#!/usr/bin/env python3
import csv, re
from pathlib import Path as P

B = P(__file__).resolve().parents[2] / "local-redesign-closure-007"
D = P(__file__).resolve().parents[2] / "targeted-009"

def read_bom(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def pick(rows, refs):
    out = {}
    for row in rows:
        ref = (row.get("ref") or row.get("Ref") or row.get("Reference") or "").strip().upper()
        if ref in refs:
            out[ref] = {
                "value": (row.get("value") or row.get("Value") or "").strip(),
                "mpn": (row.get("mpn") or row.get("MPN") or "").strip(),
            }
    return out

def parse_ohm(v):
    s = v.strip().upper().replace("\u03a9", "").replace("OHM", "")
    m = re.match(r"^([0-9]*\.?[0-9]+)\s*([KM]?)$", s)
    if not m:
        raise ValueError(v)
    x = float(m.group(1))
    suf = m.group(2)
    if suf == "K": x *= 1e3
    elif suf == "M": x *= 1e6
    return x

refs = {"R37", "R38", "R39", "R40"}
pb = pick(read_bom(B / "PWR" / "BOM.csv"), refs)
pd = pick(read_bom(D / "cad" / "PWR" / "BOM.csv"), refs)
vals = {r: parse_ohm(pd[r]["value"]) for r in refs}
Rup = vals["R37"] + vals["R38"] + vals["R39"]
R40 = vals["R40"]
VREF_LO, VREF_HI = 1.223, 1.261

def window(vref, tol):
    lo = vref * (1 + Rup * (1 - tol) / (R40 * (1 + tol)))
    hi = vref * (1 + Rup * (1 + tol) / (R40 * (1 - tol)))
    return lo, hi

for name, tol in [("candidate_sensitivity_1pct", 0.01), ("new_0p1pct", 0.001), ("new_0p35pct", 0.0035)]:
    lo, _ = window(VREF_LO, tol)
    _, hi = window(VREF_HI, tol)
    print(f"{name}: lo={lo:.6f} hi={hi:.6f}")
