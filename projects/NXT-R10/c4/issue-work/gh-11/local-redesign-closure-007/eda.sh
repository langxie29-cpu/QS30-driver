root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
a=/home/jiadama/Documents/Codex/2026-12-06-linux-agent/xl
e=$a/state/bootstrap-003-tools/root/usr
gui=/home/jiadama/Documents/Codex/2026-12-13/laboratory-xl-harness-002-heterogeneous-autonomous/work/gui-root/usr
export LD_LIBRARY_PATH=$e/lib/x86_64-linux-gnu:$e/lib:$gui/lib/x86_64-linux-gnu:$gui/lib PYTHONPATH=$e/lib/python3/dist-packages PATH=$e/bin:$PATH KICAD9_FOOTPRINT_DIR=$a/artifacts/orchestration/CAMPAIGN-006/kicad/usr/share/kicad/footprints KICAD9_SYMBOL_DIR=$e/share/kicad/symbols KICAD9_TEMPLATE_DIR=$e/share/kicad/template
export HOME=$root/home LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$HOME/.config/kicad/9.0"
eda_run() {
  local -a opts=(--ro-bind / / --dev /dev --proc /proc --tmpfs /tmp --bind "$root" "$root" --tmpfs /usr/share)
  for f in /usr/share/*; do if [[ -e "$f" && -d "$f" && ! -L "$f" ]]; then opts+=(--ro-bind "$f" "$f"); fi; done
  bwrap "${opts[@]}" --ro-bind "$e/share/kicad" /usr/share/kicad -- "$@"
}
