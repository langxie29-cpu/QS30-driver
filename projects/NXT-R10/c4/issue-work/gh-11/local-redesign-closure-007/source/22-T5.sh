cd /work && mkdir -p evidence/T5 && cat > evidence/T5/status.md <<'EOF'
PARTIAL T5 绝缘路径测量启动
依据: 上步21-T5 exit=0 regression=0 保留，开路 CTRL0 PANEL0 DRV34 PWR24
阻塞: 需完成全板绝缘路径测量
最短解法: 复用check.py几何部分测量
EOF
ls -la rc6/tools/ tools/ 2>/dev/null | head -50
echo "=== check.py ==="
ls -la rc6/tools/check.py tools/check.py 2>/dev/null
echo "=== cad ==="
ls cad/
echo "=== evidence ==="
ls evidence/ | head -30
echo "=== final ==="
ls evidence/final/ 2>/dev/null | head -20
echo "=== t0 ==="
ls -la t0.json now.json 2>/dev/null
echo "=== ed ==="
ls ed/ | head -30
echo "=== refs ==="
ls refs/ | head -30
echo "=== rc6 ==="
ls rc6/ rc6/evidence/ 2>/dev/null | head -40</｜｜DSML｜｜ parameter>
</｜｜DSML｜｜ invoke>
</｜｜DSML｜｜ calls>