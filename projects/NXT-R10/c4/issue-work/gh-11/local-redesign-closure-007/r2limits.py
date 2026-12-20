import json,pathlib
def usage(d):
 vals=[json.loads(f.read_text()) for f in d.glob('*.json')]
 old=[v for v in vals if int(v['task'].split('-')[0])<=34]
 assert len(old)==34 and sum(v['micro'] for v in old)==897108
 assert all(v['model']=='deepseek-flash' and v['micro']>=0 for v in vals)
 return len(vals),sum(v['micro'] for v in vals)
def allow(n,m,reserve):
 return n<125 and n-34<50 and 0<reserve<=min(10000000-m,5000000-(m-897108))
if __name__=='__main__':
 n,m=usage(pathlib.Path('ledger'))
 assert allow(83,5897107,1) and not allow(84,897108,1) and not allow(34,5897107,2) and not allow(125,897108,1)
 print('Cumulative',n,m,'R2',n-34,m-897108,'microCNY under inherited 2/8 rates. Limits PASS')
