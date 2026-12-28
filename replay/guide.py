from run import *
import csv,html
guides={
'PWR':'''先从 J1 沿 F1、D1 到 J2 外接开关，再从 VIN_SW 分两路。一支通过 U1 供给 J3 的 +5V，另一支经 U3、CUT_IN、U24 到 BOOST_IN。U3 和 U24 在右上方串接，但同属 TPS26600。先遮住其中一路，逐个问另一条链的电源、基准、锁存和关断端还剩什么。U22 / U23 / U26 在左侧。特别检查 SAFE5 恢复后 SAFE_CLK 能否在没有专用复位的情况下重新置位。
沿 L2.2 → Q2.2 → D6.2 高亮 BOOST_SW，返程比较 Q2.3、R26.1 和 R26.2。U12 和 Q2 相邻有缩短栅回路的可能，线长仍须看两面。Q2 中脚在 (97,58)，背片、螺钉与散热器均未建模。用 #37 核查背面 UVLO。RC013 的 R25 绕行和 PMR014 的开关区净距调整属于专项工作。
C32.1 (86,37) 到 D6.1、分压、泄放及 R49–51 都在 HV_BUS 上。J5/J6/J7 分别走三组 HV，注意 1、4 脚和中间空位，端子污染、松线和插拔不可简化为直线距离。C32 通用模型板上 10 mm，候选外形 16 mm。缺模的 Q2、U12 和 J5–J7 不得用空白空间作装配判断。复验仅看 #38–43、R11、R67 与回流变化。''',
'DRV':'''一块对应三个管位，三块用同一图。J1 来自 CTRL，J2 来自 PWR，两个接口都有 GND。沿 J1.3 DATA 和 J1.4 CLK 追 U6–U9，再从 BIT 标签进入基极电阻及 MJD340。逻辑集中在上缘、管位向下重复，便于逐列比对。U3、U4、U5 与 Q1 周边应确认消隐和新数据锁存的先后次序。
在 J3 查 2 脚 A1、3 脚 K1_0，再看 4 脚 K1_9 到 13 脚 K1_1 的逆序。用 J4、J5 同位置交叉检查旋向和线束端视图。J2.1 → R8/R9、R30/R31、R52/R53 → A1/A2/A3。Q2 是第一组阴极管，和电源板同名器件不同。高亮 2 脚集电极铜面，逐个确认至周边逻辑和地的隔离。
MJD340 封装和 J3–5 飞线焊区属于专项封装，均缺模型。基线的紧贴板边 HV 折线与 J3–5 下方阴极转角要结合板厂铣边偏差检查。候选复看 #1–4、9–10、16–17、19–20、23、26–28。三份实装分别登记 DRV1/2/3，不能只凭一块代表线束。''',
'CTRL':'''从 J1 接收电源和 HV_READY，沿 U6 到 U4 的 GPIO12。GPIO9 的 SHOW_REQ 和就绪信号进入 U3。核对本地请求与远端允许的区别。J2 心跳跳线、J3 串口、J4 按钮均值得追到共地和可触及部位。J1.3 RUN_EN、J1.4 ARM_CLK 是逻辑指令，不具备独立安全切断资格。
U4 靠近上边缘，可能为天线留空。叠看两铜层、安装柱和未来外壳，不能从空白丝印推断天线净空。J6–8 沿下缘分组，沿 TX_DATA1/2/3 比对 CLK、LATCH、SHOW 和三根地线，核查插错位置是否能被发现。J5 通往 PANEL，U7 接收 KEY_DATA。U2 看门狗和 U6/U7 的 Ioff 功能要结合失电顺序审计。
本次控制板 CAD 没有改动。先核 N8 配置和 11 个固件引脚，再查 8 个尚未被主程序 PIN 宏覆盖的面板接口。检查丢失 READY 或 GPIO 写失败后是否仍有 ARM 脉冲。主机测试只能覆盖软件路径。''',
'PANEL':'''在全幅 SVG 或功能分图打开末尾的 IDC 区域。原版 A0 横向纸高约 841 mm，J2–4 所在区域越界，英文 DETACHABLE 标题位于 y=861.06 mm。候选改竖向，未移动元件。确认三组 30 针 IDC 的方向、键位和拔插工具空间。J1 接 CTRL.J5，沿 PANEL_SIN、SCLK、LAT 进入恒流级，KEY_DATA 方向相反。
U9–U13 分成五组驱动，U14/U15 采集按键，U8 在灯电源支路。先检查上电空白和首次锁存，再沿任一 L1 通道追到接插件及远置件。U9–13 的间距可结合发热与排线出口质疑，不能从分组猜测实际亮度或温升。最外侧 J4 靠右边缘，尤其要看插头尾部和弯曲空间。
BOM 含 81 个远置件，对应网表 162 个引脚。PCB 只有 75 个板装料和 4 个安装孔。把三组排线的 1 脚、公共阳极及回路对应到实体设计，避免用 PCB 模型推断按钮和灯的位置。'''}
intro='''# Σ 人工审计手册
从 [离线首页](index.html) 按 PWR → DRV → CTRL → PANEL 浏览。原生目录锁在 3288089。先复制整个 native 到临时位置，再用 KiCad 9.0.2 打开各板 NXT-板名.kicad_pro，勿保存回基线。BOM、pins.csv、net.xml 与两面铜层按相同位号关联。图面历史标题 RC007-R2 不能代替 Git 提交号。
## 建议的第一次走查
在 PCB 编辑器用 Ctrl+F 查位号，移动到焊盘并用高亮网络工具确认网络。逐层开关 F.Cu / B.Cu，必要时在原理图搜索同一位号交叉定位。pins.csv 坐标为板顶毫米，向右、向下为正。背面布局图已镜像，原始 B.Cu 和专题图保留板顶投影。基线与候选的坐标不用翻转。
功能分区颜色来自 BOM 组，能量流向、放置意图和可疑点均为工程推断。布线继承 RC007-R2 收敛成果，未提供逐线自动布线器或人工作者标签。未列入专项变更的折线统一标作来源未定，不能凭 45 度折线判断作者。功能地图的数字指向图例。电源及回流图只画实际走线、过孔和焊盘，地铺铜看原始铜层。热图没有温度场，测试点图标的是可查节点。
## 意见如何进入整改
在 OWNER-AUDIT-REGISTER.csv 新增 ODR-Σ-序号，填写位号、网络、基线、图名和板顶坐标，附观察和期望。预置项为工程提示，Σ 意见留空。Astra 依据电气、安全、布局、机械、维修或视觉类别填写 ACCEPT、REJECT、DEFER、NEED-DECISION 及依据。仅复验影响区和相邻接口。审美意见不改变安全约束。登记簿可写，原生文件以哈希校验。'''
for b,t in guides.items():
 (B/b/'guide.html').write_text('<meta charset="utf-8"><style>body{font:18px/1.9 system-ui;max-width:840px;margin:5% auto;padding:0 3%;color:#193342}</style><a href="../index.html#'+b+'">← 返回</a><h1>'+b+' · Σ 审计</h1>'+''.join('<p>'+html.escape(x)+'</p>' for x in t.splitlines())+'<a href="pins.csv">查位号、引脚与坐标</a>　<a href="regions.html">分区图</a>　<a href="../OWNER-AUDIT-REGISTER.csv">登记</a>')
 intro+='\n\n## '+b+'\n\n'+t.replace('\n','\n\n')
