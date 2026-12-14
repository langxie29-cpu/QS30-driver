set -eu
cfg="$HOME/.config/kicad/9.0"
mkdir -p "$cfg"
{ echo '(fp_lib_table (version 7)'
for f in /usr/share/kicad/footprints/*.pretty; do
 name=${f##*/}
 printf ' (lib (name "%s") (type "KiCad") (uri "%s") (options "") (descr ""))\n' "${name%.pretty}" "$f"
done
echo ')'; } > "$cfg/fp-lib-table"
