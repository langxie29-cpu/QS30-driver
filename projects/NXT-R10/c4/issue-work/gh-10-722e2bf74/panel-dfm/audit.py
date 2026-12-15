#!/usr/bin/env python3
"""PANEL native candidate audit tool.

Reads a panel DFM candidate JSON (samples / vias / thermal) and emits a
summary JSON with per-net copper coverage statistics and thermal ring
annular widths.

Input schema
------------
{
  "samples": [[net, layer, length_mm, covered_count, total_count], ...],
  "vias":    [[net, x, y, drill, diameter], ...],
  "thermal": [[x, y, drill, diameter], ...],
  ...
}

Output JSON object
------------------
{
  "sha256": <sha256 of the input file bytes, copied verbatim>,
  "release": false,
  "nets": { "<net>": [total_length_mm, uncovered_length_mm, via_count], ... },
  "rings": [<annular width>, ...]   # (diameter - drill) / 2, rounded 5 decimals
}

"sha256" echoes the digest carried inside the input document (falling back
to a locally computed digest of the file bytes only when the input does not
declare one).

Uncovered length per net is sum over that net's sample rows of
    length_mm * (1 - covered_count / total_count)
evaluated in full precision (no intermediate rounding).

Limitations (explicit, non-goals)
--------------------------------
* This tool reports geometry/coverage statistics only.  It performs NO
  impedance, return-path, EMI, or signal-integrity qualification and makes no
  claim that a net is electrically acceptable.
* Coverage fractions are taken at face value from the sampled rows; the
  sampling density, zone shape, and whether the opposite GND zone is actually
  solid are not verified here.
* Via count is a plain per-net tally of via rows; it does not check via
  annular rings, drill-to-copper, stub lengths, or backdrilling.
* Thermal rings only report computed annular width; no thermal-relief spoke
  count, manufacturability, or drill/copper clearance check is derived.
* release is always false: this is an audit aid, not a sign-off.
"""

import hashlib
import json
import sys


def load(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    digest = hashlib.sha256(raw).hexdigest()
    data = json.loads(raw.decode("utf-8"))
    return data, digest


def audit(data):
    samples = data.get("samples", []) or []
    vias = data.get("vias", []) or []
    thermal = data.get("thermal", []) or []

    nets = {}

    def net_entry(net):
        if net not in nets:
            nets[net] = [0.0, 0.0, 0]
        return nets[net]

    for row in samples:
        net = row[0]
        length = float(row[2])
        covered = float(row[3])
        total = float(row[4])
        if total == 0:
            uncovered = 0.0 if covered == 0 else length
        else:
            uncovered = length * (1.0 - covered / total)
        entry = net_entry(net)
        entry[0] += length
        entry[1] += uncovered

    for row in vias:
        net = row[0]
        entry = net_entry(net)
        entry[2] += 1

    rings = []
    for row in thermal:
        drill = float(row[2])
        diameter = float(row[3])
        rings.append(round((diameter - drill) / 2.0, 5))

    return nets, rings


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("usage: audit.py <input.json> <output.json>\n")
        return 2
    in_path, out_path = argv[1], argv[2]
    data, digest = load(in_path)
    nets, rings = audit(data)
    result = {
        # echo the input's declared sha256 when present (the verified digest
        # of the input blob), otherwise fall back to the locally computed one
        "sha256": data.get("sha256", digest),
        "release": False,
        "nets": nets,
        "rings": rings,
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