(B/'README.md').write_text(intro+'\n')
(B/'LIBRARIES.md').write_text('''# 只读 CAD 与库
在临时副本配置 KiCad 9 的 KICAD9_FOOTPRINT_DIR 和 KICAD9_3DMODEL_DIR，分别指向本包 footprints 和 3dmodels 的绝对路径。只包含本项目用到的标准库子集，避免覆盖全局完整库。保留 native 的目录结构，R10、Issue7、NXT_Local、ED004 和 R10_Review 依赖相对路径。KiCad 9.0.2 已读入四份项目对应的原理图与板文件。未在 Windows、macOS 或其他大版本交互验收。KiCad 标准库版权见两份 license.txt。
3D 来源为 Debian kicad-packages3d 9.0.2-1，安装包 SHA256 9e366cf3a3d48d12dff32f804178fba107dfc0d4378aeffb70be6b4885b74185。34 个 STEP 源，heights.csv 是各模型原始几何包络，Z 包含引脚。每板 models.csv 按 STEP 导出日志记录。PWR.J1 的 Phoenix 通用端子独立读取时报告一个 unresolved reference，机械资格待核。C32 和缺模项以指南为准。四板装配 STEP 均能读取，板体与成品厚度分列见 ../PMR-016/regression/step.csv 和制造目录 stackup.json。鼠标插拔、工具、线束、管体和外壳包络未提供。'''.replace('鼠标插拔','接头插拔'))
p=B/'OWNER-AUDIT-REGISTER.csv'
base=json.load(open(O/'BASELINE-LOCK.json'))['commit']
if len(p.read_text().splitlines())==1:
 with p.open('a') as f:
  a=csv.writer(f)
  for i,(b,r,n,xy,risk,act,key)in enumerate([('PWR','C32','/HV_BUS','86 37','通用外形低估6mm','按16mm及公差重建排气包络','MECHANICAL'),('PWR','U24','/OV2_EN','97 25','两刀同型与恢复再许可','核独立锁存及异构切断','FUNCTIONAL'),('DRV','J3','/K1_0','4.225 60.925','飞线端视图反向','核管脚顺序及应力释放','INTERFACE'),('CTRL','U4','/PANEL_SHOW','35.025 13.875','面板接口固件覆盖不足','核面板驱动时序','FUNCTIONAL'),('PANEL','J4','/GND','92.54 16.625','原理图图框截断','对比竖向候选','MECHANICAL')],1):
   if b=='PANEL':n=next(row['网络']for row in csv.DictReader((B/b/'pins.csv').open(encoding='utf-8-sig'))if row['位号']=='J4')
   a.writerow([f'ENG-{i:03}',b,base,r,n,xy,b+'/'+key+'-MAP.svg',risk,'',risk,act,'Astra','待Σ审计',P('candidate').read_text().strip() if b=='PANEL'else '','未作人工复验','工程提示',''])
