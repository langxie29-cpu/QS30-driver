# 离线复现

本流程仅离线编译与仿真，不联网、不读取凭据、不修改规则、不放行。未保证参数须显式标记；200V仅内部筛查。

## 一、准备
1. 在空目录解压evidence.zip，全部脚本与证据位于解压根，执行：
sha256sum -c SHA256SUMS
2. 复制证据包根下*.py *.sh minimum.csv paths47.csv git_trees.txt到复跑目录。
3. 从Git基线143793083589d8e416975f7bd6ba399a8e6a8eee取根目录CAMPAIGN-012-SUPERVISION-001.zip、CAMPAIGN-012-delivery.zip、MORNING_REPORT.md。
4. 从同提交projects/NXT-R10/c4/issue-work/gh-11/targeted-009/{cad,firmware}复制到RC009/。
5. 与418814d99c3599f8002dd064865d253e9b9581b2同路径执行git rev-parse，核对git_trees.txt。

## 二、工具
python3.13、pcbnew KiCad9.0.2全库、shapely2、numpy、gcc、ngspice44.2、PlatformIO离线缓存esp-idf5.4.0。

## 三、主流程
```bash
python3 restore.py
bash check.sh
bash host.sh
```

## 四、固件构建
在工作树外的隔离临时构建目录中拷贝firmware主目录为app，进入app执行：
SOURCE_DATE_EPOCH=1797868800 IDF_COMPONENT_MANAGER=0 pio run -j 5
将app/.pio/build/esp32s3下firmware.elf与bin复制至原工作目录target/，并执行：

```bash
xtensa-esp32s3-elf-nm target/firmware.elf > target/nm.txt
python3 gate.py
```

## 五、回归与版图
在一次性离线沙盒工作目录运行 `bash regression_fw.sh` 生成 candidate。脚本使用独立临时文件系统中的 /tmp/fw_old。用 candidate 重复上面构建，复制结果与符号表到 target4 目录。
```bash
python3 layout.py
cp minimum.csv paths47.csv insulation.py t4/
(cd t4 && bash check.sh && python3 insulation.py)
# 计算与验收
python3 energy.py
python3 window.py
python3 sweep.py
python3 dual.py
python3 stress.py
python3 edge.py
python3 cycles.py
python3 verify4.py
```

## 六、交付说明
当前目录t4/cad与candidate为最终源码；candidate内VERIFIED.txt等旧日志不作交付。回归对比以数值为准，不比较时间戳；同一工具链与构建路径下核对固件哈希。不同路径或工具链可能改变构建元数据。