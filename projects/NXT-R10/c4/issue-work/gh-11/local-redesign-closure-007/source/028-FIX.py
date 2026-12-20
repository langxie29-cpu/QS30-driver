import json
import os
import subprocess
from pathlib import Path

WORK = Path("/work")
BOARDS = ["CTRL", "PANEL", "DRV", "PWR"]
EXPECTED = {"CTRL": 0, "PANEL": 0, "DRV": 34, "PWR": 24}

def main():
    result = {"ok": True, "version": None, "counts": {}, "errors": []}

    try:
        proc = subprocess.run(
            ["kicad-cli", "version"],
            cwd=str(WORK),
            capture_output=True,
            text=True,
            timeout=30,
        )
        version = (proc.stdout or proc.stderr or "").strip()
        result["version"] = version
        if proc.returncode != 0:
            result["ok"] = False
            result["errors"].append(f"kicad-cli version rc={proc.returncode}")
    except Exception as exc:
        result["ok"] = False
        result["errors"].append(f"kicad-cli version failed: {exc}")

    now_path = WORK / "now.json"
    try:
        now = json.loads(now_path.read_text(encoding="utf-8"))
        if isinstance(now, dict):
            missing = [b for b in BOARDS if b not in now]
            if missing:
                result["ok"] = False
                result["errors"].append(f"now.json missing keys: {missing}")
        else:
            result["ok"] = False
            result["errors"].append("now.json is not an object")
    except Exception as exc:
        result["ok"] = False
        result["errors"].append(f"now.json read failed: {exc}")

    for board in BOARDS:
        drc_path = WORK / "evidence" / "final" / f"{board}-drc.json"
        try:
            data = json.loads(drc_path.read_text(encoding="utf-8"))
            items = data.get("unconnected_items")
            if not isinstance(items, list):
                result["ok"] = False
                result["errors"].append(f"{board}: unconnected_items missing or not a list")
                result["counts"][board] = None
                continue
            count = len(items)
            result["counts"][board] = count
            if count != EXPECTED[board]:
                result["ok"] = False
                result["errors"].append(
                    f"{board}: unconnected_items={count}, expected {EXPECTED[board]}"
                )
        except Exception as exc:
            result["ok"] = False
            result["counts"][board] = None
            result["errors"].append(f"{board}: DRC read failed: {exc}")

    out_path = WORK / "evidence" / "repair" / "smoke.json"
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except Exception as exc:
        result["ok"] = False
        result["errors"].append(f"smoke.json write failed: {exc}")

    print(f"kicad-cli: {result['version']}")
    print("counts: " + ", ".join(f"{b}={result['counts'].get(b)}" for b in BOARDS))
    print("OK" if result["ok"] else "FAIL: " + "; ".join(result["errors"]))
    return 0 if result["ok"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
