import csv, os

BASE = os.path.dirname(os.path.abspath(__file__))
I16 = os.path.join(BASE, "..", "PMR-016", "INSULATION.csv")
L17 = os.path.join(BASE, "..", "PMR-017", "layers.csv")
OUT_PATHS = os.path.join(BASE, "paths.csv")
OUT_PAIRS = os.path.join(BASE, "pairs.csv")


def num(s):
    s = (s or "").strip()
    if s == "":
        return None
    try:
        return float(s)
    except ValueError:
        return s


def fmt(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return v


# ---- 读 PMR-016 ----
with open(I16, encoding="utf-8-sig", newline="") as f:
    ins = list(csv.DictReader(f))

# 逐 ID 1..47 严格 join，缺行保留
ins_by_id = {}
for r in ins:
    rid = (r.get("ID") or "").strip()
    if rid != "" and rid not in ins_by_id:
        ins_by_id[rid] = r

# ---- 读 PMR-017 ----
with open(L17, encoding="utf-8-sig", newline="") as f:
    lay = list(csv.DictReader(f))

lay_by_id = {}
for r in lay:
    rid = (r.get("ID") or "").strip()
    if rid != "":
        lay_by_id[rid] = r


def classify(mp):
    if mp is None or isinstance(mp, str):
        return "缺pert"
    if mp < 1.5:
        return "L1(<1.5)"
    if mp < 2.0:
        return "L2(<2)"
    return "L3(>=2)"


# ---- paths: 严格 47 行，保留原字段 ----
paths_rows = []
pair_first = {}  # (板, 无向网A, 无向网B) -> 首行

path_fields = [
    "ID", "无向首ID", "板", "实例", "分组", "网A", "网B", "层", "网A器件引脚", "网B器件引脚",
    "条件差压V", "实际差压", "类型", "旧铜距mm", "旧敏感mm", "新铜距mm", "新敏感mm", "敏感增量mm",
    "新对象A", "新对象B", "公差", "设计要求", "后果", "处置", "缺口", "状态", "证据",
    # 关联/核验
    "首ID", "F_ids", "F_orig", "F_pert", "B_ids", "B_orig", "B_pert",
    "reg_layer", "reg_layer_pert", "reg_pert_ok", "small_layer", "small_pert", "min_pert",
    "小层pert非空", "关联状态", "HOLD",
]

for i in range(1, 48):
    sid = str(i)
    a = ins_by_id.get(sid)          # PMR-016 行（可能缺）
    b = lay_by_id.get(sid)          # PMR-017 行（可能缺）

    row = {}
    # 保留 PMR-016 原字段（缺行则空）
    for f in path_fields[:27]:
        if a is not None:
            row[f] = a.get(f, "")
        else:
            row[f] = ""
    # 保留 PMR-017 原字段
    for f in ["首ID", "F_ids", "F_orig", "F_pert", "B_ids", "B_orig", "B_pert",
              "reg_layer", "small_layer", "small_pert", "HOLD"]:
        row[f] = (b.get(f, "") if b is not None else "")

    reg_layer = (row.get("reg_layer") or "").strip()
    reg_pert = None
    reg_pert_ok = ""
    if b is not None and reg_layer in ("F", "B"):
        reg_col = reg_layer + "_pert"
        reg_pert = num(b.get(reg_col))
        reg_pert_ok = "OK" if not (reg_pert is None or isinstance(reg_pert, str)) else "缺/非法"

    f_p = num(b.get("F_pert")) if b is not None else None
    b_p = num(b.get("B_pert")) if b is not None else None
    small_pert = num(b.get("small_pert")) if b is not None else None

    both = [x for x in (f_p, b_p) if not (x is None or isinstance(x, str))]
    two_nonempty = (len(both) == 2)
    min_pert = min(both) if both else None
    small_ok = ""
    if two_nonempty and small_pert is not None and not isinstance(small_pert, str):
        small_ok = "OK" if abs(small_pert - min_pert) < 1e-9 else "不一致"
    elif not two_nonempty:
        small_ok = "缺层"
    else:
        small_ok = "small缺"

    if a is None and b is None:
        astat = "双侧缺行"
    elif a is None:
        astat = "缺PMR-016"
    elif b is None:
        astat = "缺PMR-017"
    else:
        astat = "已关联"

    row["reg_layer_pert"] = fmt(reg_pert)
    row["reg_pert_ok"] = reg_pert_ok
    row["min_pert"] = fmt(min_pert)
    row["小层pert非空"] = "是" if two_nonempty else "否"
    row["关联状态"] = astat
    row["分类"] = classify(min_pert)

    assert len(ins)==len(lay)==len(ins_by_id)==len(lay_by_id)==47
    assert all(a[k]==b[k] for k in ("板","网A","网B")) and a["层"]==reg_layer
    assert abs(reg_pert-float(a["新敏感mm"]))<1e-6 and small_pert==min_pert and num(b[b["small_layer"]+"_pert"])==min_pert
    assert b["首ID"]==a["无向首ID"] and b["HOLD"]=="HOLD"
    paths_rows.append(row)

    # pairs 首行：按 板 + 排序网络 去重
    if a is not None:
        net_a = (a.get("网A") or "").strip()
        net_b = (a.get("网B") or "").strip()
        key = (a.get("板", ""), tuple(sorted((net_a, net_b))))
        if key not in pair_first:
            pair_first[key] = row

# ---- pairs: 39 行 ----
pairs_rows = [pair_first[k] for k in sorted(pair_first.keys(), key=lambda x: (x[0], x[1]))]
assert len(paths_rows) == 47, len(paths_rows)
assert len(pairs_rows) == 39, len(pairs_rows)

with open(OUT_PATHS, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=path_fields + ["分类"])
    w.writeheader()
    w.writerows(paths_rows)

with open(OUT_PAIRS, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=path_fields + ["分类"])
    w.writeheader()
    w.writerows(pairs_rows)
