"""Own animations (spec internal design notes): poses, BPGen spec, generator."""
import json, os, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if "ALTUI_DEV" not in os.environ:
    import subprocess
    os.environ["ALTUI_DEV"] = subprocess.run(["bash", "-c", 'source config.sh && printf %s "$ALTUI_DEV"'], cwd=ROOT,
                                             capture_output=True, text=True, check=True).stdout
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "assets/gen"), str(ROOT / "assets")]
from paledragon import poses as PO, anims as AN
import design as D
import pd_anim as PA


class Poses(unittest.TestCase):
    def test_reload_opening_is_what_the_weapon_turns(self):
        # the clip's bopen and PD Reload Tick's OPEN_PHASES are one curve: closed at both ends, open while the shells go in
        c = PO.clip("Reload")
        for f, p in enumerate(c): self.assertAlmostEqual(p["bopen"], PO.bopen_at(f / float(PO.FPS)), 6)
        self.assertEqual((c[0]["bopen"], c[-1]["bopen"]), (0.0, 0.0))
        t_in = [t for e, t in PO.RELOAD_EVENTS if e == "MagIn"]
        for t in t_in + [PO.EJECT[0], PO.EJECT[1], dict(PO.RELOAD_EVENTS)["NewMag"]]:
            self.assertAlmostEqual(PO.bopen_at(t), 1.0, 6)

    def test_reload_events_in_order_inside_the_clip(self):
        t = [x for _, x in PO.RELOAD_EVENTS]
        self.assertEqual(t, sorted(t)); self.assertLess(t[-1], PO.RELOAD_TIME - AN.RELOAD_FREE)
        self.assertEqual([e for e, _ in PO.RELOAD_EVENTS].count("MagIn"), 2)   # one MagIn per shell (two barrels)
        self.assertLess(PO.EJECT[1], dict(PO.RELOAD_EVENTS)["NewMag"] + 0.2)

    def test_hold_poses_keep_the_left_hand_on_the_fore_end(self):
        for name in PO.HOLDS:
            for p in PO.clip(name): self.assertTrue(p["lfree"] == 0.0 and p["lshell"] == 0.0 and p["bopen"] == 0.0, name)

    def test_shot_starts_and_ends_on_the_aim_pose(self):
        c = PO.clip("Fire")
        for k in ("gun", "spine", "neck"):
            self.assertEqual(c[0][k], PO.P_AIM[k]); self.assertEqual(c[-1][k], PO.P_AIM[k])

    def test_barrel_point_turns_muzzle_down(self):
        muzzle = PO.W(D.SOCKETS["Muzzle"])
        y, z = PO.barrel_point(muzzle, 1.0)[1:]
        self.assertLess(z, muzzle[2] - 20)       # 50 deg about the hinge: the muzzle drops ~25 cm
        self.assertEqual(PO.barrel_point(muzzle, 0.0), muzzle)

    def test_wall_line_is_the_held_gun(self):
        """poses.WALL_FROM / WALL_TO = sockets Mag and Muzzle of HoldIdle in her actor's frame (floor 83 under the capsule centre)."""
        for k, want in (("Mag", PO.WALL_FROM), ("Muzzle", PO.WALL_TO)):
            x, y, z = PO.gun_point(PO.P_IDLE["gun"], PO.W(D.SOCKETS[k]))
            for a, b in zip((-y, -x, z - 83.0), want): self.assertAlmostEqual(a, b, delta=0.6, msg=k)

    def test_fore_end_grip_behind_the_lamp(self):
        self.assertLess(PO.L_FORE[0][1] + 3.0, 23.65)     # palm (and its width) behind the game's lamp on the fore-end
        self.assertGreater(PO.L_FORE[0][1], D.BARREL_X)   # on the fore-end, not the receiver


class Spec(unittest.TestCase):
    def test_spec_entries(self):
        d = ROOT / "build" / "anim"
        if not all((d / ("A_PD_%s.fbx" % n)).exists() for n, _, _ in PO.CLIPS): self.skipTest("run tools/blender/pd_anims.py first")
        s = {e["path"]: e for e in AN.spec(str(d))["assets"]}
        self.assertEqual(s[PO.anim_path("Fire")].get("additive"), "frame0")
        self.assertNotIn("additive", s[PO.anim_path("Reload")])
        self.assertEqual(list(s[PO.anim_path("Reload")]["curves"]), ["No Montage"])

    def test_montages(self):
        self.assertEqual(dict((n, s) for n, s, _, _ in AN.MONTAGES), {"Fire": "Additive", "Reload": "UpperBody"})
        self.assertEqual([n["values"]["Event"] for n in AN.montage_notifies("Fire")], ["ShakeBody", "ShakeBody"])


class Generator(unittest.TestCase):
    def setUp(self):
        import gen_paledragon as g
        self.g = g; self.assets = {e["path"]: e for e in g.build()}

    def fns(self, path): return {f["name"]: f for f in self.assets[path].get("functions", [])}

    def test_weapon_overrides(self):
        f = self.fns(self.g.WEAPON)
        for name in ("Get Animations for AnimBlueprint", "Get Player Montage", "Pump", "Reload", "New Mag Installed"):
            self.assertTrue(f[name].get("override"), name)
        for name in (PA.OWN, PA.FOLLOW, PA.TICK): self.assertIn(name, f)
        self.assertTrue(f[PA.OWN].get("pure"))

    def test_wall_pose_while_holding(self):
        f = self.fns(self.g.WEAPON)
        nodes = f[PA.WALL]["graph"]["nodes"]
        pl = [n for n in nodes if n.get("function") == "PlaySlotAnimationAsDynamicMontage"]
        self.assertEqual(len(pl), 1)
        self.assertIn(PO.anim_path("HoldWall"), pl[0]["in"]["Asset"]); self.assertEqual(pl[0]["in"]["SlotNodeName"], "UpperBody")
        self.assertTrue(any(n.get("function") == "Montage_Stop" for n in nodes))
        self.assertIn('"%s"' % PA.WALL, json.dumps(self.assets[self.g.WEAPON].get("event_graph", self.assets[self.g.WEAPON])))
        cpb = {v["name"] for v in self.assets[self.g.P_CPB]["variables"]}
        self.assertLessEqual({"in hand weapon", "Wanna Aim"}, cpb)

    def test_parent_calls_bind_to_the_shotgun(self):
        f = self.fns(self.g.WEAPON)
        for name in ("Get Player Montage", "Pump", "Reload", "New Mag Installed"):
            sup = [n for n in f[name]["graph"]["nodes"] if n.get("kind") == "call_parent"]
            self.assertTrue(sup and all(n["class"] == PA.SHOTGUN for n in sup), name)
        stub = self.fns(self.g.GUN)
        for name in ("Get Player Montage", "Reload", "New Mag Installed"): self.assertTrue(stub[name].get("override"), name)
        self.assertIn("Pump", stub)

    def test_montages_before_the_weapon(self):
        order = [e["path"] for e in self.g.build()]
        for name, _, _, _ in AN.MONTAGES: self.assertLess(order.index(AN.montage_path(name)), order.index(self.g.WEAPON))

    def test_own_animations_default_on(self):
        for path in (self.g.SG, self.g.SETTINGS):
            v = {x["name"]: x for x in self.assets[path]["variables"]}
            self.assertEqual(v[PA.OWN_VAR].get("default"), "true", path)
