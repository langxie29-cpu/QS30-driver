from run import *
import numpy as np,shapely as sh,csv,itertools
exec((P('A/NXT-PMR-015/INSULATION-GEOMETRY-EVIDENCE/insulation.py')).read_text().split('def main')[0])
rows=lambda p:list(csv.DictReader(open(p,encoding='utf-8-sig')))
matrix=rows(O/'baseline/INSULATION-47-MATRIX.csv')
def comp(d,b):
 xs=json.load(open(d+'/geometry.json'))[b]['copper']; tree=sh.STRtree([shape(x) for x in xs]);i,j=tree.query(tree.geometries,predicate='dwithin',distance=12)
 w=i<j;i=i[w];j=j[w]; distances=sh.distance(tree.geometries[i],tree.geometries[j]);q={}
 for l,m,g in zip(i,j,distances):
  x,y=xs[l],xs[m]
  if x[1]==y[1]:continue
  if x[1]>y[1]:x,y=y,x
  n=round(float(g)-x[-1]-y[-1],6);s=round(n-.04-.1*((x[3]=='pad')+(y[3]=='pad')),6)
  for layer in set(x[2])&set(y[2]):
   k=(b,x[1],y[1],layer)
   h=q.setdefault(k,[999,999,'',''])
   if n<h[0]:h[0]=n
   if s<h[1]:h[1:]=[s,x[0],y[0]]
 return q
def scan():
 a={};c={}
 for b in ['DRV','PWR']:a.update(comp('ref',b));c.update(comp('trial',b))
 with open(A/'net-distances.csv','w')as f:
  w=csv.writer(f);w.writerow('board net1 net2 layer before sensitivity0 obj1 obj2 after sensitivity1 obj3 obj4'.split())
  for k,v in sorted(c.items()):
   u=a.get(k,[999,999,'','']);w.writerow([*k,*u,*v])
   if v[1]<u[1]-.00001 and v[1]<2.1:print('loss',k,u[:2],v[:2],v[2:])
 for r in matrix:
  k=(r['PCB'],*sorted((r['网A'],r['网B'])),r['层']);u=a[k];v=c[k]
  assert abs(float(r['敏感铜距mm'])-u[1])<.00001
  if u!=v:print(r['ID'],u[:2],v[:2])
 return a,c
if __name__=='__main__':scan()
