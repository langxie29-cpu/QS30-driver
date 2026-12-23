import os

# 参数组合：延时(us) × Cdown(uF)
delays = [30, 80]
cdowns = [2.52, 6.0, 10.0]

# 固定参数
Cbus = 3.008e-6
Vbus_ic = 173.8
Vdet = 192.9
Pconst = 35.0
Ctail = 242e-6
Vtail = 1.5
Vdown = 26.4

for d in delays:
    for cd in cdowns:
        # 尾能换算为瓦（能量/注入时间10us）
        E_tail = 0.5 * (cd * 1e-6) * (Vdown ** 2) + 0.5 * Ctail * (Vtail ** 2)
        P_tail = E_tail / 10e-6

        fname = f"d{d}_c{str(cd).replace('.', 'p')}.cir"
        datname = fname.replace('.cir', '.dat')

        lines = []
        lines.append("* independent heterogeneous series cut screening only")
        lines.append(f"Cbus bus 0 {Cbus:.6g} ic={Vbus_ic}")
        lines.append("Rleak bus 0 1e12")
        lines.append(f"Bcmp a 0 V=(v(bus)>{Vdet})?1:0")
        lines.append(f"Tdelay a 0 b 0 Z0=50 TD={d}u")
        lines.append("Rmatch b 0 50")
        lines.append("Bl 0 h I=(v(b)>0.5 && v(h)<1)?0.01:0")
        lines.append("Ch h 0 1n ic=0")
        lines.append("Rh h 0 1e12")
        lines.append("Bcut cut 0 V=(1*v(h)>0.5)?1:0")
        lines.append(f"Bfault 0 bus I=(v(cut)<0.5)?{Pconst}/max(v(bus),1):0")
        lines.append("Tpacket cut 0 done 0 Z0=50 TD=10u")
        lines.append("Rpacket done 0 50")
        lines.append(f"Btail 0 bus I=(v(cut)>0.5 && v(done)<0.5)?{P_tail:.6g}/max(v(bus),1):0")
        lines.append(".tran .05u 1m 0 .05u uic")
        lines.append(".control")
        lines.append("run")
        lines.append(f"wrdata {datname} v(bus) v(cut)")
        lines.append("quit")
        lines.append(".endc")
        lines.append(".end")

        with open(fname, "w") as f:
            f.write("\n".join(lines) + "\n")