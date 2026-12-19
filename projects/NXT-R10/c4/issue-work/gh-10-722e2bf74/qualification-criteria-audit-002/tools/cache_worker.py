"""Local XL-Harness adapter. Only compact matches and hashes leave the private cache."""
from pathlib import Path
import re,csv,json,hashlib,sys
P=Path(sys.argv[1])
R=[]; hits=[]; head=[]
for f in sorted(P.glob('*.cache')):
 data=f.read_bytes(); key=f.stem
 for rec in json.loads(data):
  label,query,txt=rec
  matches=list(dict.fromkeys(m.group(0).strip() for m in re.finditer(query,txt,re.I|re.M)))
  R.append([label,key,hashlib.sha256(txt.encode()).hexdigest(),len(matches),'HIT' if matches else 'GAP'])
  if matches: head.append(label+' '+', '.join(matches[:3])[:145])
with open('lookup.csv','w') as fp:
 w=csv.writer(fp);w.writerow(['source','cache','sha256_text','matches','lookup']);w.writerows(R)
Path('brief.txt').write_text('\n'.join(head))
