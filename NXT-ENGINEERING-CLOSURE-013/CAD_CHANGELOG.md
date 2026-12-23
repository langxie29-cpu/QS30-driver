# CAD_CHANGELOG.md

## 013工程变更记录（相对RC009）

**基线**：RC009重放012的PWR BOM.csv、NXT-PWR.kicad_sch、NXT-PWR.kicad_pcb（R59 3.16→3.20kΩ，R56–59均HOLD规格，Q2附近BOOST_UVLO改线）；恢复固件CMakeLists.txt、platformio.ini；6个共享封装由RC009补回。

**证据方向**：replay.diff为试验版→RC009反向差异，禁止当正向补丁使用。

**013实际新改**：
- PWR PCB：移动R25 100k中心(97,54)→(97,53.6)mm；0.30mm前铜GATE支线加45度段；Q2.2对R25.1间距2.0271→2.4221mm。
- 固件main/app_main.c：三个GPIO写结果逐项立即判错，写失败安全输出并锁存后返回。
- 新增mock/test_injection.c；未改interlock.h。
- 原理图、BOM、规则无新增变更。

**路径**：t4/R25.diff、fw.diff、t4/accept.json。

**冻结与限制**：W2–W4冻结，不可用旧贴装坐标；未发布制造资料；200V仅内部筛查；未保证参数须显式标记。