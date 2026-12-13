"""Generate footprint staging boards with native nets and no physical outline."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import pcbnew

PROJECT=Path(__file__).resolve().parents[2]
BOM=PROJECT/"PCB_BOM.csv"
NAMES=("PWR","DRV","CTRL","PANEL")
OUTPUT=PROJECT/"c4/eda/prelayout_issue7"
REPORT=PROJECT/"c4/evidence/geometry_issue7.json"
DEFAULT_LIB=Path("/usr/share/kicad/footprints")
OWNER_INPUTS=(
    "Enclosure datum and usable board envelopes with mounting-plane height and adjacent wall offsets",
    "Fixed mounting-hole centers and diameters relative to the same datum, with service-tool access",
    "Socket manufacturer's exact part and seated terminal/body envelope, tube centers and front-panel stack",
    "Connector mating direction and plugged height, 99-conductor harness route and minimum bend envelope",
    "Isolation partition and access envelope, materials and applicable tolerances for qualified clearance/creepage",
)


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_bom():
    with BOM.open(newline="") as src:
        return list(csv.DictReader(src))


def native_data(name):
    path=PROJECT/"evidence"/f"{name}.xml"
    netlist=ET.parse(path)
    return path,{(node.get("ref"),node.get("pin")):net.get("name")
                 for net in netlist.findall("./nets/net") for node in net.findall("node")
                 if not net.get("name").startswith("unconnected-")}


def load_footprint(libraries, footprint_id):
    lib,name=footprint_id.split(":",1)
    source=PROJECT/"R10_Review.pretty" if lib=="R10_Review" else libraries/f"{lib}.pretty"
    model=pcbnew.FootprintLoad(str(source),name)
    if model is None:
        raise ValueError(f"KiCad cannot load {footprint_id}")
    return model,source/f"{name}.kicad_mod"


def build(name, rows, libraries, dest):
    source,native=native_data(name)
    board=pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    nets={}
    for label in sorted(set(native.values())):
        net=pcbnew.NETINFO_ITEM(board,label)
        board.Add(net)
        nets[label]=net
    connected=set()
    footprints={}
    for idx,row in enumerate(rows):
        model,file=load_footprint(libraries,row["footprint"])
        footprint_id=pcbnew.LIB_ID(*row["footprint"].split(":",1))
        model.SetFPID(footprint_id)
        model.SetReference(row["ref"])
        model.SetValue(row["value"])
        # Viewing grid. There is no board edge, mechanical datum, component placement or spacing assessment.
        model.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(25*(idx%10+1)),pcbnew.FromMM(25*(idx//10+1))))
        if row["dnp"]=="True":
            model.SetAttributes(model.GetAttributes() | pcbnew.FP_DNP)
        board.Add(model)
        model.FixUuids()
        for pad in model.Pads():
            key=(row["ref"],pad.GetNumber())
            if key in native:
                pad.SetNet(nets[native[key]])
                connected.add(key)
        footprints[row["footprint"]]=fingerprint(file)
    expected={key for key in native if key[0] in {row["ref"] for row in rows}}
    if connected!=expected:
        raise ValueError(f"{name} footprint pad numbers differ from native nets: {expected-connected}")
    filename=dest/f"{name}.kicad_pcb"
    with TemporaryDirectory() as temp:
        staging=Path(temp)/filename.name
        if not pcbnew.SaveBoard(str(staging),board):
            raise OSError(f"KiCad could not save {filename}")
        shutil.copyfile(staging,filename)
    return {"file":filename.name,"board_sha256":fingerprint(filename),
            "native_sha256":fingerprint(source),"footprint_sha256":footprints,
            "refs":len(rows),"native_connected_ref_pins":len(connected)}


def generate(libraries, dest, report):
    dest.mkdir(parents=True,exist_ok=True)
    report.parent.mkdir(parents=True,exist_ok=True)
    pcbnew.KIID.SeedGenerator(7700)
    bom=read_bom()
    data={"schema":1,"engineering_state":"OPEN","release":"HOLD","source_sha256":fingerprint(BOM),
          "scope":"Editable footprint staging with native nets; arbitrary viewing grid; no Edge.Cuts or routing",
          "missing_owner_dimensions":OWNER_INPUTS,
          "root_cause":"Previous job reached pre-verification ownership check without the required receipt. Native footprint inventory was generated under /results. Staging now uses real board output and native provenance.",
          "boards":{name:build(name,[r for r in bom if r["board"]==name],libraries,dest) for name in NAMES}}
    report.write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
    validate(report,dest)


def validate(report, dest):
    data=json.loads(report.read_text())
    if (data["schema"]!=1 or data["engineering_state"]!="OPEN" or data["release"]!="HOLD"
        or data["source_sha256"]!=fingerprint(BOM) or set(data["boards"])!=set(NAMES)
        or not data["missing_owner_dimensions"]):
        raise ValueError("Invalid, stale or interim-only geometry artifact")
    bom=read_bom()
    for name,record in data["boards"].items():
        board_file=dest/f"{name}.kicad_pcb"
        native_path,native=native_data(name)
        if (record["file"]!=board_file.name or record["board_sha256"]!=fingerprint(board_file)
                or record["native_sha256"]!=fingerprint(native_path)):
            raise ValueError(f"{name} geometry provenance mismatch")
        with TemporaryDirectory() as temp:
            staging=Path(temp)/board_file.name
            shutil.copyfile(board_file,staging)
            board=pcbnew.LoadBoard(str(staging))
        if list(board.GetTracks()) or list(board.Zones()) or board.GetCopperLayerCount()!=2 or any(
            item.GetLayer()==pcbnew.Edge_Cuts for item in board.GetDrawings()):
            raise ValueError(f"{name} contains routing or a fabricated mechanical outline")
        refs=[model.GetReference() for model in board.GetFootprints()]
        expected=[r["ref"] for r in bom if r["board"]==name]
        if sorted(refs)!=sorted(expected) or record["refs"]!=len(expected):
            raise ValueError(f"{name} staging BOM coverage mismatch")
        by_pin={(fp.GetReference(),p.GetNumber()):p.GetNetname() for fp in board.GetFootprints()
                for p in fp.Pads() if p.GetNetname()}
        expected_nets={key:value for key,value in native.items() if key[0] in refs}
        if by_pin!=expected_nets or record["native_connected_ref_pins"]!=len(expected_nets):
            raise ValueError(f"{name} staging net mapping mismatch")
    print("Verified four staging boards against the C4 native netlists")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--footprints",type=Path,default=DEFAULT_LIB)
    parser.add_argument("--out-dir",type=Path,default=OUTPUT)
    parser.add_argument("--report",type=Path,default=REPORT)
    parser.add_argument("--validate",type=Path)
    args=parser.parse_args()
    try:
        if args.validate:
            validate(args.validate,args.out_dir)
        else:
            generate(args.footprints,args.out_dir,args.report)
    except (OSError,ValueError,KeyError,TypeError) as error:
        raise SystemExit(str(error))
