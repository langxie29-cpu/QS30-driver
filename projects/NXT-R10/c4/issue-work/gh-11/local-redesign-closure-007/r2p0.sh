set -eu
rm -f ledger/P0.PASS
python3 -B source/repair/replay.py
python3 -B source/repair/test_gate.py
python3 -B source/repair/test_limits.py
python3 -B r2limits.py
bash isolate.sh bash -ec 'test ! -w baseline; test ! -e /work/ledger; test ! -w rc6; test ! -w regression.sh; test ! -e /home/jiadama/.config/xl; test $(ls /proc/sys/net/ipv4/conf |wc -l) -le 3; kicad-cli version; python3 -c "import pcbnew,shapely,numpy"'
python3 -B -c 'import local;assert local.credential("deepseek")'
echo PASS > ledger/P0.PASS
