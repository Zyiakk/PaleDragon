import os, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if "ALTUI_DEV" not in os.environ:   # the AltUI checkout named in config.sh
    import subprocess
    os.environ["ALTUI_DEV"] = subprocess.run(["bash","-c",'source config.sh && printf %s "$ALTUI_DEV"'],cwd=ROOT,
                                             capture_output=True,text=True,check=True).stdout
sys.path[:0] = [str(ROOT/"assets/gen"),str(ROOT/"assets")]
import gen_paledragon as g
import design


class PaleDragon(unittest.TestCase):
    def setUp(self):
        self.assets = {e["path"]:e for e in g.build()}

    def test_inventory(self):
        for table,struct in [("Mod_ExtraItemTable",g.P_ITEM_S),("Mod_ExtraWeaponTable",g.P_WEAPONTBL_S)]:
            data = self.assets[g.MOD+"/"+table]
            self.assertEqual(data["row_struct"],struct)
            self.assertEqual(set(data["rows"]),{"PD_PaleDragon"})
        item = self.assets[g.MOD+"/Mod_ExtraItemTable"]["rows"][g.ROW]
        self.assertEqual(item["Flag"],2)
        self.assertEqual(item["InteractiveClass"],g.classname(g.WEAPON))
        self.assertEqual(item["ActorClass"],g.classname(g.ITEM))
        self.assertTrue(item["UnequipWeapon"])

    def test_buttons_give_gun_and_shells(self):
        rows = self.assets[g.MOD+"/AltUI_Fields"]["rows"]
        self.assertEqual([rows["PD_"+k]["Type"] for k,_ in g.BUTTONS],["Button","Button"])
        orders = [r["Order"] for r in rows.values()]
        self.assertEqual(sorted(orders),list(range(len(rows))))
        ev = self.assets[g.SETTINGS]["event_graph"]["nodes"]
        self.assertIn("Got A Gun",[n.get("function") for n in ev])
        put = next(n for n in ev if n.get("function")=="Put Item to Bag")
        self.assertEqual((put["in"]["item name"],put["in"]["num"]),("ShotgunAmmo","30"))

    def test_two_shot_ammo(self):
        data = self.assets[g.MOD+"/Mod_ExtraWeaponTable"]["rows"][g.ROW]
        self.assertEqual((data["Ammo"],data["DefaultMagSize"]),("ShotgunAmmo",2))
        self.assertEqual(data["Icon"],g.HUD_SPRITE)   # score screen picture

    def test_classes_are_independent(self):
        for path,parent in [(g.WEAPON,g.GUN),(g.ITEM,g.PICKUP)]:
            self.assertTrue(path.startswith(g.MOD+"/"))
            self.assertEqual(self.assets[path]["parent"],parent)
            nodes = [n for f in self.assets[path]["functions"] for n in f["graph"]["nodes"]]
            self.assertIn(g.MODEL,[n.get("in",{}).get("NewMesh") for n in nodes])
            self.assertIn(g.ROW,[n.get("in",{}).get("Item Name") for n in nodes])

    def test_gun_switch(self):
        funcs = {f["name"]:f for f in self.assets[g.WEAPON]["functions"]}
        self.assertTrue(funcs["Get Weapon Name"]["override"])
        switch = funcs[g.SHOW]
        parent = next(n for n in switch["graph"]["nodes"] if n["kind"]=="call_parent")
        self.assertEqual(parent["in"]["visible"],"true")
        self.assertEqual(parent["function"],g.SHOW)

    def test_hud_icon_is_our_sprite(self):
        f = next(f for f in self.assets[g.WEAPON]["functions"] if f["name"]==g.ICON_FN)
        self.assertTrue(f["override"] and f["pure"])
        self.assertEqual(f["graph"]["nodes"][0]["in"]["WeaponIcon"],g.HUD_SPRITE)
        stub = {f["name"] for f in self.assets[g.P_WEAPON]["functions"]}
        self.assertIn(g.ICON_FN,stub)

    def test_twice_the_shotgun(self):
        funcs = {f["name"]:f for f in self.assets[g.WEAPON]["functions"]}
        reset = funcs[g.RESET]["graph"]["nodes"]
        self.assertIn(("call_parent",g.RESET),[(n["kind"],n.get("function")) for n in reset])
        self.assertIn("2.0",[n.get("in",{}).get("Weapon Damage") for n in reset])
        loads = [n for n in funcs[g.BALLISTIC]["graph"]["nodes"] if n["kind"]=="call_parent"]
        self.assertEqual([n["function"] for n in loads],[g.BALLISTIC]*2)
        self.assertTrue(funcs[g.RESET]["override"] and funcs[g.BALLISTIC]["override"])

    def test_materials_and_sockets(self):
        self.assertTrue({"Ivory","Lacquer","Silver"} <= set(design.PALETTE))
        self.assertGreater(design.SOCKETS["Muzzle"][0],0)
        self.assertLess(design.SOCKETS["Shoulder"][0],0)

    def test_game_space_matches_shotgun(self):
        # The game's shotgun points its muzzle along Unreal +Y with Z up.
        x,y,z = design.game_space(design.SOCKETS["Muzzle"])
        self.assertGreater(y,40)
        self.assertAlmostEqual(x,0)
        self.assertEqual(z,design.SOCKETS["Muzzle"][2])

    def test_mod_page(self):
        sys.path.insert(0, os.path.join(os.environ["ALTUI_DEV"], "assets", "gen"))
        import modui as mu
        e = self.assets[g.MOD + "/" + mu.ENTRIES_TABLE]["rows"]
        self.assertEqual(e, {"PD_Skins": {"Caption": "Pale Dragon", "Actor": g.classname(g.SETTINGS), "Order": 0}})
        rows = self.assets[g.MOD + "/" + mu.FIELDS_TABLE]["rows"]
        self.assertEqual(list(rows), ["PD_GiveGun", "PD_GiveAmmo", "PD_Skin", "PD_Light", "PD_Own"])
        f = rows["PD_Skin"]
        self.assertEqual((f["Entry"], f["Key"], f["Type"], f["Label"]), ("PD_Skins", g.ROW, "WeaponSkin", "Skin"))
        self.assertEqual(f["PicDefault"], g.tex("Original", "Tile"))
        t = rows["PD_Light"]
        self.assertEqual((t["Entry"], t["Key"], t["Type"], t["Label"]), ("PD_Skins", g.LIGHT_KEY, "Toggle", "Weapon light"))
        self.assertGreater(t["Order"], f["Order"])
        loader = self.assets[g.MOD + "/TKA_BlueprintLoader"]
        self.assertEqual(loader["rows"], {"PaleDragon": {"Actor Class": g.classname(g.SETTINGS)}})

    def test_settings_actor(self):
        sys.path.insert(0, os.path.join(os.environ["ALTUI_DEV"], "assets", "gen"))
        import modui as mu
        order = [e["path"] for e in g.build()]
        full = len(order) - 1 - order[::-1].index(g.SETTINGS)
        bp = g.build()[full]
        self.assertEqual(bp["interfaces"], [mu.INTERFACE])
        self.assertEqual([(v["name"], v["type"], v.get("default")) for v in bp["variables"]], [(g.LIGHT_VAR, "bool", "true"), (g.PA.OWN_VAR, "bool", "true")])   # both default on
        self.assertEqual({f["name"] for f in bp["functions"]}, {mu.GET_VALUE, "Save", "Push"})
        ev = bp["event_graph"]["nodes"]
        self.assertIn(mu.ON_CHANGED, [n.get("name") for n in ev if n["kind"] == "event"])
        self.assertIn(g.LIGHT_KEY, [n.get("in", {}).get("B") for n in ev])
        sg = self.assets[g.SG]
        self.assertEqual([(v["name"], v.get("default")) for v in sg["variables"]], [(g.LIGHT_VAR, "true"), (g.PA.OWN_VAR, "true")])
        # classes before the tables that name them; the full settings actor after the gun's first pass (it calls PD Apply Light)
        self.assertLess(full, order.index(g.MOD + "/AltUI_Entries"))
        self.assertLess(order.index(g.WEAPON), full)
        push = next(f for f in bp["functions"] if f["name"] == "Push")
        self.assertIn(g.APPLY, [n.get("function") for n in push["graph"]["nodes"]])

    def test_weapon_light_overrides(self):
        funcs = {f["name"]: f for f in self.assets[g.WEAPON]["functions"]}
        for name in (g.HAS, g.TRY, g.SETVIS):
            self.assertTrue(funcs[name]["override"], name)
        self.assertTrue(funcs[g.HAS]["pure"] and funcs[g.LIGHT_ON]["pure"])
        self.assertEqual([p["name"] for p in funcs[g.TRY]["inputs"]], ["power on", "sound"])
        self.assertEqual([p["name"] for p in funcs[g.TRY]["outputs"]], ["successed"])
        self.assertEqual([p["name"] for p in funcs[g.HAS]["outputs"]], ["yes"])
        for name in (g.TRY, g.SETVIS):   # the game's version still runs (light on; Set Visible always first)
            parents = [n for n in funcs[name]["graph"]["nodes"] if n["kind"] == "call_parent"]
            self.assertEqual([(n["function"], n["class"]) for n in parents], [(name, g.P_WEAPON)])
        self.assertEqual(funcs[g.SETVIS]["graph"]["exec"][0][:2], ["entry", "sup"])
        apply = funcs[g.APPLY]["graph"]["nodes"]
        calls = [(n.get("class"), n.get("function")) for n in apply if n["kind"] == "call"]
        self.assertIn((g.FLASH, g.SETVIS), calls)   # the lamp's own Set Visible: hidden + powered off, never destroyed
        self.assertNotIn("K2_DestroyActor", [c[1] for c in calls])
        stub = {f["name"] for f in self.assets[g.P_WEAPON]["functions"]}
        self.assertTrue({g.HAS, g.TRY, g.ISVIS} <= stub)
        self.assertIn("Flashlight", [v["name"] for v in self.assets[g.P_WEAPON]["variables"]])

    def test_exec_nodes_are_wired(self):
        # these are exec nodes in BPGen: left out of every chain they are pruned and read as default (PD Light On, 2026-12-23)
        impure = {"GetActorOfClass", "GetAllActorsOfClass", "DoesSaveGameExist", "LoadGameFromSlot", "CreateSaveGameObject", "SaveGameToSlot"}
        for e in g.build():
            graphs = [f.get("graph") for f in e.get("functions", [])] + [e.get("event_graph")]
            for gr in filter(None, graphs):
                wired = {i.split(":")[0] for c in gr["exec"] for i in c}
                for n in gr["nodes"]:
                    if n.get("function") in impure:
                        self.assertIn(n["id"], wired, (e["path"], n["function"]))

    def test_one_primary_return_per_graph(self):
        # BPGen: a second "return" merges into the first (the last default wins); extra exits are "return_new"
        for e in g.build():
            for f in e.get("functions", []):
                kinds = [n["kind"] for n in f.get("graph", {}).get("nodes", [])]
                self.assertLessEqual(kinds.count("return"), 1, (e["path"], f["name"]))

    def test_skin_table(self):
        sys.path.insert(0, os.path.join(os.environ["ALTUI_DEV"], "scripts"))
        import weapon_skins as ws, skins
        t = self.assets[g.MOD + "/" + ws.TABLE_NAME]
        self.assertEqual(t["row_struct"], ws.STRUCT_PATH)
        ids = [s["id"] for s in skins.SKINS if s["id"] != "Original"]
        self.assertEqual(list(t["rows"]), ["PD_" + i for i in ids])
        for s in skins.SKINS[1:]:
            row = t["rows"]["PD_" + s["id"]]
            self.assertEqual((row["Weapon"], row["Caption"]), (g.ROW, s["caption"]))
            for member, suffix in (("MainTex", "D"), ("NormalTex", "N"), ("MetallicTex", "M"), ("Icon", "Tile")):
                self.assertEqual(row[member], g.tex(s["id"], suffix))
        # one pak = one mod: every asset in /Game/Mod/PaleDragon/, a single TKA_Mod_Table
        self.assertTrue(all(p.startswith(g.MOD + "/") for p in self.assets if p.startswith("/Game/Mod/")), list(self.assets))
        self.assertEqual([p for p in self.assets if p.endswith("/TKA_Mod_Table")], [g.MOD + "/TKA_Mod_Table"])
        self.assertTrue(all(g.tex(s["id"], "D").startswith(g.MOD + "/") for s in skins.SKINS))
