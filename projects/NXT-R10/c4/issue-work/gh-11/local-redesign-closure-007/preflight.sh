set -euo pipefail
test "$(git -C repo rev-parse HEAD)" = 5d2a7a39ee7a0ee54c6e90b3524e73df2921231b
test "$(git -C repo branch --show-current)" = xl/nxt-local-redesign-closure-007
test ! -e ledger/STOP
test -z "$(ls ledger)"
git -C repo diff --exit-code
git -C repo archive HEAD:projects/NXT-R10/c4/issue-work/gh-11/engineering-closure-006/tools | tar tf - | grep '^flash.py$'
diff -qr repo/projects/NXT-R10/c4/issue-work/gh-11/engineering-closure-006/cad handoff/cad
python3 -B -c 'import local;assert local.credential("deepseek")'
if bash isolate.sh bash -ec 'exit 47; touch /work/should-not-exist'; then exit 1; else test "$?" = 47; fi
test ! -e handoff/should-not-exist
echo 'fail-fast check OK'
bash isolate.sh bash -ec '
test "$PWD" = /work
test ! -w /work/baseline
for b in DRV PWR CTRL PANEL; do
 f=cad/$b/NXT-$b.kicad_pcb
 cp "$f" "$f.probe"; cmp "$f" "$f.probe"; rm "$f.probe"
 test -s cad/$b/fp-lib-table
done
bash tools/T0.sh
bash regression.sh
python3 rc6/tools/measure.py t0.json
'
cp -a handoff/evidence/final handoff/evidence/T0/raw
diff -qr handoff/cad handoff/baseline
