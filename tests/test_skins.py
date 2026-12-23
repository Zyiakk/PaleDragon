import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"assets"), str(ROOT/"tools")]
import design, skins, finish

IDS = ["Original", "Fieldworn", "NeonWyrm", "Eclipse", "Ashwood", "BloodOath", "JadeEmperor", "Frostbite",
       "EmberDamascus", "Makie", "Scavenger"]


class Skins(unittest.TestCase):
    def test_ids_and_order(self):
        self.assertEqual([s["id"] for s in skins.SKINS], IDS)
        self.assertEqual((skins.SIZE, skins.SIZE_M), (2048, 1024))

    def test_every_zone_has_a_known_finish(self):
        for s in skins.SKINS:
            self.assertEqual(set(s["zones"]), set(design.ZONES), s["id"])
            for zone, spec in s["zones"].items():
                self.assertIn(spec["kind"], finish.KINDS, (s["id"], zone))
                self.assertEqual(len(spec["color"]), 3)
                self.assertTrue(0 <= spec["metal"] <= 1 and 0.02 <= spec["rough"] <= 1, (s["id"], zone))

    def test_glow_only_where_wanted(self):
        self.assertEqual({s["id"] for s in skins.SKINS if s["glow"]}, {"NeonWyrm", "EmberDamascus"})

    def test_original_keeps_todays_palette(self):
        o = skins.by_id("Original")
        for zone in design.ZONES:
            self.assertEqual(tuple(o["zones"][zone]["color"]), tuple(design.PALETTE[zone][0]), zone)


if __name__ == "__main__":
    unittest.main()
