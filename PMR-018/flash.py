#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""离线核对 Gerber 焊盘与参考 geometry / summary 的一致性。"""
from __future__ import annotations  # 若环境较旧可删

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

# X/Y 坐标：带符号整数，可选负号
RE_XY = re.compile(r'X([+-]?\d+)Y([+-]?\d+)D03\*')
RE_X = re.compile(r'X([+-]?\d+)')
RE_Y = re.compile(r'Y([+-]?\d+)')


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def parse_pad_id(p_obj_fields: str):
    """%TO.P,C20,1*% -> 'C20.1'；取前两段。"""
    parts = p_obj_fields.split(',')
    if len(parts) < 2:
        return None
    return parts[0].strip() + '.' + parts[1].strip()


def parse_gerber(path: Path, layer: str):
    """
    逐行解析一个 gerber 文件，返回 (Counter(焊盘多集), 解析统计dict)。
    焊盘元组: (标号.脚号, net, 层, x_nm, y_nm)
    """
    counter = Counter()
    pad_id = None       # 当前 %TO.P 指定的焊盘ID（None 表示未设置/已重置）
    net = None          # 当前 %TO.N 指定的 net
    has_pobj = False    # 当前是否有 TO.P 定义（D03 才算焊盘）

    with path.open('r', encoding='utf-8', errors='replace') as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue

            # 重置
            if line.startswith('%TD') and line.endswith('%'):
                pad_id = None
                net = None
                has_pobj = False
                continue

            # TO.P
            if line.startswith('%TO.P,') and line.endswith('%'):
                # line[6:-2].split(',') 前两段拼 C20.1
                body = line[6:-2]
                pad_id = parse_pad_id(body)
                has_pobj = pad_id is not None
                continue

            # TO.N
            if line.startswith('%TO.N,') and line.endswith('%'):
                body = line[6:-2].split(',')[0].strip() if len(line) > 6 else ''
                net = body
                continue

            # D03 焊盘闪光
            if 'D03' in line:
                if not has_pobj or pad_id is None:
                    continue  # 没有 TO.P 的 D03 不算焊盘
                mx = RE_X.search(line)
                my = RE_Y.search(line)
                if not mx or not my:
                    continue
                x_nm = int(mx.group(1))
                y_nm = -int(my.group(1))  # Y 取负
                counter[(pad_id, net, layer, x_nm, y_nm)] += 1
                continue

    return counter


def split_net_ref_items(board_ref: dict):
    """把参考 geometry 的 copper 中 pad 项拆成 (pad_id, net, layer, x_nm, y_nm) 列表。"""
    out = []
    copper = board_ref.get('copper', [])
    for item in copper:
        # [标号.脚号, net, F或B, pad, [x_mm,y_mm,...], 半径]
        if len(item) < 5:
            continue
        pad_id, net, layer, pad, coords = item[0], item[1], item[2], item[3], item[4]
        if pad != 'pad':
            continue
        origin_fn = item[5].get('origin_fn') if isinstance(item[5], dict) else None
        # 取 x_mm,y_mm 坐标；也兼容 origin_fn 为空或 None
        if origin_fn in ('None', None, '', 'nan'):
            origin_fn = None
        if not isinstance(coords, (list, tuple)) or len(coords) < 2:
            continue
        x_mm, y_mm = coords[0], coords[1]
        x_nm = int(round(float(x_mm) * 1e6))
        y_nm = int(round(float(y_mm) * 1e6))
        layers = ['F', 'B'] if layer == 'FB' else [layer]
        for lyr in layers:
            out.append((pad_id, net, lyr, x_nm, y_nm))
    return out


def list_gerber_files(gerber_dir: Path):
    """返回 (文件名, 层) 列表：*.gtl -> F, *.gbl -> B。"""
    result = []
    for p in sorted(gerber_dir.iterdir()):
        if not p.is_file():
            continue
        low = p.name.lower()
        if low.endswith('.gtl'):
            result.append((p.name, 'F'))
        elif low.endswith('.gbl'):
            result.append((p.name, 'B'))
    return result


