import os, re, json, csv, sys
import xml.etree.ElementTree as ET

BOARDS = ["PWR", "CTRL", "DRV", "PANEL"]
TIME_PAT = re.compile(r'(CreationDate|G04 Created by KiCad)')

result = {"boards": {}}

def strip_time_lines(data: bytes):
    lines = data.splitlines(keepends=True)
    out = []
    for ln in lines:
        s = ln.decode("utf-8", "replace")
        if TIME_PAT.search(s):
            continue
        out.append(ln)
    return b"".join(out)

def parse_net_nodes(path):
    tree = ET.parse(path)
    root = tree.getroot()
    nets = {}
    # 每个 net name 下 node ref,pin 三元组集合
    for net in root.iter():
        tag = net.tag.split('}')[-1]
        if tag != "net":
            continue
        name = net.get("name")
        nodes = set()
        for node in net.iter():
            ntag = node.tag.split('}')[-1]
            if ntag == "node":
                ref = node.get("ref")
                pin = node.get("pin")
                pinfunction = node.get("pinfunction")
                nodes.add((ref, pin, pinfunction))
        nets.setdefault(name, set()).update(nodes)
    return nets

def parse_components(path):
    tree = ET.parse(path)
    root = tree.getroot()
    comps = {}
    for comp in root.iter():
        tag = comp.tag.split('}')[-1]
        if tag != "comp":
            continue
        ref = comp.get("ref")
        mpn = None
        for f in comp.iter():
            ftag = f.tag.split('}')[-1]
            if ftag == "field" and f.get("name") == "MPN":
                mpn = (f.text or "").strip()
                break
        comps[ref] = mpn
    return comps

