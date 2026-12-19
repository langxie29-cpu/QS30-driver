#!/bin/bash
set -eu
cd "$1"
base=42e5dffe5c3a2ccd9dfdc703a253dd61d430b391
git show -s --format='%H %P %s' 28de4da 28de4da^ 8299214 "$base"
git diff 28de4da^ 28de4da -- projects/NXT-M3/r10/{PCB_LAYOUT.md,eda/NXT-M3-R10.kicad_dru}
git grep -nE '2 ?mm|60664|绝缘' 28de4da^ -- 'projects/NXT-M3/r9/*.md' | head -15
git grep -nE '2 ?mm' 52eaa95 -- design_decisions.md docs/lceda_implementation_guide.md || :
git grep -nE '2\.0|60664|0\.40|0\.4 mm|手焊|筛查' "$base" -- projects/NXT-M3/r11/PCB_ROUTING_REPORT.md projects/NXT-M3/r14_2/INSULATION_COORDINATION_DECISION.md projects/NXT-R10/{c2/power/README.md,c3/driver/RESEARCH_CHECKPOINT.md,c4/ENGINEERING_REVIEW.md,c4/issue-work/gh-10-722e2bf74/{inspect_candidate.py,drv-dfm/audit.py,pwr-dfm/audit.py,dfm/REVIEW.md}}
git log --format='%H %s' -S 'STP7NM60N' "$base" -- 'projects/NXT-R10/c4/*/PWR/BOM.csv'
git ls-tree -r --name-only "$base" projects/NXT-R10 | grep -iE 'assembly.csv|decisions.csv|cpl|\.pos$' || :
