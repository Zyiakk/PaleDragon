#!/bin/bash
# Builds build/PaleDragon.pak and copies it into the test instance's Mods/ (--no-deploy: not). Close the game first.
# Release packaging (versions/<v>/) is scripts/package.sh.
# Chain: model (tools/blender/dragon.py: receiver, barrel group, shell) -> skins -> her animations (tools/blender/pd_anims.py on the kit's
# rig, scripts/paledragon/poses.py; every check must pass) -> unit tests -> generator -> import -> BPGen over build/anim/manifest.txt (the
# sequences A_PD_*) -> BPGen over the main manifest (montages, classes, tables) -> Wine cook -> pak -> checks -> test instance.
set -euo pipefail
source "$(dirname "$0")/../config.sh"
cd "$W"
MOD=PaleDragon
DEPLOY=1; [[ " $* " == *" --no-deploy "* ]] && DEPLOY=0
if pgrep -f '[S]hipping\.exe' >/dev/null || pgrep -x TheKillingAntid >/dev/null; then
    echo "Close the game before running the editor." >&2
    exit 1
fi
mkdir -p "$BUILD"
if [[ " $* " != *" --from-import "* ]]; then
    blender -b --factory-startup --threads 5 --python-exit-code 1 --python tools/blender/dragon.py >build/mesh.log 2>&1 || { tail -20 build/mesh.log; exit 1; }
    python3 tools/skin_textures.py >build/skins.log || { tail -20 build/skins.log; exit 1; }
    blender -b --factory-startup --threads 10 --python-exit-code 1 --python tools/blender/skin_preview.py >build/preview.log 2>&1 || { tail -20 build/preview.log; exit 1; }
    python3 tools/skin_board.py >>build/preview.log
fi
python3 tools/hud_icon.py >build/hud.log
# her animations: our keys on the kit's rig (read at build time, never in the repo), checked, FBX round trip
[ -f "$EXTRACTED/kit/female.fbx" ] || { echo "the kit's rig is missing: $EXTRACTED/kit/female.fbx (AltUI's kit export)"; exit 1; }
NCLIPS=$(cd scripts && python3 -c 'from paledragon import poses; print(len(poses.CLIPS))')
mkdir -p build/anim
blender -b --factory-startup --python-exit-code 1 --python tools/blender/pd_anims.py -- build/anim >build/anim.log 2>&1 \
  || { grep -E 'PDANIMS BAD|Error|Traceback' build/anim.log | head -20; tail -5 build/anim.log; exit 1; }
grep -qE "^PDANIMS OK clips=$NCLIPS\$" build/anim.log || { tail -20 build/anim.log; exit 1; }
python3 scripts/paledragon/anims.py spec build/anim >/dev/null
python3 -m unittest discover -s tests >build/unit.log 2>&1 || { tail -30 build/unit.log; exit 1; }
python3 assets/gen/gen_paledragon.py
printf '92_paledragon.json\n' >assets/paledragon_manifest.txt
# Only clean the generated kit outputs for this mod.
for dir in "${KIT:?}/Content/Mod/$MOD" "${COOKED_WIN:?}/Mod/$MOD"; do
    if [[ -d "$dir" ]]; then
        mv "$dir" "$(mktemp -d "$BUILD/prior.XXXXXXXX")/$MOD"
    fi
done
"$ALTUI_DEV/scripts/edtest.sh" "$W/scripts/import_mesh.py" >build/import.log 2>&1 || { tail -14 build/import.log; exit 1; }
grep -q "EDTEST PASS PaleDragon" build/import.log || { grep -iE "error|Traceback" build/import.log | head -20; exit 1; }
# the animations first (their own manifest beside the FBX files): the montages of the main manifest name them
"$ALTUI_DEV/scripts/ue.sh" "$UPROJECT" -run=TKA_BPGen.BPGen -manifest="$W/build/anim/manifest.txt" \
  -fastexit -unattended -nullrhi -nosplash -stdout >build/bpgen_anim.log 2>&1 || true
grep -q "BPGEN manifest ok .*anims.json" build/bpgen_anim.log && ! grep -q "BPGEN FAILED" build/bpgen_anim.log \
  || { grep -iE 'error|BPGEN.*fail' build/bpgen_anim.log | head -30; echo "bpgen (animations) failed: build/bpgen_anim.log"; exit 1; }
"$ALTUI_DEV/scripts/ue.sh" "$UPROJECT" -run=TKA_BPGen.BPGen -manifest="$W/assets/paledragon_manifest.txt" \
  -fastexit -unattended -nullrhi -nosplash -stdout >build/bpgen.log 2>&1 || true
grep -q 'BPGEN manifest ok .*92_paledragon.json' build/bpgen.log || { grep -iE 'error:|BPGEN.*fail' build/bpgen.log|head -14; exit 1; }
# a node without exec wire compiles "fine" and reads as default: never let one through
if grep -q 'was pruned' build/bpgen.log; then grep 'was pruned' build/bpgen.log | head -5; exit 1; fi
! grep -q "BPGEN FAILED" build/bpgen.log || { grep "BPGEN FAILED" build/bpgen.log | head -5; exit 1; }
"$ALTUI_DEV/scripts/wincook.sh" -cookdir=Mod/$MOD | tee build/cook.log
(cd "$COOKED_WIN" && find "Mod/$MOD" -type f | sort) | while read -r f; do
    echo "\"$COOKED_WIN/$f\" \"../../../TheKillingAntidote/Content/$f\""
done >build/pak.rsp
"$UNREALPAK" "$BUILD/$MOD.pak" -create="$BUILD/pak.rsp" >build/pak.log 2>&1
# Mod_WeaponSkin's row struct S_WeaponSkin, AltUI's page structs and BPI_AltUIMod come from AltUI.pak, the loader row's struct from
# the Blueprint Loader's pak (never from ours): their files count as present
FL="$BUILD/game_filelist_with_altui.txt"; cp "$GAME_PAK_FILELIST" "$FL"
for P in "$GAME/Mods/AltUI.pak" "$GAME/Content/Paks/~mods/TKA_BlueprintLoader.pak"; do
python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); from pak11_extract import Pak; p = Pak(sys.argv[2])
print("\n".join((p.mount + f).replace("../../../", "").replace("//", "/") for f in p.files))' "$ALTUI_DEV/scripts" "$P" >>"$FL"; done
GAME_PAK_FILELIST="$FL" python3 "$TOOLS_DEV/scripts/verify_modpak.py" "$BUILD/$MOD.pak" >build/verify.log 2>&1 || true
grep 'VERIFY OK' build/verify.log
python3 scripts/verify_cooked.py "$BUILD/$MOD.pak"
python3 "$ALTUI_DEV/scripts/mod_ui_check.py" "$BUILD/$MOD.pak" | tail -3
if [[ $DEPLOY == 1 ]]; then
    rm -f "$GAME/Mods/$MOD.pak"; cp "$BUILD/$MOD.pak" "$GAME/Mods/$MOD.pak"
    echo "deployed $GAME/Mods/$MOD.pak"
fi
