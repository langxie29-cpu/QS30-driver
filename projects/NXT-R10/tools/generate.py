"""Generate editable KiCad 9 schematics and the per-reference BOM."""
from collections import defaultdict
import csv
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from design import PINS, boards

ROOT = Path(__file__).resolve().parents[1]
TYPES = {"p": "passive", "i": "input", "o": "output", "pi": "power_in",
         "po": "power_out", "od": "open_collector", "n": "no_connect", "b": "bidirectional"}
GRID = 1.27


def uid(*items):
    return str(uuid5(NAMESPACE_URL, "sigma/nxt-r10/" + "/".join(map(str, items))))


def q(value):
    return json.dumps(str(value), ensure_ascii=False)


def pt(x, y):
    return f"{x:.2f} {y:.2f}"


def prop(name, value, x, y, *, hide=False):
    return (f'(property {q(name)} {q(value)} (at {pt(x,y)} 0) '
            f'(effects (font (size 1.02 1.02)){" (hide yes)" if hide else ""}))')


def pins(kind):
    specification = PINS[kind] if kind in PINS else " ".join(map(str, range(1, int(kind[1:]) + 1)))
    return [token.split(":") if ":" in token else (token, "p") for token in specification.split()]


def geometry(kind):
    pinset = pins(kind)
    if kind == "P":
        return (0, [], [(0, 0, 90)])
    left, right = [], []
    for number, (name, typ) in enumerate(pinset, 1):
        if kind.startswith("J") or typ not in {"o", "po", "od"}:
            left.append(number)
        else:
            right.append(number)
    if kind in {"R", "C", "CP", "L", "D", "D_LED", "F", "SW"}:
        left, right = [1], [2]
    height = max(len(left), len(right))
    width = 5.08 if kind in {"R", "C", "CP", "L", "D", "F", "SW"} else (12.7 if len(pinset) > 2 else 6.35)
    anchors = [None] * len(pinset)
    for column, direction in ((left, 1), (right, -1)):
        for row, number in enumerate(column):
            anchors[number-1] = (-direction * (width + 2.54), -row * 2.54, 0 if direction == 1 else 180)
    return (width, height, anchors)


def symbol(kind, footprint="", lib=False):
    width, depth, anchors = geometry(kind)
    name = ("R10:" if lib else "") + kind
    lines = [f'(symbol {q(name)} (pin_names (offset 0.65)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
             prop("Reference", kind[0], 0, 5.08),
             prop("Value", kind, 0, 2.54),
             prop("Footprint", footprint, 0, 0, hide=True)]
    lines.append(f'(symbol {q(kind + "_0_1")}')
    stroke = '(stroke (width 0.254) (type default)) (fill (type none))'
    if kind == "P":
        lines.append(f'(polyline (pts (xy 0 0) (xy 0 2.54) (xy 1.27 3.18) (xy 0 3.81) (xy -1.27 3.18) (xy 0 2.54)) {stroke})')
    elif kind in {"C", "CP"}:
        for x in (-0.76, 0.76):
            lines.append(f'(polyline (pts (xy {x} -2.54) (xy {x} 2.54)) {stroke})')
        if kind == "CP":
            lines.append(f'(polyline (pts (xy -2.54 1.40) (xy -2.54 2.54)) {stroke})')
        lines.append(f'(polyline (pts (xy {-width} 0) (xy -0.76 0)) {stroke})')
        lines.append(f'(polyline (pts (xy 0.76 0) (xy {width} 0)) {stroke})')
    elif kind in {"D", "D_LED"}:
        lines.append(f'(polyline (pts (xy -1.5 -1.6) (xy -1.5 1.6)) {stroke})')
        lines.append(f'(polyline (pts (xy -1.5 0) (xy 1.5 1.6) (xy 1.5 -1.6) (xy -1.5 0)) {stroke})')
        lines.append(f'(polyline (pts (xy {-width} 0) (xy -1.5 0)) {stroke})')
        lines.append(f'(polyline (pts (xy 1.5 0) (xy {width} 0)) {stroke})')
    elif kind in {"R", "F", "L", "SW"}:
        lines.append(f'(rectangle (start {-width} 1.27) (end {width} -1.27) {stroke})')
    else:
        lines.append(f'(rectangle (start {-width} 1.27) (end {width} {-2.54 * depth + 1.27:.2f}) {stroke})')
    lines.extend([")", f'(symbol {q(kind + "_1_1")}'])
    for number, ((name, typ), (x,y,angle)) in enumerate(zip(pins(kind), anchors, strict=True), 1):
        length = 0 if kind == "P" else 2.54
        lines.append(f'(pin {TYPES[typ]} line (at {pt(x,y)} {angle}) (length {length})'
                     f' (name {q(name)} (effects (font (size 0.90 0.90))))'
                     f' (number "{number}" (effects (font (size 0.90 0.90)))))')
    lines.extend([")", ")"])
    return "\n".join(lines)


