#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/../config.sh"
cd "$W"
python3 -m unittest discover -s tests
python3 scripts/verify_cooked.py build/PaleDragon.pak
grep -q 'VERIFY OK' build/verify.log
V=0.3.0
out=versions/$V
mkdir -p "$out"
sed -e "1s/\$/ $V/" -e "s#versions/$V/##g" -e "/^## Build/,\$d" README.md >"$out/README.md"
sed -i -e :a -e '/^\n*$/{$d;N;ba' -e '}' "$out/README.md"
cat >"$out/CHANGELOG.md" <<'EOF2'
# Pale Dragon 0.3.0

Needs AltUI 3.5.0 or later and the Blueprint Loader, as before.

* Own animations instead of the game's shotgun ones. Jodi holds Pale Dragon by the fore-end; before, her left hand sat
  at the muzzle end where the game's shotgun has its pump.
* Aiming, she brings the gun up to her cheek and looks over the barrels.
* A shot only kicks, with no pumping.
* Reloading breaks the gun open: the barrels drop, the spent shells slide out, she takes as many shells from her belt as
  are missing, pushes them into the chambers and swings the gun shut.
* Near a wall she raises the gun upright, also when she is not aiming (the game did this only while aiming).
* New switch "Own animations" on the "Pale Dragon" page, on by default. Turned off, the gun uses the game's shotgun
  animations again the next time she draws it.
* Buttons "Get Pale Dragon" and "Get 30 shells" at the top of the "Pale Dragon" page.

# Pale Dragon 0.2.0

Needs AltUI 3.5.0 or later (was 3.0.0) and the Blueprint Loader.

* Ten skins besides the original look, all in the pak: Fieldworn, Neon Wyrm, Eclipse, Ashwood, Blood Oath, Jade Emperor,
  Frostbite, Ember Damascus, Maki-e and Scavenger. Neon Wyrm and Ember Damascus glow in the dark. Chosen on AltUI's Mods tab,
  page "Pale Dragon", or in the Weapons tab, which shows the skins' own pictures. Followers carrying Pale Dragon change with it.
* The carved dragons have all four legs, a split beard and a neck that joins the head.
* The game's weapon light now points along the barrels; it pointed sideways before. New switch "Weapon light" on the
  "Pale Dragon" page takes it off the gun and back on.
* Own white silhouette in the HUD, the radial weapon menu and the score list after a map (was a white square there).

# Pale Dragon 0.1.3

First release. A standalone double-barrel shotgun with its own pickup, inventory icon, weapon class and two-shell
capacity. Each shot fires one load of pellets per barrel and every pellet hits twice as hard as the game's shotgun.
Uses standard shotgun ammunition and the game's shotgun animations.
EOF2
cp build/PaleDragon.pak "$out/"
# Blender writes the .blend path into the PNG text chunks: copy the pixels only
python3 -c 'import sys; from PIL import Image; Image.open(sys.argv[1]).save(sys.argv[2])' build/Preview.png "$out/Preview.png"
cd "$out"
zip -q PaleDragon-$V.zip PaleDragon.pak Preview.png README.md CHANGELOG.md
sha256sum PaleDragon.pak PaleDragon-$V.zip >SHA256SUMS
sha256sum -c SHA256SUMS
unzip -tq PaleDragon-$V.zip
