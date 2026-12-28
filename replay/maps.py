from geom import *
from html import escape as esc
from shapely.ops import nearest_points
G=json.load(open('ref/geometry.json'));T=json.load(open('trial/geometry.json'))
pal='#0e7490 #d6552a #6d50a4 #168251 #ba2463 #996500 #1554af #6d7835 #913c1e #7f43ba #274756'.split()
hv={(r['board'],r['net'])for r in rows('A/NXT-PMR-015/INSULATION-GEOMETRY-EVIDENCE/minimum.csv')}
heat={'PWR':{'Q2':'4.711–7.696 W 组合情景','D6':'反向恢复待测','C32':'4.49–24.96 mW 前百次假设','L2':'磁芯与铜损待测','U3 U24':'两道同型切断','R45 R46 R47 R48':'均压时每只约34 mW @173.8V'},'DRV':{' '.join('Q'+str(i) for i in range(2,32)):'MJD340 · 低基流饱和待测','R8 R9 R30 R31 R52 R53':'11k 每只约120mW @3.3mA，核具体位号','U1':'LDO 负载待测'},'CTRL':{'U4':'无线模块峰值待测','U1':'稳压器 · 压差 × 电流'},'PANEL':{'U9 U10 U11 U12 U13':'恒流驱动 · 同时亮灯待测','U8':'负载开关','U1':'稳压器'}}
def pt(x,y):return f'{x:.4f},{y:.4f}'
def text(x,y,t,c='#162f45',s=1.25,anchor='start'):return f'<text x="{x}" y="{y}" fill="{c}" font-family="sans-serif" font-size="{s}" text-anchor="{anchor}">{esc(str(t))}</text>'
def dot(x,y,r,c,t=''):return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"><title>{esc(t)}</title></circle>'
def line(x,y,u,v,c,r=.17,dash=''):return f'<path d="M{pt(x,y)} L{pt(u,v)}" fill="none" stroke="{c}" stroke-width="{r}" stroke-linecap="round" {dash}/>'
def draw(x,c):
 a,b,u,v=x[4];r=x[-1]
 if x[3]=='line':return line(a,b,u,v,c,2*r,'stroke-dasharray=".5 .24"'if x[2]=='B'else '')
 if x[3]=='via':return dot(a,b,r,c)+dot(a,b,.11,'white')
 return f'<rect x="{a-u-r}" y="{b-v-r}" width="{2*(u+r)}" height="{2*(v+r)}" rx="{r}" fill="{c}"><title>{esc(x[0]+" "+x[1])}</title></rect>'
