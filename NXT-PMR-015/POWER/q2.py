import csv
import math
import os
import sys

# 离线确定性分析：仅读取当前目录 soa.csv，生成 q2.csv。
# 200V 仅用于内部筛查/预算换算，不构成任何放行结论。

INPUT_FILE = "soa.csv"
OUTPUT_FILE = "q2.csv"

FREQ_HZ = 115000.0
TA_C = 60.0
TJ_TARGET_C = 140.0
RJC = 0.83
RCS = 2.0
PCOND_REPEAT_W = 0.725625
P_EXTRA_UNALLOCATED_W = 1.0
RSA_CASE_C = 10.0
EON_ASSUMED_UJ = [0.0, 10.0, 25.95645]
V_SCREEN = 200.0


def fail(msg):
    print("失败：" + msg)
    sys.exit(1)


def read_soa(path):
    if not os.path.isfile(path):
        fail("当前目录缺少 soa.csv")
    rows = []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            fail("soa.csv 无表头")
        required = ["case", "t_s", "V_V", "I_A"]
        for name in required:
            if name not in reader.fieldnames:
                fail("soa.csv 缺少列：" + name)
        for idx, row in enumerate(reader, start=2):
            try:
                case = row["case"].strip()
                t_s = float(row["t_s"])
                v_v = float(row["V_V"])
                i_a = float(row["I_A"])
            except Exception:
                fail("soa.csv 第%d行数值解析失败" % idx)
            if not (math.isfinite(t_s) and math.isfinite(v_v) and math.isfinite(i_a)):
                fail("soa.csv 第%d行存在非有限数值" % idx)
            rows.append((case, t_s, v_v, i_a))
    if not rows:
        fail("soa.csv 无数据行")
    return rows


def trapezoid_energy(rows):
    # 对 case=max 原轨迹按时间梯形积分 V*I，得到能量（焦耳）。
    if len(rows) < 2:
        fail("case=max 轨迹点数不足，无法梯形积分")
    energy_j = 0.0
    for k in range(1, len(rows)):
        t0, v0, i0 = rows[k - 1][1], rows[k - 1][2], rows[k - 1][3]
        t1, v1, i1 = rows[k][1], rows[k][2], rows[k][3]
        dt = t1 - t0
        if dt < 0.0:
            fail("case=max 轨迹时间非单调递增")
        p0 = v0 * i0
        p1 = v1 * i1
        energy_j += 0.5 * (p0 + p1) * dt
    return energy_j


def main():
    rows = read_soa(INPUT_FILE)

    cases = sorted(set(r[0] for r in rows))
    if "max" not in cases:
        fail("soa.csv 中不存在 case=max")
    max_rows = [r for r in rows if r[0] == "max"]
    max_rows.sort(key=lambda r: r[1])

    # 峰值 V*I
    peak_power_w = max(r[2] * r[3] for r in max_rows)

    # 重叠时间：V>0 且 I>0 的时间跨度（首末重叠点之差）
    overlap_times = [r[1] for r in max_rows if r[2] > 0.0 and r[3] > 0.0]
    if overlap_times:
        overlap_time_s = max(overlap_times) - min(overlap_times)
    else:
        overlap_time_s = 0.0

    # 末端：最后一点的 V、I、V*I
    end_t_s = max_rows[-1][1]
    end_v_v = max_rows[-1][2]
    end_i_a = max_rows[-1][3]
    end_power_w = end_v_v * end_i_a

    # Eoff 取积分
    eoff_j = trapezoid_energy(max_rows)
    eoff_uj = eoff_j * 1e6

    # 断言 Eoff 在 25.95..25.96 微焦
    if not (25.95 <= eoff_uj <= 25.96):
        fail("Eoff=%.9f 微焦不在 25.95..25.96 微焦范围内" % eoff_uj)

    # 固定其余项：重复 Pcond + 附加未分配功耗
    p_fixed_w = PCOND_REPEAT_W + P_EXTRA_UNALLOCATED_W

    # 允许总 Eon 上限（Rsa=10，固定其余项）：
    # Tj = Ta + Ptotal * (Rjc + Rcs + Rsa)
    # Ptotal = p_fixed + (Eoff + Eon_total) * f
    # 令 Tj = Tj_target，解 Eon_total
    r_total_case = RJC + RCS + RSA_CASE_C
    p_total_limit_w = (TJ_TARGET_C - TA_C) / r_total_case
    eon_total_limit_j = (p_total_limit_w - p_fixed_w) / FREQ_HZ - eoff_j
    eon_total_limit_uj = eon_total_limit_j * 1e6

    # 等效 200V*Q 对应的剩余开通能量换算 nC，仅作预算：
    # 剩余开通能量 = 允许总 Eon 上限 - 假设独立 Eon
    # Q_eq = E_remaining / 200V
    out_rows = []
    for eon_uj in EON_ASSUMED_UJ:
        eon_j = eon_uj * 1e-6
        p_sw_w = (eoff_j + eon_j) * FREQ_HZ
        p_total_w = p_fixed_w + p_sw_w

        # Rsa 上限：Tj = Ta + Ptotal*(Rjc+Rcs+Rsa) <= Tj_target
        rsa_limit_c = (TJ_TARGET_C - TA_C) / p_total_w - RJC - RCS
        out_rows.append([end_t_s*1e9,overlap_time_s*1e9,peak_power_w,end_v_v,end_i_a,eoff_uj,eon_uj,p_total_w,rsa_limit_c,TA_C+p_total_w*r_total_case,eon_total_limit_uj,(eon_total_limit_uj-eon_uj)*1e3/V_SCREEN])
    with open(OUTPUT_FILE,'w',newline='') as f:
        w=csv.writer(f)
        w.writerow('end_ns positive_sample_span_ns peak_W end_V end_A off_uJ on_assumed_uJ total_W Rsa_max_K_per_W Tj_at10_C Eon_max_at10_uJ Qremaining_nC'.split())
        w.writerows(out_rows)
if __name__=='__main__':main()
