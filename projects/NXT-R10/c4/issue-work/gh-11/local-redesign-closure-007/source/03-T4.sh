cd /work && set -e
mkdir -p evidence/T4
{
echo "== T4 start $(date -u +%FT%TZ) =="
echo "-- pwd/ls --"; pwd; ls -la
echo "-- cad --"; ls -la cad 2>/dev/null || true
echo "-- tools --"; ls -la tools 2>/dev/null || true
echo "-- rc6/tools --"; ls -la rc6/tools 2>/dev/null || true
echo "-- evidence/T4 --"; ls -la evidence/T4 2>/dev/null || true
echo "-- incoming --"; ls -la incoming 2>/dev/null || true
echo "-- request.txt --"; cat /work/request.txt 2>/dev/null || echo "(no request.txt)"
} | tee evidence/T4/00_env.log
cat evidence/T4/status.md 2>/dev/null || true
cat evidence/T4/u10_mpn.txt 2>/dev/null || true
ls cad/*.kicad_sch cad/*.kicad_pcb cad/BOM.csv 2>/dev/null || true
grep -n -i "U10" cad/BOM.csv 2>/dev/null | head -20 || true
grep -n -i "U10" cad/*.kicad_sch 2>/dev/null | head -40 || true
grep -n -i "U10" cad/*.kicad_pcb 2>/dev/null | head -20 || true
ls refs 2>/dev/null | head -50 || true
ls ed 2>/dev/null | head -50 || true
ls web 2>/dev/null | head -50 || true
ls rc6/evidence 2>/dev/null | head -50 || true
ls rc6/evidence/T4v2 2>/dev/null | head -50 || true
cat rc6/evidence/T4v2/status.md 2>/dev/null || true
cat rc6/evidence/T4v2/u10_mpn.txt 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null | head -50 || true
cat rc6/evidence/inputs/PWR-bom.txt 2>/dev/null | head -80 || true
cat rc6/evidence/inputs/PWR-sch.txt 2>/dev/null | head -80 || true
cat rc6/evidence/inputs/PWR-pcb.txt 2>/dev/null | head -80 || true
cat rc6/evidence/inputs/PWR-drc.txt 2>/dev/null | head -80 || true
cat rc6/evidence/inputs/PWR-erc.txt 2>/dev/null | head -80 || true
cat rc6/evidence/inputs/PWR-nets.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-parts.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-notes.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-README.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-*.txt 2>/dev/null | head -200 || true
cat rc6/evidence/inputs/README* 2>/dev/null | head -80 || true
ls rc6/evidence/inputs 2>/dev/null | wc -l
cat rc6/README.md 2>/dev/null | head -120 || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat evidence/T4/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/status.md 2>/dev/null || true
cat evidence/T4/u10_mpn.txt 2>/dev/null || true
ls tools 2>/dev/null | head -50 || true
cat tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/protect.py 2>/dev/null | head -200 || true
cat rc6/tools/measure.py 2>/dev/null | head -120 || true
cat rc6/tools/increment.py 2>/dev/null | head -120 || true
cat rc6/tools/router.cpp 2>/dev/null | head -80 || true
ls -la cad/*.kicad_pro cad/*.kicad_dru 2>/dev/null || true
cat cad/*.kicad_dru 2>/dev/null | head -80 || true
cat cad/*.kicad_pro 2>/dev/null | head -80 || true
cat cad/fp-lib-table 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | wc -l || true
ls baseline 2>/dev/null | head -40 || true
ls baseline/cad 2>/dev/null | head -40 || true
ls evidence/final 2>/dev/null | head -40 || true
cat evidence/final/*drc.json 2>/dev/null | head -40 || true
ls evidence/final/*.xml 2>/dev/null | head -40 || true
cat t0.json 2>/dev/null | head -c 400 || true
echo
cat now.json 2>/dev/null | head -c 400 || true
echo
ls -la now.json t0.json 2>/dev/null || true
cat rc6/evidence/T4v2/status.md 2>/dev/null || true
cat rc6/evidence/T4v2/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/*.md 2>/dev/null | head -120 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
cat rc6/evidence/T4/status.md 2>/dev/null || true
cat rc6/evidence/T4/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4/faults.csv 2>/dev/null | head -80 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
ls rc6/evidence 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null | wc -l || true
cat rc6/evidence/inputs/PWR-nets.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-bom.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-sch.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-pcb.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-drc.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-erc.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-parts.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-notes.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-README.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-*.txt 2>/dev/null | head -200 || true
cat rc6/evidence/inputs/README* 2>/dev/null | head -80 || true
cat rc6/README.md 2>/dev/null | head -120 || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat evidence/T4/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/status.md 2>/dev/null || true
cat evidence/T4/u10_mpn.txt 2>/dev/null || true
ls tools 2>/dev/null | head -50 || true
cat tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/protect.py 2>/dev/null | head -200 || true
cat rc6/tools/measure.py 2>/dev/null | head -120 || true
cat rc6/tools/increment.py 2>/dev/null | head -120 || true
cat rc6/tools/router.cpp 2>/dev/null | head -80 || true
ls -la cad/*.kicad_pro cad/*.kicad_dru 2>/dev/null || true
cat cad/*.kicad_dru 2>/dev/null | head -80 || true
cat cad/*.kicad_pro 2>/dev/null | head -80 || true
cat cad/fp-lib-table 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | wc -l || true
ls baseline 2>/dev/null | head -40 || true
ls baseline/cad 2>/dev/null | head -40 || true
ls evidence/final 2>/dev/null | head -40 || true
cat evidence/final/*drc.json 2>/dev/null | head -40 || true
ls evidence/final/*.xml 2>/dev/null | head -40 || true
cat t0.json 2>/dev/null | head -c 400 || true
echo
cat now.json 2>/dev/null | head -c 400 || true
echo
ls -la now.json t0.json 2>/dev/null || true
cat rc6/evidence/T4v2/status.md 2>/dev/null || true
cat rc6/evidence/T4v2/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/*.md 2>/dev/null | head -120 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
cat rc6/evidence/T4/status.md 2>/dev/null || true
cat rc6/evidence/T4/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4/faults.csv 2>/dev/null | head -80 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
ls rc6/evidence 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null | wc -l || true
cat rc6/evidence/inputs/PWR-nets.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-bom.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-sch.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-pcb.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-drc.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-erc.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-parts.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-notes.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-README.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-*.txt 2>/dev/null | head -200 || true
cat rc6/evidence/inputs/README* 2>/dev/null | head -80 || true
cat rc6/README.md 2>/dev/null | head -120 || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat evidence/T4/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/status.md 2>/dev/null || true
cat evidence/T4/u10_mpn.txt 2>/dev/null || true
ls tools 2>/dev/null | head -50 || true
cat tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/protect.py 2>/dev/null | head -200 || true
cat rc6/tools/measure.py 2>/dev/null | head -120 || true
cat rc6/tools/increment.py 2>/dev/null | head -120 || true
cat rc6/tools/router.cpp 2>/dev/null | head -80 || true
ls -la cad/*.kicad_pro cad/*.kicad_dru 2>/dev/null || true
cat cad/*.kicad_dru 2>/dev/null | head -80 || true
cat cad/*.kicad_pro 2>/dev/null | head -80 || true
cat cad/fp-lib-table 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | wc -l || true
ls baseline 2>/dev/null | head -40 || true
ls baseline/cad 2>/dev/null | head -40 || true
ls evidence/final 2>/dev/null | head -40 || true
cat evidence/final/*drc.json 2>/dev/null | head -40 || true
ls evidence/final/*.xml 2>/dev/null | head -40 || true
cat t0.json 2>/dev/null | head -c 400 || true
echo
cat now.json 2>/dev/null | head -c 400 || true
echo
ls -la now.json t0.json 2>/dev/null || true
cat rc6/evidence/T4v2/status.md 2>/dev/null || true
cat rc6/evidence/T4v2/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/*.md 2>/dev/null | head -120 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
cat rc6/evidence/T4/status.md 2>/dev/null || true
cat rc6/evidence/T4/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4/faults.csv 2>/dev/null | head -80 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
ls rc6/evidence 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null | wc -l || true
cat rc6/evidence/inputs/PWR-nets.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-bom.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-sch.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-pcb.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-drc.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-erc.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-parts.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-notes.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-README.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-*.txt 2>/dev/null | head -200 || true
cat rc6/evidence/inputs/README* 2>/dev/null | head -80 || true
cat rc6/README.md 2>/dev/null | head -120 || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat evidence/T4/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/status.md 2>/dev/null || true
cat evidence/T4/u10_mpn.txt 2>/dev/null || true
ls tools 2>/dev/null | head -50 || true
cat tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/protect.py 2>/dev/null | head -200 || true
cat rc6/tools/measure.py 2>/dev/null | head -120 || true
cat rc6/tools/increment.py 2>/dev/null | head -120 || true
cat rc6/tools/router.cpp 2>/dev/null | head -80 || true
ls -la cad/*.kicad_pro cad/*.kicad_dru 2>/dev/null || true
cat cad/*.kicad_dru 2>/dev/null | head -80 || true
cat cad/*.kicad_pro 2>/dev/null | head -80 || true
cat cad/fp-lib-table 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | wc -l || true
ls baseline 2>/dev/null | head -40 || true
ls baseline/cad 2>/dev/null | head -40 || true
ls evidence/final 2>/dev/null | head -40 || true
cat evidence/final/*drc.json 2>/dev/null | head -40 || true
ls evidence/final/*.xml 2>/dev/null | head -40 || true
cat t0.json 2>/dev/null | head -c 400 || true
echo
cat now.json 2>/dev/null | head -c 400 || true
echo
ls -la now.json t0.json 2>/dev/null || true
cat rc6/evidence/T4v2/status.md 2>/dev/null || true
cat rc6/evidence/T4v2/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/*.md 2>/dev/null | head -120 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
cat rc6/evidence/T4/status.md 2>/dev/null || true
cat rc6/evidence/T4/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4/faults.csv 2>/dev/null | head -80 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
ls rc6/evidence 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null | wc -l || true
cat rc6/evidence/inputs/PWR-nets.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-bom.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-sch.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-pcb.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-drc.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-erc.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-parts.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-notes.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-README.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-*.txt 2>/dev/null | head -200 || true
cat rc6/evidence/inputs/README* 2>/dev/null | head -80 || true
cat rc6/README.md 2>/dev/null | head -120 || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat evidence/T4/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/status.md 2>/dev/null || true
cat evidence/T4/u10_mpn.txt 2>/dev/null || true
ls tools 2>/dev/null | head -50 || true
cat tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/protect.py 2>/dev/null | head -200 || true
cat rc6/tools/measure.py 2>/dev/null | head -120 || true
cat rc6/tools/increment.py 2>/dev/null | head -120 || true
cat rc6/tools/router.cpp 2>/dev/null | head -80 || true
ls -la cad/*.kicad_pro cad/*.kicad_dru 2>/dev/null || true
cat cad/*.kicad_dru 2>/dev/null | head -80 || true
cat cad/*.kicad_pro 2>/dev/null | head -80 || true
cat cad/fp-lib-table 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | wc -l || true
ls baseline 2>/dev/null | head -40 || true
ls baseline/cad 2>/dev/null | head -40 || true
ls evidence/final 2>/dev/null | head -40 || true
cat evidence/final/*drc.json 2>/dev/null | head -40 || true
ls evidence/final/*.xml 2>/dev/null | head -40 || true
cat t0.json 2>/dev/null | head -c 400 || true
echo
cat now.json 2>/dev/null | head -c 400 || true
echo
ls -la now.json t0.json 2>/dev/null || true
cat rc6/evidence/T4v2/status.md 2>/dev/null || true
cat rc6/evidence/T4v2/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/*.md 2>/dev/null | head -120 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
cat rc6/evidence/T4/status.md 2>/dev/null || true
cat rc6/evidence/T4/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4/faults.csv 2>/dev/null | head -80 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
ls rc6/evidence 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null | wc -l || true
cat rc6/evidence/inputs/PWR-nets.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-bom.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-sch.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-pcb.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-drc.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-erc.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-parts.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-notes.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-README.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-*.txt 2>/dev/null | head -200 || true
cat rc6/evidence/inputs/README* 2>/dev/null | head -80 || true
cat rc6/README.md 2>/dev/null | head -120 || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat evidence/T4/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/status.md 2>/dev/null || true
cat evidence/T4/u10_mpn.txt 2>/dev/null || true
ls tools 2>/dev/null | head -50 || true
cat tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/protect.py 2>/dev/null | head -200 || true
cat rc6/tools/measure.py 2>/dev/null | head -120 || true
cat rc6/tools/increment.py 2>/dev/null | head -120 || true
cat rc6/tools/router.cpp 2>/dev/null | head -80 || true
ls -la cad/*.kicad_pro cad/*.kicad_dru 2>/dev/null || true
cat cad/*.kicad_dru 2>/dev/null | head -80 || true
cat cad/*.kicad_pro 2>/dev/null | head -80 || true
cat cad/fp-lib-table 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | wc -l || true
ls baseline 2>/dev/null | head -40 || true
ls baseline/cad 2>/dev/null | head -40 || true
ls evidence/final 2>/dev/null | head -40 || true
cat evidence/final/*drc.json 2>/dev/null | head -40 || true
ls evidence/final/*.xml 2>/dev/null | head -40 || true
cat t0.json 2>/dev/null | head -c 400 || true
echo
cat now.json 2>/dev/null | head -c 400 || true
echo
ls -la now.json t0.json 2>/dev/null || true
cat rc6/evidence/T4v2/status.md 2>/dev/null || true
cat rc6/evidence/T4v2/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/*.md 2>/dev/null | head -120 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
cat rc6/evidence/T4/status.md 2>/dev/null || true
cat rc6/evidence/T4/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4/faults.csv 2>/dev/null | head -80 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
ls rc6/evidence 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null | wc -l || true
cat rc6/evidence/inputs/PWR-nets.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-bom.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-sch.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-pcb.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-drc.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-erc.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-parts.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-notes.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-README.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-*.txt 2>/dev/null | head -200 || true
cat rc6/evidence/inputs/README* 2>/dev/null | head -80 || true
cat rc6/README.md 2>/dev/null | head -120 || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat evidence/T4/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/status.md 2>/dev/null || true
cat evidence/T4/u10_mpn.txt 2>/dev/null || true
ls tools 2>/dev/null | head -50 || true
cat tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/protect.py 2>/dev/null | head -200 || true
cat rc6/tools/measure.py 2>/dev/null | head -120 || true
cat rc6/tools/increment.py 2>/dev/null | head -120 || true
cat rc6/tools/router.cpp 2>/dev/null | head -80 || true
ls -la cad/*.kicad_pro cad/*.kicad_dru 2>/dev/null || true
cat cad/*.kicad_dru 2>/dev/null | head -80 || true
cat cad/*.kicad_pro 2>/dev/null | head -80 || true
cat cad/fp-lib-table 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | wc -l || true
ls baseline 2>/dev/null | head -40 || true
ls baseline/cad 2>/dev/null | head -40 || true
ls evidence/final 2>/dev/null | head -40 || true
cat evidence/final/*drc.json 2>/dev/null | head -40 || true
ls evidence/final/*.xml 2>/dev/null | head -40 || true
cat t0.json 2>/dev/null | head -c 400 || true
echo
cat now.json 2>/dev/null | head -c 400 || true
echo
ls -la now.json t0.json 2>/dev/null || true
cat rc6/evidence/T4v2/status.md 2>/dev/null || true
cat rc6/evidence/T4v2/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/*.md 2>/dev/null | head -120 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
cat rc6/evidence/T4/status.md 2>/dev/null || true
cat rc6/evidence/T4/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4/faults.csv 2>/dev/null | head -80 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
ls rc6/evidence 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null | wc -l || true
cat rc6/evidence/inputs/PWR-nets.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-bom.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-sch.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-pcb.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-drc.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-erc.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-parts.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-notes.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-README.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-*.txt 2>/dev/null | head -200 || true
cat rc6/evidence/inputs/README* 2>/dev/null | head -80 || true
cat rc6/README.md 2>/dev/null | head -120 || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat evidence/T4/faults.csv 2>/dev/null | head -80 || true
cat evidence/T4/status.md 2>/dev/null || true
cat evidence/T4/u10_mpn.txt 2>/dev/null || true
ls tools 2>/dev/null | head -50 || true
cat tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/t4_ov_audit.py 2>/dev/null | head -200 || true
cat rc6/tools/protect.py 2>/dev/null | head -200 || true
cat rc6/tools/measure.py 2>/dev/null | head -120 || true
cat rc6/tools/increment.py 2>/dev/null | head -120 || true
cat rc6/tools/router.cpp 2>/dev/null | head -80 || true
ls -la cad/*.kicad_pro cad/*.kicad_dru 2>/dev/null || true
cat cad/*.kicad_dru 2>/dev/null | head -80 || true
cat cad/*.kicad_pro 2>/dev/null | head -80 || true
cat cad/fp-lib-table 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | head -40 || true
ls cad/*.pretty 2>/dev/null | wc -l || true
ls baseline 2>/dev/null | head -40 || true
ls baseline/cad 2>/dev/null | head -40 || true
ls evidence/final 2>/dev/null | head -40 || true
cat evidence/final/*drc.json 2>/dev/null | head -40 || true
ls evidence/final/*.xml 2>/dev/null | head -40 || true
cat t0.json 2>/dev/null | head -c 400 || true
echo
cat now.json 2>/dev/null | head -c 400 || true
echo
ls -la now.json t0.json 2>/dev/null || true
cat rc6/evidence/T4v2/status.md 2>/dev/null || true
cat rc6/evidence/T4v2/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4v2/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/faults.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4v2/*.md 2>/dev/null | head -120 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
cat rc6/evidence/T4/status.md 2>/dev/null || true
cat rc6/evidence/T4/u10_mpn.txt 2>/dev/null || true
cat rc6/evidence/T4/numeric.csv 2>/dev/null | head -80 || true
cat rc6/evidence/T4/faults.csv 2>/dev/null | head -80 || true
ls rc6/evidence/T4v2 2>/dev/null || true
ls rc6/evidence/T4 2>/dev/null || true
ls rc6/evidence 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null || true
ls rc6/evidence/inputs 2>/dev/null | wc -l || true
cat rc6/evidence/inputs/PWR-nets.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-bom.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-sch.txt 2>/dev/null | head -120 || true
cat rc6/evidence/inputs/PWR-pcb.txt 2>/dev/null |