import json,pathlib
def usage(d):
 vals=[json.loads(f.read_text()) for f in d.glob('*.json')]
 assert all(v['model']=='deepseek-flash' and v['micro']>=0 for v in vals)
 return len(vals),sum(v['micro'] for v in vals)
def allow(n,m,reserve):
 return n<40 and 0<reserve<=2000000-m
