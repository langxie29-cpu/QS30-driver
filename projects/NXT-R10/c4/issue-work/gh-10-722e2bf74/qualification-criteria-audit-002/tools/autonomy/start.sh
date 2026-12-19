#!/bin/bash
set -eu
cd "/home/jiadama/Documents/Codex/2026-12-19-nxt-qualification-criteria-audit-002-0"
export W="/home/jiadama/Documents/Codex/2026-12-19-nxt-qualification-criteria-audit-002-0" A="/home/jiadama/Documents/Codex/2026-12-19-nxt-qualification-criteria-audit-002-0/repo/projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/qualification-criteria-audit-002" B="projects/NXT-R10/c4/issue-work/gh-10-722e2bf74" XL_HARNESS_STATE="/home/jiadama/Documents/Codex/2026-12-19-nxt-qualification-criteria-audit-002-0/ledger" PYTHONPATH="/home/jiadama/Documents/Codex/2026-12-13/laboratory-xl-harness-002-heterogeneous-autonomous/work/../outputs/xl-harness:/home/jiadama/Documents/Codex/2026-12-19/nxt-footprint-qualification-001-0-nxt/work/deps" PYTHONDONTWRITEBYTECODE=1
exec /usr/bin/python3 -u scheduler.py >> "/home/jiadama/Documents/Codex/2026-12-19-nxt-qualification-criteria-audit-002-0/outputs/background.log" 2>&1
