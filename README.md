# Pale Dragon

Pale Dragon adds a separate two-shot shotgun to The Killing Antidote. White lacquer covers the stock and fore-end. Ivory dragons with jade eyes run along the sides beneath twin silver barrels.

![Jodi aims Pale Dragon at night](versions/0.1.3/screenshots/01-aiming-at-night.jpg)

| | |
|---|---|
| ![The twin silver barrels](versions/0.1.3/screenshots/02-twin-barrels.jpg) | ![Barrels raised](versions/0.1.3/screenshots/03-barrels-raised.jpg) |
| ![The barrels pointing towards the camera](versions/0.1.3/screenshots/04-barrels-towards-the-camera.jpg) | ![Both muzzles close up](versions/0.1.3/screenshots/05-muzzles-close-up.jpg) |
| ![A carved dragon on the receiver](versions/0.1.3/screenshots/06-dragon-on-the-receiver.jpg) | ![Aiming in the skatepark](versions/0.1.3/screenshots/07-aiming-in-the-skatepark.jpg) |
| ![Ivory dragons on white lacquer](versions/0.1.3/screenshots/08-ivory-dragons-and-white-lacquer.jpg) | ![Stock and receiver](versions/0.1.3/screenshots/09-stock-and-receiver.jpg) |

## In game

Install AltUI 3.0.0 or later. Close the game and place PaleDragon.pak in TheKillingAntidote/Mods. In AltUI, turn on “All items”, open the Inventory tab and take Pale Dragon from the list. Use regular shotgun ammunition. The original shotgun remains available.

Pale Dragon holds only two shells, so you reload after every second shot. Each shot fires two loads of pellets, twice as many as the game's shotgun, and every pellet hits twice as hard. The weapon otherwise inherits the game's shotgun firing, sound and reload animations. The two barrels are part of the new static model. The action does not open during reloading.

Pale Dragon also appears in the radial weapon menu like the game's own guns.

![Pale Dragon in the radial weapon menu](versions/0.1.3/screenshots/10-radial-weapon-menu.jpg)

## Build

Start from an Unreal 4.27 TKA mod kit with the AltUI editor stubs. Copy config.example.sh to config.sh and adjust the paths. Run `python3 -m unittest discover -s tests` and `scripts/build.sh`. The latter runs Blender, imports the mesh and icon, generates the Blueprints and tables, cooks the Windows assets and verifies build/PaleDragon.pak. It does not install or publish the mod.
