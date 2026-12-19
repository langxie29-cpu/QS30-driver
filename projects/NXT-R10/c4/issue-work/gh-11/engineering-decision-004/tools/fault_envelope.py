#!/usr/bin/env python3
"""ED004 离线敏感性分析：独立 OVP 传播延时 + 电容有效值 对 C32(额定250V) 过压风险。
仅离线工程计算；HOLD 保留。额定值非安全限值; 未含热/箝位/损坏; 过额定后数值不代表真实器件。
"""
import csv, itertools, math

RATING_V = 250.0
U0_LIST = [183.9403, 190.2596]            # V, 初始门槛
C_LIST = [3.76, 4.8, 5.74]                 # uF, 有效电容
P_LIST = [5.0, 10.0]                       # W, 关断前恒定净注入
T_LIST = [0.0, 0.1, 1.0, 2.0, 5.0]         # ms, 总延时
L_H = 242e-6                               # H, 独立剩余电感
I_A = 1.1                                  # A
E_LIST = [0.5 * L_H * I_A * I_A, 0.0]      # J, 独立能量包(与P*t不重复假设)

def end_v(u0, c_f, p_w, t_s, e_j):
    """电容储能: 0.5*C*(U^2-U0^2) = P*t + E"""
    return math.sqrt(u0 * u0 + 2.0 * (p_w * t_s + e_j) / c_f)

def t_to_rating_ms(u0, c_f, p_w, e_j):
    """从初始到 250V 的延时数学交点（不可作为保护设计限值）, 需先扣掉 E。无交点返回 -1。"""
    if p_w <= 0.0:
        return -1.0
    need = 0.5 * c_f * (RATING_V ** 2 - u0 ** 2) - e_j
    if need < 0.0:
        return 0.0
    return 1000.0 * need / p_w

def main():
    rows = []
    for u0, c_uF, p_w, t_ms, e_j in itertools.product(U0_LIST, C_LIST, P_LIST, T_LIST, E_LIST):
        c_f = c_uF * 1e-6
        ev = end_v(u0, c_f, p_w, t_ms * 1e-3, e_j)
        rows.append({
            "u0_V": "%.4f" % u0,
            "C_uF": "%g" % c_uF,
            "P_W": "%g" % p_w,
            "delay_ms": "%g" % t_ms,
            "packet_mJ": "%.5f" % (e_j * 1e3),
            "end_V": "%.4f" % ev,
            "margin_to_rating_V": "%.4f" % (RATING_V - ev),
            "time_to_rating_ms": "%.4f" % t_to_rating_ms(u0, c_f, p_w, e_j),
            "decision": "HOLD",
        })
    cols = ["u0_V", "C_uF", "P_W", "delay_ms", "packet_mJ", "end_V",
            "margin_to_rating_V", "time_to_rating_ms", "decision"]
    with open("FAULT-ENVELOPE.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols,lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return rows

if __name__ == "__main__":
    rows = main()
    assert len(rows) == 120, len(rows)
    assert any(float(r["margin_to_rating_V"]) < 0 for r in rows)
    assert all(r["decision"] == "HOLD" for r in rows)
    print("rows=%d, over_rating=%d, HOLD=all" % (
        len(rows), sum(1 for r in rows if float(r["margin_to_rating_V"]) < 0)))
