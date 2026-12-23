set -eu
python3 state.py
python3 gen.py
python3 refine.py
for f in *.cir; do
 ngspice -b "$f" > "$f.log" 2>&1
 grep 'No. of Data Rows' "$f.log"
 test -s "${f%.cir}.dat"
done
