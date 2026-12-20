cat > tools/t5_diag.py <<'PY'
import pcbnew as k, json, os, sys
b = k.LoadBoard('/work/cad/DRV/NXT-DRV.kicad_pcb')
b.BuildConnectivity()
c = b.GetConnectivity()
print("board:", b.GetFileName())
print("has GetUnconnectedCount:", hasattr(c,'GetUnconnectedCount'))
try:
    print("unconnected(False):", c.GetUnconnectedCount(False))
except Exception as e:
    print("err1:", e)
try:
    print("unconnected(True):", c.GetUnconnectedCount(True))
except Exception as e:
    print("err2:", e)
# per-net pad counts and ratsnest
nets = {}
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetAttribute() == k.PAD_ATTRIB_NPTH: continue
        n = p.GetNetname()
        if not n: continue
        nets.setdefault(n, []).append((fp.GetReference(), p.GetNumber(), p.GetPosition().x/1e6, p.GetPosition().y/1e6))
print("total nets with pads:", len(nets))
# use ratsnest edges
try:
    rn = b.GetConnectivity().GetRatsnestForNet if False else None
except Exception:
    pass
# count open per net via GetUnconnectedCount on net? fallback: use board.GetConnectivity().GetNetCount
print("netcount:", c.GetNetCount() if hasattr(c,'GetNetCount') else 'n/a')
PY
python3 tools/t5_diag.py 2>&1 | tee evidence/T5/diag.log
echo "=== measure now ==="
python3 rc6/tools/measure.py now.json 2>&1 | tail -5
echo "=== open summary ==="
python3 - <<'PY'
import json
d=json.load(open('now.json'))
print(type(d), list(d)[:10] if isinstance(d,dict) else len(d))
PY
</｜DSML｜parameter>