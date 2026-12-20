import pcbnew as k
from pathlib import Path as P
b=P('before_gate');d=P('cad/PWR');p='NXT-PWR.kicad_pcb'
board=k.LoadBoard(str(b/p));refs={f.GetReference():f for f in board.GetFootprints()}
def pt(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
def xy(t):return t.x/1e6,t.y/1e6
def path(n,l,w,*pts):
 for s,e in zip(pts,pts[1:]):
  t=k.PCB_TRACK(board);t.SetLayer(l);t.SetNet(board.FindNet('/'+n));t.SetWidth(round(w*1e6));t.SetStart(pt(*s));t.SetEnd(pt(*e));board.Add(t)
F=k.F_Cu;B=k.B_Cu
for t in list(board.GetTracks()):
 n=t.GetNetname();a=xy(t.GetStart());end=xy(t.GetEnd())
 if n in ['/BOOST_CS','/GATE_DRV'] or (n=='/GND' and a in [(92.6,50.7),(93.1,50.2)] and t.GetLayer()==F):board.Delete(t)
refs['C27'].SetPosition(pt(91.5,50.8))
refs['R24'].SetValue('15')
path('GATE_DRV',F,.25,(88.95,52.3),(89.75,52.3))
path('GATE_DRV',F,.3,(89.75,52.3),(91.125,52.3),(91.5,52.675))
path('BOOST_CS',F,.25,(88.95,51.3),(89.8,51.3))
path('BOOST_CS',F,.3,(89.8,51.3),(90.225,51.3),(90.725,50.8),(91.825,49.7),(93.875,49.7),(95.175,51))
path('GND',F,.25,(88.95,51.8),(91.7,51.8),(92.275,51.225))
path('GND',F,.3,(93.1,48.3),(93.1,48.95))
t=k.PCB_VIA(board);t.SetNet(board.FindNet('/GND'));t.SetPosition(pt(93.1,48.95));t.SetWidth(600000);t.SetDrill(300000);board.Add(t)
path('GND',B,.35,(93.1,48.95),(93.1,51.3),(92.4,52))
k.SaveBoard(str(d/p),board)
for n in ['BOM.csv','NXT-PWR.kicad_sch']:
 s=(b/n).read_text();assert s.count('RC0603FR-0733RL')==1
 if n=='BOM.csv':s=s.replace('R24,33,','R24,15,')
 else:
  i=s.index('(property "Reference" "R24"');s=s[:i]+s[i:].replace('(property "Value" "33"','(property "Value" "15"',1)
 (d/n).write_text(s.replace('RC0603FR-0733RL','RC0603FR-0715RL'))
