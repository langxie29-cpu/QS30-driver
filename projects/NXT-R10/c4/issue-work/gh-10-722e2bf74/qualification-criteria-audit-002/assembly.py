#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""QCA002-r2-assembly : 50 目标位号的装配/工艺可行性矩阵生成器（草案，非放行文件）。

用途
----
按 77 对 + 12 对连接器扩展涉及的唯一 (pcb, ref) 集合（本输入集为 50 个），
逐个输出装配与工艺证据链：Columning 见下。结果写入当前工作目录
ASSEMBLY-PROCESS-MATRIX.csv。

输入根
------
QCA_ROOT 环境变量（默认 "."）。只读；不复制、不修改输入。

产出的性质
----------
* 新导出的装配/工艺矩阵，**不是下单 CPL，也不是可交付的装配图或采购清单**。
* 全部为「待复核草案」。Astra 已暂停；不得放行、推送、外发、投板、采购、上电、
  改 CAD。PARTIAL，BLOCKER_A OPEN，RC1_MANUFACTURING 与 EVT_RELEASE 均 HOLD。
* 只对手装件（manual / wire field）考虑手工焊接工艺；SMT 件不写手焊方案。

用法
----
    QCA_ROOT=projects/.../qualification-criteria-audit-002 python3 assembly.py
