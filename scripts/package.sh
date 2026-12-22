#!/bin/bash
set -euo pipefail
source "$(dirname "$0")/../config.sh"
cd "$W"
python3 -m unittest discover -s tests
python3 scripts/verify_cooked.py build/PaleDragon.pak
grep -q 'VERIFY OK' build/verify.log
out=versions/0.1.3
mkdir -p "$out"
sed -e "1s/\$/ 0.1.3/" -e "s#versions/0.1.3/##g" -e "/^## Build/,\$d" README.md >"$out/README.md"
sed -i -e :a -e '/^\n*$/{$d;N;ba' -e '}' "$out/README.md"
cat >"$out/CHANGELOG.md" <<'EOF'
# Pale Dragon 0.1.3

First release. A standalone double-barrel shotgun with its own pickup, inventory icon, weapon class and two-shell
capacity. Each shot fires one load of pellets per barrel and every pellet hits twice as hard as the game's shotgun.
Uses standard shotgun ammunition and the game's shotgun animations.
EOF
cp build/PaleDragon.pak build/Preview.png "$out/"
cd "$out"
zip -q PaleDragon-0.1.3.zip PaleDragon.pak Preview.png README.md CHANGELOG.md
sha256sum PaleDragon.pak PaleDragon-0.1.3.zip >SHA256SUMS
sha256sum -c SHA256SUMS
unzip -tq PaleDragon-0.1.3.zip
