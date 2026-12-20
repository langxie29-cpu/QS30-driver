cd /work && mkdir -p evidence/T5 && cat > evidence/T5/status.md <<'EOF'
PARTIAL T5 综合回归启动
依据: 上步22-T5 exit=2 regression=0 回退，CAD保持 CTRL0 PANEL0 DRV34 PWR24
阻塞: 需完成全板绝缘路径测量与综合回归
最短解法: 复用check.py几何部分测量，核对四板/BOM/库/16孔/30路映射
EOF
echo "=== cad ==="; ls cad/
echo "=== evidence ==="; ls evidence/ | head -40
echo "=== final ==="; ls evidence/final/ 2>/dev/null | head -20
echo "=== t0/now ==="; ls -la t0.json now.json 2>/dev/null
echo "=== ed ==="; ls ed/ | head -30
echo "=== refs ==="; ls refs/ | head -30
echo "=== rc6 ==="; ls rc6/ rc6/evidence/ 2>/dev/null | head -40
echo "=== tools ==="; ls tools/
echo "=== check.py head ==="; head -60 rc6/tools/check.py
echo "=== regression.sh ==="; cat rc6/tools/regression.sh
echo "=== T0.sh ==="; cat tools/T0.sh
echo "=== spinit ==="; cat tools/spinit</｜｜DSML｜｜ parameter>
</｜｜DSML｜｜ invoke>
</｜｜DSML｜｜ calls>