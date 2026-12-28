from geom import *
import shutil,math
G=json.load(open('trial/geometry.json'))
def write(p,head,data):
 with open(p,'w',encoding='utf-8-sig')as f:w=csv.writer(f);w.writerow(head.split());w.writerows(data)
q={(x['board'],x['net1'],x['net2'],x['layer']):x for x in rows(A/'net-distances.csv')}
risks=dict(zip('阳极限流 母线对地 阴极间 阴极对逻辑/地 泄放 反馈分压 开关对UVLO 支路熔阻 备用分压对逻辑 主保护分压 READY分压'.split(),'旁路限流致过流 局部电弧及共地故障 串亮与器件过载 向逻辑回灌 关机残压与单支过热 反馈偏低致过压 误使能与控制损伤 支路失去限能 备用闭锁失效 主通道失去过压判别 误报就绪'.split()))
rr=[]
for r in matrix:
 b=r['PCB'];n,m=r['网A'],r['网B'];i=(b,*sorted([n,m]),r['层']);t=q[i]
 u,v=float(t['sensitivity0']),float(t['sensitivity1']);assert v>=u
 a,c=t['obj3'],t['obj4']
 if n>m:a,c=c,a
 def node(n):
  return ' '.join(sorted(x[0]for x in G[b]['copper']if x[1]==n and x[3]=='pad'))
 rr.append([r['ID'],r['无向首ID'],b,r['实例'],r['分组'],n,m,r['层'],node(n),node(m),r['014标称情景V或条件'],r['实际差压'],r['类别候选'],t['before'],u,t['after'],v,round(v-u,6),a,c,'未签核，铜边每侧20µm，另每焊盘100µm仅扰动','双距离待定，#11 1.50mm外铜预筛，2mm追踪，涂覆不抵扣',risks[r['分组']],('已移线。' if v>u else '')+r['整改'],r['缺口'],'MODIFIED'if v>u else 'BLOCKED','net-distances.csv + regression/'+b+'/drc.json'])
write(A/'INSULATION.csv','ID 无向首ID 板 实例 分组 网A 网B 层 网A器件引脚 网B器件引脚 条件差压V 实际差压 类型 旧铜距mm 旧敏感mm 新铜距mm 新敏感mm 敏感增量mm 新对象A 新对象B 公差 设计要求 后果 处置 缺口 状态 证据',rr)
ss=[]
for t in rows('A/NXT-PMR-015/INSULATION-GEOMETRY-EVIDENCE/minimum.csv'):
 b=t['board'];n=t['net'];choices=[r for i,r in q.items()if i[0]==b and n in i[1:3]];a=min(choices,key=lambda r:float(r['sensitivity0']));c=min(choices,key=lambda r:float(r['sensitivity1']))
 assert float(c['sensitivity1'])>=float(a['sensitivity0'])-.00001
 ss.append([b,n,a['sensitivity0'],c['sensitivity1'],c['obj3'],c['obj4'],c['layer']])
write(A/'nets52.csv','board net min0 min1 object1 object2 layer',ss)
print(len(rr),len(set(t[1]for t in rr if t[-2]=='MODIFIED')),sum(t[16]<2 for t in rr),len(ss))
shutil.copy(O/'baseline/INSULATION-EXTRA.csv',A/'additional-boundaries.csv')
br=rows(O/'baseline/UPDATED-BLOCKER-REGISTER.csv')
codes={'D1':'Σ','D2':'数字+实测','D3b':'数字+工厂+实测','D4':'机械+实测','D5':'原厂+实测','W3':'原厂+工厂','W4':'Σ+工厂','W5':'数字+依赖','EVT':'实测+Σ','N01':'原厂+实测','N02':'数字+实测','N03':'数字+Σ','N04':'已关闭','W2':'移交Σ'}
delta=['边界待签','两处下拉改值，未切换异构架构','20条改善，0关闭','重算Rsa，可用包络未知','扩展残压情景','保留4个PWR占位料号','STEP基体复测，工艺未签','重导四板，冻结前置项未齐','分期草案','40/80nF与再注入反例','未移除U24，替代后短路限能未证','未改旧复位','复用8MB，主机回归','成本独立']
write(A/'BLOCKERS.csv','ID 项目 轨道 前 后 变化 依赖 关闭条件 责任',[[r['编号'],r['范围'],codes[r['编号']],r['状态'],{'W2':'TRANSFERRED','N04':'CLOSED','EVT':'EVT-PENDING'}.get(r['编号'],'BLOCKED'),delta[list(codes).index(r['编号'])],r['依赖'],r['关闭条件'],r['责任']]for r in br])
t=[]
for e in [0,10,25.95645]:
 p=1.725625+.115*(e+25.95645)
 for rs in [6,8,10]:
  tj=60+p*(.83+2+rs);t.append([e,round(p,6),rs,round(80/p-2.83,4),round(tj,3),round(140-tj,3)])
write(A/'thermal.csv','Eon_uJ P_W Rsa_K_W RsaMax_K_W Tj_C margin140_K',t)
for f in ['geometry.json','measure.log']:
 if P('trial/'+f).exists():shutil.copy('trial/'+f,A/'regression'/f)
shutil.copy('ref/geometry.json',B/'geometry.json')