def main(argv):
    if len(argv) != 3:
        print(f'用法: {argv[0]} <板名> <checks目录>', file=sys.stderr)
        return 2

    board = argv[1]
    base = Path.cwd()
    gerber_dir = Path(argv[2]) / board / 'gerber'
    summary_path = base / '..' / 'PMR-017' / 'checks' / 'summary.json'
    geometry_path = base / '..' / 'PMR-016' / 'regression' / 'geometry.json'

    out_path = base / f'flash-{board}.json'
    errors = []
    detail = {'board': board, 'checks': {}, 'diff': {}}

    # ---------- 1. hash 校验 ----------
    summary = {}
    try:
        summary = json.loads(summary_path.read_text(encoding='utf-8'))
    except Exception as e:
        errors.append(f'读取 summary.json 失败: {e}')

    ref_hashes = {}
    if isinstance(summary, dict):
        ref_hashes = summary.get(board, {}).get('gerber', {}) if isinstance(summary.get(board), dict) else {}

    hash_results = {}
    gerber_files = list_gerber_files(gerber_dir)

    if not gerber_files:
        errors.append(f'gerber 目录无 .gtl/.gbl 文件: {gerber_dir}')

    for name in sorted(ref_hashes):
        p = gerber_dir / name
        actual = sha256_of(p)
        expected = ref_hashes.get(name)
        ok = (expected is not None and expected.lower() == actual.lower())
        hash_results[name] = {'actual': actual, 'expected': expected, 'match': ok}
        if expected is None:
            errors.append(f'hash: 文件名 {name} 在 summary.json 中缺失')
        elif not ok:
            errors.append(f'hash: {name} 不匹配 (expect={expected}, actual={actual})')

    # summary 里多出的文件（可选提示）
    actual_names = {p.name for p in gerber_dir.iterdir()}
    assert len(ref_hashes)==10 and actual_names==set(ref_hashes)
    for n in ref_hashes:
        if n not in actual_names:
            errors.append(f'hash: summary.json 中 {n} 在 gerber 目录不存在')

    detail['checks']['hash'] = hash_results

    # ---------- 2. 解析 gerber 焊盘 ----------
    actual_counter = Counter()
    per_file = {}
    for name, layer in gerber_files:
        c = parse_gerber(gerber_dir / name, layer)
        per_file[name] = sum(c.values())
        actual_counter += c

    detail['checks']['actual_pads'] = {
        'total': sum(actual_counter.values()),
        'per_file': per_file,
    }

    # ---------- 3. 参考 geometry 焊盘 ----------
    expected_counter = Counter()
    try:
        geometry = json.loads(geometry_path.read_text(encoding='utf-8'))
        board_ref = geometry.get(board, {})
        for tup in split_net_ref_items(board_ref):
            expected_counter[tup] += 1
    except Exception as e:
        errors.append(f'读取 geometry.json 失败: {e}')

    detail['checks']['expected_pads'] = {'total': sum(expected_counter.values())}

    # ---------- 4. 多集比较 ----------
    missing = actual_counter - expected_counter  # 实际多出
    extra = expected_counter - actual_counter    # 参考多出
    if missing or extra:
        errors.append('焊盘多集不匹配')

    def fmt(t):
        return f'{t[0]}|net={t[1]}|layer={t[2]}|x={t[3]}|y={t[4]}'

    detail['diff'] = {
        'actual_extra': [{'key': fmt(k), 'count': v} for k, v in sorted(missing.items())],
        'expected_missing': [{'key': fmt(k), 'count': v} for k, v in sorted(extra.items())],
    }

    detail['errors'] = errors
    detail['status'] = 'ok' if not errors else 'mismatch'

    out_path.write_text(json.dumps(detail, ensure_ascii=False, indent=2), encoding='utf-8')

    print(f"[{board}] 实际焊盘={sum(actual_counter.values())} 参考焊盘={sum(expected_counter.values())}")
    if errors:
        print('存在差异/错误:')
        for e in errors:
            print('  -', e)
        for k, v in sorted(missing.items()):
            print(f'  实际多出: {fmt(k)} x{v}')
        for k, v in sorted(extra.items()):
            print(f'  参考多出: {fmt(k)} x{v}')
        print(f'已写 {out_path}')
        return 1

    print('全部一致')
    print(f'已写 {out_path}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
