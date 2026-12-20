import re,json,os
from pathlib import Path
p=Path('refs/mjd.txt')
print('exists',p.exists(),'size',p.stat().st_size if p.exists() else 0)
t=p.read_text(errors='replace') if p.exists() else ''
print('chars',len(t))
for kw in ['MJD340','TO-252','TO252','DPAK','D-PAK','pin','Pin','1.','2.','3.','B','C','E','VCE','hFE','thermal','Rth','package','Package','DS31609','Diodes']:
    idx=[m.start() for m in re.finditer(re.escape(kw),t)]
    print('KW',kw,len(idx))
print('---HEAD---')
print(t[:3000])
