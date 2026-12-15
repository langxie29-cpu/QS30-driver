#!/usr/bin/env python3
"""CTRL native candidate audit tool.

Consumes a JSON input file holding:

  * ``samples`` rows ``[net, layer, length_mm, covered_count, total_count]`` --
    one row per track segment sampled against the opposite GND zone.
  * ``vias`` rows ``[net, x, y, drill, diameter]``.
  * ``thermal`` rows ``[x, y, drill, diameter]``.
  * a ``sha256`` value that is copied verbatim from the input.

Outputs a JSON object:

  * ``nets``: ``{net: [total_length_mm, uncovered_length_mm, via_count]}`` for
    every net that appears in ``samples``. ``total_length_mm`` is the plain sum
    of ``length_mm``. ``uncovered_length_mm`` is
    ``sum(length_mm * (1 - covered_count / total_count))`` computed with full
    (float) precision. ``via_count`` counts the ``vias`` rows on that net.
  * ``rings``: thermal annular widths ``(diameter - drill) / 2`` in input order,
    rounded to 5 decimals.
  * ``sha256`` copied from the input and ``release`` always ``false``.

Limitations
-----------
This is a coverage *audit* only. Rows with ``total_count == 0`` contribute zero
uncovered length (nothing to sample). Coverage fractions are geometric
sampling counts supplied by the caller; they do not establish impedance,
return-path continuity, current capacity, or any other electrical
qualification. No impedance or return qualification is claimed or implied.
"""
import json
import sys


def audit(data):
    """Return the audit result dict for a parsed input document."""
    nets = {}
    for row in data.get("samples", []):
        net, _layer, length_mm, covered_count, total_count = row
        entry = nets.get(net)
        if entry is None:
            entry = [0.0, 0.0, 0]
            nets[net] = entry
        entry[0] += float(length_mm)
        if total_count:
            entry[1] += float(length_mm) * (1.0 - float(covered_count) / float(total_count))

    for row in data.get("vias", []):
        net = row[0]
        entry = nets.get(net)
        if entry is not None:
            entry[2] += 1

    rings = []
    for row in data.get("thermal", []):
        _x, _y, drill, diameter = row
        rings.append(round((float(diameter) - float(drill)) / 2.0, 5))

    return {
        "nets": nets,
        "rings": rings,
        "sha256": data.get("sha256"),
        "release": False,
    }


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("usage: audit.py INPUT.json OUTPUT.json\n")
        return 2
    with open(argv[1], "r", encoding="utf-8") as fh:
        data = json.load(fh)
    result = audit(data)
    with open(argv[2], "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
