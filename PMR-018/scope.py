import csv
G={'阳极限流':('阳极过流/限流失效','限流器件额定与温升降额',''),'阴极间':('阴极间短路/窜扰','阴极间距与绝缘配合',''),
'阴极对逻辑/地':('阴极-逻辑/地击穿','共地故障传播与可触及域',''),'泄放':('泄放失效/漏电','泄放电阻阻值与功耗',''),
'反馈分压':('分压漂移致稳压失控','分压电阻精度与温漂',''),'开关对UVLO':('UVLO误触发/不关断','分压比与阈值计算',''),
'支路熔阻':('熔阻选型与分断','熔阻失效曲线与分断能力',''),'母线对地':('母线-地短路/绝缘','母线对地耐压与爬电',''),
'备用分压对逻辑':('备用分压误动作','逻辑接口电平与抗扰',''),'主保护分压':('主保护分压失效','保护阈值与失效模式',''),
'READY分压':('READY信号错误','输出电平与上拉/下拉','')}
old='项目旧清单IEC60664-1 F.2 F.8 F.5，开关另核60664-4，均不抵扣涂覆'
with open('paths.csv',encoding='utf-8-sig',newline='') as f:
 rows=list(csv.DictReader(f));hdr='ID 无向首ID 板 网A 网B 分组 类型 min_pert small_layer 分类 HOLD'.split()
with open('scope.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(hdr+['达2mm跟踪线所差mm','基准待核','故障关注点','缺证'])
 for r in rows:
  g=(r.get('分组') or '').strip();fc,mc,_=G.get(g,('待定','待定',''))
  d=max(0,2-float(r['min_pert']))
  w.writerow([r[k] for k in hdr]+[round(d,6),old,fc,mc])
