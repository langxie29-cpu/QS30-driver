# NXT-C011-GH10-722e2bf74-r003-q2 复核记录（DIGITAL NON-RELEASE，gate=HOLD）

## 1. 来源与范围
- 绝对路径：`/work/projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/routing-002/candidate-02`（下文简称 `C`）。
- 读取：`C/dfm/exposure.csv`（Python csv.DictReader，filter `board=="PWR"` 且 `pad1.startswith("Q2.")`），仅命中 2 对行，与 `C/dfm/PWR.review.json` 中的 Q2 两对一致，但本次以 `C/dfm/PWR.json` 的 `lands` 独立重算，未单方面采信 review.json。
- `lands` 行格式为 `[padID, net, x, y, w, h]`，坐标取方框左上角，单位 mm。
  - `Q2.1 /GATE    x=99.027501 y=38.425 w=1.905 h=2.000`
  - `Q2.2 /BOOST_SW x=101.567501 y=38.425 w=1.905 h=2.000`
  - `Q2.3 /SHUNT_HI x=104.107501 y=38.425 w=1.905 h=2.000`

## 2. 计算（可复现）
```
dx = max(0, x1-(x2+w2), x2-(x1+w1))
dy = max(0, y1-(y2+h2), y2-(y1+h1))
gap = hypot(dx, dy) ;  deficit = 2.000 - gap
```
- `Q2.1-Q2.2`: dx = 101.567501 - (99.027501 + 1.905) = 0.635000 ; dy = 0 （同行） ⇒ gap = 0.635 mm，deficit = 1.365 mm。
- `Q2.2-Q2.3`: dx = 104.107501 - (101.567501 + 1.905) = 0.635000 ; dy = 0 ⇒ gap = 0.635 mm，deficit = 1.365 mm。
- 与 `C/dfm/exposure.csv` 中 `gap_mm=0.635`、`deficit_mm=1.365` 一致（误差 < 1e-5）。
- `r003/q2/check.py` 为上述公式的唯一实现，直接写出 `r003/q2/result.json`，本记录的数字即脚本输出。

## 3. 约束判定（全部 HOLD）
- 机械：STP7NM60N 封装 `Package_TO_SOT_THT:TO-220-3_Vertical`，直插引脚中心距 2.540 mm，焊盘宽 1.905 mm ⇒ 边缘间隙 0.635 mm。已成型/交错（formed/staggered）引脚方案未获 ME 确认，故不得据此放行。
- 端子/组装：0.635 mm 边缘间隙对通孔焊接连锡风险高，且明显低于 2.0 mm 目标间隙，波峰焊/手工焊/返修均无工艺余量。
- 开关：`/GATE`–`/BOOST_SW`–`/SHUNT_HI` 属栅极驱动与开关节点、分流高端，附近 dv/dt 高，邻近焊盘间耦合、尖端放电与局部电场集中需单独评估。
- 节距：若要达 2.000 mm 边缘间隙，按中心距 2.540 mm 计算需焊盘宽度 ≤ 1.505 mm（或节距加大），两者都属于焊盘/规则改动，本次明确禁止。
- 公差：缺 TO-220 引脚位置公差与孔位公差数据；0.635 mm 剩余不足一个常规 0.1 mm 级位置公差周期，叠加钻孔偏移仍可能恶化。
- 绝缘：**本结果不推算爬电距离/电气间隙，也不由焊盘间距推断绝缘等级**；IPI、隔离挡墙、涂覆等需 HV 安规另行签认。
- ECR：需登记具体 ECR（工程变更请求）编号，覆盖 Q2 器件改型或引脚成型方案，并对 `pcb_count=2`（`installed_count=1`）的两块 PWR 板同步。

## 4. 未解决条件（不得放行）
1. formed/staggered 引脚方案未确认；
2. TO-220 引脚成型尺寸与公差数据缺失；
3. HV 安规间距下限与绝缘方案未签认；
4. ECR 编号与批准未发出；
5. 本结论为数字记录，非制造放行；所有物理、HV、制造门限维持 HOLD，release=false。

## 5. 保持不变的基线
- nets、rules、BOM 均未改动；未做任何焊盘编辑；基线 `6aa285f6b398858c3dc49c91c3a772c99c8054e1` 保留。
- 仅写入 `r003/q2/check.py`、`r003/q2/result.json`、`r003/q2/review.md`；无 git、无上传、无网络。
