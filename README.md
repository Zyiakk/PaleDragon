# Pale Dragon

Pale Dragon adds a separate two-shot shotgun to The Killing Antidote. White lacquer covers the stock and fore-end. Ivory dragons with jade eyes run along the sides beneath twin silver barrels. Ten more skins come with it, from worn field wood to a glowing neon wyrm.

![Jodi aims Pale Dragon in the Blood Oath skin](versions/0.2.0/screenshots/01-blood-oath-aiming.jpg)

| | |
|---|---|
| ![Blood Oath by the container](versions/0.2.0/screenshots/02-blood-oath-by-the-container.jpg) | ![Aiming in the Neon Wyrm skin](versions/0.2.0/screenshots/03-neon-wyrm-aiming.jpg) |
| ![Neon Wyrm in the yard](versions/0.2.0/screenshots/04-neon-wyrm-in-the-yard.jpg) | ![The original look and the skin row on the mod page](versions/0.2.0/screenshots/05-skin-original-on-the-mod-page.jpg) |

## Own animations

Jodi holds Pale Dragon by the fore-end, not at the muzzle end where the game's shotgun has its pump. Aiming, she brings the gun up to her cheek and looks over the barrels. A shot only kicks, with no pumping. Reloading breaks the gun open: the barrels drop, the spent shells slide out, she takes as many shells from her belt as are missing, pushes them into the chambers and swings the gun shut. Near a wall she raises the gun upright, also when she is not aiming.

The switch “Own animations” on the Mods tab page “Pale Dragon” is on by default. Turned off, the next time she draws the gun it uses the game's shotgun poses, pump and shell-by-shell reload again.

![Breaking the gun open to reload](versions/0.3.0/screenshots/05-break-action-reload.gif)

| | |
|---|---|
| ![Aiming: the gun up at her cheek](versions/0.3.0/screenshots/06-aiming.jpg) | ![Aiming, close up](versions/0.3.0/screenshots/07-aiming-close-up.jpg) |
| ![Aiming, seen from the front](versions/0.3.0/screenshots/08-aiming-from-the-front.jpg) | ![Cheek on the stock](versions/0.3.0/screenshots/09-aiming-cheek-on-the-stock.jpg) |
| ![Looking over the barrels](versions/0.3.0/screenshots/10-aiming-over-the-barrels.jpg) | ![Aiming, seen from her left](versions/0.3.0/screenshots/11-aiming-from-the-left.jpg) |

| | |
|---|---|
| ![At a wall she raises the gun upright](versions/0.3.0/screenshots/01-wall-pose-standing.jpg) | ![Along the wall](versions/0.3.0/screenshots/02-wall-pose-along-the-wall.jpg) |
| ![Crouched at the wall](versions/0.3.0/screenshots/03-wall-pose-crouched.jpg) | ![Crouched along the wall](versions/0.3.0/screenshots/04-wall-pose-crouched-along-the-wall.jpg) |

## Skins

Original plus ten skins, all in the pak: Fieldworn, Neon Wyrm, Eclipse, Ashwood, Blood Oath, Jade Emperor, Frostbite, Ember Damascus, Maki-e and Scavenger. Neon Wyrm and Ember Damascus glow in the dark. Pick a skin on AltUI's Mods tab, page "Pale Dragon", or in the Weapons tab; both show the same choice. Followers carrying Pale Dragon change with it at once; a Pale Dragon lying on the ground keeps the original look.

| | |
|---|---|
| ![Fieldworn](versions/0.2.0/screenshots/06-skin-fieldworn-on-the-mod-page.jpg) | ![Neon Wyrm](versions/0.2.0/screenshots/07-skin-neon-wyrm-on-the-mod-page.jpg) |
| ![Eclipse](versions/0.2.0/screenshots/08-skin-eclipse-on-the-mod-page.jpg) | ![Ashwood](versions/0.2.0/screenshots/09-skin-ashwood-on-the-mod-page.jpg) |
| ![Blood Oath](versions/0.2.0/screenshots/10-skin-blood-oath-on-the-mod-page.jpg) | ![Jade Emperor](versions/0.2.0/screenshots/11-skin-jade-emperor-on-the-mod-page.jpg) |
| ![Frostbite](versions/0.2.0/screenshots/12-skin-frostbite-on-the-mod-page.jpg) | ![Ember Damascus](versions/0.2.0/screenshots/13-skin-ember-damascus-on-the-mod-page.jpg) |
| ![Maki-e](versions/0.2.0/screenshots/14-skin-maki-e-on-the-mod-page.jpg) | ![Scavenger](versions/0.2.0/screenshots/15-skin-scavenger-on-the-mod-page.jpg) |

## In game

Install the Blueprint Loader and AltUI 3.5.0 or later. Close the game and place PaleDragon.pak in TheKillingAntidote/Mods. Take it with the button “Get Pale Dragon” at the top of the Mods tab page “Pale Dragon”, or turn on “All items” in AltUI, open the Inventory tab and take Pale Dragon from the list. Use regular shotgun ammunition; the button “Get 30 shells” on the same page puts 30 into the backpack. The original shotgun remains available.

Pale Dragon holds only two shells, so you reload after every second shot. Each shot fires two loads of pellets, twice as many as the game's shotgun, and every pellet hits twice as hard. The sound is the game's shotgun.

The weapon light the game mounts on its guns sits under the barrels and shines forward. The switch “Weapon light” on the Mods tab page “Pale Dragon” takes it off the gun and back on at once.

Pale Dragon has its own white silhouette in the HUD, in the radial weapon menu like the game's own guns, and in the score list after a map.

![Pale Dragon in the radial weapon menu](versions/0.1.3/screenshots/10-radial-weapon-menu.jpg)

## The first look (0.1.3)

| | |
|---|---|
| ![Jodi aims Pale Dragon at night](versions/0.1.3/screenshots/01-aiming-at-night.jpg) | ![The twin silver barrels](versions/0.1.3/screenshots/02-twin-barrels.jpg) |
| ![A carved dragon on the receiver](versions/0.1.3/screenshots/06-dragon-on-the-receiver.jpg) | ![Ivory dragons on white lacquer](versions/0.1.3/screenshots/08-ivory-dragons-and-white-lacquer.jpg) |

## Build

Start from an Unreal 4.27 TKA mod kit with the AltUI editor stubs. Copy config.example.sh to config.sh and adjust the paths. Run `python3 -m unittest discover -s tests` and `scripts/build.sh --no-deploy`. The latter runs Blender, bakes the maps and paints the skin textures, imports the mesh, textures and icons, generates the Blueprints and tables, cooks the Windows assets and verifies build/PaleDragon.pak. Without `--no-deploy` it also copies the pak into the game folder named in config.sh. `scripts/package.sh` makes the release folder `versions/<version>`.
