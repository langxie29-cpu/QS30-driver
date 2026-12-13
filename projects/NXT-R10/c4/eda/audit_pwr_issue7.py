"""Generate PWR assembly evidence from the C4 BOM, native netlist and footprint audit."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

PROJECT=Path(__file__).resolve().parents[2]
EVIDENCE=PROJECT/"c4/evidence"
EXPOSED = {
    "TPS54260DGQR": ("https://www.ti.com/lit/ds/symlink/tps54260.pdf","DGQ0010D PowerPAD; retain the audited TI land pattern"),
    "LM51551DSST": ("https://www.ti.com/lit/ds/symlink/lm51551.pdf","DSS0012B; retain the audited center land and PGND/CS constraints"),
    "TPS26600PWPR": ("https://www.ti.com/lit/ds/symlink/tps2660.pdf","PWP PowerPAD; retain thermal path and eFuse protection"),
}
PARTS = {
    "0451001.MRL": ("https://www.littelfuse.com/assetdocs/fuse-451-and-453-datasheet?assetguid=533cd5cc-956c-4243-867f-6ab5a62f6ba1",
        "Retain audited fuse land; inspect orientation/marking and solder fillets. Fault interrupt rating and operating voltage remain open"),
    "SRR1260-221K": ("https://www.bourns.com/docs/product-datasheets/srr1260.pdf","Retain SMT magnetics; check body tolerance, placement clearance, saturation and process exposure"),
    "SRR1260-470M": ("https://www.bourns.com/docs/product-datasheets/srr1260.pdf","Retain SMT magnetics; check body tolerance, placement clearance, saturation and process exposure"),
    "STP7NM60N": ("https://www.st.com/resource/en/datasheet/stp7nm60n.pdf",
        "Retain post-SMT through-hole MOSFET. Check drain tab isolation, thermal path and service access before considering a qualified SMT substitute"),
    "EEU-FR1C101": ("https://industrial.panasonic.com/ww/products/pt/aluminum-cap-lead/models/EEUFR1C101",
        "Retain post-SMT through-hole capacitor. Check polarity, height, ripple and thermal qualification before substituting"),
}


def audit():
    bom_path=PROJECT/"PCB_BOM.csv"
    native_path=PROJECT/"evidence/PWR.xml"
    with bom_path.open(newline="") as src:
        bom=[row for row in csv.DictReader(src) if row["board"]=="PWR"]
    nets=ET.parse(native_path)
    native={node.attrib["ref"]:node for node in nets.findall("./components/comp")}
    lands=json.loads((EVIDENCE/"footprint_lands.json").read_text())["land_patterns"]
    out=[]
    for row in bom:
        ref,mpn,footprint=row["ref"],row["mpn"],row["footprint"]
        node=native.get(ref)
        if node is None or node.findtext("footprint")!=footprint:
            raise ValueError(f"Native footprint for {ref} differs from BOM: {footprint}")
        pads=lands[footprint]["pads"]
        front=sum(bool(p["number"]) and p["front_paste"] for p in pads)
        back=sum(bool(p["number"]) and p["back_paste"] for p in pads)
        apertures=sum(p["front_paste"] for p in pads)
        source="projects/NXT-R10/c4/evidence/footprint_lands.json"
        if row["dnp"]=="True":
            kind,process="DNP","Do not populate in this candidate"
            front=back=apertures=0
        elif front:
            kind,process="TOP_SMT","Retain top-side placement; inspect solder fillets and orientation where applicable"
        else:
            kind,process="MANUAL","Retain post-SMT installation; inspect hole fill, mechanical seating and access"
            if ref.startswith("J"):
                process+=". Check connector polarity/keying, voltage spacing and retention before evaluating SMT alternatives"
        if mpn in EXPOSED:
            source,note=EXPOSED[mpn]
            process=(note+". Use professional top-side reflow; inspect hidden joint coverage by X-ray or qualified "
                     "supplier inspection. Confirm aperture, voiding, thermal-via fill and rework method on final stackup")
        elif mpn in PARTS:
            source,process=PARTS[mpn]
        elif "Diode" in footprint:
            process="Retain SMT diode; inspect polarity and confirm reverse voltage, surge and thermal constraints on candidate lands"
        out.append({"ref":ref,"mpn":mpn,"footprint":footprint,"class":kind,"process":process,"source":source,
                    "front_numbered_paste_pads":front,"back_numbered_paste_pads":back,"front_stencil_apertures":apertures})
    counts=Counter(x["class"] for x in out)
    report={"engineering_state":"OPEN","release":"HOLD","buck_switching_qualification":"OPEN",
            "bom_sha256":hashlib.sha256(bom_path.read_bytes()).hexdigest(),
            "native_netlist_sha256":hashlib.sha256(native_path.read_bytes()).hexdigest(),
            "assembly_surface":"F.Cu and F.Paste; B.Cu remains available for qualified routing",
            "top_smt_placements":counts["TOP_SMT"],"manual_placements":counts["MANUAL"],"dnp":counts["DNP"],
            "unique_top_smt_mpns":len({r["mpn"] for r in out if r["class"]=="TOP_SMT"}),
            "numbered_front_paste_pads":sum(r["front_numbered_paste_pads"] for r in out),
            "front_stencil_apertures":sum(r["front_stencil_apertures"] for r in out),
            "quote_gaps":["Paid MOQ and one-board active allocation","Setup, stencil, feeder and handling",
                          "Hidden-joint inspection, rework and post-SMT manual labor","PCB stackup, area and freight"],
            "scenario_evidence":"evt_cost_issue7.json",
            "provisional_placement_board":"../eda/prelayout_issue7/PWR.kicad_pcb",
            "part_policy":"Retain existing parts for professional single-side SMT. Substitute only after electrical, thermal, inspection and insulation evidence is supported.",
            "manual_refs":[r["ref"] for r in out if r["class"]=="MANUAL"]}
    if any(r["back_numbered_paste_pads"] for r in out):
        raise ValueError("A populated PWR footprint has backside paste")
    return out,report


def write(output):
    output.mkdir(parents=True,exist_ok=True)
    rows,report=audit()
    with (output/"pwr_assembly_issue7.csv").open("w",newline="") as file:
        table=csv.DictWriter(file,fieldnames=list(rows[0]),lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    (output/"pwr_assembly_issue7.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,default=EVIDENCE)
    write(parser.parse_args().output_dir)
