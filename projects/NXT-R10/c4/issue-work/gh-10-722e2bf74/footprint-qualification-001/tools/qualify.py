"""FQ001. Run with KiCad 9 pcbnew from package root. Fail closed on unexpected inputs."""
import pcbnew as k,math,csv,json,re,itertools,hashlib,xml.etree.ElementTree as et
from pathlib import Path
from collections import Counter
def read(p):return list(csv.DictReader(open(p,encoding='utf-8-sig')))
def write(p,rows):
 with open(p,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def xy(v):return (v.x/1e6,v.y/1e6)
def shape(p):
 # rect, circle, oval and rounded rectangle = inset rectangle plus disk
 w,h=xy(p.GetSize());s=int(p.GetShape())
 assert s in (0,1,2,4) and abs(p.GetOrientationDegrees()%90)<1e-5
 if int(round(p.GetOrientationDegrees()/90))%2:w,h=h,w
 r={0:min(w,h)/2,1:0,2:min(w,h)/2,4:p.GetRoundRectRadiusRatio()*min(w,h)}[s]
 return (*xy(p.GetPosition()),w/2-r,h/2-r,r)
def edge(a,b):
 x,y,u,v,r=shape(a);X,Y,U,V,R=shape(b)
 return max(0,math.hypot(max(0,abs(x-X)-u-U),max(0,abs(y-Y)-v-V))-r-R)
def gap(a,b):
 l=a.GetBoundingBox();m=b.GetBoundingBox()
 return math.hypot(max(0,l.GetLeft()-m.GetRight(),m.GetLeft()-l.GetRight()),max(0,l.GetTop()-m.GetBottom(),m.GetTop()-l.GetBottom()))/1e6
def desc(p):
 return f'{["circle","rect","oval","other","roundrect"][int(p.GetShape())]} {xy(p.GetSize())} hole={xy(p.GetDrillSize())[0]} at={xy(p.GetPosition())}'
pattern=re.compile(r'^/(K\d_|A\d|HV(?:_BUS|[123]|$)|BLEED|BOOST_SW|OV_SENSE_[12]|READY_SENSE_[12]|BOOST_FB_[12])')
def model(root,b):
 board=k.LoadBoard(str(Path(root)/b/f'NXT-{b}.kicad_pcb'))
 pads={f.GetReference()+'.'+p.GetNumber():p for f in board.GetFootprints() for p in f.Pads() if p.GetNumber()}
 hits=set();near=[]
 for (i,x),(j,y) in itertools.combinations(pads.items(),2):
  n,m=x.GetNetname(),y.GetNetname()
  if n==m or not(pattern.match(n) or pattern.match(m)):continue
  d=gap(x,y)
  if d<2 and n.startswith('/') and m.startswith('/'):hits.add((b,*sorted([i,j])))
  if '/BOOST_SW' in (n,m) and d<3.2:near.append((i,j,n,m,round(d,6),round(edge(x,y),6)))
 return board,pads,hits,near
src=read('evidence/all-77-pairs.csv')
expected={(t['PCB'],*sorted([t['Pad A'],t['Pad B']])) for t in src}
assert len(src)==len(expected)==77
B={r['ref']:r for r in read('evidence/B.csv')}
assert len(B)==13
for row in read('evidence/C.csv'):
 w,p=(1.905,2.54) if row['ref']=='Q2' else (1.6,3.5)
 h=float(row['screen'])+float(row['intrusion'])
 assert abs(math.hypot(float(row['stagger']),p)-h-w)<1e-6
 assert abs(float(row['pitch_min'])-h-w)<1e-6 and abs(float(row['width_max'])-p+h)<1e-6
nom=173.8; high=1.01*(1+1728*1.001/(10*.999));ov=1.13*high
D=[];M=[];T=[];J=[];found=set();risk={}
for b in ['DRV','PWR']:
 board,pads,hits,near=model('cad',b);found|=hits;risk[b]=near
 net=et.parse('evidence/'+b+'.xml')
 nodes={p.get('ref')+'.'+p.get('pin'):n.get('name') for n in net.findall('nets/net') for p in n}
 comps={c.get('ref'):c for c in net.findall('components/comp')}
 bom={x['ref']:x for x in read('cad/'+b+'/BOM.csv')}
 for con in (['J2'] if b=='DRV' else ['J5','J6','J7']):
  for y in range(1,4):
   l,h=[f'{con}.{z}' for z in (y,y+1)]
   a,c=pads[l],pads[h]
   assert nodes[l]==a.GetNetname() and nodes[h]==c.GetNetname()
   J.append(dict(pcb=b,connector=con,pin1=l,pin2=h,net1=nodes[l],net2=nodes[h],gap_mm=round(edge(a,c),6),direct_HV=y==1,decision='HOLD',potential='floating metal, unknown under contamination'))
 if b=='PWR':
  trial,tp,th,tn=model('trial-only',b)
  assert nodes['U12.8']=='/BOOST_FB' and nodes['U10.4']=='/OV_SENSE' and nodes['U10.5']==nodes['U10.3']=='/OV_REF'
  assert nodes['U12.10']==nodes['R19.1']=='/BOOST_RT' and bom['R19']['value']=='220k'
  x=pads['Q2.2'];q0=x.GetPosition();cases=[]
  for s,e,sign in itertools.product([2.,3.2],[0.,.10,.20],[-1,1]):
   target=s+e
   def move(h):
    x.SetPosition(k.VECTOR2I(q0.x,q0.y+sign*round(1e6*h)))
    return min(edge(x,pads['Q2.1']),edge(x,pads['Q2.3']))
   lo,hi=0.,9.
   for _ in range(32):
    mid=(lo+hi)/2
    if move(mid)<target:lo=mid
    else:hi=mid
   h=math.ceil(hi*1000)/1000;clear=move(h)
   nearpad=min((edge(x,a),key) for key,a in pads.items() if not key.startswith('Q2.') and x.GetNetname()!=a.GetNetname() and gap(x,a)<30)
   cases.append(dict(screen=s,total_intrusion=e,delta_y=sign*h,min_adjacent_copper_mm=round(clear,6),external_pad=nearpad[1],external_copper_mm=round(nearpad[0],6),status='GEOMETRY ONLY - NOT A FORMING INSTRUCTION'))
   x.SetPosition(q0)
  write('evidence/Q2-stagger.csv',cases)
  assert edge(x,pads['Q2.1'])>.63499
  for u in (1.223,1.242,1.260): print('U10 Vref',u,'resistor-only threshold range',u*(1+149.7*.999/1.001),u*(1+149.7*1.001/.999))
  print('at 198.753V static proxy: surviving bleed worst mW',ov**2/(220*.99),'stored mJ',(4.7+.1)*ov**2/2000)

  assert th=={h for h in hits if not h[1].startswith('R')},th
  assert sorted((i,p.GetNetname()) for i,p in tp.items())==sorted((i,p.GetNetname()) for i,p in pads.items())
  def tracks(brd):return sorted((t.m_Uuid.AsString(),t.GetNetname(),xy(t.GetStart()),xy(t.GetEnd()),t.GetWidth(k.F_Cu) if isinstance(t,k.PCB_VIA) else t.GetWidth()) for t in brd.GetTracks())
  assert tracks(trial)==tracks(board)
  for r in [32,36,40]:
   assert bom[f'R{r}']['value']=='10k' and nodes[f'R{r}.2']=='/GND'
  for first,num in [(29,4),(33,4),(37,4),(45,2),(47,2)]:
   assert nodes[f'R{first}.1']=='/HV_BUS' and nodes[f'R{first+num-1}.2']=='/GND'
   for z in range(first,first+num-1):assert nodes[f'R{z}.2']==nodes[f'R{z+1}.1']
 for t in (v for v in src if v['PCB']==b):
  ref=t['Reference'];mp=bom[ref]['mpn'];fp=bom[ref]['footprint']
  i,j=t['Pad A'],t['Pad B'];u,v=pads[i],pads[j]
  assert all(nodes[a]==pads[a].GetNetname()==t['Net '+z] for a,z in [(i,'A'),(j,'B')])
  assert fp==board.FindFootprintByReference(ref).GetFPIDAsString()==comps[ref].findtext('footprint')
  assert mp==t['MPN']==comps[ref].findtext("fields/field[@name='MPN']"),(ref,mp,comps[ref].findtext("fields/field[@name='MPN']"))
  d=edge(u,v);assert abs(d-float(t['Actual clearance']))<.00001
  ident=dict(id=b+'-'+i+'-'+j,pcb=b,ref=ref,pin_a=i,pin_b=j,net_a=nodes[i],net_b=nodes[j])
  decision='HOLD';hw='未证实';peak='未定，含寄生和保护延迟';short='';mw='';steady=nom;mx=high
  if b=='DRV':
   cls='C+D';role='阴极关断对'+('基极' if i.endswith('.1') else '共地发射极')
   rating='VCEO/VCBO 300V VEBO 5V IC 0.3A';land='晶导 SOT-23 0.90×0.80 排2.00 同侧1.90 mm 公英制冲突';source='S1'
   cond='关断K按母线，B/E近零，导通取决于气体放电和饱和';fault='195 V条件全压，失供/半导通/CB注入无上界证明'
   action='保留数字阵列，热SOA、模塑料路径、焊料和失供证据待补'
  elif ref=='Q2':
   cls='C+D+E';role='开关漏极对'+('门极' if i.endswith('.1') else '源极采样')
   rating='VDS 600V ID 5A Rds(on) max 0.9Ω 依数据表条件';land='TO-220 G/D/S，厂商受控孔盘未核定';source='S2'
   cond='仅母线基值；关断SW≈母线+Vf，另减Gate或Shunt，导通按驱动/分流压差';fault='195 V母线+Vf+尖峰，短路/雪崩未界定'
   peak='重复峰值及负摆未知，须量化Vdg/Vds';decision='REWORK_REQUIRED';action='拒收直列孔，复审错列成形/替代封装、散热片、栅环路'
  elif ref.startswith('C'):
   cls='C+D';role='母线对地储能/旁路';cond='跨母线，含直流偏置';fault='195 V条件全压，短路放能和独立关断待证'
   rating,land,source=('4.7uF 250V','径向8×11.5 P3.50，孔盘未核定','S3') if ref=='C32' else ('100nF 630V X7T 旧目录','3216，精确料号回流推荐未核定','S4')
   action='核实引脚/端头、纹波和泄放；试验更长节距或更大本体'
  else:
   z=int(ref[1:]);group=(0 if z<33 else 1 if z<37 else 2 if z<45 else 3)
   r=[576,499,442,220][group];err=[.001,.001,.01,.01][group]
   assert bom[ref]['value']==str(r)+'k'
   m=2 if group==3 else 3; low=0 if m==2 else 10
   cls=('B+C+D' if z in [31,35,39,46,48] else 'B+D');role=['调节反馈','独立过压','就绪比较','泄放'][group]
   steady=nom*r/(m*r+low)
   def div(k):return r*(1+err)/(r*(1+err)+((k-1)*r+low)*(1-err))
   mx=high*div(m);short=float(B[ref]['short_V']);mw=float(B[ref]['short_mW'])
   assert abs(195*div(m)-float(B[ref]['normal_V']))<1e-5 and abs(195*div(m-1)-short)<1e-5
   cond='无负载静态，独立母线上限和阻差保守组合';fault='本体开路按195 V全压筛查，其他单短见数值列；控制失调或钳位失效上限未知'
   rating=f'{r}kΩ ±{err*100:g}% 200V 0.25W 条件及降额见来源';land='Yageo通用回流表1 RECT 1.0×1.5 内距2.2，系列适用待确认';source='S'+str(5+group)+'+S9'
   action='试验盘已复量，核实端头跨距、贴装偏差、脉冲与热降额'
   alt=edge(tp[i],tp[j]);assert abs(alt-2.2)<1e-6
   other=min((edge(tp[a],p),a,l) for a in (i,j) for l,p in tp.items() if not l.startswith(ref+'.') and p.GetNetname()!=tp[a].GetNetname() and gap(tp[a],p)<20)
   T.append(dict(**ident,original_mm=round(d,6),trial_mm=round(alt,6),min_external_pad_mm=round(other[0],6),from_pin=other[1],to_pin=other[2],state='HOLD'))
  e=dict(**ident,classes=cls,role=role,nominal_model_V=round(steady,5),normal_static_screen_V=round(mx,5),normal_max_V=hw,model=cond,startup='0→工作点，过冲及分布电容未定',shutdown='工作点→残压，反灌/失供和时序未定',fault=fault,other_short_at195_V=short,short_mW=mw,transient=peak)
  D.append(dict(**e,bus_static_high_V=round(high,6),FB_OVP_high_equiv_V=round(ov,6),netlist='evidence/'+b+'.xml'))
  M.append(dict(**e,mpn=mp,footprint=fp,pad_a_mm=desc(u),pad_b_mm=desc(v),edge_nominal_mm=round(d,6),air_assembled_mm='未知，裸铜平面代理见edge',creepage_mm='未知，须实测板面与壳面',screen_mm=2.0,shortfall_mm=round(2-d,6),intrusion_0p10_sensitivity_mm=round(d-.10,6),rating=rating,recommended=land,source=source,standard='S0 范围，历史F.2/F.4，适用产品条款未定'+('，HF复核' if 'E' in cls else ''),conditions='板材/CTI、PD、海拔、绝缘类别、冲击和涂覆均未锁定',manufacturing='蚀刻、贴偏、锡角、端子公差未知；0.10仅总侵入敏感度',decision=decision,action=action,confidence='几何高/静态条件模型中/动态与绝缘低'))
assert expected==found,(expected-found,found-expected)
assert len(T)==13
write('CLEARANCE-MATRIX.csv',M);write('VOLTAGE-DOMAIN-MATRIX.csv',D);write('trial-only/measurement.csv',T)
assert len(J)==12
write('CONNECTOR-EXTENSION.csv',J)
summary=dict(total=len(M),counts={z:sum(x['decision']==z for x in M) for z in ['PASS','REWORK_REQUIRED','HOLD']},screen=Counter(z[0] for z in found),extra_switch_3p2_bbox=risk,bus_high=high,ovp_equivalent=ov,trial_remaining=len(th),release=False)
Path('evidence/audit.json').write_text(json.dumps(summary,indent=2))
print(summary)
