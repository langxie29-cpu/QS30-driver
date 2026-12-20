cd /work && mkdir -p evidence/T1 && cat > evidence/T1/status.md <<'EOF'
BLOCKED · T1 本步回退（10-T1），详见 logs/10-T1.log 与 .regression。
依据：上一步 11-T1 exit=0 regression=0 保留，但证据复核未通过；本步需先修复首个失败断言或换方法。
阻塞：需读取 logs/10-T1.log 与 .regression 定位首个失败断言。
最短解法：读取日志，修复断言或改换方法，再按 QUEUE 复核。
EOF
echo "=== logs ==="; ls -la logs/ 2>/dev/null | head -40; echo "=== .regression ==="; ls -la .regression 2>/dev/null | head -40; echo "=== QUEUE ==="; cat QUEUE 2>/dev/null | head -60; echo "=== 10-T1.log tail ==="; tail -80 logs/10-T1.log 2>/dev/null; echo "=== 11-T1.log tail ==="; tail -40 logs/11-T1.log 2>/dev/null</｜｜DSML｜｜ parameter>
</｜｜DSML｜｜ invoke>
</｜｜DSML｜｜ calls>