for b in boards:
 z=G[b];v=B/b;fp=z['fp'];w,h=map(round,z['box']);cu=z['copper'];bom={r['ref']:r for r in rows(B/'native'/b/'BOM.csv')};groups=list(dict.fromkeys(r['group'] for r in bom.values()));lookup={x[0]:x for x in cu}
 if b=='DRV':heat[b][' '.join(r for r,q in bom.items()if q['value']=='11k')]=heat[b].pop('R8 R9 R30 R31 R52 R53')
 with open(v/'pins.csv','w',encoding='utf-8-sig')as f:
  a=csv.writer(f);a.writerow('位号 编号 网络 x_mm y_mm 钻孔mm 层 功能组 型号 封装'.split())
  for r,q in fp.items():
   for p in q['pads']:a.writerow([r,p['num'],p['net'],*p['xy'],p['drill'],p['layers'],bom.get(r,{}).get('group','机械'),bom.get(r,{}).get('mpn',''),q['id']])
 sch=(B/'native'/b/('NXT-'+b+'.kicad_sch')).read_text()
 areas=[(t,float(y))for t,y in re.findall(r'^\(text "([^"]+)" \(at [\d.]+ ([\d.]+)',sch,re.M)]
 if b=='PWR':areas.append(('R2 independent HV trip',586.0))
 svg=v/('NXT-'+b+'.svg');data=svg.read_text()
 if b=='PANEL':
  data=re.sub(r'height="[\d.]+mm" viewBox="[^"]+"','height="980mm" viewBox="0 0 1189 980"',data);(v/'full.svg').write_text(data)
 index='<meta charset="utf-8"><style>body{font:16px sans-serif;margin:3%}figure{margin:12px}img{width:100%}</style><a href="../index.html#'+b+'">← 四板审计</a><h1>'+b+' · 原理图分区</h1>点击分图打开矢量原图。相邻区有重叠以保留边缘引脚。'
 for i,(title,y) in enumerate(areas):
  end=areas[i+1][1] if i+1<len(areas)else {'PWR':770,'PANEL':959,'CTRL':370,'DRV':510}[b]
  y=max(y-6,0);ht=end+4-y;ww=915 if b=='PWR'else 785
  frag=f'0,{y:.3f},{ww},{ht:.3f}';src=('full.svg'if b=='PANEL'else 'NXT-'+b+'.svg')+'#svgView(viewBox('+frag+'))'
  index+=f'<h3>{i+1}　{esc(title)}</h3><a href="{src}"><svg width="100%" viewBox="0 {y} {ww} {ht}" style="border:1px solid #ccc"><image width="1188.9994" height="{980 if b=="PANEL" else 840.994}" href="{src.split("#")[0]}"/></svg></a>'
 (v/'regions.html').write_text(index)
 for key in 'FUNCTIONAL HV POWER RETURN THERMAL INTERFACE TESTPOINT MECHANICAL holes DELTA'.split():
  if key=='DELTA' and b not in ['PWR','DRV']:continue
  body=f'<rect x="0" y="0" width="{w}" height="{h}" fill="#f5f8fa" stroke="#496877" stroke-width=".2"/>'
  for x in range(10,w,10):body+=line(x,0,x,h,'#e2e8ee',.08)+text(x,-.65,x,s=.95,anchor='middle')
  for y in range(10,h,10):body+=line(0,y,w,y,'#e2e8ee',.08)+text(-.45,y,y,s=.95,anchor='end')
  for x in cu:
   if x[3]=='pad':body+=draw(x,'#d6dee4')
  labels=[];leg=[];netset={}
  if key=='FUNCTIONAL':
   for i,grp in enumerate(groups):
    leg.append((pal[i],str(i+1)+' '+grp))
    for r,z1 in bom.items():
     if r in fp and z1['group']==grp:
      x,y=fp[r]['pos'];body+=dot(x,y,1.05,pal[i],r+' '+grp)+text(x,y+.36,i+1,'white',1.05,'middle')
  if key=='HV':
   netset={n:'#be4421' for board,n in hv if board==b};leg=[('#be4421','历史敏感网集，双面同投影。标号对应原始 47 条，反向记录共点。' if netset else '无登记高压网。共地及可触及接口仍须查故障传递。')]
   seen=set()
   for r in matrix:
    if r['PCB']!=b or r['无向首ID'] in seen:continue
    seen.add(r['ID']);x,y=[lookup[r[k]]for k in ('敏感A','敏感B')];a1,a2=nearest_points(shape(x),shape(y));m=(a1.x+a2.x)/2;n=(a1.y+a2.y)/2
    ids='/'.join(t['ID']for t in matrix if t['无向首ID']==r['ID'])
    labels.append(line(a1.x,a1.y,a2.x,a2.y,'#094066',.22)+dot(m,n,1.46,'#0a3c59',ids)+text(m,n+.33,ids,'white',.84,'middle'))
  if key in ['POWER','RETURN']:
   for net in sorted(set(x[1]for x in cu)):
    if (key=='POWER' and re.match(r'^/(VIN_|CUT_IN|BOOST_IN|BOOST_SW|HV($|[1-3]|_BUS)|\+5V|SAFE5|.*3V3|BIAS_12V|A[123])',net))or(key=='RETURN' and net in ['/GND','/SHUNT_HI']):netset[net]=pal[len(netset)%len(pal)]
   leg=[(c,n)for n,c in netset.items()]
   if key=='RETURN':leg.append(('#264655','显示显式走线与焊盘。地铺铜另看 F.Cu / B.Cu。' if z['zones']else '无地平面，核对跨层过孔、共享地线与线束。'))
  if key=='THERMAL':
   for i,(rr,desc) in enumerate(heat[b].items()):
    leg.append((pal[i],(rr if len(rr)<28 else 'Q2–31')+' · '+desc))
    for r in rr.split():
     x,y=fp[r]['pos'];body+=dot(x,y,1.5,pal[i],r)+text(x,y+.28,r,'white',.87,'middle')
   leg.append(('#333333','功耗来自条件计算或待测，颜色仅区分类别。'))
  if key in ['INTERFACE','TESTPOINT','MECHANICAL']:
   for r,q in fp.items():
    if not r.startswith(('J','H','TP')):continue
    x,y=q['pos']
    if r.startswith('H'):
     if key=='MECHANICAL':leg.append(('#17384a',f'{r} · ({x:g}, {y:g}) Ø{q["pads"][0]["drill"]} mm'))
     continue
    for p in q['pads']:
     u,l=p['xy'];body+=dot(u,l,.56,'#ba4017' if p['num']=='1' else '#126674',r+'.'+p['num']+' '+p['net'])
    labels.append(text(x,y-1.3,r,'#0f253e',1.35))
    if key=='INTERFACE':leg.append(('#126674',r+' · '+bom[r]['mpn']+' · '+str(len(q['pads']))+' pads'))
   if key=='TESTPOINT':leg=[('#126674','未见 TP 前缀专点。仅标接插件焊盘索引，橙色为 1 脚。'),('#ba4017','可测性、隔离、探头空间未证，不作带电探测许可。')]
   if key=='MECHANICAL':
    leg+=[('#126674','接插件投影。插拔、返修及高度净空待整机验证。')]
    if b=='PWR':leg+=[('#ae3f26','Q2 绝缘散热件未建模，C32 候选 Ø10 × 16 mm')]
    for r in (['Q2','C32','L2'] if b=='PWR' else ['U4'] if b=='CTRL' else []):
     x,y=fp[r]['pos'];body+=dot(x,y,1,'#ae3f26')+text(x+1,y,r)
  if key=='holes':
   for x in cu:
    if x[3]!='line':body+=draw(x,'#b15123' if x[3]=='via'else '#287187')
   leg=[('#b15123','过孔'),('#287187','焊盘')]
  if key=='DELTA':
   for state,col in [(G,'#e57631'),(T,'#005c87')]:
    changed={p['uuid'] for p in rows(A/'routing.csv') if p['board']==b}
    for x in state[b]['copper']:
     if x[0] in changed:body+=draw(x,col)
   leg=[('#e57631','原始'),('#005c87','候选，重叠处以候选为准')]
   if b=='PWR':
    for r in ['R11','R67']:
     x,y=fp[r]['pos'];body+=dot(x,y,1.2,'#005c87')+text(x-4,y-1.8,r+' → 10k')
  for x in cu:
   if x[1] in netset:body+=draw(x,netset[x[1]])
  for r,q in fp.items():
   if r.startswith('H'):body+=dot(*q['pos'],1.6,'#526477')+dot(*q['pos'],1.27,'white')
  body+=''.join(labels)
  for i,(c,t) in enumerate(leg):body+=dot(1,h+4+2.6*i,.69,c)+text(3,h+4.44+2.6*i,t,c,1.24)
  title=f'{b}  /  {key}    ·    {w} × {h} mm   ·   '+('016  Δ  015' if key=='DELTA' else '3288089')
  body+=text(0,-7,title,s=2.3)+text(0,-3.6,'板顶坐标 mm · 实线 F / 虚线 B · 位置取自 CAD，功能与风险为判读，非电流或温度分布。',s=1.05)
  dest=A/(b+'-DELTA.svg') if key=='DELTA' else v/(key+('.svg'if key=='holes'else '-MAP.svg'))
  dest.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="100%" viewBox="-4 -10 {w+9} {h+18+2.6*len(leg)}"><rect x="-4" y="-10" width="100%" height="100%" fill="white"/>{body}</svg>')
