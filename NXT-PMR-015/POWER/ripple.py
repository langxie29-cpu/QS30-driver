import csv, gzip, math, cmath, os

def close_1p1(x):
    try:
        v = float(x)
    except Exception:
        return False
    return abs(v - 1.1) <= 1e-6

def parse_float(x):
    try:
        return float(x)
    except Exception:
        return None

def main():
    path = "lowline.csv.gz"
    if not os.path.isfile(path):
        print("失败：未找到 lowline.csv.gz")
        return
    last = None
    with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        need = ["c_in_uF","scenario","t","rail","u","v","peak","comp","i","duty","latch","ef_latch","hiccup","tubes"]
        if reader.fieldnames is None:
            print("失败：CSV无表头")
            return
        missing = [c for c in need if c not in reader.fieldnames]
        if missing:
            print("失败：缺少列 " + ",".join(missing))
            return
        for row in reader:
            if row.get("scenario") != "stable":
                continue
            if not close_1p1(row.get("c_in_uF")):
                continue
            t = parse_float(row.get("t"))
            if t is None or t < 0.24:
                continue
            last = row
    if last is None:
        print("失败：无满足筛选条件的样本")
        return

    u = parse_float(last["u"]); v = parse_float(last["v"]); peak = parse_float(last["peak"])
    i = parse_float(last["i"]); duty = parse_float(last["duty"])
    if None in (u, v, peak, i, duty):
        print("失败：最后样本关键字段非数值")
        return
    if peak < 0 or i < 0 or duty < 0 or duty > 1:
        print("失败：最后样本参数越界")
        return

    f = 85000.0
    T = 1.0 / f
    if i <= 1e-8:
        denom = v + 0.85 - u
        if denom <= 0:
            print("失败：v+0.85-u 非正，无法计算d")
            return
        d = min(1.0 - duty, peak * 176e-6 * 85000.0 / denom)
    else:
        d = 1.0 - duty
    if d < 0:
        d = 0.0
    if d > 1:
        d = 1.0

    # 波形：归一时间[0,d]上线性由peak降到i，其他为0
    # 均值
    mean = 0.5 * (peak + i) * d
    # 交流RMS
    # ∫0^d (peak + (i-peak)*x/d)^2 dx = d*(peak^2 + peak*i + i^2)/3
    ms_total = d * (peak*peak + peak*i + i*i) / 3.0
    ac_ms = ms_total - mean*mean
    if ac_ms < -1e-12:
        print("失败：交流均方为负")
        return
    if ac_ms < 0:
        ac_ms = 0.0
    ac_rms = math.sqrt(ac_ms)

    # 傅里叶系数（周期T，归一时间x=t/T）
    # a_n = 2∫0^d w(x)cos(2πnx)dx, b_n = 2∫0^d w(x)sin(2πnx)dx
    # w(x)=peak + (i-peak)*x/d
    # 解析积分
    def coeffs(n):
        k = 2.0 * math.pi * n
        # ∫0^d (A + B x) cos(kx) dx
        # A=peak, B=(i-peak)/d
        A = peak
        B = (i - peak) / d if d > 0 else 0.0
        # ∫ cos = sin(kd)/k
        # ∫ x cos = d sin(kd)/k + (cos(kd)-1)/k^2
        if abs(k) < 1e-15:
            return 0.0, 0.0
        sin_kd = math.sin(k*d)
        cos_kd = math.cos(k*d)
        int_cos = sin_kd / k
        int_xcos = d * sin_kd / k + (cos_kd - 1.0) / (k*k)
        a = 2.0 * (A * int_cos + B * int_xcos)
        # ∫ sin = (1-cos(kd))/k
        # ∫ x sin = -d cos(kd)/k + sin(kd)/k^2
        int_sin = (1.0 - cos_kd) / k
        int_xsin = -d * cos_kd / k + sin_kd / (k*k)
        b = 2.0 * (A * int_sin + B * int_xsin)
        return a, b

    harm_rms = []
    harm_amp = []
    for n in range(1, 101):
        a, b = coeffs(n)
        amp = math.hypot(a, b)
        harm_amp.append(amp)
        harm_rms.append(amp / math.sqrt(2.0))

    harm_ms = sum(r*r for r in harm_rms)
    # Parseval: ac_ms = sum_{n>=1} (a_n^2+b_n^2)/2 = sum harm_rms^2
    remainder_ms = ac_ms - harm_ms
    if remainder_ms < -1e-9:
        print("失败：Parseval余项为负，核对失败")
        return
    if remainder_ms < 0:
        remainder_ms = 0.0
    remainder_rms = math.sqrt(remainder_ms)

    # 三个假设等效串联RLC并联分流情景
    C32 = 3.008e-6
    C33 = 0.1e-6
    ESL32 = 20e-9
    ESL33 = 2e-9
    ESR33 = 0.03
    esr32_list = [0.3, 1.0, 3.0]
    Rth = 50.0

    thermal_rows = []
    split = []
    for esr32 in esr32_list:
        c32_ms = 0.0
        for n in range(1, 101):
            w = 2.0 * math.pi * n * f
            # 串联RLC阻抗 Z = ESR + j(w*ESL - 1/(w*C))
            Z32 = complex(esr32, w*ESL32 - 1.0/(w*C32))
            Z33 = complex(ESR33, w*ESL33 - 1.0/(w*C33))
            # 并联分流：总电流I，I32 = I * Z33/(Z32+Z33)
            # 用谐波幅值作为总电流幅值
            Iamp = harm_amp[n-1]
            I32 = Iamp * Z33 / (Z32 + Z33)
            I32_rms = abs(I32) / math.sqrt(2.0)
            split.append([n,esr32,I32_rms,abs(Z33/(Z32+Z33))])
            c32_ms += I32_rms * I32_rms
        c32_rms = math.sqrt(c32_ms)
        loss = c32_ms * esr32
        temp_rise = loss * Rth
        thermal_rows.append((esr32, c32_rms, loss, temp_rise))

    with open("harmonics.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["n","freq_Hz","amp","rms"])
        for n in range(1, 101):
            w.writerow([n, n*f, harm_amp[n-1], harm_rms[n-1]])
    with open("split.csv","w",newline="") as fp:
        w=csv.writer(fp)
        w.writerow(["n","ESR32","Irms32","gain"])
        w.writerows(split)
    print("d,mean,ac_rms,harm_rms,remainder_rms",d,mean,ac_rms,math.sqrt(harm_ms),remainder_rms)
    with open("thermal.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["ESR32_ohm","C32_current_rms_A","loss_W","temp_rise_K"])
        for row in thermal_rows:
            w.writerow(row)

    print("最后样本：c_in_uF=%s scenario=%s t=%s rail=%s u=%s v=%s peak=%s comp=%s i=%s duty=%s latch=%s ef_latch=%s hiccup=%s tubes=%s" % (
        last["c_in_uF"], last["scenario"], last["t"], last["rail"], last["u"], last["v"],
        last["peak"], last["comp"], last["i"], last["duty"], last["latch"],
        last["ef_latch"], last["hiccup"], last["tubes"]))

main()
