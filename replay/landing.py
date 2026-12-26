from run import *
import shutil,csv
from html import escape
geo=json.load(open('ref/geometry.json'))
final=(B/'README.md').exists()
def link(t,p):return f'<a href="{p}">{escape(t)}</a>'
page="""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NXT ｜Σ 设计审计</title><style>body{font:16px/1.7 system-ui;color:#11283b;background:#edf2f4;margin:32px auto;padding:0 4%;max-width:1120px}article{background:white;padding:18px 28px;margin:22px 0;border-radius:12px}h1,h2{margin:.25em 0}a{display:inline-block;padding:4px 10px;background:#e4f1f2;color:#005968;text-decoration:none;margin:3px;border-radius:5px}a:hover{background:#1a5360;color:white}small{color:#993c18}img{max-width:100%;border-radius:6px}b{color:#154358}section{display:grid;grid-template-columns:minmax(250px,39%) auto;gap:20px}@media(max-width:750px){section{display:block}}p{margin:8px 0}</style><b>Σ　/　NXT–R10　 ·　ODR 001　 /　3288089</b><h1>四板设计审计</h1><small>只读基线　·　NON-RELEASE　·　采购、制造、投板、EVT、高压上电全部 HOLD</small><p>"""
page+=' '.join(link(b,'#'+b)for b in boards)+link('基线锁','../BASELINE-LOCK.json')+link('问题登记','OWNER-AUDIT-REGISTER.csv')
if final:page+=link('中文指南','README.md')+link('候选差异','../PMR-016/DELTA.md')+link('绝缘矩阵','../PMR-016/INSULATION.csv')+link('审计包说明','LIBRARIES.md')
if final: page+=link('PWR 叠图','../PMR-016/PWR-DELTA.svg')+link('DRV 叠图','../PMR-016/DRV-DELTA.svg')+link('PANEL 修正 PDF','../PMR-016/NON-RELEASE/manufacturing/PANEL/schematic.pdf')+link('模型高度','heights.csv')
page+='</p>正面及单层均从板顶看。背面布局已镜像。3D 只表示已关联的通用封装，空位请核对缺模表。PWR 缺 Q2，C32 模型低估 6 mm，J1 模型待核。PANEL 基线 PDF 末段裁切，请用全幅 SVG。点击等轴图放大。'
for b,t in zip(boards,['电源、升压与保护','三位静态驱动 × 3','主控与互锁','按键与显示面板']):
 v=B/b; n=B/'native'/b; q=geo[b];count=0;missing=[]
 with (v/'models.csv').open('w',encoding='utf-8-sig')as f:
  w=csv.writer(f); w.writerow(['位号','封装','STEP导出'])
  for r,z in q['fp'].items():
   lib,part=z['id'].split(':');src=P(os.environ['KICAD9_FOOTPRINT_DIR'])/(lib+'.pretty')/(part+'.kicad_mod')
   if src.exists():
    dest=B/'footprints'/src.parent.name;dest.mkdir(parents=True,exist_ok=True);shutil.copy(src,dest)
   else:assert any((p/(lib+'.pretty')/src.name).exists() for p in (n,n.parent))
   ok='Adding component '+r+'.' in (v/'logs/step.log').read_text()
   if not ok:missing.append(r)
   w.writerow([r,z['id'],'通用模型' if ok else '无模型/机械孔'])
 page+=f'<article id="{b}"><h2>{b}　{t}</h2><section><div><a href="{b}/iso.png"><img src="{b}/iso.png"></a><br>{len(q["fp"])} 个封装 · 未建模含孔 {len(missing)}<br><small>{" ".join(missing)}</small></div><div>'
 for k,items in [('电路',[('原理图 PDF','schematic.pdf'),('全幅 SVG','full.svg' if b=='PANEL' else 'NXT-'+b+'.svg'),('网表','net.xml')]),('板图',[(s,s+'.svg')for s in ('front','back','F.Cu','B.Cu','pads','silk')]),('三维',[('正','top.png'),('背','bottom.png'),('等轴','iso.png'),('STEP',b+'.step'),('缺模表','models.csv')]),('原生',[(x,'../native/'+b+'/NXT-'+b+'.kicad_'+x) for x in ['pro','sch','pcb']]+[('BOM','../native/'+b+'/BOM.csv')])]:
  page+='<p><b>'+k+'　</b>'+''.join(link(a,b+'/'+x) for a,x in items)+'</p>'
 if final:
  page+='<p><b>审计　</b>'+link('位号与引脚',b+'/pins.csv')+link('焊盘与过孔',b+'/holes.svg')+link('功能分图',b+'/regions.html')+link('分板指南',b+'/guide.html')+'</p>'
  page+=''.join(link(k,b+'/'+k+'-MAP.svg')for k in 'FUNCTIONAL HV POWER RETURN THERMAL INTERFACE TESTPOINT MECHANICAL'.split())
 page+='</div></section></article>'
(B/'index.html').write_text(page+'</html>')
p=B/'OWNER-AUDIT-REGISTER.csv'
if not p.exists():p.write_text('Audit ID,板卡,基线 commit,位号,网络,坐标mm,截图引用,问题描述,Σ 意见,工程风险,建议处置,责任人,当前状态,对应整改 commit,复验结果,类别,裁决依据\n',encoding='utf-8-sig')