for b in BOARDS:
    bres = {}
    g = os.path.join("golden", b)
    f = os.path.join("fresh", b)

    # 1. cpl.csv 逐字节
    cpl_g = os.path.join(g, "cpl.csv")
    cpl_f = os.path.join(f, "cpl.csv")
    if os.path.exists(cpl_g) and os.path.exists(cpl_f):
        with open(cpl_g, "rb") as fh: dg = fh.read()
        with open(cpl_f, "rb") as fh: df = fh.read()
        bres["cpl_csv"] = {"identical": dg == df, "golden_size": len(dg), "fresh_size": len(df)}
    else:
        bres["cpl_csv"] = {"identical": False, "error": "missing file",
                           "golden_exists": os.path.exists(cpl_g), "fresh_exists": os.path.exists(cpl_f)}

    # 2. gerber 目录 10 文件逐个仅剔除时间行后比较
    gd = os.path.join(g, "gerber")
    fd = os.path.join(f, "gerber")
    gerber_res = {"diffs": [], "matched": [], "files_golden": [], "files_fresh": []}
    if os.path.isdir(gd) and os.path.isdir(fd):
        gfiles = sorted(os.listdir(gd))
        ffiles = sorted(os.listdir(fd))
        gerber_res["files_golden"] = gfiles
        gerber_res["files_fresh"] = ffiles
        allnames = sorted(set(gfiles) | set(ffiles))
        for name in allnames:
            gp = os.path.join(gd, name)
            fp = os.path.join(fd, name)
            if not os.path.isfile(gp) or not os.path.isfile(fp):
                gerber_res["diffs"].append({"file": name, "reason": "missing",
                                            "golden_exists": os.path.isfile(gp),
                                            "fresh_exists": os.path.isfile(fp)})
                continue
            with open(gp, "rb") as fh: dg = fh.read()
            with open(fp, "rb") as fh: df = fh.read()
            sg = strip_time_lines(dg)
            sf = strip_time_lines(df)
            if sg == sf:
                gerber_res["matched"].append(name)
            else:
                gerber_res["diffs"].append({"file": name, "reason": "content_diff",
                                            "golden_size": len(dg), "fresh_size": len(df),
                                            "golden_filtered_size": len(sg),
                                            "fresh_filtered_size": len(sf)})
    else:
        gerber_res["error"] = "missing gerber dir"
    bres["gerber"] = gerber_res

    # 3. net.xml 比较每 net name 下 node ref,pin 三元组集合
    net_g = os.path.join(g, "net.xml")
    net_f = os.path.join(f, "net.xml")
    net_res = {}
    if os.path.exists(net_g) and os.path.exists(net_f):
        ng = parse_net_nodes(net_g)
        nf = parse_net_nodes(net_f)
        net_res["golden_net_count"] = len(ng)
        net_res["fresh_net_count"] = len(nf)
        net_res["identical"] = ng == nf
        names = sorted(set(ng) | set(nf))
        diffs = []
        for n in names:
            sg = ng.get(n, set())
            sf = nf.get(n, set())
            if sg != sf:
                diffs.append({"net": n,
                              "golden_only": sorted(list(x) for x in sg - sf),
                              "fresh_only": sorted(list(x) for x in sf - sg)})
        net_res["diff_nets"] = diffs
    else:
        net_res["error"] = "missing net.xml"
    bres["net_xml"] = net_res

    # 4. fresh net.xml components MPN 与 PMR-017/cad/{板}/BOM.csv 比对
    bom_path = os.path.join("PMR-017", "cad", b, "BOM.csv")
    cmp_res = {}
    if os.path.exists(net_f) and os.path.exists(bom_path):
        comps = parse_components(net_f)
        # 解析 BOM
        bom = {}
        bom_dup = []
        with open(bom_path, "r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            fieldnames = reader.fieldnames or []
            cmp_res["bom_fields"] = fieldnames
            # 字段 ref,mpn 大小写兼容
            ref_key = "ref" if "ref" in fieldnames else None
            mpn_key = "mpn" if "mpn" in fieldnames else None
            if ref_key is None:
                for fn in fieldnames:
                    if fn.lower() == "ref": ref_key = fn; break
            if mpn_key is None:
                for fn in fieldnames:
                    if fn.lower() == "mpn": mpn_key = fn; break
            if ref_key is None or mpn_key is None:
                cmp_res["error"] = "missing ref/mpn column"
            else:
                for row in reader:
                    r = (row.get(ref_key) or "").strip()
                    m = (row.get(mpn_key) or "").strip()
                    if r in bom:
                        bom_dup.append(r)
                    bom[r] = m
        if "error" not in cmp_res:
            match = 0
            diffs = []
            allrefs = set(comps) | set(bom)
            for r in sorted(allrefs):
                in_net = r in comps
                in_bom = r in bom
                nm = comps.get(r)
                bm = bom.get(r)
                if in_net and in_bom:
                    if (nm or "") == (bm or ""):
                        match += 1
                    else:
                        diffs.append({"ref": r, "net_mpn": nm, "bom_mpn": bm, "reason": "mpn_mismatch"})
                elif in_net:
                    diffs.append({"ref": r, "net_mpn": nm, "bom_mpn": None, "reason": "only_in_net"})
                else:
                    diffs.append({"ref": r, "net_mpn": None, "bom_mpn": bm, "reason": "only_in_bom"})
            cmp_res["matched_count"] = match
            cmp_res["diffs"] = diffs
            cmp_res["bom_duplicate_refs"] = sorted(set(bom_dup))
            cmp_res["net_component_count"] = len(comps)
            cmp_res["bom_row_count"] = len(bom)
            print(f"[{b}] net/MPN vs BOM matched: {match}, diffs: {len(diffs)}")
            for d in diffs:
                print(f"   DIFF {d}")
    else:
        cmp_res["error"] = "missing net.xml or BOM.csv"
        cmp_res["net_exists"] = os.path.exists(net_f)
        cmp_res["bom_exists"] = os.path.exists(bom_path)
        print(f"[{b}] BOM compare error: {cmp_res['error']}")
    bres["mpn_vs_bom"] = cmp_res

    result["boards"][b] = bres
    print(f"[{b}] cpl identical: {bres['cpl_csv'].get('identical')}; gerber diffs: {len(bres['gerber'].get('diffs', []))}; net identical: {bres['net_xml'].get('identical')}")

with open("comparison.json", "w", encoding="utf-8") as fh:
    json.dump(result, fh, ensure_ascii=False, indent=2)
print("Wrote comparison.json")
