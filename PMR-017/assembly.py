#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PMR-017 离线设计评审脚本（非放行）。
仅使用 Python 标准库。
从 PMR-016 读取 geometry.json / BOM.csv / assembly.svg，
校验并生成每板 {板}-index.svg、positions.csv，并汇总缺标与总数。
"""

import csv
import json
import math
import os
import sys
import xml.etree.ElementTree as ET
from typing import Dict, List, Tuple, Optional

CWD = os.getcwd()  # 应为 .../PMR-017
PMR016 = os.path.normpath(os.path.join(CWD, "..", "PMR-016"))

GEOMETRY_JSON = os.path.join(PMR016, "regression", "geometry.json")
BOM_DIR = os.path.join(PMR016, "NON-RELEASE", "cad")
MFG_DIR = os.path.join(PMR016, "NON-RELEASE", "manufacturing")

BOARDS = [
    ("PWR", 1),
    ("DRV", 1),
    ("DRV", 2),
    ("DRV", 3),
    ("CTRL", 1),
    ("PANEL", 1),
]

EXPECTED_TOTAL = 700
EXPECTED_PRIOR_MISSING = 117
PIX_PER_MM = 24.0
FONT_SIZE = 12

# ------------------------------------------------------------
# 工具函数
# ------------------------------------------------------------
def board_directory(prefix: str, idx: int) -> str:
    """板目录名：DRV1/DRV2/DRV3，其余为 PWR/CTRL/PANEL。"""
    if prefix == "DRV":
        return f"DRV{idx}"
    return prefix


def load_geometry(path: str) -> Dict[str, dict]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("geometry.json 顶层必须是对象")
    return data


def read_bom(path: str) -> List[dict]:
    """读取 BOM.csv（utf-8-sig），自动识别 system_qty 或 qty。"""
    rows: List[dict] = []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError("BOM 缺少表头：" + path)
        fields = set(reader.fieldnames)
        if "ref" not in fields or "mpn" not in fields or "footprint" not in fields:
            raise ValueError("BOM 缺少必要列 ref/mpn/footprint：" + path)
        if "system_qty" not in fields and "qty" not in fields:
            raise ValueError("BOM 缺少 qty/system_qty 列：" + path)
        for r in reader:
            assembly = (r.get("assembly") or "").strip()
            if assembly.upper() == "REMOTE":
                continue
            qty_key = "system_qty" if "system_qty" in fields else "qty"
            qty_raw = (r.get(qty_key) or "").strip()
            try:
                qty = int(float(qty_raw)) if qty_raw else 0
            except ValueError:
                qty = 0
            rows.append({
                "assembly": assembly,
                "ref": (r.get("ref") or "").strip(),
                "mpn": (r.get("mpn") or "").strip(),
                "footprint": (r.get("footprint") or "").strip(),
                "qty": qty,
            })
    return rows


def read_svg_texts(path: str) -> List[str]:
    """读取 assembly.svg 中所有 <text> 元素的文本内容（含拼接子文本）。"""
    tree = ET.parse(path)
    root = tree.getroot()
    texts: List[str] = []
    for el in root.iter():
        tag = el.tag
        if tag.endswith("}text") or tag == "text":
            txt = "".join(el.itertext())
            if txt is not None and txt.strip() != "":
                texts.append(txt.strip())
    return texts


def prior_missing_set(texts: List[str]) -> set:
    """从历史装配图文本中识别位号（宽松匹配），用于标记 prior_missing。"""
    found = set()
    for t in texts:
        cleaned = t.strip()
        if cleaned:
            found.add(cleaned)
    return found


def is_prior_missing(ref: str, prior_texts: List[str]) -> bool:
    # 历史缺失：在历史 SVG 文本中找不到该位号
    for t in prior_texts:
        if ref == t:
            return False
    return True


def classify_kind(mpn: str, footprint: str, paste) -> str:
    """
    kind 规则：
    - 含 HOLD 或 TBD 的 PLACEHOLDER
    - PCB TERMINATIONS -> WIRE
    - paste 为真（SMT） -> SMT，否则 OTHER
    不能补造。
    """
    up_mpn = (mpn or "").upper()
    up_fp = (footprint or "").upper()
    if "HOLD" in up_mpn or "TBD" in up_mpn:
        return "PLACEHOLDER"
    if "PCB TERMINATIONS" in up_fp or "PCB TERMINATIONS" in up_mpn:
        return "WIRE"
    if paste:
        return "SMT"
    return "OTHER"


def paste_is_smt(v) -> bool:
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return bool(v)
    s = str(v or "").strip().lower()
    return s in ("1", "true", "yes", "y", "smt")


# ------------------------------------------------------------
# 冲突检测与螺旋扩张避碰
# ------------------------------------------------------------
def rects_overlap(a: Tuple[float, float, float, float],
                  b: Tuple[float, float, float, float],
                  eps: float = 1e-6) -> bool:
    """矩形 (x0,y0,x1,y1) 冲突检测。"""
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    return not (ax1 <= bx0 + eps or bx1 <= ax0 + eps or
                ay1 <= by0 + eps or by1 <= ay0 + eps)


def spiral_candidates(cx: float, cy: float, step: float = 6.0, max_rings: int = 64):
    """以 (cx,cy) 为中心的螺旋扩张候选点生成器。"""
    yield (cx, cy)
    for ring in range(1, max_rings + 1):
        r = ring * step
        # 按角度取点，覆盖足够密
        n = max(8, int(round(2 * math.pi * r / step)))
        for i in range(n):
            ang = (2 * math.pi * i) / n + ring * 0.37
            yield (cx + r * math.cos(ang), cy + r * math.sin(ang))


def text_rect(x: float, y: float, w: float, h: float) -> Tuple[float, float, float, float]:
    """以 (x,y) 为左上角的文本矩形。"""
    return (x, y, x + w, y + h)


def place_label(ref: str,
                cx: float, cy: float,
                pad: float,
                occupied: List[Tuple[float, float, float, float]],
                bounds: Tuple[float, float, float, float],
                ) -> Tuple[float, float, Tuple[float, float, float, float], Tuple[float, float]]:
    """
    为位号文本寻找不冲突点。
    返回 (text_x, text_y, rect, anchor) —— anchor 是中心点（引线起点）。
    """
    w = max(1, len(ref)) * (FONT_SIZE * 0.62) + 4.0
    h = FONT_SIZE + 4.0
    bx0, by0, bx1, by1 = bounds

    def fits(x: float, y: float) -> bool:
        if x < bx0 or y < by0 or x + w > bx1 or y + h > by1:
            return False
        r = text_rect(x, y, w, h)
        for occ in occupied:
            if rects_overlap(r, occ):
                return False
        return True

    # 起始候选：中心点右上偏移
    for dx, dy in spiral_candidates(pad, -pad, step=7.0, max_rings=96):
        tx = cx + dx
        ty = cy + dy - h
        # 保持在边界内
        tx = min(max(tx, bx0), max(bx0, bx1 - w))
        ty = min(max(ty, by0), max(by0, by1 - h))
        if fits(tx, ty):
            return tx, ty, text_rect(tx, ty, w, h), (cx, cy)

    # 兜底：夹紧到边界内并强制放置
    tx = min(max(cx + pad, bx0), max(bx0, bx1 - w))
    ty = min(max(cy - h, by0), max(by0, by1 - h))
    return tx, ty, text_rect(tx, ty, w, h), (cx, cy)


# ------------------------------------------------------------
# SVG 生成
# ------------------------------------------------------------
def esc(s: str) -> str:
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def build_svg(prefix: str,
              board: str,
              box: List[float],
              items: List[dict],
              out_path: str) -> None:
    w_mm, h_mm = float(box[0]), float(box[1])
    W = w_mm * PIX_PER_MM
    H = h_mm * PIX_PER_MM
    margin = 48.0  # 留白，供图例/坐标轴
    vb_w = W + margin * 2
    vb_h = H + margin * 2 + 40

    # 变换：板坐标(顶视 mm) -> 像素；原生 KiCad y 轴向下
    def to_px(x_mm: float, y_mm: float) -> Tuple[float, float]:
        px = margin + x_mm * PIX_PER_MM
        py = margin + y_mm * PIX_PER_MM
        return px, py

    occupied: List[Tuple[float, float, float, float]] = []
    # 记录已放置文本，供引线
    placed = []

    # 先占位板内所有点（中心点区域），避免文本压住点
    for it in items:
        px, py = to_px(it["x"], it["y"])
        r = 3.0
        occupied.append((px - r, py - r, px + r, py + r))

    bounds = (margin + 2, margin + 2, margin + W - 2, margin + H - 2)

    # 放置文本
    for it in items:
        px, py = to_px(it["x"], it["y"])
        tx, ty, rect, anchor = place_label(it["ref"], px, py, 8.0, occupied, bounds)
        occupied.append(rect)
        placed.append((it, px, py, tx, ty, rect))

    svg_lines = []
    svg_lines.append('<?xml version="1.0" encoding="UTF-8"?>')
    svg_lines.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{vb_w:.0f}" height="{vb_h:.0f}" '
        f'viewBox="0 0 {vb_w:.0f} {vb_h:.0f}">'
    )
    svg_lines.append(f'<desc>PMR-017 {board} 顶视评审图，1mm={PIX_PER_MM:.0f}px，坐标单位mm；PMR017 HOLD 非放行</desc>')
    svg_lines.append(f'<title>{esc(board)}-index</title>')

    # 背景
    svg_lines.append(f'<rect x="0" y="0" width="{vb_w:.0f}" height="{vb_h:.0f}" fill="#ffffff"/>')

    # 淡网格
    grid_step_mm = 10.0
    nx = int(math.ceil(w_mm / grid_step_mm))
    ny = int(math.ceil(h_mm / grid_step_mm))
    gx0, gy0 = to_px(0, h_mm)
    gx1, gy1 = to_px(w_mm, 0)
    svg_lines.append('<g id="grid" stroke="#eeeeee" stroke-width="0.5">')
    for i in range(nx + 1):
        xmm = i * grid_step_mm
        if xmm > w_mm:
            break
        px, _ = to_px(xmm, 0)
        svg_lines.append(f'<line x1="{px:.3f}" y1="{gy0:.3f}" x2="{px:.3f}" y2="{gy1:.3f}"/>')
    for j in range(ny + 1):
        ymm = j * grid_step_mm
        if ymm > h_mm:
            break
        _, py = to_px(0, ymm)
        svg_lines.append(f'<line x1="{gx0:.3f}" y1="{py:.3f}" x2="{gx1:.3f}" y2="{py:.3f}"/>')
    svg_lines.append('</g>')

    # 板框
    svg_lines.append(
        f'<rect x="{gx0:.3f}" y="{gy1:.3f}" width="{gx1-gx0:.3f}" '
        f'height="{gy0-gy1:.3f}" fill="none" stroke="#333333" stroke-width="1.5"/>'
    )

    # 坐标轴（单位 mm）
    svg_lines.append('<g id="axes" font-family="monospace" font-size="12" fill="#333333">')
    # x 轴
    svg_lines.append(f'<line x1="{gx0:.3f}" y1="{gy0+20:.3f}" x2="{gx1:.3f}" y2="{gy0+20:.3f}" stroke="#333333"/>')
    svg_lines.append(f'<text x="{gx0:.3f}" y="{gy0+34:.3f}">0mm</text>')
    svg_lines.append(f'<text x="{gx1-30:.3f}" y="{gy0+34:.3f}">{w_mm:.0f}mm</text>')
    # y 轴
    svg_lines.append(f'<line x1="{gx0-20:.3f}" y1="{gy0:.3f}" x2="{gx0-20:.3f}" y2="{gy1:.3f}" stroke="#333333"/>')
    svg_lines.append(f'<text x="{gx0-46:.3f}" y="{gy0+4:.3f}">{h_mm:.0f}mm</text>')
    svg_lines.append(f'<text x="{gx0-46:.3f}" y="{gy1:.3f}">0mm</text>')
    svg_lines.append('</g>')

    # 图例 + PMR017 HOLD
    legend_y = gy0 + 51
    svg_lines.append('<g id="legend" font-family="monospace" font-size="12">')
    svg_lines.append(f'<text x="{gx0:.3f}" y="{legend_y:.3f}" font-weight="bold" fill="#b00000">PMR017 HOLD — 离线设计评审，非放行</text>')
    svg_lines.append(
        f'<circle cx="{gx0+6:.3f}" cy="{legend_y+20:.3f}" r="4" fill="#0066cc"/>'
        f'<text x="{gx0+18:.3f}" y="{legend_y+24:.3f}" fill="#333333">常规位号</text>'
    )
    svg_lines.append(
        f'<circle cx="{gx0+120:.3f}" cy="{legend_y+20:.3f}" r="4" fill="#ff8c00"/>'
        f'<text x="{gx0+132:.3f}" y="{legend_y+24:.3f}" fill="#333333">历史缺失位号（缺标）</text>'
    )
    svg_lines.append('</g>')

    # 位号中心点、文本与引线
    for it, px, py, tx, ty, rect in placed:
        color = "#ff8c00" if it["prior_missing"] else "#0066cc"
        # 引线：若文本矩形不覆盖中心点，则画线连接
        rcx = rect[0] + (rect[2] - rect[0]) / 2.0
        rcy = rect[1] + (rect[3] - rect[1]) / 2.0
        dist = math.hypot(rcx - px, rcy - py)
        if dist > (FONT_SIZE + 6):
            svg_lines.append(
                f'<line x1="{px:.3f}" y1="{py:.3f}" x2="{rcx:.3f}" y2="{rcy:.3f}" '
                f'stroke="{color}" stroke-width="0.7" stroke-dasharray="2,2" opacity="0.8"/>'
            )
        # 中心点
        svg_lines.append(f'<circle cx="{px:.3f}" cy="{py:.3f}" r="3.2" fill="{color}"/>')
        # 文本
        svg_lines.append(
            f'<text x="{tx:.3f}" y="{ty + FONT_SIZE:.3f}" '
            f'font-family="monospace" font-size="{FONT_SIZE}" fill="{color}" '
            f'data-ref="{esc(it["ref"])}">{esc(it["ref"])}</text>'
        )

    svg_lines.append('</svg>')

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(svg_lines) + "\n")


# ------------------------------------------------------------
# 主流程
# ------------------------------------------------------------
def main() -> int:
    geometry = load_geometry(GEOMETRY_JSON)

    positions_rows: List[dict] = []
    total_loaded = 0
    total_prior_missing = 0
    problems: List[str] = []

    for prefix, idx in BOARDS:
        board = board_directory(prefix, idx)
        geo_key = prefix  # 顶层：PWR / DRV / CTRL / PANEL

        if geo_key not in geometry:
            problems.append(f"[{board}] geometry.json 缺少键 {geo_key}")
            continue
        g = geometry[geo_key]
        box = g.get("box")
        fp = g.get("fp", {})
        if not box or len(box) != 2:
            problems.append(f"[{board}] box 格式错误")
            continue
        box = [float(box[0]), float(box[1])]

        # 读取 BOM
        bom_path = os.path.join(BOM_DIR, prefix, "BOM.csv")
        if not os.path.isfile(bom_path):
            problems.append(f"[{board}] 缺少 BOM：{bom_path}")
            continue
        bom_rows = read_bom(bom_path)

        # 读取历史装配图文本
        svg_path = os.path.join(MFG_DIR, prefix, "assembly.svg")
        if os.path.isfile(svg_path):
            try:
                prior_texts = read_svg_texts(svg_path)
            except Exception as e:
                problems.append(f"[{board}] assembly.svg 解析失败：{e}")
                prior_texts = []
        else:
            problems.append(f"[{board}] 缺少 assembly.svg：{svg_path}")
            prior_texts = []

        # 校验位号集合与数量
        bom_refs = [r["ref"] for r in bom_rows]
        fp_refs = [r for r in fp if r not in {"H1","H2","H3","H4"}]
        assert all(not pad["num"] for r in set(fp)-set(fp_refs) for pad in fp[r]["pads"])

        bom_set = set(bom_refs)
        fp_set = set(fp_refs)

        only_bom = bom_set - fp_set
        only_fp = fp_set - bom_set
        if only_bom:
            problems.append(f"[{board}] BOM 位号不在 geometry.fp：{sorted(only_bom)}")
        if only_fp:
            problems.append(f"[{board}] geometry.fp 位号不在 BOM：{sorted(only_fp)}")

        # 数量校验：DRV 三张，其余一张
        expected_qty = 3 if prefix == "DRV" else 1
        bom_total_qty = sum(max(0, r["qty"]) for r in bom_rows)
        if any(r["qty"]!=expected_qty for r in bom_rows):
            problems.append(
                f"[{board}] 数量校验失败：BOM 合计 {bom_total_qty}，期望 {expected_qty}"
            )

        # 逐位号合并
        items_for_svg: List[dict] = []
        bom_by_ref = {r["ref"]: r for r in bom_rows}
        for ref in sorted(fp_set):
            f = fp[ref]
            pos = f.get("pos")
            if not pos or len(pos) < 2:
                problems.append(f"[{board}] 位号 {ref} 缺少 pos")
                continue
            x, y = float(pos[0]), float(pos[1])
            side = str(f.get("side", "F.Cu"))
            if side != "F.Cu":
                problems.append(f"[{board}] 位号 {ref} 非正面封装：side={side}")
            theta = f.get("theta", 0)
            try:
                theta = float(theta)
            except (TypeError, ValueError):
                theta = 0.0
            paste = paste_is_smt(f.get("paste"))

            br = bom_by_ref.get(ref, {})
            mpn = br.get("mpn", "")
            footprint = br.get("footprint", "")
            assert footprint==f["id"]
            kind = classify_kind(mpn, footprint, paste)

            pm = is_prior_missing(ref, prior_texts)

            positions_rows.append({
                "board": board,
                "instance": f"{prefix}#{idx}",
                "ref": ref,
                "x": f"{x:.4f}",
                "y": f"{y:.4f}",
                "theta": f"{theta:.4f}",
                "mpn": mpn,
                "kind": kind,
                "prior_missing": "true" if pm else "false",
            })

            items_for_svg.append({
                "ref": ref,
                "x": x,
                "y": y,
                "prior_missing": pm,
                "kind": kind,
            })

            total_loaded += 1
            if pm:
                total_prior_missing += 1

        # 生成每板 SVG
        out_svg = os.path.join(CWD, f"{board}-index.svg")
        build_svg(prefix, board, box, items_for_svg, out_svg)

    # 输出 positions.csv
    csv_path = os.path.join(CWD, "positions.csv")
    fieldnames = ["board", "instance", "ref", "x", "y", "theta",
                  "mpn", "kind", "prior_missing"]
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in positions_rows:
            writer.writerow(row)

    # 汇总
    print("=" * 60)
    print("PMR-017 离线设计评审（非放行）汇总")
    print("=" * 60)
    print(f"已加载位号总数：{total_loaded}（期望 {EXPECTED_TOTAL}）")
    print(f"历史缺失实例：{total_prior_missing}（期望 {EXPECTED_PRIOR_MISSING}）")
    print(f"positions.csv：{csv_path}")
    if problems:
        print("-" * 60)
        print("校验问题：")
        for p in problems:
            print("  -", p)
    else:
        print("校验：未发现位号集合/封装/数量问题。")

    ok = (total_loaded == EXPECTED_TOTAL and
          total_prior_missing == EXPECTED_PRIOR_MISSING)
    if not ok:
        print("注意：汇总数量与期望不一致，请检查输入数据。")
    return 0 if ok and not problems else 1


if __name__ == "__main__":
    sys.exit(main())
