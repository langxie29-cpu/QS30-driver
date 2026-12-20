import hashlib
import json
import csv
import io
from pathlib import Path

_SKIP_DIRS = {"__pycache__"}
_SKIP_EVIDENCE = {"final", "T0"}


def _is_skipped(rel_parts):
    if any(p in _SKIP_DIRS for p in rel_parts):
        return True
    if len(rel_parts) >= 2 and rel_parts[0] == "evidence" and rel_parts[1] in _SKIP_EVIDENCE:
        return True
    return False


def snapshot(root):
    root = Path(root)
    result = {}
    for base in ("cad", "evidence"):
        bdir = root / base
        if not bdir.is_dir() or bdir.is_symlink():
            continue
        for p in bdir.rglob("*"):
            try:
                if p.is_symlink() or not p.is_file():
                    continue
                rel = p.relative_to(root)
                parts = rel.parts
                if _is_skipped(parts):
                    continue
                h = hashlib.sha256()
                with open(p, "rb") as f:
                    for chunk in iter(lambda: f.read(65536), b""):
                        h.update(chunk)
                result[rel.as_posix()] = h.hexdigest()
            except Exception:
                continue
    return result


def _valid_json(data):
    try:
        text = data.decode("utf-8")
        obj = json.loads(text)
    except Exception:
        return False
    if obj is None:
        return False
    if isinstance(obj, (dict, list)):
        return len(obj) > 0
    return True


def _valid_csv(data):
    try:
        text = data.decode("utf-8")
    except Exception:
        return False
    if not text.strip():
        return False
    try:
        rows = list(csv.reader(io.StringIO(text)))
    except Exception:
        return False
    rows = [r for r in rows if any(c.strip() for c in r)]
    if len(rows) < 2:
        return False
    width = len(rows[0])
    if width == 0:
        return False
    for r in rows[1:]:
        if len(r) != width:
            return False
    return True


def _valid_md(data):
    try:
        text = data.decode("utf-8")
    except Exception:
        return False
    lines = [ln.strip() for ln in text.splitlines()]
    body = [ln for ln in lines if ln and not ln.startswith("#")]
    if not body:
        return False
    total = sum(len(ln) for ln in body)
    return total >= 10


def _check_file(root, rel):
    p = root / rel
    if p.is_symlink() or not p.is_file():
        return False, "missing"
    try:
        data = p.read_bytes()
    except Exception:
        return False, "unreadable"
    if not data.strip():
        return False, "empty"
    ext = p.suffix.lower()
    if ext == ".json":
        if not _valid_json(data):
            return False, "invalid json"
    elif ext == ".csv":
        if not _valid_csv(data):
            return False, "invalid csv"
    elif ext in (".md", ".markdown"):
        if not _valid_md(data):
            return False, "invalid md"
    return True, "ok"


def assess(root, before, board, targets, require_cad):
    root = Path(root)
    if not targets:
        return False, "no targets specified"
    if board not in ("PWR", "DRV", "-"):
        return False, "invalid board"
    if not isinstance(before, dict):
        return False, "invalid before snapshot"

    after = snapshot(root)

    changed = []
    for rel in targets:
        ok, why = _check_file(root, rel)
        if not ok:
            return False, f"target {rel}: {why}"
        old = before.get(rel)
        new = after.get(rel)
        if new is None:
            return False, f"target {rel}: not in snapshot"
        if old != new:
            changed.append(rel)

    if not changed:
        return False, "no target artifact added or changed"

    if require_cad:
        if board == "-":
            return False, "require_cad with board '-'"
        cad_changed = False
        for rel, h in after.items():
            if before.get(rel) == h:
                continue
            parts = rel.split("/")
            if len(parts) >= 3 and parts[0] == "cad" and parts[1] == board:
                name = parts[-1]
                if name in (f"NXT-{board}.kicad_pcb", f"NXT-{board}.kicad_sch"):
                    cad_changed = True
                    break
        if not cad_changed:
            return False, f"no cad/{board}/NXT-{board}.kicad_pcb or kicad_sch change"

    return True, "ok: " + ",".join(changed)
