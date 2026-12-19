"""Bounded digital scenarios. Results are samples, never certified upper bounds."""
from layout import ROOT,sha
from pairs import VHI,write
from dataclasses import replace
from math import exp,log,sqrt
import sys, inspect
sys.path.insert(0,str(ROOT.parents[3]/'c2/power'))
assert sha(ROOT.parents[3]/'c2/power/switching.py')=='59cdc8d54678f93dac9dab8447441832c961d2dc48ccaeb489593f176a019d58'
import switching as sw

def timer(r,c,vref):
    return -r*c*log(1-vref/3.3)
deadline=timer(330e3,1e-6,1.242)

# Instrument the pinned cycle model in memory. Do not edit the C2 archive.
def simulate(d,c,v0=0,ovp=sw.OVP):
    src=inspect.getsource(sw.model)
    for a,b in [
        ('fault == "mosfet_stuck_on" and u > 0','fault == "mosfet_stuck_on"'),
        ('i = v = u = ss = 0.0','i = u = ss = 0.0\n    v = v0'),
        ('demand = min(ss, 1.0)','''if fault == "fb_upper_short":
            fb = v / 116.2
        if fault == "fb_bottom_open":
            fb = v  # ideal high-impedance input, pre-clamp only
        demand = min(ss, 1.0)'''),
        ('if n % 20 == 0:', 'if n % 20 == 0 or n == round(c.seconds*d.freq)-1:')]:
        assert src.count(a)==1
        src=src.replace(a,b)
    env=dict(vars(sw),v0=v0,OVP=ovp)
    exec(compile(src,'ED004 C2 cycle model','exec'),env)
    return env['model'](d,c,startup_deadline=deadline)[0]

rows=[]
def add(name,mode,assume,observed,risk,**kw):
    row=dict(case=name,category=mode,inputs=assume,result=observed,
        latest_2ms_cycle_end_range_V='',event_window_min_max_V='',run_peak_cycle_end_V='',
        peak_inductor_A='',reg_ms='',trip='',trip_ms='',hiccup_count='',efuse_latch='',
        repetitive_peak_V='UNVERIFIED',transient_limit_V='UNVERIFIED',fault_ceiling_V='UNVERIFIED',
        remaining_risk=risk,release='HOLD')
    row.update(kw)
    rows.append(row)
def f(n):
    return '' if n is None else round(n,5)
def trial(name,d,c,risk,v0=0,ovp=sw.OVP):
    r=simulate(d,c,v0,ovp)
    if name=='full':
        assert abs(r['peak_v']-sw.model(d,c)[0]['peak_v'])<1e-9
    desc=(f'Vin={d.vin}V; L={d.l*1e6:g}uH; C={d.cap*1e6:g}uF; f={d.freq/1e3:g}kHz; '
          f'V0={v0}V; Rloop={d.r_l}; Rds={d.r_mos}; load={c.load*1e3:g}mA; '
          f'OVP={ovp:g}V; t_end={c.seconds:g}s')
    if c.step: desc+=f'; load->{c.end_load*1e3:g}mA @{c.step}s'
    if c.vin_step: desc+=f'; Vin->{c.vin_after}V @{c.vin_step}s'
    if c.fault: desc+=f'; {c.fault} @{c.fault_at}s'
    add(name,'cycle model',desc,f"end={r['final_v']:.4f} V",risk,
        latest_2ms_cycle_end_range_V=f"{r['steady_min_v']:.4f}..{r['steady_max_v']:.4f}",
        event_window_min_max_V=f"{r['post_window_min_v']:.4f}..{r['post_window_max_v']:.4f}",
        run_peak_cycle_end_V=f(r['peak_v']),peak_inductor_A=f(r['peak_i']),reg_ms=f(r['reg_ms']),
        trip=r['trip_reason'] or 'none',trip_ms=f(r['independent_trip_ms']),
        hiccup_count=r['hiccup_events'],efuse_latch=r['efuse_latch'])

