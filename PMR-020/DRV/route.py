import os, shutil, subprocess, json, sys, re

SRC = "cad/DRV/NXT-DRV.kicad_pcb"
TRIAL = "trial"

def read_src():
    with open(SRC, "r", encoding="utf-8") as f:
        return f.read()

# Candidate definitions: list of (old_xy, new_xy)
CANDS = {'A': [('10.9 54', '10.84 53.94'), ('10.9 62.55', '10.84 62.49'), ('50.9 54', '50.84 53.94'), ('50.9 62.55', '50.84 62.49'), ('47.3 54', '47.36 53.94'), ('47.3 62.55', '47.36 62.49'), ('37.3 54', '37.36 53.94'), ('37.3 62.55', '37.36 62.49'), ('77.3 54', '77.36 53.94'), ('77.3 62.55', '77.36 62.49'), ('70.9 54', '70.84 53.94'), ('70.9 62.55', '70.84 62.49')], 'B': [('80.6 54.1', '80.46 53.96'), ('80.6 62.3', '80.46 62.16')]}
ORDER = ["AB", "A", "B"]

def apply_points(text, pairs):
    """Replace each point in (start x y)/(end x y). Each point -> 2 occurrences."""
    for old, new in pairs:
        n_start = text.count("(start %s)" % old)
        n_end = text.count("(end %s)" % old)
        # pattern must exist as start and end occurrences
        if n_start + n_end == 0:
            raise SystemExit("point not found: %s" % old)
        text = text.replace("(start %s)" % old, "(start %s)" % new)
        text = text.replace("(end %s)" % old, "(end %s)" % new)
    return text

def run_case(name, pairs):
    if os.path.exists(TRIAL):
        shutil.rmtree(TRIAL)
    shutil.copytree("cad/DRV", TRIAL)
    text = read_src()
    new_text = apply_points(text, pairs)
    if new_text == text:
        raise SystemExit("no change for %s" % name)
    with open(os.path.join(TRIAL, "NXT-DRV.kicad_pcb"), "w", encoding="utf-8") as f:
        f.write(new_text)
    out = name + ".json"
    cmd = ["kicad-cli", "pcb", "drc", "--severity-all", "--all-track-errors",
           "--schematic-parity", "--exit-code-violations", "--format", "json",
           "-o", out, os.path.join(TRIAL, "NXT-DRV.kicad_pcb")]
    r = subprocess.run(cmd, capture_output=True, text=True)
    viol = None
    if os.path.exists(out):
        try:
            with open(out, "r", encoding="utf-8") as f:
                viol = json.load(f)
        except Exception as e:
            viol = {"parse_error": str(e)}
    return {"name": name, "rc": r.returncode, "out": out, "violations": viol,
            "stdout": r.stdout[-2000:], "stderr": r.stderr[-2000:]}

def viol_count(res):
    v = res.get("violations")
    if not isinstance(v, dict):
        return 10**9
    total = 0
    for key in ("violations", "unconnected_items", "schematic_parity"):
        arr = v.get(key)
        if isinstance(arr, list):
            total += len(arr)
    return total

def passed(res):
    return res["rc"] == 0 and viol_count(res) == 0

def main():
    src_text = read_src()
    results = {}
    for name in ORDER:
        if name == "AB":
            pairs = CANDS["A"] + CANDS["B"]
        else:
            pairs = CANDS[name]
        try:
            results[name] = run_case(name, pairs)
        except SystemExit as e:
            results[name] = {"name": name, "rc": -1, "violations": None,
                             "stdout": "", "stderr": str(e)}

    summary = {}
    for name in ORDER:
        r = results[name]
        summary[name] = {"rc": r["rc"], "violation_count": viol_count(r)}
        print("case %s rc=%s violations=%s" % (name, r["rc"], viol_count(r)))

    choice = None
    for name in ORDER:
        if passed(results[name]):
            choice = name
            break

    with open("report.json", "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "choice": choice}, f, indent=2)

    if choice is not None:
        # rebuild winning case file into chosen.kicad_pcb
        if choice == "AB":
            pairs = CANDS["A"] + CANDS["B"]
        else:
            pairs = CANDS[choice]
        new_text = apply_points(src_text, pairs)
        with open("chosen.kicad_pcb", "w", encoding="utf-8") as f:
            f.write(new_text)
        with open("choice.txt", "w", encoding="utf-8") as f:
            f.write(choice + "\n")
        print("chosen=%s" % choice)
    else:
        for p in ("chosen.kicad_pcb",):
            if os.path.exists(p):
                os.remove(p)
        with open("choice.txt", "w", encoding="utf-8") as f:
            f.write("NONE\n")
        with open("HOLD", "w", encoding="utf-8") as f:
            f.write("all candidates failed; HOLD\n")
        print("chosen=NONE HOLD")

main()
