"""Replay the measurements without the external TI model. Run from any cwd."""
import csv
import json
import math
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parents[3] / 'evidence/vendor-buck/c4-exact-cold.cir'


def measure(name):
    text = (ROOT / (name+'-run.log')).read_text()
    data = {}
    for key in ['v_min', 'v_max', 'v_final', 'load_peak', 'i_max', 'startup_peak']:
        hits = re.findall(r'^'+key+r'\s*=\s+([0-9.e+-]+)', text, re.M)
        assert len(set(hits)) == 1
        data[key] = float(hits[0])
    data['t_min_ms'] = 1000*float(re.search(r'^v_min .*?at=\s*([0-9.e+-]+)', text, re.M)[1])
    with (ROOT/(name+'-wave.csv')).open() as f:
        rows = [list(map(float, row)) for row in list(csv.reader(f))[1:]]
    assert len(rows) == 16001
    assert all(len(r)==5 and all(map(math.isfinite,r)) and abs(r[0]-i*5e-7)<1e-12 for i,r in enumerate(rows))
    interval = [r[1] for r in rows if .0038 <= r[0] <= .008]
    data.update(sample_min=min(interval), sample_max=max(interval),
                window_pass=data['v_min']>=4.75 and data['v_max']<=5.25,
                margin_mV=round((data['v_min']-4.75)*1000,3))
    return data


class Switching(unittest.TestCase):
    def test_only_css(self):
        cold=BASE.read_text()
        trial=(ROOT/'css75.cir').read_text()
        self.assertNotEqual(cold,trial)
        self.assertEqual(cold.replace('Css ss 0 10n','Css ss 0 7.5n'),trial)
        for name,src in [('reference',cold),('css75',trial)]:
            deck=(ROOT/(name+'-run.cir')).read_text()
            self.assertEqual(deck.split('.control')[0],src.rsplit('.end',1)[0])
            self.assertIn('.meas tran v_min MIN v(out) from=3.8m to=8m',deck)
            self.assertEqual(json.loads((ROOT/(name+'-exit.json')).read_text())['exit'],0)

    def test_full_window(self):
        for name,v in [('reference',4.194472),('css75',4.816432)]:
            data=measure(name)
            self.assertEqual(data['v_min'],v)
            self.assertLess(abs(data['sample_min']-v),.001)
            self.assertLess(abs(data['sample_max']-data['v_max']),.001)
            self.assertEqual(data['window_pass'],name=='css75')
        self.assertLess(measure('reference')['t_min_ms'],4)

    def test_protection_evidence(self):
        fault=json.loads((ROOT/'protection.json').read_text())
        self.assertEqual(fault['healthy_corners'],32)
        self.assertLess(fault['timer']['slow']['cutoff_ms'],250)
        self.assertLess(fault['established_short_ms'],250)
        self.assertLess(fault['independent_ovp_ms'],250)


if __name__ == '__main__':
    unittest.main(verbosity=2)