D=sw.Design()
hi=replace(D,vin=26,l=242e-6,cap=3.76e-6,freq=115e3,dmax=.90)
lo=replace(D,vin=21,l=176e-6,cap=5.74e-6,freq=85e3,limit=.093,rs=.09191)
Case=sw.Case
stress=sw.STRESS
for name,amps in [('no_load',0),('center',.02295),('full',.027),('stress',stress)]:
    trial(name,D,Case(name,amps),'端点采样漏掉周期内波峰，负载按延时恒流近似')
trial('cold_full',lo,Case('cold_full',stress,seconds=.46),'冷态压力代理，150 V 即加载，低温 ESR 及点火待测')
trial('cold_delayed',lo,Case('delayed',stress,seconds=.46),'同低线角，仅在 READY 持续60 ms 后加载')
trial('hot_restart',replace(hi,r_l=.8,r_mos=2.9),Case('hot',stress),'余压重启及热阻值敏感性，非温箱极值',150)
trial('load_dump',D,Case('dump',stress,.12),'29.7 mA 突卸，需查真实振铃和电容有效值')
trial('line_down',D,Case('down',stress,vin_step=.12,vin_after=21),'输入跌落，检查失压锁存')
trial('line_up',lo,Case('up',stress,vin_step=.12,vin_after=26),'输入跃升，检查适配器与过冲')
for name,fault,note in [
 ('R29/30/31 open','fb_open_high_side','共用 FB 的内部 OVP 失效，U10 延时与关断能量未知'),
 ('R32 short','fb_open_high_side','FB 拉低等价控制情景，未改分压支路微小负载'),
 ('R29/30/31 short','fb_upper_short','目标降至116.2 V，READY 丢失。需查关断竞争'),
 ('R32 open','fb_bottom_open','理想输入悬高，钳位注入及控制器损坏后不可预测'),
 ('Q2 jam','mosfet_stuck_on','持续导通近似，真实击穿阻抗、饱和和热失控未知'),
 ('PWM inhibit','external_inhibit','控制失电仅禁 PWM 边界，U3 仍通时检查直通'),
 ('control loss','thermal_open','失电且 U3/PWM 同时关断代理。另见 PWM inhibit 与回灌情景'),
 ('lid','lid_open','联锁正常切断代理，需另测开盖机械时序'),
 ('weld+shutdown','forced_ovp_with_weld','强制停机且输入焊死的组合诊断，未模拟母线过压'),
 ('branch short','short_47r','47 Ω 代理，非硬短，持续故障需查保险与温升')]:
    trial(name,hi,Case(name,fault=fault,seconds=.35),note)
trial('U10 blind',hi,Case('blind',stress,.12),'单独丢失独立保护，FB 正常。该曲线不能证明容错',ovp=float('inf'))
trial('FB lost + U10 blind',hi,Case('both',fault='fb_open_high_side',seconds=.15),
      '组合诊断，越过器件额定后数值失效。不能用于定耐压',ovp=float('inf'))
def calc(name,inputs,result,risk):
    add(name,'conditional calculation',inputs,result,risk)
calc('startup timer','R52=330k ±1%, C41=1u ±5%, VCC=3.3V fixed, U21 ref=1.223..1.260V',
     f'{timer(326700,.95e-6,1.223)*1000:.3f}..{timer(333300,1.05e-6,1.260)*1000:.3f} ms; nominal {deadline*1000:.3f} ms',
     'U20 释放至 SEEN_BUS 复位窗口，忽略漏电、残压和阈值迟滞')
calc('regulation','Vref 0.99..1.01, 3x576k/10k ±0.1%',
     f'{.99*(1+1728*.999/(10*1.001)):.4f}..{VHI:.4f} V; FB 113%={VHI*1.13:.4f} V','不含偏流、温漂、故障及动态项')
