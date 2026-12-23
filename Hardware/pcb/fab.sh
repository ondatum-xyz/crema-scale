#!/bin/sh
# Factory files: gerbers and drill in fab/, and the schematic as a PDF. Run run.sh first.
set -e; cd "$(dirname "$0")"; N=crema-carrier; R=C
APP="${KICAD_APP:-/Applications/KiCad/KiCad.app}"; [ -d "$APP" ] || APP="$HOME/Applications/KiCad/KiCad.app"; CLI="$APP/Contents/MacOS/kicad-cli"
T=$(mktemp -d); mkdir -p fab; HERE=$PWD; exec 2>/dev/null
"$CLI" pcb export gerbers --no-protel-ext -l F.Cu,B.Cu,F.Mask,B.Mask,F.SilkS,B.SilkS,Edge.Cuts -o "$T/" $N.kicad_pcb
"$CLI" pcb export drill -o "$T/" $N.kicad_pcb
rm -f "fab/$N-$R-gerbers.zip"; (cd "$T" && zip -qX "$HERE/fab/$N-$R-gerbers.zip" *)
"$CLI" sch export pdf -o $N-schematic.pdf $N.kicad_sch; unzip -l "fab/$N-$R-gerbers.zip"
