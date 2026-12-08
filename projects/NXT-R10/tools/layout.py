"""Scale drawing and component-packing checks for the unrouted R10 review."""
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def draw():
    scale = 3
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1140" height="640" viewBox="0 0 1140 640">',
             '<rect width="1140" height="640" fill="#131815"/>',
             '<style>text{fill:#f5e9d0;font:12px sans-serif}.title{font-size:19px;font-weight:bold}.dim{fill:#d8b97d}.lv{fill:#24372e;stroke:#759985}.hv{fill:#3e291e;stroke:#d48c49}.keep{fill:#171d19;stroke:#bdb3a0;stroke-dasharray:4 3}.board{fill:#1b241f;stroke:#c9c4a9;stroke-width:1.5}.tube{fill:#33231a;stroke:#e8ae5e;stroke-width:1.5}</style>']

    def text(x, y, content, style=""):
        parts.append(f'<text x="{x}" y="{y}" class="{style}">{escape(content)}</text>')

    def rect(x, y, w, h, kind):
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" class="{kind}"/>')

    def zone_origin(ox, oy):
        def zone(x, y, w, h, label, kind):
            rect(ox+x*scale, oy+y*scale, w*scale, h*scale, kind)
            if label:
                text(ox+x*scale+5, oy+y*scale+15, label)
        return zone

    text(36, 33, "NXT-R10 • packaging and routing study", "title")
    text(36, 56, "Scale 3 px/mm. Rectangles are allocation envelopes. PCB routing and clearance qualification are pending.", "dim")

    pwr = zone_origin(36,100)
    pwr(0,0,88,65,"", "board")
    pwr(3,4,23,14,"24 V entry","lv")
    pwr(3,22,24,23,"5 V buck + eFuse","lv")
    pwr(3,49,43,12,"Trip, latch and LV connectors","lv")
    pwr(31,3,31,41,"Boost hot loop","hv")
    pwr(66,3,18,42,"HV bus","hv")
    pwr(50,49,34,12,"Three HV feeds","hv")
    text(36, 88, "PWR • 88 × 65 mm", "dim")

    ctrl = zone_origin(347,100)
    ctrl(0,0,58,47,"","board")
    ctrl(15,1,28,10,"RF keepout","keep")
    ctrl(17,13,24,22,"ESP32-S3","lv")
    ctrl(3,14,11,20,"LDO","lv")
    ctrl(3,37,52,7,"PWR, DRV outputs and TFT","lv")
    text(347, 88, "CTRL • 58 × 47 mm", "dim")

    drv = zone_origin(36,347)
    drv(0,0,96,70,"","board")
    drv(3,3,36,9,"HV feed / feed rail","hv")
    for i,x in enumerate((3,34,65), 1):
        drv(x,15,29.8,10,f"Tube {i} wire pads","hv")
        drv(x,29,28,21,f"10 static switches","hv")
    drv(3,51,90,3,"","keep")
    drv(3,55,90,11,"4 × 595, Ioff buffer, /OE and logic inlet","lv")
    text(36, 335, "DRV • 96 × 70 mm  |  identical ×3", "dim")
    text(36, 582, "Each tube cell reserves 2 × 5 switch positions.", "dim")
    text(36, 601, "Wider transistor package can move DRV above 100 mm.", "dim")

    face = zone_origin(620,100)
    face(0,0,163,123,"","board")
    text(620, 88, "Front module study • 163 × 123 mm", "dim")
    face(114,23,43,78,"","keep")
    for row in range(3):
        for col in range(3):
            x, y = 620+(20+36*col)*scale, 100+(25+36*row)*scale
            parts.append(f'<circle cx="{x}" cy="{y}" r="{30.2*scale/2}" class="tube"/>')
        face(118,38+16.32*row,36.72,16.32,f"Ch {row+1}", "lv")
    text(620, 494, "Tubes Ø30.2, pitch 36. Front glass and sockets mount to a separate carrier.", "dim")
    text(620, 514, "32–36 mm optical margin on the right accommodates the shared TFT.", "dim")
    parts.append("</svg>")
    return "\n".join(parts)+"\n"


def main():
    # Allowance includes courtyard/pickup reserve for a SOT23 and two 0603.
    assert 5*5.5 <= 28 and 2*9.5 <= 21
    assert 25.4+4.4 <= 31 and 5.08+4.4 <= 10
    assert 30.2 < 36
    assert max(96,88,58) <= 100
    (ROOT / "evidence/LAYOUT_STUDY.svg").write_text(draw())


if __name__ == "__main__":
    main()
