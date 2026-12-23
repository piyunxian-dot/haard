#!/bin/bash
# Usage: build.sh [--generate]   (--generate overwrites the schematic, including manual edits)
K="${KICAD:-$LOCALAPPDATA/Programs/KiCad/10.0}"; K="${K//\\//}"
cd "$(dirname "$0")/.." || exit 1; N=esp32s3_pilot; CLI="$K/bin/kicad-cli.exe"
[ "$1" = --generate ] && { "$K/bin/python.exe" tools/generate.py "$K/share/kicad/symbols" . || exit 1; }
"$CLI" sch erc --severity-all --exit-code-violations -o output/erc.rpt $N.kicad_sch & e=$!
"$CLI" sch export netlist -o output/$N.net $N.kicad_sch & n=$!
"$CLI" sch export pdf -o output/$N.pdf $N.kicad_sch & p=$!
"$CLI" sch export bom --group-by Value,Footprint --fields 'Reference,Value,Footprint,MPN,${QUANTITY}' -o output/bom.csv $N.kicad_sch & b=$!
wait $e; echo "ERC exit $?"; wait $n || exit 1; wait $p || exit 1; wait $b || exit 1
"$K/bin/python.exe" tools/verify.py output/$N.net "$K/share/kicad/footprints"
