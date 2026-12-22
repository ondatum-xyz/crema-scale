#!/bin/sh
# Rebuild the project, then run KiCad's checks. KICAD_APP: path to KiCad.app if it isn't in /Applications.
set -e; cd "$(dirname "$0")"
APP="${KICAD_APP:-/Applications/KiCad/KiCad.app}"; [ -d "$APP" ] || APP="$HOME/Applications/KiCad/KiCad.app"
CLI="$APP/Contents/MacOS/kicad-cli"; PY="$APP/Contents/Frameworks/Python.framework/Versions/Current/bin/python3"
"$PY" build.py; OUT="${OUT:-$(mktemp -d)}"
"$CLI" sch erc --severity-all --exit-code-violations -o "$OUT/erc.rpt" *.kicad_sch || { cat "$OUT/erc.rpt"; BAD=1; }
"$CLI" pcb drc --refill-zones --save-board --severity-all --schematic-parity --exit-code-violations -o "$OUT/drc.rpt" *.kicad_pcb || { cat "$OUT/drc.rpt"; BAD=1; }
[ -z "$BAD" ] && echo "ERC, DRC and schematic parity: clean"