calc('independent trip','U10 25C 1.223..1.260 V; 3x499k/10k ±0.1%',
     f'{1.223*(1+149.7*.999/1.001):.4f}..{1.26*(1+149.7*1.001/.999):.4f} V','CLR_N 传播延迟、失调、供电及复位竞争')
calc('SW repetitive','SWoff=Vhigh+0.85; CS 93..107mV / R26 ±1%',
     f'{VHI+.85:.4f} V before ringing; CS {.093/.09191:.3f}..{.107/.09009:.3f} A','门源反摆及寄生 L·di/dt 未定，85–115 kHz 需高频审查')
calc('loss of regulation','190.26V start, C=3.76uF, 10W net injection for 1/5ms',
     ', '.join(f'{sqrt(190.26**2+2*10*t/3.76e-6):.3f} V' for t in [.001,.005]),'示例延时能量，实际功率、钳位与响应时间未知')
calc('cathode CE short','gas drop assumed zero, 2x11k -1%, bus high',
     f'{VHI/21.78:.4f} mA; {VHI**2/21780:.4f} W per chain','持续亮或异常放电，需查阳极电阻热降额')
calc('cathode CB short','collector drives 3.3k + 22k anode chain, gas=0, logic clamp=0, -1%',
     f'{VHI/(25.3*.99):.4f} mA if emitter path lost','组合注入代理，实际 B-E 分流、逻辑钳位、UART 回流未知')
calc('cathode open','K charged toward anode; B/E near zero',f'{VHI:.4f} V static screen','断续点火及多阴极耦合峰值未知')
for v in [VHI,250]:
    calc('energy '+str(round(v,3)),'nominal 4.8uF, sample high 5.74uF',
         f'{.0024*v*v:.3f} / {.00287*v*v:.3f} mJ','仅母线电容，不含适配器持续供能')
for strings in [2,1]:
    tau=444400/strings*5.74e-6
    calc(f'discharge {strings} strings','isolated 250 V, 5.74uF, 440k +1% each; dividers ignored',
         f'tau={tau:.4f}s; 1s={250*exp(-1/tau):.3f} V; 5s={250*exp(-5/tau):.3f} V; 30V at {tau*log(250/30):.3f}s',
         '30 V 仅比较点。输入回灌、双断路或电容回升时无此保证')
calc('bleeder mate short','250V across 220k -1%',f'{250**2/217.8:.3f} mW','超过 0.25 W 和 200 V 筛查，校核冗余串数和热故障')
calc('humidity / coating void','10Mohm leakage across R32 at Vref=1V; 1Mohm across bus at 250V',
     f'{1+1728*(1/10+1/10000):.4f} V setpoint; 250uA / 62.5mW','非线性炭化及持续凝露不可按固定泄漏预测，撤销 Type 1 信用')
calc('flying wire','anode wire via 22k at Vhigh; upstream HVx via 100 ohm -5%',
     f'{VHI/21.78:.3f} mA vs {VHI/95:.3f} A initial resistive proxy','飞线触壳、UART 或低压接口，弧阻及熔断 I²t 未定，需独立固定与防护')
calc('Q2 open / no PWM','Vin high -0.50 -0.85 V, U3 conducting','24.65 V feedthrough proxy','不保证失电，检查 U3 和 D6 回灌')
calc('VH 2/3 floating','nonnegative conductances to rails, each node within 0..Vhigh',
     f'0..{VHI:.4f} V per adjacent segment independently','无均压或串加，静电及电容耦合可越界')
by_case={r['case']:r for r in rows}
assert by_case['cold_full']['hiccup_count']>0 and by_case['cold_full']['trip']=='startup_deadline'
assert by_case['cold_delayed']['reg_ms'] and by_case['cold_delayed']['trip']=='none'
assert len(rows)==len({x['case'] for x in rows})
write('WORST-CASE-MATRIX.csv',rows)
