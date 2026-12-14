#!/usr/bin/env python3
"""Build zones.json: board -> group -> sorted ref list, plus owner missing dims and gates."""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
BOM = os.path.join(HERE, "../../../../../PCB_BOM.csv")
GEOM = os.path.join(HERE, "../../../../evidence/geometry_issue7.json")
OUT = os.path.join(HERE, "zones.json")

boards = {}
with open(BOM, newline="") as f:
    for row in csv.DictReader(f):
        boards.setdefault(row["board"], {}).setdefault(row["group"], []).append(row["ref"])

boards = {
    b: {g: sorted(refs) for g, refs in sorted(groups.items())}
    for b, groups in sorted(boards.items())
}

with open(GEOM) as f:
    missing = json.load(f)["missing_owner_dimensions"]

zones = {
    "boards": boards,
    "missing": missing,
    "gates": {"dimensions": "ASSUMED", "routing": False, "fab": False},
}

with open(OUT, "w") as f:
    json.dump(zones, f, indent=2, sort_keys=True)
    f.write("\n")
print("wrote", OUT)
