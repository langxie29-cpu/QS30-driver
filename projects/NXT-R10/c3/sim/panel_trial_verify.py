import json, math, re, subprocess
from pathlib import Path
deck=Path('projects/NXT-R10/c3/sim/panel_max_trial.cir')
source=deck.read_text().lower()
# Require ordinary SPICE analysis of the load and blanking nodes, not a scripted verdict.
assert not any(doc in source for doc in ('.control', '.include', '.lib', '.shell')), source
assert re.search(r'(?m)^\.tran\s',source)
for name in ('v(led5v)', 'i(vsense)'):
    assert name in source
proc=subprocess.run(['ngspice', '-b', str(deck)], capture_output=True, text=True, timeout=25)
receipt=proc.stdout+proc.stderr
Path('/results/panel-sim.log').write_text(receipt)
assert proc.returncode == 0 and 'failed' not in receipt.lower(), receipt
findings={}
for key in ('load_blanked_a','load_enabled_a','load_sink_off_a','led_supply_v'):
    match=re.search(r'(?im)^'+key+r'\s*=\s*([0-9.e+-]+)',receipt)
    assert match, receipt
    findings[key]=float(match[1])
assert all(math.isfinite(x) for x in findings.values())
assert max(abs(findings['load_blanked_a']), abs(findings['load_sink_off_a'])) <= 1e-4, findings
assert abs(abs(findings['load_enabled_a'])-72*0.002646) <= 0.0005, findings
assert 0 < findings['led_supply_v'] <= 5.01, findings
Path('/results/panel-trial.json').write_text(json.dumps(findings,sort_keys=True))
print(findings)
