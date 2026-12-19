#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
QCA002-r2-spacing / Astra NXT-R10 资格判据复核（草案，全部待复核）

独立复算第 2 版间距/电压应力矩阵与全板筛查。
- 输入根: Path(os.getenv("QCA_ROOT", "."))  ->  只读
- 输出:   当前工作目录 (cwd=/work)
      CLEARANCE-MATRIX-V2.csv
      VOLTAGE-STRESS-MATRIX.csv
      scan.csv

纪律：
* 只按网名/几何做工程初筛，不签发任何正式绝缘毫米值。
* 真实空气距离与表面(爬电)路径未知：只给名义板面(裸铜平面)估计。
* 浮置单段不分压：浮置铜(空脚焊盘/孤岛)整段按可被充到最高可用电位处理。
* 无已证违反正式绝缘值 != 安全。
* 所有绝缘/电气/封装/装配资格一律 HOLD，EVT 一律 EVT_PENDING。
"""
import csv
import json
import math
import os
from pathlib import Path

INP = Path(os.getenv("QCA_ROOT", ".")) / "evidence" / "inputs"
GEO = Path(os.getenv("QCA_ROOT", ".")) / "evidence" / "geometry.json"
OUT = Path.cwd()

# ---- 工程判据（草案常量，非标准签发值）----------------------------------
SCREEN_MM = 2.00          # 全板异网高压初筛（历史冻结值）
BOOST_SW_SCREEN_MM = 3.20  # BOOST_SW 重复尖峰路径历史规划预警
TOL_MM = 0.10             # JLC 双层 1oz 线距/焊盘差量级总侵入敏感度代理
EPS = 1e-6

# ---- 与电压域/应力相关的网名分类 ----------------------------------------
HV_NAMED = ("/HV", "/HV1", "/HV2", "/HV3", "/HV_BUS", "/BOOST_SW", "/K1_", "/K2_",
            "/K3_", "/B1_", "/B2_", "/B3_", "/A1")
LOW_NAMED = ("/GND", "/PWR_3V3", "/DRV_3V3", "/DRV_5V_ISO", "/3V3", "/5V", "/AGND",
             "/GNDA", "/PWR_5V", "/VCC", "/VDD", "/BIT", "/CLK", "/DATA", "/OE_",
             "/B2_", "/B3_", "/B1_4", "/BOOST_FB", "/OV_SENSE", "/ARMED", "/CTRL")


def net_class(net: str) -> str:
    """网名 -> 电压域类。只做文字分类，不代表已证应力。"""
    n = (net or "").strip()
    if n.startswith("unconnected-") or n.startswith("unconnected") or n == "":
        return "FLOAT"
    if n in ("NC", "N/C", "NOCONNECT", "<NC>"):
        return "FLOAT"
    if n.startswith("/BOOST_SW"):
        return "HV_SWITCH"
    if n.startswith("/HV") or n.startswith("/K1_") or n.startswith("/K2_") \
            or n.startswith("/K3_") or n.startswith("/B1_") or n.startswith("/A1") \
            or n.startswith("/B2_") or n.startswith("/B3_"):
        return "HV"
    if n.startswith("/GND") or "3V3" in n or n.startswith("/5V") or "5V" in n \
            or n.startswith("/VCC") or n.startswith("/VDD") or n.startswith("/AGND"):
        return "LV_OR_REF"
    return "SIGNAL_OR_CTRL"


def net_rank(c: str) -> int:
    return {"HV_SWITCH": 3, "FLOAT": 2, "HV": 2, "SIGNAL_OR_CTRL": 1,
            "LV_OR_REF": 0}.get(c, 0)


PLACEHOLDER = None

# =========================================================================
# 几何：内缩矩形 + 圆半径公式（独立重算，不引用旧矩阵数值）
# =========================================================================
def prim_bbox(x, y, hw, hh, r):
    """焊盘/铜图元外框（含圆半径）。hx,hy 为内缩半宽/半高，r 为圆角半径。"""
    return (x - hw - r, y - hh - r, x + hw + r, y + hh + r)


def seg_dist_bbox(x1, y1, x2, y2, bb):
    """线段到轴对齐矩形的最近距离（0 = 相交/接触）。"""
    bx0, by0, bx1, by1 = bb
    # 采样解析：线段-矩形距离 = 分解到 x / y 两轴
    dx = _seg_axis_gap(x1, x2, bx0, bx1)
    dy = _seg_axis_gap(y1, y2, by0, by1)
    if dx == 0.0 and dy == 0.0:
        # 需区分“轴向投影重叠但不交”与“真相交”：用线段-矩形精确判定
        return 0.0 if _seg_hits_rect(x1, y1, x2, y2, bx0, by0, bx1, by1) else \
            math.hypot(_proj_gap_1d(min(x1, x2), max(x1, x2), bx0, bx1),
                       _proj_gap_1d(min(y1, y2), max(y1, y2), by0, by1))
    return math.hypot(dx, dy)


def _proj_gap_1d(a0, a1, b0, b1):
    return max(0.0, b0 - a1, a0 - b1)


def _seg_axis_gap(a0, a1, b0, b1):
    return _proj_gap_1d(min(a0, a1), max(a0, a1), b0, b1)


def _seg_hits_rect(x1, y1, x2, y2, bx0, by0, bx1, by1):
    """Liang-Barsky 线段-矩形相交（含边界）。"""
    dx, dy = x2 - x1, y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1 - bx0), (dx, bx1 - x1), (-dy, y1 - by0), (dy, by1 - y1)):
        if abs(p) < 1e-15:
            if q < 0:
                return False
            continue
        t = q / p
        if p < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return False
    return True


def bbox_gap(a, b):
    dx = max(0.0, b[0] - a[2], a[0] - b[2])
    dy = max(0.0, b[1] - a[3], a[1] - b[3])
    return math.hypot(dx, dy)


def pad_gap(pa, pb):
    """两个铜图元(内缩矩形+圆半径)之间的名义净距 mm。

    pad/via: 中心±(内缩半宽/半高) 的矩形，再加各自的圆半径 r（= 外框直边距离）。
    line: 线段 xx yy xx yy + 线宽半径 r。
    混合/线段-线段: 仅作保守外包初筛（偏小=保守），已在 distance_model 中标明。
    """
    ta, tb = pa["kind"], pb["kind"]
    if ta in ("pad", "via") and tb in ("pad", "via"):
        return max(0.0, bbox_gap(prim_bbox(pa["g"][0], pa["g"][1], pa["g"][2], pa["g"][3], pa["r"]), prim_bbox(pb["g"][0], pb["g"][1], pb["g"][2], pb["g"][3], pb["r"])))
    if ta == "line" and tb == "line":
        return max(0.0, min(_segseg_gap(pa["g"], pb["g"])) - pa["r"] - pb["r"])
    ln, pd = (pa, pb) if ta == "line" else (pb, pa)
    bb = prim_bbox(pd["g"][0], pd["g"][1], pd["g"][2], pd["g"][3], pd["r"])
    d = seg_dist_bbox(ln["g"][0], ln["g"][1], ln["g"][2], ln["g"][3], bb)
    return max(0.0, d - ln["r"])


def _segseg_gap(g1, g2):
    """两线段最近距离的下界近似（保守）：端点-线段最近距离的最小值。"""
    x1, y1, x2, y2 = g1
    a1, b1, a2, b2 = g2
    vals = [
        _pt_seg(x1, y1, a1, b1, a2, b2), _pt_seg(x2, y2, a1, b1, a2, b2),
        _pt_seg(a1, b1, x1, y1, x2, y2), _pt_seg(a2, b2, x1, y1, x2, y2),
    ]
    if _seg_hits_rect(x1, y1, x2, y2, min(a1, a2) - 1e-9, min(b1, b2) - 1e-9,
                      max(a1, a2) + 1e-9, max(b1, b2) + 1e-9):
        vals.append(0.0)
    return vals


def _pt_seg(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy
    if L2 < 1e-18:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


# =========================================================================
# 读取输入（只读）
# =========================================================================
def rd(name):
    with open(INP / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_geometry():
    with open(GEO, encoding="utf-8") as f:
        return json.load(f)


def copper_prims(board_geo):
    """copper[] -> 图元列表 {id,net,layers,kind,g,r,bbox}"""
    out = []
    for row in board_geo["copper"]:
        cid, net, layers, kind, g, r = row[0], row[1], row[2], row[3], row[4], row[5]
        p = {"id": cid, "net": net, "layers": layers, "kind": kind,
             "g": g, "r": float(r)}
        if kind == "line":
            p["bbox"] = (min(g[0], g[2]) - r, min(g[1], g[3]) - r,
                         max(g[0], g[2]) + r, max(g[1], g[3]) + r)
        else:
            p["bbox"] = prim_bbox(g[0], g[1], g[2], g[3], r)
        p["center"] = (g[0], g[1])
        out.append(p)
    return out


def pad_index(prims):
    return {p["id"]: p for p in prims if p["kind"] in ("pad", "via")}


# =========================================================================
# 主键：旧 77 行 CLEARANCE-MATRIX.csv + CONNECTOR-EXTENSION.csv 12 行 = 89
# =========================================================================
def build_instances():
    cm = rd("CLEARANCE-MATRIX.csv")
    ce = rd("CONNECTOR-EXTENSION.csv")
    vm = {r["id"]: r for r in rd("VOLTAGE-DOMAIN-MATRIX.csv")}
    inst = []
    for r in cm:
        inst.append({
            "id": r["id"], "pcb": r["pcb"], "ref": r["ref"],
            "pin_a": r["pin_a"], "pin_b": r["pin_b"],
            "net_a": r["net_a"], "net_b": r["net_b"],
            "origin": "CLEARANCE-MATRIX.csv(77)",
            "legacy": r,
            "vm": vm.get(r["id"], {}),
            "legacy_edge_mm": r.get("edge_nominal_mm", ""),
        })
    for i, r in enumerate(ce, start=1):
        iid = "CE-%02d-%s-%s-%s" % (i, r["pcb"], r["connector"],
                                    r["pin1"].split(".")[-1] + "-" + r["pin2"].split(".")[-1])
        inst.append({
            "id": iid, "pcb": r["pcb"], "ref": r["connector"],
            "pin_a": r["pin1"], "pin_b": r["pin2"],
            "net_a": r["net1"], "net_b": r["net2"],
            "origin": "CONNECTOR-EXTENSION.csv(12)",
            "legacy": r,
            "vm": {},
            "legacy_edge_mm": r.get("gap_mm", ""),
        })
    return inst


# =========================================================================
# CLEARANCE-MATRIX-V2.csv
# =========================================================================
CL_COLS = ["id", "pcb", "ref", "pin_a", "pin_b", "net_a", "net_b",
           "origin", "net_a_class", "net_b_class",
           "geometry_model", "edge_nominal_mm", "legacy_edge_mm", "delta_vs_legacy_mm",
           "copper_mm", "air_mm", "creepage_mm",
           "terminal", "solder", "tolerance",
           "normal", "fault", "source",
           "screen_mm", "shortfall_mm", "screen_state",
           "ELECTRICAL_QUALIFICATION", "FOOTPRINT_QUALIFICATION",
           "ASSEMBLY_QUALIFICATION", "EVT_VALIDATION",
           "decision", "action", "confidence", "notes"]

GEOM_MODEL = ("内缩矩形+圆半径: 焊盘=中心±(内缩半宽/半高)+r, "
              "间距=max(0,|dx|-hwA-hwB) 与 max(0,|dy|-hhA-hhB) 的斜边")


def edge_gap_mm(pa, pb):
    """按内缩矩形+圆半径公式重算的焊盘(或铜图元)边到边净距。"""
    return pad_gap(pa, pb)


def build_clearance(inst, geo, prims_by_board, padidx_by_board):
    rows = []
    for it in inst:
        b = it["pcb"]
        pa = padidx_by_board[b].get(it["pin_a"])
        pb = padidx_by_board[b].get(it["pin_b"])
        if pa is None or pb is None:
            edge = ""
            miss = "几何缺失: 未在 geometry.json 铜图元中找到 %s/%s" % (it["pin_a"], it["pin_b"])
        else:
            edge = round(edge_gap_mm(pa, pb), 6)
            miss = ""
        leg = it["legacy_edge_mm"]
        try:
            delta = round(float(edge) - float(leg), 6) if edge != "" and leg != "" else ""
        except Exception:
            delta = ""
        ca, cb = net_class(it["net_a"]), net_class(it["net_b"])
        floating = "FLOAT" in (ca, cb)
        shortfall = round(SCREEN_MM - float(edge), 6) if edge != "" else ""
        state = ("HOLD(BELOW_SCREEN)" if edge != "" and float(edge) < SCREEN_MM - EPS
                 else ("HOLD" if edge != "" else "HOLD(NO_GEOMETRY)"))
        notes = []
        if miss:
            notes.append(miss)
        if floating:
            notes.append("浮置铜: 单段不分压, 整段按可充到最高可用电位处理")
        if it["origin"].startswith("CONNECTOR"):
            notes.append("JST VH 3.96mm 节距; 实际孔径1.70 vs 标称1.65(+0.10/0) 未复核")
        notes.append("名义板面(裸铜平面)估计=copper_mm; 真实空气/表面路径未知")
        rows.append({
            "id": it["id"], "pcb": it["pcb"], "ref": it["ref"],
            "pin_a": it["pin_a"], "pin_b": it["pin_b"],
            "net_a": it["net_a"], "net_b": it["net_b"],
            "origin": it["origin"],
            "net_a_class": ca, "net_b_class": cb,
            "geometry_model": GEOM_MODEL,
            "edge_nominal_mm": edge if edge != "" else "",
            "legacy_edge_mm": leg,
            "delta_vs_legacy_mm": delta,
            "copper_mm": edge if edge != "" else "",
            "air_mm": ("未知: 真实空气间隙需实测装配后(含弯脚/端子/焊料), 名义板面代理=copper_mm"
                       if edge != "" else "未知"),
            "creepage_mm": "未知: 真实表面路径含阻焊/板面/壳面, 须实测",
            "terminal": ("端子(引脚/弯脚/线缆)空气间隙未测; 需按 TO-220/JST 实际装配复核"
                         if not floating else
                         "端子/浮置金属在污染与凝露下电位未定"),
            "solder": "焊料(锡角/束腰/桥连)窗口未知; 旧矩阵未扣手焊公差",
            "tolerance": "总公差未被证明; 代理 +0.10mm 侵入敏感度: %s" % (
                "" if edge == "" else round(float(edge) - TOL_MM, 6)),
            "normal": it["vm"].get("normal_static_screen_V", "") or (
                it["legacy"].get("normal_static_screen_V", "")),
            "fault": it["vm"].get("fault", "") or it["legacy"].get("fault", ""),
            "source": "evidence/geometry.json + CLEARANCE-MATRIX.csv + CONNECTOR-EXTENSION.csv",
            "screen_mm": SCREEN_MM,
            "shortfall_mm": shortfall,
            "screen_state": state,
            "ELECTRICAL_QUALIFICATION": "HOLD",
            "FOOTPRINT_QUALIFICATION": "HOLD",
            "ASSEMBLY_QUALIFICATION": "HOLD",
            "EVT_VALIDATION": "EVT_PENDING",
            "decision": "HOLD",
            "action": ("保留 2.00mm 初筛; 待补: 应用标准与版本、PD/CTI/海拔/涂覆、"
                       "实际装配空气与爬电路径、器件额定与热故障证据"),
            "confidence": "几何高/静态条件模型中/动态与绝缘低",
            "notes": "; ".join(notes),
        })
    return rows


# =========================================================================
# VOLTAGE-STRESS-MATRIX.csv
# =========================================================================
VS_COLS = ["id", "pcb", "ref", "pin_a", "pin_b", "net_a", "net_b",
           "nominal_model_V", "normal_static_screen_V", "bus_static_high_V",
           "FB_OVP_high_equiv_V", "abs_max_V_shape",
           "normal_voltage_formula", "normal_voltage_source",
           "model", "startup", "shutdown",
           "fault", "fault_short_V", "short_mW",
           "transient", "transient_peak_V",
           "other_short_at195_V",
           "B_csv_normal_V", "B_csv_short_V", "B_csv_short_mW",
           "evidence_gap",
           "ELECTRICAL_QUALIFICATION", "FOOTPRINT_QUALIFICATION",
           "ASSEMBLY_QUALIFICATION", "EVT_VALIDATION",
           "decision", "action"]

NORMAL_FORMULA = ("静/动态条件模型: V_diff = |V_nodeA - V_nodeB|; "
                  "173.8V 名义母线角点, 175.887V 静态高角, 198.753V FB_OVP 等效；"
                  "均非硬上限, 未覆盖启动/掉电/故障")
SOURCE_TXT = ("VOLTAGE-DOMAIN-MATRIX.csv(标称/静态筛查/FB_OVP等效) + "
              "B.csv(正常/短接电压与 mW) + CLEARANCE-RULE-BASIS.md 计算边界; "
              "TI U12.10 R19=220k 85-115kHz(未证实际驱动); "
              "R26=0.091Ω CS 门槛93-107mV 仅理想代理; U10 TLV3011B")


def fnum(s):
    try:
        return float(s)
    except Exception:
        return None


def build_voltage(inst, b_by_ref):
    rows = []
    for it in inst:
        vm = it["vm"] or {}
        br = b_by_ref.get(it["ref"], {})
        nom = vm.get("nominal_model_V", "") or it["legacy"].get("nominal_model_V", "")
        nscr = vm.get("normal_static_screen_V", "") or it["legacy"].get("normal_static_screen_V", "")
        bus = vm.get("bus_static_high_V", "")
        ovp = vm.get("FB_OVP_high_equiv_V", "")
        vals = [fnum(x) for x in (nom, nscr, ovp)]
        vals = [v for v in vals if v is not None]
        shape = max(vals) if vals else ""
        gaps = ["启动过冲/掉电时序未定", "瞬态峰值与重复率未定", "未做波形/探头实测",
                "未取得适用标准现行版本全文(产品归属未定)"]
        if it["net_a"].startswith("unconnected") or it["net_b"].startswith("unconnected"):
            gaps.append("浮置空脚: 单段不分压, 污染下电位未定")
        if fnum(vm.get("other_short_at195_V", "")) is not None:
            gaps.append("195V 条件全压/短路再分配仅模型, 失供/半导通/CB注入无上界证明")
        rows.append({
            "id": it["id"], "pcb": it["pcb"], "ref": it["ref"],
            "pin_a": it["pin_a"], "pin_b": it["pin_b"],
            "net_a": it["net_a"], "net_b": it["net_b"],
            "nominal_model_V": nom,
            "normal_static_screen_V": nscr,
            "bus_static_high_V": bus,
            "FB_OVP_high_equiv_V": ovp,
            "abs_max_V_shape": shape,
            "normal_voltage_formula": NORMAL_FORMULA,
            "normal_voltage_source": SOURCE_TXT,
            "model": it["legacy"].get("model", "") or
                     "静态/条件模型; 动态与绝缘低置信",
            "startup": it["legacy"].get("startup", "") or
                       "0→工作点, 过冲及分布电容未定",
            "shutdown": it["legacy"].get("shutdown", "") or
                        "工作点→残压, 反灌/失供和时序未定",
            "fault": vm.get("fault", "") or it["legacy"].get("fault", ""),
            "fault_short_V": vm.get("other_short_at195_V", ""),
            "short_mW": vm.get("short_mW", ""),
            "transient": vm.get("transient", "") or "未定, 含寄生与保护延迟",
            "transient_peak_V": "未知(无波形/实测)",
            "other_short_at195_V": vm.get("other_short_at195_V", ""),
            "B_csv_normal_V": br.get("normal_V", ""),
            "B_csv_short_V": br.get("short_V", ""),
            "B_csv_short_mW": br.get("short_mW", ""),
            "evidence_gap": "; ".join(gaps),
            "ELECTRICAL_QUALIFICATION": "HOLD",
            "FOOTPRINT_QUALIFICATION": "HOLD",
            "ASSEMBLY_QUALIFICATION": "HOLD",
            "EVT_VALIDATION": "EVT_PENDING",
            "decision": "HOLD",
            "action": "补: 实测波形与峰值/重复率、起停时序、故障注入边界、"
                      "适用标准版本与产品类别; 不得用标称差压消项",
        })
    return rows


# =========================================================================
# scan.csv — 全板异网高压 + 四座浮针与邻铜预警
# =========================================================================
SCAN_COLS = ["scan_id", "pcb", "kind", "a_id", "a_net", "b_id", "b_net",
             "a_class", "b_class", "layers", "distance_mm", "distance_model",
             "threshold_mm", "state", "note"]

# 全板筛查只看“高压侧”(HV / HV_SWITCH / 浮置) 与“非同级网”
SCR_THRESH = {"default": SCREEN_MM, "BOOST_SW": BOOST_SW_SCREEN_MM}


def threshold_for(ca, cb, neta, netb):
    if "BOOST_SW" in (neta or "") or "BOOST_SW" in (netb or ""):
        return BOOST_SW_SCREEN_MM
    return SCREEN_MM


def scan_all(geo, prims_by_board):
    rows = []
    n = 0
    for b in sorted(prims_by_board):
        prims = prims_by_board[b]
        for i in range(len(prims)):
            pa = prims[i]
            ca = net_class(pa["net"])
            for j in range(i + 1, len(prims)):
                pb = prims[j]
                cb = net_class(pb["net"])
                if pa["net"] == pb["net"]:
                    continue  # 同网: 沿用原生全板 DRC/载流热(不在此重复)
                # 只看至少一侧为高压/开关/浮置, 且两侧不同级
                hi = max(net_rank(ca), net_rank(cb))
                if hi < 2:
                    continue  # 两侧均为低压/参考域: 沿用原生全板 DRC, 不纳入高压异网扫描
                if ca == cb and ca == "HV":
                    # 同为高压网: 仍属异网(不同高压节点), 保留
                    pass
                # 层重叠判定(FB = 全层 via)
                la, lb = pa["layers"], pb["layers"]
                if not (set("FB") & set("FB") and
                        (la == "FB" or lb == "FB" or la == lb)):
                    continue
                # 保守外包粗筛
                bb_a, bb_b = pa["bbox"], pb["bbox"]
                th = threshold_for(ca, cb, pa["net"], pb["net"])
                if bbox_gap(bb_a, bb_b) > th + 5.0:
                    continue
                d = pad_gap(pa, pb)
                if d > th + EPS:
                    continue
                n += 1
                rows.append({
                    "scan_id": "S%04d" % n, "pcb": b,
                    "kind": "%s_%s_vs_%s_%s" % (pa["kind"], ca, pb["kind"], cb),
                    "a_id": pa["id"], "a_net": pa["net"], "b_id": pb["id"],
                    "b_net": pb["net"], "a_class": ca, "b_class": cb,
                    "layers": "%s|%s" % (la, lb),
                    "distance_mm": round(d, 6),
                    "distance_model": "内缩矩形+圆半径(线段用端点/外包保守下界)",
                    "threshold_mm": th,
                    "state": "HOLD_BELOW_%0.2f" % th,
                    "note": "线/过孔/焊盘全量; 低压同网沿用原生全板DRC; 筛查不足不证明不合规",
                })
    return rows


def scan_floating_pins(geo, prims_by_board):
    """四座浮针(J2.2/2.3,J5.2/3,J6.2/3,J7.2/3)与最近邻铜的距离/预警。"""
    rows = []
    n = 0
    targets = []
    for pcb, board in geo.items():
        for ref, f in board["fp"].items():
            for p in f["pads"]:
                net = p["net"]
                if net.startswith("unconnected-"):
                    targets.append((pcb, ref, p["num"], net, p))
    for pcb, ref, num, net, p in sorted(targets):
        prims = prims_by_board[pcb]
        me = None
        key = "%s.%s" % (ref, num)
        for pr in prims:
            if pr["id"] == key:
                me = pr
                break
        if me is None:
            continue
        best = []
        for pr in prims:
            if pr["id"] == key or pr["net"] == net:
                continue
            d = pad_gap(me, pr)
            best.append((d, pr))
        best.sort(key=lambda t: t[0])
        for d, pr in best[:3]:
            n += 1
            rows.append({
                "scan_id": "F%04d" % n, "pcb": pcb, "kind": "FLOATING_PIN_NEIGHBOR",
                "a_id": key, "a_net": net, "b_id": pr["id"], "b_net": pr["net"],
                "a_class": "FLOAT", "b_class": net_class(pr["net"]),
                "layers": "%s|%s" % (me["layers"], pr["layers"]),
                "distance_mm": round(d, 6),
                "distance_model": "内缩矩形+圆半径(保守)",
                "threshold_mm": threshold_for("FLOAT", net_class(pr["net"]), net, pr["net"]),
                "state": ("WARN_BELOW_%0.2f" % SCREEN_MM if d < SCREEN_MM - EPS
                          else "INFO"),
                "note": "浮针不分压: 污染/凝露下可充至相邻最高电位; 座子实际针脚公差与飞线未证",
            })
    return rows


# =========================================================================
# main: 写三张 CSV
# =========================================================================
def _write(path, cols, rows):
    rows = list(rows)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter=",",
                           lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})
    return len(rows)


def main():
    inst = build_instances()
    geo = load_geometry()
    boards = [b for b in geo if isinstance(geo[b], dict) and "copper" in geo[b]]
    prims_by_board = {b: copper_prims(geo[b]) for b in boards}
    padidx_by_board = {b: pad_index(prims_by_board[b]) for b in boards}
    b_by_ref = {}
    for r in rd("B.csv"):
        b_by_ref.setdefault(r["ref"], r)
    cl = build_clearance(inst, geo, prims_by_board, padidx_by_board)
    vs = build_voltage(inst, b_by_ref)
    sc = scan_all(geo, prims_by_board)
    fp = scan_floating_pins(geo, prims_by_board)
    scan = []
    seen = set()
    for r in list(sc) + list(fp):
        k = r.get("scan_id", "")
        while k in seen:
            k = k + "x"
        seen.add(k)
        r = dict(r)
        r["scan_id"] = k
        scan.append(r)
    n1 = _write("CLEARANCE-MATRIX-V2.csv", CL_COLS, cl)
    n2 = _write("VOLTAGE-STRESS-MATRIX.csv", VS_COLS, vs)
    n3 = _write("scan.csv", SCAN_COLS, scan)
    # 自检
    ids = [r["id"] for r in cl]
    assert len(cl) == 89, "clearance rows=%d" % len(cl)
    assert len(set(ids)) == 89, "clearance ids not unique"
    assert len(vs) == 89 and len(set(r["id"] for r in vs)) == 89, "voltage rows=%d" % len(vs)
    assert set(ids) == set(r["id"] for r in vs), "id set mismatch"
    for r in cl:
        assert r.get("ELECTRICAL_QUALIFICATION") == "HOLD", r["id"]
        assert r.get("FOOTPRINT_QUALIFICATION") == "HOLD", r["id"]
        assert r.get("ASSEMBLY_QUALIFICATION") == "HOLD", r["id"]
        assert r.get("EVT_VALIDATION") == "EVT_PENDING", r["id"]
    for r in vs:
        assert r.get("ELECTRICAL_QUALIFICATION") == "HOLD", r["id"]
        assert r.get("FOOTPRINT_QUALIFICATION") == "HOLD", r["id"]
        assert r.get("ASSEMBLY_QUALIFICATION") == "HOLD", r["id"]
        assert r.get("EVT_VALIDATION") == "EVT_PENDING", r["id"]
    missing = [r["id"] for r in cl if r.get("copper_mm") == ""]
    print("boards:", boards)
    print("clearance rows:", n1, "voltage rows:", n2, "scan rows:", n3)
    print("geometry missing (copper_mm empty):", len(missing), missing[:10])
    print("PARTIAL / BLOCKER_A OPEN / RC1_MANUFACTURING HOLD / EVT_RELEASE HOLD")


if __name__ == "__main__":
    main()
