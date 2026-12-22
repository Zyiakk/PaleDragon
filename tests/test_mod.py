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

    def test_two_shot_ammo(self):
        data = self.assets[g.MOD+"/Mod_ExtraWeaponTable"]["rows"][g.ROW]
        self.assertEqual((data["Ammo"],data["DefaultMagSize"]),("ShotgunAmmo",2))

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
