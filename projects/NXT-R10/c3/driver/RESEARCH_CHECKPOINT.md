# DRV 单面 SMT 研究检查点

保留 C2 的 MPSA42G 成形套管捕获为当前权威 DRV 电路。每板 30 路，三板共 90 路。原电路每路保留 3.3 kΩ 基极串联及 22 kΩ 下拉，四片 74HC595PW 以板载 3.3 V 供电。C2 对形成焊盘 B–C 的 2.16 mm 结果已扣 0.40 mm，但成形、套管、电器体出脚与整板路径仍待实物确认。C1 MMBTA42 SOT-23 焊盘约 1.11 mm 低于既有局部 2.00 mm 研究门槛。PZTA42 的 SOT-223 具备便宜国产供货线索 C148121，但 2.3 mm 脚距排列中的中间引脚仍为 C，左右脚分别为 B/E，另有 C 散热片。按常规相邻焊盘难达带误差的 2.00 mm，不能因换用更大外壳直接放行。 [C2 原判据](../../c2/power/README.md) · [Nexperia PZTA42 原厂规格](https://assets.nexperia.com/documents/data-sheet/PZTA42.pdf) · [立创商城 C148121](https://item.szlcsc.com/159454.html)

## 下一轮优先候选

MJD340-13 为 300 V NPN、TO252 DPAK，1=B、2=C、3=E、4=C 散热片。DigiKey 明示两外脚加散热片，原厂尺寸图见第六页。以 2 号脚无焊端及 4 号片承载 C 为起点，复核原厂尺寸、裸露中心短脚和底部散热片到 B/E 的实际净距、焊脚区覆盖、回流焊区膏厚及实际爬电。不要把取消一个焊盘或减少铜皮直接等同于引脚间距离合格。Diodes PDF 标题含 100 V 与正文、产品页的 300 V 不一致，依原厂产品页与规格表确认后应将此差异列入审查。原厂 hFE 最小值 30 对应 50 mA，漏电上限 100 µA 对应 300 V，均不可换算为九管实际工作点保证；待纳入高温消隐漏电、管子幽灵数字、低电流饱和、VCE 瞬态和回流后几何检查。 [Diodes 原厂产品](https://www.diodes.com/part/view/MJD340) · [Diodes 原厂规格与尺寸](https://www.diodes.com/datasheet/download/MJD340.pdf#page=6) · [DigiKey 封装信息](https://www.digikey.com/en/products/detail/diodes-incorporated/MJD340-13/7725111)

不得以料号近似混用不同供应商的 DPAK 图纸。MJD340T4G Mouser 中国目录显示 100 件 ¥3.5595/件、库存 27,384 的可变快照，仅 90 个已达约 ¥320.36，不能作为核心材料降本路线。蓝箭 MJD340 C358415、Shikues C5344628 为目录线索，未取得装配库可用性及已确认价格。立创商城与嘉立创 SMT 的库存和价格独立。 [onsemi 原厂规格](https://www.onsemi.com/pdf/datasheet/mjd340-d.pdf) · [Mouser 中国](https://www.mouser.cn/zh/c/semiconductors/discrete-semiconductors/transistors/bipolar-transistors-bjt/?m=onsemi&series=MJD340) · [蓝箭目录](https://item.szlcsc.com/333434.html) · [Shikues 目录](https://www.lcsc.com/product-detail/C5344628.html) · [平台说明](https://prodocs.lceda.cn/cn/schematic/export-order-parts/)

## 制造与成本核算入口

- 保留全自装及 C2 成形晶体管的 DRV 局部外部贴装对照。合格 SMT 晶体管方案比 C2 少 90 次成形、90 次套管、90 次插装、270 个 THT 焊点；连接器与管座终端仍按 C2 实网核对。待从原生网表/封装算 DRV F.Cu 贴片数量与焊点，工时须标工程估算，另列检查及返工。
- C2 的 LED 两层核心材料低端 ¥406.885，X27 成形套管最低 ¥4.50，90 个 MPSA42G 最低 ¥27。沿用其他 C2 输入时，即使晶体管与套管免费，核心仍为 ¥375.385，距 ¥350 仍 ¥25.385。优先分离裸板、管座 ¥54–153、线束、光学/外壳、采购余料、贴装器件、SMT 工程费及贴装费，再追踪项目变更影响。 [成本基线](../../evidence/COST_TOTALS.json) · [逐项账](../../COST_LEDGER.csv)
- 嘉立创国内经济型公开说明列 ¥50 工程费、¥0.01/焊盘、钢网 ¥0、扩展库 ¥20/种。另一官方同站 2026-08 客服答复将经济型 0–10,000 焊点写作 ¥0.10/点，应保留费率敏感性，以实际核价为准。没有工艺确认或下单。 [公开收费](https://m.jlc.com/portal/newV2/smt.jsp) · [同站客服公开答复](https://www.jlc.com/portal/server_guide_26.html)

当前状态为 DRV SMT 候选研究进行中。高压绝缘、贴装可制造性、扩展库/来料及成本签署保持 HOLD。
