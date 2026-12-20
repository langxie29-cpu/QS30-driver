cd /work && set -e
mkdir -p evidence/T4
echo "=== 1. 定位首个失败断言 ==="
ls -la logs/ 2>/dev/null | tail -20
echo "--- 07-T4.log 尾部 ---"
tail -60 logs/07-T4.log 2>/dev/null || echo "no 07-T4.log"
echo "--- .regression ---"
cat .regression 2>/dev/null | tail -40 || echo "no .regression"
echo "--- 06-T4.log 尾部 ---"
tail -40 logs/06-T4.log 2>/dev/null || echo "no 06-T4.log"
echo "--- 05-T4.log 尾部 ---"
tail -40 logs/05-T4.log 2>/dev/null || echo "no 05-T4.log"
echo "=== 2. 当前 T4 证据 ==="
cat evidence/T4/assertions.txt 2>/dev/null
echo "--- status ---"
cat evidence/T4/status.md 2>/dev/null
echo "--- u10_mpn ---"
cat evidence/T4/u10_mpn.txt 2>/dev/null
echo "--- u10_sch_ctx (size) ---"
wc -c evidence/T4/u10_sch_ctx.txt 2>/dev/null
echo "=== 3. 工具脚本 ==="
ls -la tools/
echo "--- t4_chain_audit.py 头部 ---"
head -80 tools/t4_chain_audit.py 2>/dev/null
echo "=== 4. 回归脚本 ==="
cat regression.sh 2>/dev/null
echo "=== 5. 当前 CAD 状态 ==="
ls -la cad/PWR/
echo "--- 开路 ---"
python3 - <<'PY'
import json,os
p='now.json'
if os.path.exists(p):
    d=json.load(open(p))
    print(type(d), list(d.keys())[:20] if isinstance(d,dict) else len(d))
PY
echo "=== 6. 证据目录 ==="
ls -la evidence/T4/ evidence/final/ 2>/dev/null
echo "=== 7. 请求文件 ==="
cat /work/request.txt 2>/dev/null || echo "no request.txt"
ls -la incoming/ 2>/dev/null</｜｜DSML｜｜ parameter>
</｜｜DSML｜｜ invoke>
</｜｜DSML｜｜ calls>