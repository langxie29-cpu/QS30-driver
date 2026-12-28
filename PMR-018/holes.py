#!/usr/bin/env python3
import hashlib
import json
import sys
from pathlib import Path

TOL = 0.00051

def main():
    holes = {}
    with open('../PMR-016/regression/geometry.json') as f:
        geo = json.load(f)

    base = Path(sys.argv[1])

    for b, d in geo.items():
        # 每板：从铜层数据取所有 FB 的 via/pad 参考点
        ref = [tuple(e[4][:2]) for e in d['copper']
               if e[2] == 'FB' and e[3] in ('via', 'pad')]

        # 读该板钻孔文件，X 开头行为孔位（Y 取负）
        path = base / f'NXT-{b}-PTH.drl'
        pts = []
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line.startswith('X'):
                    continue
                x, y = line[1:].split('Y')
                pts.append((float(x), -float(y)))

        # 每个钻孔点必须在 ref 中唯一匹配，并消耗该参考点
        for p in pts:
            matches = [q for q in ref
                       if abs(p[0] - q[0]) <= TOL and abs(p[1] - q[1]) <= TOL]
            assert len(matches) == 1, f'{b}: {p} matches {matches}'
            ref.remove(matches[0])

        # 所有参考点都被覆盖
        assert not ref, f'{b}: unmatched refs {ref}'

        holes[b] = dict(count=len(pts),sha256=hashlib.sha256(path.read_bytes()).hexdigest())

    out = Path('holes.json')
    with open(out, 'w') as f:
        json.dump(holes, f,indent=2)

    print('holes.json sha256:', hashlib.sha256(out.read_bytes()).hexdigest())
    for b, pts in holes.items():
        print(f'{b}: {pts["count"]} holes')

if __name__ == '__main__':
    main()
