"""Run KiCad ERC and native XML exports, storing shareable evidence."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

from digital import main as audit

ROOT = Path(__file__).resolve().parents[1]


def run_eda(cli):
    subprocess.run([cli, "version"], check=True)
    with tempfile.TemporaryDirectory(prefix="nxt-r10-kicad-") as temporary:
        temp = Path(temporary)
        for board in ("PWR", "CTRL", "DRV", "PANEL"):
            sheet = Path(board, f"NXT-{board}.kicad_sch")
            xml = temp / f"{board}.xml"
            erc = temp / f"{board}.erc.json"
            subprocess.run([cli, "sch", "export", "netlist", "--format", "kicadxml",
                            "-o", xml, sheet], cwd=ROOT, check=True)
            subprocess.run([cli, "sch", "erc", "--format", "json", "--exit-code-violations",
                            "-o", erc, sheet], cwd=ROOT, check=True)
            tree = ET.parse(xml)
            tree.find("design/source").text = sheet.as_posix()
            tree.find("design/date").text = None
            for uri in tree.findall("libraries/library/uri"):
                uri.text = (sheet.parent / Path(uri.text).name).as_posix()
            tree.write(ROOT / "evidence" / xml.name, encoding="UTF-8", xml_declaration=True)
            data = json.loads(erc.read_text())
            data.pop("date", None)
            data["source"] = sheet.as_posix()
            (ROOT / "evidence" / erc.name).write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n")
    audit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kicad-cli", default=os.environ.get("KICAD_CLI", "kicad-cli"))
    run_eda(parser.parse_args().kicad_cli)
