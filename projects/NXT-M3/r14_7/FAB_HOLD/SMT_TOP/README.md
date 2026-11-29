# 完整高压首版装配审查

KiCad 的 `HV_PROTO` 配置用于完整高压首件。当前电路有未连通和关键净距问题，文件仅供审查与估算。

- [正面 SMT 物料](SMT_BOM_REVIEW.csv) 和 [正面坐标](SMT_CPL_REVIEW.csv) 逐位号一致。U1、U2、U3、U11、U13、U14、U16、U17、U18、U25、U26 共 11 个贴装位，9 个采购料号。坐标为 KiCad 原生钻孔原点、毫米和原生角度，板厂预览需逐个确认 1 脚与方向。U3 为贴片模组，中央焊盘有 0.30 mm 接地孔，复核钢网开口与孔吸锡。
- [完整装配表](HV_POPULATION_REVIEW.csv) 按位号列出手焊、外置管座、裸铜测试点和 R40。RC1206JR-070RL 是首件跳线候选，最初留空。闭合前要确认支路实测电流适合实际跳线额定值。Q32 标记待换封装，表内的 DPAK 位号用于追踪整改。
- U6、U8 和 U20–U23 在背面，沿用有外露焊脚的封装手焊。J1、J2–J4、J6、C47、D3、阴极三极管及阻容等详见装配表。V1–V3 接外置管座，TP1–TP9 不装器件。参见 [焊接与阶段测试](../../TEST_PLAN.md) 和 [管座接线](../../TUBE_WIRING.svg)。
- `HV_PROTO` 将高压主功率级、反馈、栅极偏置与硬件切断纳入实装。C48/R86 吸收预留与 R21/R22、D14、J5、R508 共七个位号留空。吸收参数须根据实体开关波形决定。
- 2026-11-29 嘉立创公开库核价时，9 个料号中仅 U26 的 C506650 缺货。其余 10 个贴装件的目录料价为 ¥133.93/板（1 套数量）或 ¥127.88/板（按 5 套阶梯价）。U26 的目录占位价为 ¥24.60/板。金额按 ¥7.2/USD 折算，仅用于预算。最终下单前核对可贴装数量，DigiKey 有同一 ST 料号的剪带渠道，可走板厂的全球采购或供料流程。贴装费按订单核算。经济型公开价仅开机与钢网合计约 ¥70/单，以预算汇率 ¥7.2/USD 计算，另计收费料号的换料、焊点、元器件与税运。 [嘉立创 U26](https://jlcpcb.com/partdetail/STMicroelectronics-STUSB4500LQTR/C506650) · [嘉立创费用表](https://jlcpcb.com/help/article/pcb-assembly-price) · [DigiKey 剪带](https://www.digikey.com/en/products/detail/stmicroelectronics/STUSB4500LQTR/10709019) · [供料流程](https://jlcpcb.com/help/article/pcba-parts-sourcing-instruction)

从本目录所属的 R14.7 工程运行 KiCad 自带 Python 和 `export_smt_review.py`，可重建上述三张表。放行后用最终 PCB 生成制造和贴装订单文件。
