#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/../config.sh"
cd "$W"
MOD=PaleDragon
if pgrep -x TheKillingAntid >/dev/null; then
    echo "Close the game before running the editor." >&2
    exit 1
fi
mkdir -p "$BUILD"
if [[ "${1:-}" != --from-import ]]; then
    blender -b --factory-startup --threads 5 --python-exit-code 1 --python tools/blender/dragon.py >build/mesh.log 2>&1
fi
python3 assets/gen/gen_paledragon.py
printf '92_paledragon.json\n' >assets/paledragon_manifest.txt
# Only clean the generated kit outputs for this mod.
for dir in "${KIT:?}/Content/Mod/$MOD" "${COOKED_WIN:?}/Mod/$MOD"; do
    if [[ -d "$dir" ]]; then
        mv "$dir" "$(mktemp -d "$BUILD/prior.XXXXXXXX")/$MOD"
    fi
done
"$ALTUI_DEV/scripts/edtest.sh" "$W/scripts/import_mesh.py" >build/import.log 2>&1 || { tail -14 build/import.log; exit 1; }
"$ALTUI_DEV/scripts/ue.sh" "$UPROJECT" -run=TKA_BPGen.BPGen -manifest="$W/assets/paledragon_manifest.txt" \
  -fastexit -unattended -nullrhi -nosplash -stdout >build/bpgen.log 2>&1 || true
grep -q 'BPGEN manifest ok .*92_paledragon.json' build/bpgen.log || { grep -iE 'error:|BPGEN.*fail' build/bpgen.log|head -14; exit 1; }
"$ALTUI_DEV/scripts/wincook.sh" -cookdir=Mod/$MOD | tee build/cook.log
(cd "$COOKED_WIN" && find "Mod/$MOD" -type f | sort) | while read -r f; do
    echo "\"$COOKED_WIN/$f\" \"../../../TheKillingAntidote/Content/$f\""
done >build/pak.rsp
"$UNREALPAK" "$BUILD/$MOD.pak" -create="$BUILD/pak.rsp" >build/pak.log 2>&1
python3 "$TKAINFO_DEV/scripts/verify_modpak.py" "$BUILD/$MOD.pak" >build/verify.log 2>&1
grep 'VERIFY OK' build/verify.log
"$W/scripts/package.sh"
