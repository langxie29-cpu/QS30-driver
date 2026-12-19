import csv, math

refs = [("Q2", 2.54, 1.905), ("C32", 3.50, 1.60)]
screens = [2.0, 3.2]
intrusions = [0, 0.1, 0.2]

rows = []
for ref, p, w in refs:
    for s in screens:
        for e in intrusions:
            pitch_min = s + w + e
            stagger = math.sqrt(pitch_min**2 - p**2)
            width_max = p - s - e
            rows.append([ref, f"{s:.6f}", f"{e:.6f}", f"{pitch_min:.6f}", f"{stagger:.6f}", f"{width_max:.6f}"])

with open("C.csv", "w", newline="") as f:
    wr = csv.writer(f)
    wr.writerow(["ref", "screen", "intrusion", "pitch_min", "stagger", "width_max"])
    wr.writerows(rows)
