#!/usr/bin/env python3
"""Update KiCad PCB/SCH metadata for the four NXT boards.

Adds a title_block to each PCB (after the unique paper "A4" line) and
replaces the revision / review comment in each schematic.  All eight files
are validated in memory before any file is written; a SHA-256 manifest is
saved to revisions.json.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

BOARDS = ("PWR", "CTRL", "DRV", "PANEL")
CAD_DIR = Path(".") / "cad"
REVISIONS_FILE = Path(".") / "revisions.json"

OLD_REV = 'RC007-R2'
NEW_REV = "PMR017-HOLD"
OLD_REVIEW = "RC007-R2 DIGITAL REVIEW ONLY"
NEW_REVIEW = "PMR017-HOLD DIGITAL REVIEW ONLY"

PAPER_RE = re.compile(r'^(\s*)\(paper\s+"A4"\s*\)\s*$', re.MULTILINE)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def transform_pcb(text: str, board: str) -> str:
    if "(title_block" in text:
        raise ValueError(f"{board}: PCB already contains a title_block")
    matches = list(PAPER_RE.finditer(text))
    if len(matches) != 1:
        raise ValueError(
            f"{board}: expected exactly one paper \"A4\" line, found {len(matches)}"
        )
    m = matches[0]
    indent = m.group(1)
    title = f"NXT-{board}"
    block = (
        f'\n{indent}(title_block'
        f'\n{indent}    (title "{title}")'
        f'\n{indent}    (rev "{NEW_REV}")'
        f'\n{indent}    (comment 1 "DIGITAL ONLY - NO FAB")'
        f'\n{indent})'
    )
    end = m.end()
    return text[:end] + block + text[end:]


def transform_sch(text: str, board: str) -> str:
    lines = text.splitlines(keepends=True)
    if len(lines) < 2 or "title_block" not in lines[1]:
        raise ValueError(f'{board}: title_block not found on second line')

    if "(title_block" in text and sum(
        1 for ln in lines if "(title_block" in ln
    ) != 1:
        raise ValueError(f"{board}: expected exactly one title_block in schematic")

    if text.count(OLD_REVIEW) != int(board in ("PWR","DRV")):
        raise ValueError(
            f"{board}: expected exactly one '{OLD_REVIEW}' review comment, "
            f"found {text.count(OLD_REVIEW)}"
        )

    OLD_REV={"CTRL":"R10-C4","PANEL":"R3 remote PANEL"}.get(board,"RC007-R2")
    old_rev_token = f'(rev "{OLD_REV}")'
    if text.count(old_rev_token) != 1:
        raise ValueError(
            f"{board}: expected exactly one revoked revision string, "
            f"found {text.count(old_rev_token)}"
        )
    if f'(rev "{NEW_REV}")' in text:
        raise ValueError(f"{board}: new revision already present")

    new_text = text.replace(old_rev_token, f'(rev "{NEW_REV}")')
    new_text = new_text.replace(OLD_REVIEW, NEW_REVIEW)
    if new_text.count(NEW_REV) < 1:
        raise ValueError(f"{board}: replacement failed")
    return new_text


def main() -> None:
    if not CAD_DIR.is_dir():
        raise SystemExit(f"missing directory: {CAD_DIR.resolve()}")

    pending: list[tuple[Path, bytes, bytes]] = []
    before: dict[str, str] = {}
    after: dict[str, str] = {}

    for board in BOARDS:
        for suffix, transform in ((".kicad_pcb", transform_pcb), (".kicad_sch", transform_sch)):
            path = CAD_DIR / board / f"NXT-{board}{suffix}"
            if not path.is_file():
                raise SystemExit(f"missing file: {path}")
            raw = path.read_bytes()
            text = raw.decode("utf-8")
            new_text = transform(text, board)
            new_raw = new_text.encode("utf-8")
            key = str(path.as_posix())
            before[key] = sha256(raw)
            after[key] = sha256(new_raw)
            pending.append((path, raw, new_raw))

    # All eight files validated — only now write.
    for path, raw, new_raw in pending:
        if path.read_bytes() != raw:
            raise SystemExit(f"file changed during processing: {path}")
        path.write_bytes(new_raw)

    manifest = [
        {"file": key, "before": before[key], "after": after[key]}
        for key in before
    ]
    REVISIONS_FILE.write_text(
        json.dumps({"before": before, "after": after, "files": manifest}, indent=2, ensure_ascii=False)
        + "\n",
        encoding="utf-8",
    )
    print(f"updated {len(pending)} files; manifest written to {REVISIONS_FILE}")


if __name__ == "__main__":
    main()
