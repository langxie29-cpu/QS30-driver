"""Export the full high-voltage candidate and its front-only assembly subset."""

from collections import defaultdict
import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import pcbnew


HERE = Path(__file__).resolve().parent
EDA = HERE / "eda"
STEM = "NXT-M3-R14.7"
CLI = Path(sys.executable).with_name("kicad-cli.exe")
VARIANT = "HV_PROTO"
OUTPUT = HERE / "FAB_HOLD" / "SMT_TOP"

# An optional OLED pull-up pair, unmeasured snubber and optional button port.
OPTIONAL_DNP = {"R21", "R22", "C48", "R86", "J5", "D14", "R508"}
# Manually fitted only after the low-voltage and protection checks.
POWER_LINK = "R40"
JUMPER = "RC1206JR-070RL"
PART_CODES = {
    "U1": "C2864845",
    "U2": "C40256",
    "U3": "C2913198",
    "U11": "C2864845",
    "U13": "C2870937",
    "U14": "C2870937",
    "U16": "C7722",
    "U17": "C545416",
    "U18": "C191027",
    "U25": "C2870545",
    "U26": "C506650",
}


def run(*args):
    subprocess.run([str(CLI), *map(str, args)], cwd=EDA, check=True)


def read_parts(path):
    return {
        comp.attrib["ref"]: comp
        for comp in ET.parse(path).findall("./components/comp")
    }


def unstuffed(parts, variant=None):
    dnp = {ref for ref, comp in parts.items() if comp.find("property[@name='dnp']") is not None}
    if variant is None:
        return dnp
    for ref, comp in parts.items():
        override = comp.find(f"variants/variant[@name='{variant}']/property[@name='dnp']")
        if override is not None:
            if override.get("value") == "1":
                dnp.add(ref)
            else:
                dnp.discard(ref)
    return dnp

def read_rows(path, key):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len({row[key] for row in rows}) == len(rows), "Unexpected grouped or repeated references"
    return {row[key]: row for row in rows}


def write_rows(name, headers, rows):
    with (OUTPUT / name).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(headers)
        writer.writerows(rows)


def main():
    sch = EDA / f"{STEM}.kicad_sch"
    pcb_path = EDA / f"{STEM}.kicad_pcb"
    board = pcbnew.LoadBoard(str(pcb_path))
    assert board.HasVariant(VARIANT)
    footprints = {fp.GetReference(): fp for fp in board.GetFootprints()}

    with TemporaryDirectory(prefix="nxt-r147-hv-") as directory:
        scratch = Path(directory)
        default_xml = scratch / "default.xml"
        full_bom = scratch / "full.csv"
        position_file = scratch / "front.csv"
        run("sch", "export", "netlist", "--format", "kicadxml", "-o", default_xml, sch)
        run("sch", "export", "bom", "--variant", VARIANT, "--exclude-dnp",
            "--fields", "Reference,Value,Footprint,MPN", "--labels", "Ref,Value,Footprint,MPN",
            "-o", full_bom, sch)
        # U3 is an SMT module with plated ground drills under its center land.
        run("pcb", "export", "pos", "--variant", VARIANT, "--format", "csv", "--side", "front",
            "--smd-only", "--exclude-dnp", "--units", "mm",
            "--use-drill-file-origin", "-o", position_file, pcb_path)
        default_parts = read_parts(default_xml)
        positions = read_rows(position_file, "Ref")
        bom = read_rows(full_bom, "Ref")

    default_dnp = unstuffed(default_parts)
    assert POWER_LINK in default_dnp and POWER_LINK not in PART_CODES
    assert unstuffed(default_parts, VARIANT) == OPTIONAL_DNP
    assert OPTIONAL_DNP <= default_dnp
    assert (default_dnp - OPTIONAL_DNP) <= bom.keys()
    assert bom[POWER_LINK]["MPN"] == JUMPER and bom[POWER_LINK]["Value"] == "0R"
    assert PART_CODES.keys() <= bom.keys() & positions.keys()
    assert not (OPTIONAL_DNP & bom.keys())
    assert all(ref in bom for ref in ("F1", "D3", "Q32", "L2", "L3", "C47", "R73",
                                     "R60", "R61", "R62", "R63", "R65", "R66", "R67", "R68",
                                     "R81", "R82", "R83", "R84", "R85"))
    for ref in default_parts.keys() & footprints.keys():
        assert footprints[ref].IsDNP() == (ref in default_dnp)
        assert footprints[ref].GetDNPForVariant(VARIANT) == (ref in OPTIONAL_DNP), ref
    assert all(positions[ref]["Side"] == "top" and footprints[ref].GetLayer() == pcbnew.F_Cu
               and bom[ref]["MPN"] for ref in PART_CODES)

    grouped = defaultdict(list)
    for ref, code in PART_CODES.items():
        row = bom[ref]
        grouped[row["MPN"], row["Footprint"], code].append(ref)

    OUTPUT.mkdir(exist_ok=True)
    write_rows("SMT_BOM_REVIEW.csv", ("Comment", "Designator", "Footprint", "LCSC Part #"),
               ((mpn, ",".join(refs), footprint.split(":", 1)[1], code)
                for (mpn, footprint, code), refs in grouped.items()))
    write_rows("SMT_CPL_REVIEW.csv", ("Designator", "Mid X", "Mid Y", "Layer", "Rotation"),
               ((ref, positions[ref]["PosX"], positions[ref]["PosY"], "Top", positions[ref]["Rot"])
                for ref in PART_CODES))
    write_rows("HV_POPULATION_REVIEW.csv", ("Ref", "Value", "Footprint", "MPN", "Board side", "Assembly"),
               ((ref, row["Value"], row["Footprint"], row["MPN"],
                 "Top" if footprints[ref].GetLayer() == pcbnew.F_Cu else "Bottom",
                 "SMT_TOP" if ref in PART_CODES else
                 "HAND_AFTER_LV_CHECKS" if ref == POWER_LINK else
                 "HAND_PENDING_FOOTPRINT" if ref == "Q32" else
                 "EXTERNAL_HANDWIRE" if ref in {"V1", "V2", "V3"} else
                 "BARE_PAD" if row["Footprint"].startswith("TestPoint:") else "HAND")
                for ref, row in bom.items() if ref in footprints))
    print(f"{len(PART_CODES)} top placements, {len(set(PART_CODES.values()))} part codes, "
          f"{len(bom.keys() & footprints.keys())} BOM references")


if __name__ == "__main__":
    main()
