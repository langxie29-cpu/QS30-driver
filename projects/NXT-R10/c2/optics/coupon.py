"""Parameter sweep for low-voltage optical coupons. Units are millimetres."""
import csv
from itertools import product
from math import hypot, tan, radians
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "evidence"


def angular_ratio(distance, depth):
    # 120° full angle approximated as Lambertian: source cosine, projected
    # receiving area cosine, and inverse square. No scattering or baffles.
    return (depth/hypot(distance, depth))**4


def candidates():
    for stroke, pitch, span, depth in product((.25,.40,.60,.85), (5.,8.,12.), (3.,5.), (1.5,3.,5.,8.)):
        wall, tolerance, liner = .8, .15, .1
        clear = pitch - span - 2*tolerance
        # Print/process allowance illustrative only. Panel wall and layer
        # alignment tolerances are included, while tool-specific stock is open.
        fit = clear >= wall + 2*liner
        uniform = angular_ratio(span/2, depth)
        unbaffled = angular_ratio(pitch-span/2, depth)
        overlap_two_leds = 2 * angular_ratio(pitch/2, depth)
        cone_radius = depth*tan(radians(60))
        yield (stroke, pitch, span, depth, wall, clear, uniform, unbaffled,
               overlap_two_leds, cone_radius, int(fit), int(fit and uniform >= .65))


def main():
    rows = list(candidates())
    assert len(rows) == 96
    assert all(0 <= row[6] <= 1 for row in rows)
    header = ("stroke_mm", "pitch_mm", "glyph_span_mm", "gap_mm", "wall_mm",
              "spare_between_glyphs_mm", "edge_to_center_ideal", "adjacent_edge_unbaffled_ideal",
              "two_led_midpoint_ratio", "half_angle_footprint_mm", "baffle_fit", "optical_coupon_priority")
    with (OUT/"optics_coupons.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows([round(v, 5) for v in row] for row in rows)
    print(f"{len(rows)} geometry cases, {sum(row[-1] for row in rows)} priority coupons")


if __name__ == "__main__":
    main()
