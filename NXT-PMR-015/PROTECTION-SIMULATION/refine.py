import os

OUT = os.path.dirname(os.path.abspath(__file__))

def fmt(x):
    return ("%.12g" % x)

def build_case(name, branch, vin, p, cdown, delay_a, delay_b, cgate_b):
    # branch: 'A' or 'B' alive
    if branch == 'A':
        rh = 3 * 499e3 * 1.0015
        rl = 20e3 * 0.9985
        vth = 2.5 * 1.002 + 0.008 + 0.020
        delay = delay_a
        cgate = 8e-9
        vgate_ic = 10.0
        rgate = 1e3
        igate = 10e-3
        gate_model = False
    else:
        rh = 3 * 249e3 * 1.0015
        rl = 10e3 * 0.9985
        vth = 2.5 * 1.0015 + 0.016 + 0.020
        delay = delay_b
        cgate = cgate_b
        vgate_ic = 10.0
        rgate = 1e3
        igate = 10e-3
        gate_model = True

    cbus = 3.008e-6
    vbus_ic = 173.8
    csense = 100e-12
    vsense_ic = vbus_ic * rl / (rh + rl)
    isense_leak = 50e-9
    z0 = 50.0
    tdelay = delay
    tline_len = tdelay  # Td parameter
    tail_c = cdown
    tail_e = 0.5 * cdown * vin * vin + 0.5 * 242e-6 * 1.5 * 1.5 + 0.3e-3
    # PMR015-A reviewed circuit. Current orientation is INTO the bus.
    parts = [f"* {name} survivor {branch}, conditional only",
        "Cbus bus 0 3.008u ic=173.8",
        "Rleak bus 0 1e12",
        f"Bfault 0 bus I=(v(cut)<0.5)?{p}/max(v(bus),1):0",
        f"R1 bus h1 {rh/3}",f"R2 h1 h2 {rh/3}",f"R3 h2 sense {rh/3}",
        f"Rlow sense 0 {rl}",f"Csense sense 0 100p ic={vsense_ic}",
        "Isense sense 0 50n",
        f"Braw raw 0 V=(v(sense)>{vth})?1:0",
        "Bl 0 l I=(v(raw)>0.5 && v(l)<1)?0.05:0",
        "Cl l 0 1n ic=0","Rl l 0 1e12",
        "Bhold hold 0 V=(v(l)>0.5)?1:0",
        f"Tchain hold 0 waitout 0 Z0=50 TD={delay}","Rw waitout 0 50"]
    if gate_model and name.startswith("B2"):
        # Idealized controlled clamp. 680 ohm source and gate pull, 10V initial.
        parts+=["Bdrive 0 sg I=(v(waitout)<0.5)?0.01470588235:0",f"Cg sg 0 {cgate} ic=10","Rg sg 0 680","Bcut cut 0 V=(v(sg)<0.4)?1:0"]
    elif gate_model:
        parts+=["Bdrive 0 sg I=(v(waitout)<0.5)?0.01:0",f"Cg sg 0 {cgate} ic=10","Rg sg 0 1k","Bcut cut 0 V=(v(sg)<1)?1:0"]
    else:
        parts+=["Bcut cut 0 V=(v(waitout)>0.5)?1:0"]
    parts+=["Tend cut 0 done 0 Z0=50 TD=10u","Rend done 0 50",
        f"Btail 0 bus I=(v(cut)>0.5 && v(done)<0.5)?{tail_e/1e-5}/max(v(bus),1):0",
        ".tran 0.05u 1m 0 0.025u uic",".control","run",
        f"wrdata {name}.dat v(bus) v(sense) v(raw) v(cut) v(done)","quit",".endc",".end"]
    return "\n".join(parts)+"\n"

cases = []

# A branch cases
cases.append(("caseA_vin26p4_p39p6", 'A', 26.4, 39.6, 2.52e-6, 30e-6, 2e-6, 8e-9))
cases.append(("caseA_vin21_p25", 'A', 21.0, 25.0, 2.52e-6, 30e-6, 2e-6, 8e-9))
cases.append(("caseA_vin26p4_p60", 'A', 26.4, 60.0, 2.52e-6, 30e-6, 2e-6, 8e-9))
cases.append(("caseA_vin26p4_p39p6_delay100u", 'A', 26.4, 39.6, 2.52e-6, 100e-6, 2e-6, 8e-9))

# B branch cases
cases.append(("caseB_vin26p4_p39p6", 'B', 26.4, 39.6, 1.32e-6, 30e-6, 2e-6, 8e-9))
cases.append(("caseB_vin21_p25", 'B', 21.0, 25.0, 1.32e-6, 30e-6, 2e-6, 8e-9))
cases.append(("caseB_vin26p4_p60", 'B', 26.4, 60.0, 1.32e-6, 30e-6, 2e-6, 8e-9))
cases.append(("caseB_vin26p4_p39p6_cgate40n", 'B', 26.4, 39.6, 1.32e-6, 30e-6, 2e-6, 40e-9))

cases=[("B2_12n",'B',26.4,39.6,1.32e-6,30e-6,2e-6,12e-9),
       ("B2_40n",'B',26.4,39.6,1.32e-6,30e-6,2e-6,40e-9),
       ("B2_60W",'B',26.4,60.,1.32e-6,30e-6,2e-6,12e-9)]
names = set()
for c in cases:
    assert c[0] not in names, "duplicate name"
    names.add(c[0])

for c in cases:
    name = c[0]
    netlist = build_case(*c)
    path = os.path.join(OUT, name + ".cir")
    with open(path, "w", encoding="ascii") as f:
        f.write(netlist)

# B2.csv parameter index
csv_lines = ["name,branch,vin,p,cdown,delay_a,delay_b,cgate_b,netlist,dat"]
for c in cases:
    name, branch, vin, p, cdown, da, db, cg = c
    csv_lines.append("%s,%s,%s,%s,%s,%s,%s,%s,%s.cir,%s.dat" % (
        name, branch, fmt(vin), fmt(p), fmt(cdown), fmt(da), fmt(db), fmt(cg), name, name))
with open(os.path.join(OUT, "B2.csv"), "w", encoding="ascii") as f:
    f.write("\n".join(csv_lines) + "\n")

print("generated 3 netlists and B2.csv in", OUT)
