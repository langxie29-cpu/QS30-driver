# REPLAY
from pathlib import Path as P
import csv, json, re
D=P(__file__).resolve().parent.parent
B=D.parent/'local-redesign-closure-007'
C=D.parent/'electrical-safety-008'
rows=list(csv.DictReader((B/'evidence/R2/minimum.csv').open(encoding='utf-8')))
disp=list(csv.DictReader((C/'evidence/T2/under2_disposition.csv').open(encoding='utf-8')))
print('min',len(rows),'disp',len(disp))
print('blocked: CTI/公差/海拔污染/过电压/3D未定; 禁止2mm或涂覆放行')
# END_REPLAY
