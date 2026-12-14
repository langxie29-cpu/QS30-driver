#!/usr/bin/env python3
"""NXT-C010-GH8-R2-review: incremental cash moving mode pwr2 -> pwr5, per band (low, high).

Reads ../cost/scenarios.csv with csv.DictReader. Uses Decimal on the first
cash field, named 'cash'. Supplier quote fields are NOT used.
Output delta.json: {"low": "<exact decimal string>", "high": "<exact decimal string>"}
"""
import csv
import json
from decimal import Decimal

PATH = "../cost/scenarios.csv"
BANDS = ("low", "high")
FROM_MODE, TO_MODE = "pwr2", "pwr5"

with open(PATH, newline="") as f:
    fields = list(csv.DictReader(f).fieldnames or [])
with open(PATH, newline="") as f:
    rows = list(csv.DictReader(f))

def pick(pred, what):
    for name in fields:
        if pred(name.lower()):
            return name
    raise SystemExit("cannot locate %s column in %s" % (what, fields))

band_col = pick(lambda n: "band" in n, "band")
mode_col = pick(lambda n: n == "mode", "mode")
cash_col = "cash" if "cash" in fields else pick(lambda n: "cash" in n, "cash")

def cash_for(band, mode):
    vals = []
    for r in rows:
        if r[band_col] == band and r[mode_col] == mode:
            vals.append(Decimal(r[cash_col]))
    if not vals:
        raise SystemExit("no rows for band=%r mode=%r" % (band, mode))
    if len(vals) > 1:
        print("note: %d rows for band=%s mode=%s; summing cash" % (len(vals), band, mode))
    return sum(vals, Decimal(0))

out = {}
for band in BANDS:
    c_from = cash_for(band, FROM_MODE)
    c_to = cash_for(band, TO_MODE)
    delta = c_to - c_from  # incremental cash moving pwr2 -> pwr5
    out[band] = str(delta)
    print("%s: cash(%s)=%s cash(%s)=%s delta=%s" % (band, FROM_MODE, c_from, TO_MODE, c_to, delta))

with open("delta.json", "w") as f:
    json.dump(out, f, indent=2, sort_keys=True)
    f.write("\n")
print("columns:", fields)
print("wrote delta.json:", out)
