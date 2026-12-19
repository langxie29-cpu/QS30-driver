from launch import *
with connect(True) as db:
 db.execute("insert or ignore into budgets values ('deepseek',5000000,0,'QCA002 local isolated cap')")
 db.execute("insert or ignore into budgets values ('glm',0,0,'no fallback')")
 db.execute("""CREATE TRIGGER IF NOT EXISTS auditcap BEFORE INSERT ON calls WHEN (select count(*) from calls)>=25 BEGIN SELECT RAISE(ABORT,'25 cap'); END""")
brief=(A/'evidence/cache/brief.txt').read_text()
t=[]
for name,goal,words in [('case','以STP7NM60N的TO-220 PWR Q2为主，按DS12751 p10表8引脚矩形最坏外接圆、实际孔1.10、节距2.54铜宽1.905及JLC通孔公开公差，比较直列、受控成形、替代及工艺风险。旧3.537仅是2mm筛查反算。另评JST B4P-VH实际1.70孔及3.96节距。厂商资料与分销状态区分。',['STP7NM60N','HOLD']),('report','起草审计报告和工艺判断。R10在28de4da将历史版2.5kV、PD2 III 200V取大2mm筛查，当时SW另3.2。当前DRV晶导候选30个顶面SMT共60对1.11018。PWR 13颗回流电阻1.8、C32 THT 1.9、C33 SMT 1.8、Q2 THT两对0.635。四座JST浮置12段另计。无手焊误差直接扣在这77对的证据。531开路，按预审和EVT实物分门禁，拒绝未经验证降距。',['EVT','HOLD'])]:
 f=name+'.md'
 t.append(dict(id='QCA002-b-'+name,kind='engineer',goal=goal+' 材料仅用以下压缩摘录。直接一次shell用here-doc生成 /work/'+f+'，只写这个文件。中文450字内，限结论、证据定位、参数、置信度、缺口、待决项。禁止网络与再次读取资料、不要修改工程，无资格审批权。写完即结束。\n'+brief,paths=[root+'/DECISION-REQUEST.md'],owned=[f],required=[f],route=['deepseek-flash'],attempts=1,turns=4,output_tokens=2100,budget=2450000,timeout=85,verify=' && '.join('grep -q '+w+' '+f for w in words)))
launch(t)
