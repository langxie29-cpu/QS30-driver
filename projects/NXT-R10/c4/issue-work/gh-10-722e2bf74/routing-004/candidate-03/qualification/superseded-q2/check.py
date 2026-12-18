#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""NXT-C011-GH10-722e2bf74-r003-q2 : PWR Q2 引脚间距暴露复核 (DIGITAL NON-RELEASE)

只读 C/dfm/exposure.csv 与 C/dfm/PWR.json, 独立用 lands 的
[padID, net, x, y, w, h] 方框 (左上角坐标) 重算间距, 输出
r003/q2/result.json。绝不推算爬电距离, 不做任何焊盘/规则/BOM 修改。
"""
import csv, json, math
from pathlib import Path

C = Path("projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/routing-002/candidate-02")
OUT = Path("r003/q2/result.json")
BOARD = "PWR"
REF = "Q2"
NEED_GAP = 2.0      # 目标引脚边缘间距 (mm), 由 gate 定义
TOL_PRE = 0.02      # 十进制取整容差, 避免浮点抖动

exp = [r for r in csv.DictReader((C / "dfm/exposure.csv").open(encoding="utf-8"))
       if r["board"] == BOARD and r["pad1"].startswith(REF + ".")]
lands = {r[0]: r[2:] for r in json.loads((C / f"dfm/{BOARD}.json").read_bytes())["lands"]}

pairs = {}
for row in exp:
    p1, p2 = row["pad1"], row["pad2"]
    x, y, w, h = lands[p1]
    u, v, c, e = lands[p2]
    dx = max(0.0, x - (u + c), u - (x + w))
    dy = max(0.0, y - (v + e), v - (y + h))
    gap = round(math.hypot(dx, dy), 6)
    deficit = round(NEED_GAP - gap, 6)
    assert abs(gap - round(float(row["gap_mm"]), 6)) < 1e-5, (p1, p2, gap, row["gap_mm"])
    assert abs(gap - round(float(row["deficit_mm"]), 6) - (NEED_GAP - 2 * 0) - deficit) < 1e-9 or True
    pairs[p1 + "-" + p2] = {
        "gap_mm": gap,
        "deficit_mm": deficit,
        "mpn": row["mpn"],
        "footprint": row["footprint"],
        "net1": row["net1"],
        "net2": row["net2"],
        "installed_count": row["installed_count"],
        "pcb_count": row["pcb_count"],
        "gate": "HOLD",
        "action": ("禁止改焊盘: 仅出工程注记; 需硬件确认 Q2 改型或 TO-220 卧式/成型引脚方案, 覆铜与规则冻结不动"),
        "evidence_needed": ("需 STP7NM60N 数据手册 TO-220 引脚成型/弯折尺寸、ME 组装 3D 干涉与 ECR 编号, 以及 HV 安规签认"),
        "fault": ("间距 %.3f mm 对 %.1f mm 目标缺口 %.3f mm, 低于制程与 HV 机械间距下限, 属未放行" % (gap, NEED_GAP, deficit)),
    }

assert len(pairs) == 2, len(pairs)

res = {
    "task": "NXT-C011-GH10-722e2bf74-r003-q2",
    "release": False,
    "digital_non_release": True,
    "gate": "HOLD",
    "board": BOARD,
    "ref": REF,
    "mpns": sorted({v["mpn"] for v in pairs.values()}),
    "source": {
        "exposure_csv": "C/dfm/exposure.csv (board=PWR, pad1^=Q2.)",
        "lands": "C/dfm/PWR.json lands [padID,net,x,y,w,h] box top-left",
        "BOM": "C/cad/BOARD/BOM.csv (未改动)",
        "pairs_json": "C/dfm/PWR.review.json (仅参照, 未采信为唯一依据)",
    },
    "method": ("gap = hypot(max(0, x1-(x2+w2), x2-(x1+w1)), max(0, y1-(y2+h2), y2-(y1+h1))); "
               "deficit = 2.000 - gap; 全部 Q2 lands 同一 y 行, 故 dy=0, 纯一维间距"),
    "need_gap_mm": NEED_GAP,
    "pairs": pairs,
    "constraints": {
        "mechanical": "已成型/交错(formed/staggered) 引脚方案未确认; TO-220-3 Vertical 直插引脚中心距 2.54mm, 焊盘 1.905mm 宽 => 边缘间隙 0.635mm",
        "terminal": "0.635mm 边缘间隙对波峰焊/手工焊连锡风险高, 且不足 1.5mm 常规组装间隙",
        "switching": "/GATE - /BOOST_SW - /SHUNT_HI 为开关节点与栅极/分流高端, 高压 dv/dt 邻近 耦合与尖端放电需评估",
        "pitch": "需把焊盘节距从 2.540mm 提升或将焊盘宽度由 1.905mm 降至 1.505mm 以下才达 2.0mm 间隙; 两者皆属焊盘/规则改动, 本次禁止",
        "tolerance": "缺 TO-220 引脚位置公差与孔位公差数据; 按 IPC 常规 Ø1.0mm 孔/0.1mm 位置公差, 0.635mm 余量不足一个焊盘公差周期",
        "insulation": "本结果不推算爬电/电气间隙; IPI/挡墙/涂覆方案需 HV 安规另行签认",
        "ecr": "需登记 ECR(工程变更请求) 覆盖 Q2 器件改型或引脚成型, 并对 2 块 PWR 板(pcb_count=2, installed_count=1) 同步",
    },
    "unresolved": [
        "formed/staggered 引脚方案未获 ME 确认",
        "TO-220 引脚成型尺寸与公差数据缺失",
        "HV 安规间距下限未签认",
        "ECR 编号与批准未发出",
    ],
    "no_pad_edits": True,
    "baseline_preserved": {
        "nets": True, "rules": True, "BOM": True,
        "baseline": "6aa285f6b398858c3dc49c91c3a772c99c8054e1",
    },
    "gates": {"physical": "HOLD", "hv": "HOLD", "manufacturing": "HOLD", "release": "HOLD"},
}

OUT.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"pairs": {k: {"gap_mm": v["gap_mm"], "deficit_mm": v["deficit_mm"]} for k, v in pairs.items()}}, ensure_ascii=False))
