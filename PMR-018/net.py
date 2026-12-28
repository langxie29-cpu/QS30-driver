from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from shapely import affinity
import re
import math


def copper(path):
    # 解析 Gerber 铜图形，返回 list of polygons
    apertures = {}
    cur = None
    region = False
    region_pts = []
    xs = []
    ys = []
    pos = (0.0, 0.0)
    interpolation = None

    def make_aperture(defn):
        # defn: 如 "C,0.25" 或 "R,1.0X2.0"
        parts = defn.split(",")
        kind = parts[0]
        if kind == "C":
            d = float(parts[1])
            return ("C", d / 2.0)
        if kind == "R":
            w, h = [float(v) for v in parts[1].split("X")]
            return ("R", w, h)
        if kind == "O":
            w, h = [float(v) for v in parts[1].split("X")]
            return ("O", w, h)
        if kind == "RoundRect":
            # RoundRect,半径Xx1Xy1Xx2Xy2Xx3Xy3Xx4Xy4X0*
            vals = [float(v) for v in parts[1].split("X")]
            # 以 "X" 分拆: 半径, x1,y1,x2,y2,x3,y3,x4,y4
            vals = parts[1].split("X")
            r = float(vals[0])
            corners = [(float(vals[1 + 2 * i]), float(vals[2 + 2 * i])) for i in range(4)]
            return ("RR", r, corners)
        raise ValueError("unsupported aperture %s" % defn)

    def aperture_polygon(ap, cx, cy):
        # 经过 -y 镜像后使用
        kind = ap[0]
        if kind == "C":
            r = ap[1]
            return Point(cx, cy).buffer(r, quad_segs=16)
        if kind == "R":
            w, h = ap[1], ap[2]
            return Polygon([(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2),
                            (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)])
        if kind == "O":
            w, h = ap[1], ap[2]
            r = min(w, h) / 2.0
            if w >= h:
                a = LineString([(cx - (w / 2 - r), cy), (cx + (w / 2 - r), cy)])
            else:
                a = LineString([(cx, cy - (h / 2 - r)), (cx, cy + (h / 2 - r))])
            return a.buffer(r, quad_segs=16)
        if kind == "RR":
            r, corners = ap[1], ap[2]
            # 输入角点圆心已反 y
            cpts = [(cx+x, cy-y) for (x, y) in corners]
            hull = Polygon(cpts).convex_hull
            return hull.buffer(r, quad_segs=16)
        raise ValueError("unsupported aperture")

    def stroke_poly(p0, p1, ap):
        # 圆笔画
        kind = ap[0]
        if kind != "C":
            # 非圆孔径 D01 不支持，按错误
            raise ValueError("stroke only supported for circular aperture")
        r = ap[1]
        if p0 == p1:
            return Point(*p0).buffer(r, quad_segs=16)
        line = LineString([p0, p1])
        return line.buffer(r, quad_segs=16)

    def flush():
        nonlocal region_pts
        if region and len(region_pts) >= 3:
            poly = Polygon(region_pts)
            if not poly.is_empty:
                xs.append(poly)
        region_pts = []

    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            if line.startswith(("G04","0 ","1,1,","20,1,","4,1,")) or line=="M02*": continue
            if line.startswith("%LPC"): raise ValueError(line)
            if line.startswith("%"):
                if line.startswith("%ADD"):
                    m = re.match(r"%ADD(\d+)([^*]+)\*%", line)
                    if not m:
                        raise ValueError("bad ADD: " + line)
                    code = int(m.group(1))
                    apertures[code] = make_aperture(m.group(2))
                # 其他属性/宏忽略
                continue

            # 去 * 结尾
            line = line.rstrip("*")
            if not line:
                continue

            # G36 / G37 区域
            if line == "G36":
                flush()
                region = True
                continue
            if line == "G37":
                flush()
                region = False
                continue

            # G93 单四象限等忽略（属性）
            # 处理 D 命令、X/Y、G01/G02/G03
            if re.search(r"G0?2|G0?3", line):
                raise ValueError("arc not supported: " + line)

            # 提取坐标与命令
            m = re.match(r"^(?:G0?1)?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I[-+]?\d+)?(?:J[-+]?\d+)?(?:D(\d+))?(?:G0?[0-9]+)?$", line)
            if not m:
                # 可能为 D10 选孔径
                m2 = re.match(r"^D(\d+)$", line)
                if m2:
                    d = int(m2.group(1))
                    if d >= 10:
                        cur = apertures[d]
                        continue
                    else:
                        # D01/02/03 裸命令
                        pass
                else:
                    raise ValueError("unsupported command: " + line)
            # 解析 X/Y
            xm = re.search(r"X(-?\d+)", line)
            ym = re.search(r"Y(-?\d+)", line)
            dm = re.search(r"D(\d+)", line)
            nx, ny = pos
            if xm:
                nx = int(xm.group(1)) / 1e6
            if ym:
                ny = -int(ym.group(1)) / 1e6  # 取负 y
            if dm:
                d = int(dm.group(1))
                if d == 1:  # 画线
                    if region:
                        region_pts.append((nx, ny))
                    else:
                        if cur is None:
                            raise ValueError("no aperture selected")
                        xs.append(stroke_poly(pos, (nx, ny), cur))
                elif d == 2:  # 移动
                    if region: region_pts.append((nx,ny))
                elif d == 3:  # 闪
                    if cur is None:
                        raise ValueError("no aperture selected")
                    xs.append(aperture_polygon(cur, nx, ny))
                elif d >= 10:
                    cur = apertures[d]
                else:
                    raise ValueError("unsupported D code: %d" % d)
            pos = (nx, ny)

    geom = unary_union(xs)
    # 转为 list of polygons（外部提网）
    result = []
    if geom.is_empty:
        return result
    if geom.geom_type == "Polygon":
        result.append(geom)
    elif geom.geom_type == "MultiPolygon":
        result.extend(list(geom.geoms))
    else:
        # 可能是 GeometryCollection
        for g in getattr(geom, "geoms", []):
            if g.geom_type == "Polygon":
                result.append(g)
            elif g.geom_type == "MultiPolygon":
                result.extend(list(g.geoms))
    return result