def schematic(board):
    name = "NXT-" + board.name
    root_id = uid(name)
    kinds = sorted({part.kind for part in board.parts})
    lines = [f'(kicad_sch (version 20250114) (generator "nxt_r10") (uuid {root_id}) (paper "A1")',
             f'(title_block (title "{name} / engineering candidate") (rev "R10-C2")'
             ' (company "Sigma Laboratory") (comment 1 "DIGITAL DESIGN ONLY / FAB HOLD"))',
             "(lib_symbols", *[symbol(kind, lib=True) for kind in kinds], ")"]
    groups = defaultdict(list)
    for part in board.parts:
        groups[part.group].append(part)

    y = 20.32
    for group, parts in groups.items():
        lines.append(f'(text {q(group)} (at 22.86 {y:.2f} 0)'
                     f' (effects (font (size 2.03 2.03) (bold yes)) (justify left))'
                     f' (uuid {uid(name, group)}))')
        x = 60.96
        y += 10.16
        row_depth = 0
        for part in parts:
            width, depth, anchors = geometry(part.kind)
            depth = max(1, depth or 1)
            if x > 767:
                x, y, row_depth = 60.96, y + row_depth + 10.16, 0
            row_depth = max(row_depth, depth * 2.54)
            ref = part.ref
            lines.extend([
                f'(symbol (lib_id "R10:{part.kind}") (at {pt(x,y)} 0) (unit 1)',
                f' (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp {"yes" if part.dnp else "no"})',
                f' (uuid {uid(name, ref)})',
                prop("Reference", ref, x, y-5.08, hide=part.kind == "P"),
                prop("Value", part.value, x, y-2.54, hide=part.kind == "P"),
                prop("Footprint", part.footprint, x, y, hide=True),
                prop("MPN", part.mpn, x, y, hide=True),
                *[f'(pin "{i}" (uuid {uid(name, ref, i)}))' for i in range(1,len(anchors)+1)],
                f' (instances (project "{name}" (path "/{root_id}" (reference "{ref}") (unit 1)))))',
            ])
            for number, ((px, py, angle), net) in enumerate(zip(anchors, part.nets, strict=True), 1):
                px, py = x + px, y - py
                if net is None:
                    lines.append(f'(no_connect (at {pt(px,py)}) (uuid {uid(name, ref, number, "nc")}))')
                    continue
                lx = px - 5.08 if angle == 0 or part.kind == "P" else px + 5.08
                lines.append(f'(wire (pts (xy {pt(px,py)}) (xy {pt(lx,py)}))'
                             f' (stroke (width 0) (type default)) (uuid {uid(name, ref, number, "wire")}))')
                lines.append(f'(label {q(net)} (at {pt(lx,py)} 0) (effects (font (size 0.95 0.95)) (justify {"right" if angle == 0 or part.kind == "P" else "left"} bottom))'
                             f' (uuid {uid(name, ref, number, "net")}))')
            x += 73.66
        y += row_depth + 15.24
    if y >= 565 and board.name == "PANEL":
        lines[0] = lines[0].replace('(paper "A1")', '(paper "A0")')
    elif y >= 565:
        raise ValueError(f"{name} extends past the A1 drawing area ({y:.2f} mm)")
    lines.append(")")
    return "\n".join(lines) + "\n"


def generate():
    sections = boards()
    for b in sections:
        directory = ROOT / b.name
        directory.mkdir(exist_ok=True)
        name = "NXT-" + b.name
        (directory / f"{name}.kicad_sch").write_text(schematic(b))
        (directory / f"{name}.kicad_pro").write_text("{}\n")
        library = ["(kicad_symbol_lib (version 20241209) (generator nxt_r10)",
                   *[symbol(kind) for kind in sorted({p.kind for p in b.parts})], ")"]
        (directory / "R10.kicad_sym").write_text("\n".join(library) + "\n")
        (directory / "sym-lib-table").write_text(
            '(sym_lib_table (version 7) (lib (name "R10") (type "KiCad") (uri "${KIPRJMOD}/R10.kicad_sym") (options "") (descr "")))\n'
        )

        entries = []
        for lib in sorted({p.footprint.split(":")[0] for p in b.parts if p.footprint}):
            base = "${KIPRJMOD}/.." if lib == "R10_Review" else "${KICAD9_FOOTPRINT_DIR}"
            entries.append(f'  (lib (name "{lib}") (type "KiCad") (uri "{base}/{lib}.pretty")'
                           ' (options "") (descr ""))')
        (directory / "fp-lib-table").write_text(
            "(fp_lib_table\n  (version 7)\n" + "\n".join(entries) + "\n)\n"
        )

    with (ROOT / "PCB_BOM.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["board", "ref", "value", "mpn", "footprint", "group", "system_qty", "cost_key", "dnp"])
        for b in sections:
            for p in b.parts:
                if p.cost != "virtual":
                    writer.writerow([b.name, p.ref, p.value, p.mpn, p.footprint, p.group,
                                     0 if p.dnp else 3 if b.name == "DRV" else 1, p.cost, p.dnp])


if __name__ == "__main__":
    generate()