"""

import csv
import json
import math
import os
import sys
import xml.etree.ElementTree as ET
from collections import OrderedDict

ROOT = os.path.abspath(os.getenv("QCA_ROOT", "."))
INP = os.path.join(ROOT, "evidence", "inputs")
CLI = os.path.join(ROOT, "evidence", "cli")
CAD = os.path.join(ROOT, "cad")
OUT = os.path.join(".", "ASSEMBLY-PROCESS-MATRIX.csv")

COLUMNS = [
    "pcb", "ref", "manufacturer", "mpn", "footprint", "process", "side", "method",
    "recommended", "actual", "tolerance", "source", "qualification",
    # --- 追加的装配/工艺证据列（不改变上面 13 列语义）---
    "cluster", "pads", "tht_pads", "paste_pads", "terminal_zh", "lap_zh",
    "aperture_zh", "hand_zh", "tolerance_zh", "missing_zh", "note_zh",
]

# 少量已由本轮输入引用的外部资料线索，仅作索引，不作判定依据
CITATIONS = {
    "jst_vh": "JST VH 规格书 p4（jst-mfg.com VH.pdf）：孔 1.65+0.10/0、节距 3.96±0.05 不累积；本 CAD 实际钻孔 1.70 mm",
    "jlc_tht": "JLC 制程能力：通孔 +0.13/-0.08 mm、孔位 ±0.075 mm；异网 SMD 盘 0.15 mm；2 层 1 oz 线距 0.10 mm、线宽 ±20% —— 线宽公差不等同于盘位公差",
    "jlc_smt": "JLC SMT（jlc-smt.com/vtechnology）标准型：工艺边、Mark、SPI、AOI；未确认接单厂对贴片偏移/钢网开口的承诺",
    "st_to220": "ST DS12751 Rev1 p1-3、p10 表 8：TO-220 A b 最大 0.88、c 最大 0.70、e 2.40-2.70 mm；最大对角线需自行计算，锐角联合极值属保守包络，不等于必然装不上",
    "mmbta42_mfr": "MMBTA42 厂牌未锁定在 BOM；JLC 分销候选（partdetail 5321818）对应晶导候选，非已确认封装图纸",
    "screen_rule": "2.000 mm 为项目筛查阈值（DFM REVIEW / drv-dfm audit SCREEN_MM），不是 KiCad DRC 规则、不是器件额定值、也不是已认证绝缘限值",
    "no_rule": "本轮不写入新 CAD 规则；任何 ECR 均未批准",
}

REISSUE_NOTE = ("新导出的装配/工艺矩阵草案，用于复核（非下单 CPL）："
                "不是可交付装配文件、不是采购清单、不是放行依据。"
                "PARTIAL / BLOCKER_A OPEN / RC1_MANUFACTURING 与 EVT_RELEASE HOLD。")


def rpath(*parts):
    return os.path.join(*parts)


def read_csv(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def load_targets():
    """唯一 (pcb, ref) 集合 = 77 对中的 (PCB, Reference) + 连接器扩展中的 (pcb, connector)。"""
    seen = OrderedDict()
    for row in read_csv(rpath(INP, "all-77-pairs.csv")):
        seen.setdefault((row["PCB"].strip(), row["Reference"].strip()), "77-pairs")
    for row in read_csv(rpath(INP, "CONNECTOR-EXTENSION.csv")):
        seen.setdefault((row["pcb"].strip(), row["connector"].strip()), "connector-extension")
    return seen


def load_inputs():
    data = {"targets": load_targets()}
    data["r3"] = {}
    for row in read_csv(rpath(INP, "r3-assembly.csv")):
        data["r3"][(row["board"].strip(), row["ref"].strip())] = row
    data["geometry"] = json.load(open(rpath(ROOT, "evidence", "geometry.json"), encoding="utf-8"))
    boards = sorted(data["geometry"].keys())
    data["bom"], data["pos"], data["xml"] = {}, {}, {}
    for b in boards:
        p = rpath(CAD, b, "BOM.csv")
        data["bom"][b] = {}
        if os.path.exists(p):
            data["bom"][b] = {r["ref"].strip(): r for r in read_csv(p)}
        q = rpath(CLI, b + "-pos.csv")
        data["pos"][b] = {}
        if os.path.exists(q):
            data["pos"][b] = {r["Ref"].strip(): r for r in read_csv(q)}
        x = rpath(CLI, b + ".xml")
        data["xml"][b] = {}
        if os.path.exists(x):
            tree = ET.parse(x)
            for comp in tree.getroot().iter("comp"):
                ref = (comp.get("ref") or "").strip()
                fp = None
                el = comp.find("footprint")
                if el is not None and el.text:
                    fp = el.text.strip()
                mpn = None
                for fld in comp.iter("field"):
                    if (fld.get("name") or "").upper() == "MPN":
                        mpn = (fld.text or "").strip()
                        break
                data["xml"][b][ref] = {"footprint": fp, "mpn": mpn}
    data["measurement"] = {}
    for row in read_csv(rpath(INP, "measurement.csv")):
        data["measurement"].setdefault((row["pcb"].strip(), row["ref"].strip()), []).append(row)
    return data


def pad_box(p):
    cx, cy = p["xy"]
    w, h = p["wh"]
    return (cx - w / 2.0, cy - h / 2.0, cx + w / 2.0, cy + h / 2.0)


def min_edge_gap(pads):
    """两焊盘外框之间最小边缘距（mm），连同对应焊盘号。"""
    best, pair = float("inf"), None
    boxes = [(p["num"], pad_box(p)) for p in pads]
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            (na, a), (nb, b) = boxes[i], boxes[j]
            dx = max(a[0] - b[2], b[0] - a[2], 0.0)
            dy = max(a[1] - b[3], b[1] - a[3], 0.0)
            d = math.hypot(dx, dy)
            if d < best:
                best, pair = d, (na, nb)
    return best, pair


def have(v):
    return v is not None and str(v).strip() != ""


def fmt_d(d, nd=2):
    return ("%." + str(nd) + "f") % d if d is not None and d != float("inf") else ""


def build_row(pcb, ref, data):
    geo = data["geometry"][pcb]["fp"][ref]
    r3 = data["r3"].get((pcb, ref), {})
    bom = data["bom"].get(pcb, {}).get(ref, {})
    xc = data["xml"].get(pcb, {}).get(ref, {})
    po = data["pos"].get(pcb, {}).get(ref)
    pads = geo["pads"]
    tht = [p for p in pads if p["drill"] > 0]
    smd = [p for p in pads if p["drill"] <= 0]
    paste_pads = [p for p in pads if p.get("paste")]
    fp_full = geo["id"]
    fp_short = fp_full.split(":")[-1]
    side = "top" if geo["side"].startswith("F") else "bottom"

    # ---- 来源交叉核对：3 处声明（geometry / BOM.csv / xml） ----
    src = []
    src.append("evidence/geometry.json:fp[%s]%s" % (pcb, ref))
    src.append("cad/%s/BOM.csv" % pcb if bom else "cad/%s/BOM.csv(无行)" % pcb)
    src.append("evidence/cli/%s.xml" % pcb if xc else "evidence/cli/%s.xml(无 comp)" % pcb)
    src.append("evidence/inputs/r3-assembly.csv board=%s ref=%s" % (pcb, ref))
    if po:
        src.append("evidence/cli/%s-pos.csv" % pcb)
    if data["measurement"].get((pcb, ref)):
        src.append("evidence/inputs/measurement.csv")
    src.append("evidence/inputs/all-77-pairs.csv / CONNECTOR-EXTENSION.csv")

    # ---- 一致性核对结果写进"缺口"列，不改输入 ----
    cross = []
    if bom and bom.get("footprint", "") .split(":")[-1] != fp_short:
        cross.append("BOM.csv footprint(%s) != geometry(%s)" % (bom["footprint"], fp_full))
    if xc.get("footprint", "") and xc["footprint"].split(":")[-1] != fp_short:
        cross.append("xml footprint(%s) != geometry(%s)" % (xc["footprint"], fp_full))
    mpn_vals = [v for v in [bom.get("mpn"), r3.get("mpn"), xc.get("mpn")] if have(v)]
    if len(set(v.strip() for v in mpn_vals)) > 1:
        cross.append("MPN 三处不一致: %s" % "/".join(sorted(set(v.strip() for v in mpn_vals))))
    if po is None:
        cross.append("pos CSV 无此行（通孔件未列入顶层贴装坐标）")
    else:
        try:
            if abs(float(po["PosX"]) - geo["pos"][0]) > 0.005 or abs(float(po["PosY"]) + geo["pos"][1]) > 0.005:
                cross.append("pos CSV 坐标与 geometry 不一致")
        except Exception:
            cross.append("pos CSV 字段不可解析")
        if po.get("Side") != side:
            cross.append("pos Side(%s) != geometry side(%s)" % (po.get("Side"), side))

    mpn = bom.get("mpn") or xc.get("mpn") or r3.get("mpn") or ""
    # 制造商：输入集内没有厂牌字段；只在有明确线索时写出候选并标注"未锁厂"
    manufacturer = "未锁定（BOM 无厂牌字段）"
    if mpn == "MMBTA42":
        manufacturer = "未锁厂（BOM 仅 MMBTA42 通用型；分销候选晶导，见 MMBTA42_MANUFACTURER_FOOTPRINT_AUDIT.md）"

    process = (r3.get("process") or "").strip()
    is_hand = process.lower().startswith("manual")
    gap, gpair = min_edge_gap(pads) if len(pads) > 1 else (float("inf"), None)

    # ---- 聚类（几何 / 工艺） ----
    if geo["id"].endswith("Jingdao_MMBTA42_nominal"):
        cluster = "C-TO92-SOT23-NOMINAL-3PAD-SMT"
    elif "JST_VH_B4P" in geo["id"]:
        cluster = "C-THT-4P-3.96MM-CONNECTOR"
    elif "TO-220" in geo["id"]:
        cluster = "C-THT-TO220-3P-POWER"
    elif "CP_Radial" in geo["id"]:
        cluster = "C-THT-RADIAL-ELEC-3.50MM"
    elif "C_1206" in geo["id"]:
        cluster = "C-SMT-1206-CHIP-CAP"
    elif "R_1206" in geo["id"]:
        cluster = "C-SMT-1206-CHIP-RES"
    else:
        cluster = "C-其他"

    # ---- 端头 / 搭接 / 锡膏开口 / 手装 / 公差 ----
    if cluster == "C-TO92-SOT23-NOMINAL-3PAD-SMT":
        terminal = ("3 pad × 0.9×0.8 mm 矩形，无钻孔；引脚中心 2.00 mm（1-2 纵向 1.90 mm），"
                    "最小盘外框距 %.2f mm（pad %s）；无手装/无通孔" % (gap, "%s-%s" % gpair))
        lap = "SMT 靠锡膏搭接，无孔壁填充；焊后搭接面积无 SPICE/工艺证据"
        aperture = "3/3 pad 定义 paste（paste=1，margin 0），开口=盘 0.9×0.8 mm；钢网厚度、开口缩比、"
        aperture += "面积比与下锡量未定（jlc-smt 标准型 SPI/AOI 已说明，未确认贴偏与钢网承诺）"
        hand = "不适用（SMT 件；只对手装件考虑手焊，此处不得给手焊方案）"
        tol = ("名义盘距 2.00/1.90 mm，最小盘外框距 %.2f mm 低于 2.000 mm 项目筛查阈值；"
               "0.9×0.8 mm 盘 + 无公差余量的 nominal 封装（Issue7:Jingdao_MMBTA42_nominal，"
               "descr: 'Jingdao 2020.12 p.3 nominal metric copper'）" % gap)
        missing = ("厂牌封装图纸未持有（MMBTA42 未锁厂）；没有引脚宽度/共面/±公差、贴片偏移与旋转、"
                   "焊膏体积、立碑/移位、焊后间隙与清洗残留证据；2.000 mm 只是项目筛查阈值")
    elif cluster == "C-THT-4P-3.96MM-CONNECTOR":
        terminal = ("4 pin 通孔，盘 2.7×2.7 mm，钻孔 %.2f mm（实际），引脚中心间距 %.2f mm；"
                    "最小盘外框距 %.2f mm（pad %s）" %
                    (tht[0]["drill"], 3.96, gap, "%s-%s" % gpair))
        lap = ("通孔焊：孔壁+双面盘（layers FB）波峰/手工填充，搭接由孔填充与焊角决定；"
               "孔填充率、透锡角未测")
        aperture = "无锡膏开口（paste=0，全部 paste pad 关闭）；通孔件不走钢网—与 hand 分类一致"
        hand = ("手装件（r3 process='manual / wire field'）：只考虑手焊——单件点焊/局部加热，"
                "需孔填充、机械就位、可触及性与二次装配空间确认；不得给回流方案")
        tol = ("孔 1.65+0.10/0 vs CAD 实际 %.2f mm（+0.05）；节距 3.96±0.05 不累积；"
               "制程孔 +0.13/-0.08、孔位 ±0.075（非盘位公差）；连接器引脚公差与保持力未取值" % tht[0]["drill"])
        missing = ("JST VH 图纸已引（p4），但引脚±公差/保持力/插拔循环未取证；"
                   "手焊工艺、助焊剂、孔填充与巡检要求未定；机械/可触及边界未定")
    elif cluster == "C-THT-TO220-3P-POWER":
        terminal = ("3 pin TO-220，盘 9×? 通孔（见 pads），钻孔 %.2f mm；"
                    "最小盘外框距 %.2f mm（pad %s）。ST DS12751 Rev1 p10 表8：A b≤0.88、c≤0.70、"
                    "e 2.40-2.70 mm；最大对角线需算，锐角联合极值属保守包络不等于装不上" %
                    (tht[0]["drill"], gap, "%s-%s" % gpair))
        lap = ("TO-220 引脚需成形（旧 R2 明确保留回流后手装；旧错列 3.537 mm 只对 2 mm 节距，"
               "+Y 会碰 D4.2）——当前 CAD 未改，成形指令未批准")
        aperture = "无锡膏开口（paste=0）；不在回流焊盘列表中"
        hand = ("手装件（r3 process='manual / wire field'）：只考虑手焊——通孔插装+手焊/局部加热；"
                "旧 R2 保留回流后手装，需就位、成形、散热与可触及性确认")
        tol = ("e 2.40-2.70 与 CAD 焊盘列间距需逐脚复核；d 脚径 0.88/0.70 与孔 %.2f mm 的余量、"
               "成形后共面与歪斜无公差证据；总误差 0.40 是旧 C2 成型 TO92 外推值，"
               "不是当前回流正常容差" % tht[0]["drill"])
        missing = ("成形/插装公差、孔盘配合与散热器/绝缘垫片装配证据缺失；"
                   "RθJC 2.78 / JA 62.5、Qg 典型 14nC 属器件数据，非装配公差；"
                   "分销页标 Obsolete，非 PCN")
    elif cluster == "C-THT-RADIAL-ELEC-3.50MM":
        terminal = ("2 pin 径向铝电解，盘 1.6×1.6 mm，钻孔 %.2f mm，引脚中心 3.50 mm；"
                    "最小盘外框距 %.2f mm" % (tht[0]["drill"], gap))
        lap = "通孔焊，孔壁+双面盘（layers FB）；焊角与孔填充未测"
        aperture = "无锡膏开口（paste=0）"
        hand = ("手装件（r3 process='manual / wire field'）：只考虑手焊——极性、就位高度、"
                "外壳直径 8 mm 与周边干涉需确认")
        tol = "孔径与引脚直径（未取证）、节距 3.50 mm 与外壳 8.0 mm 直径的占位余量缺证据"
        missing = "极性防错、器件引脚公差、极性丝印/装配方向与壳体净空证据缺失"
    elif cluster == "C-SMT-1206-CHIP-CAP":
        terminal = ("2 pad 1206（盘 1.15×1.8 mm），无钻孔，盘内边距 %.2f mm" % gap)
        lap = "SMT 锡膏搭接；1206 端头焊后弯月面/搭接面积未取证"
        aperture = "2/2 pad 定义 paste（paste=1，margin 0，圆角 r=0.25）；开口缩比/面积比/厚度未定"
        hand = "不适用（SMT 件）"
        tol = ("盘外框距 %.2f mm 与测量.csv 的 1.8→2.2 试验记录属试验行（HOLD），"
               "精确贴装公差未证（4 种 R 及 C33 精确贴装未证）" % gap)
        missing = "器件端头尺寸公差、贴片偏移/旋转、焊膏体积与弯月面证据缺失；2.000 mm 筛查仅代理"
    elif cluster == "C-SMT-1206-CHIP-RES":
        meas = data["measurement"].get((pcb, ref), [])
        m = meas[0] if meas else {}
        terminal = ("2 pad 1206（盘 1.0×1.45 mm 级，见 pads），无钻孔，盘内边距 %.2f mm" % gap)
        lap = "SMT 锡膏搭接；13 颗 R 试验盘 1.8→2.2 mm 最小外距 2.06 mm 未合并（HOLD）"
        aperture = "2/2 pad 定义 paste（paste=1，margin 0）；开口缩比/面积比/厚度未定"
        hand = "不适用（SMT 件）"
        tol = ("测量.csv: original %s mm → trial %s mm，min_external_pad %s mm，state=%s；"
               "试验盘为几何研究，未合并进 CAD 规则" %
               (m.get("original_mm", "?"), m.get("trial_mm", "?"),
                m.get("min_external_pad_mm", "?"), m.get("state", "?")))
        missing = ("精确贴装公差未证（4 种 R 及 C33 精确贴装未证）；试验盘 1.8→2.2 mm 未合并；"
                   "阻值端头公差与贴片偏移/旋转/焊膏体积证据缺失")
    else:
        terminal = "pads %d（tht %d），最小盘外框距 %s mm" % (len(pads), len(tht), fmt_d(gap))
        lap = "未分类，未见搭接证据"
        aperture = "paste pad %d 个，开口参数未定" % len(paste_pads)
        hand = "手装件（按 r3 process 分类）" if is_hand else "不适用（SMT 件）"
        tol = "无公差证据"
        missing = "未分类，证据链未建立"

    # ---- 方法 / 建议 / 实际 / 资格 ----
    if is_hand:
        method = "THT 手焊（仅手装件）"
        recommended = "保留手装：回流后局部手焊/点焊，需孔填充、就位与可触及性确认（HOLD 草案）"
        actual = ("在当前装配包中为手装、无贴装坐标行（pos CSV 无此项）；"
                  "未提供孔填充率/手焊工艺记录")
        qualification = ("PARTIAL / HOLD：装配可行但未被证明——PARTIAL，BLOCKER_A OPEN，"
                         "RC1_MANUFACTURING 与 EVT_RELEASE 均 HOLD；全部为待复核草案，不得放行")
    else:
        method = "SMT 回流（正面钢网锡膏）"
        recommended = "保留正面 SMT；不得改为手焊（只对手装件考虑手焊）——资格未证明前 HOLD"
        actual = ("pos CSV 有顶层坐标（%s, %s, rot %s）与 Side=%s；paste pad %d 个，"
                  "盘内边距 %.2f mm；精确贴装与焊膏参数无证据" %
                  (po.get("PosX") if po else "?", po.get("PosY") if po else "?",
                   po.get("Rot") if po else "?", po.get("Side") if po else "?", len(paste_pads), gap))
        qualification = ("PARTIAL / HOLD：贴装几何已核对，但贴装公差、焊膏体积与 2.000 mm 筛查阈值"
                         "未被证明扣除了手焊公差；PARTIAL，BLOCKER_A OPEN，HOLD")

    note_bits = []
    if cluster == "C-TO92-SOT23-NOMINAL-3PAD-SMT":
        note_bits.append("Q2 两行原返工因旧筛查；现有真实装配风险需独立评定（不得引用旧返工结论）")
        note_bits.append("无已证违反正式绝缘值不等于安全")
    if cross:
        note_bits.append("交叉核对：" + "；".join(cross))
    note_bits.append(REISSUE_NOTE)

    return OrderedDict([
        ("pcb", pcb), ("ref", ref), ("manufacturer", manufacturer), ("mpn", mpn),
        ("footprint", fp_full), ("process", process or "未标注"), ("side", side),
        ("method", method), ("recommended", recommended), ("actual", actual),
        ("tolerance", tol), ("source", " | ".join(src)), ("qualification", qualification),
        ("cluster", cluster), ("pads", len(pads)), ("tht_pads", len(tht)),
        ("paste_pads", len(paste_pads)), ("terminal_zh", terminal), ("lap_zh", lap),
        ("aperture_zh", aperture), ("hand_zh", hand), ("tolerance_zh", tol),
        ("missing_zh", missing + ("；" + "；".join(cross) if cross else "")),
        ("note_zh", "；".join(note_bits)),
    ])


def main():
    data = load_inputs()
    rows = [build_row(pcb, ref, data) for pcb, ref in data["targets"].keys()]
    with open(OUT, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, extrasaction="raise")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    uniq = len({(r["pcb"], r["ref"]) for r in rows})
    sys.stderr.write("rows=%d unique=%d targets=%d -> %s\n" %
                     (len(rows), uniq, len(data["targets"]), OUT))
    if uniq != len(rows) or uniq != len(data["targets"]):
        raise SystemExit("duplicate or missing target rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
