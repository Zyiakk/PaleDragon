import unittest
from pathlib import Path
from PIL import Image

BUILD = Path(__file__).resolve().parents[1]/"build"


@unittest.skipUnless((BUILD/"PaleDragon.fbx").exists(), "run Blender first")
class Export(unittest.TestCase):
    def test_inventory_thumbnail(self):
        with Image.open(BUILD/"Icon.png") as icon:
            self.assertEqual(icon.size,(320,224))
            a = icon.getchannel("A")
            self.assertEqual(a.getextrema(),(0,255))
            left,top,right,bottom = a.getbbox()
            self.assertGreater(min(left,top,320-right,224-bottom),4)
            self.assertTrue(235 <= right-left <= 265)
            self.assertTrue(135 <= bottom-top <= 200)
            self.assertIsNotNone(a.crop((0,0,100,100)).getbbox())
            self.assertIsNone(a.crop((0,140,100,224)).getbbox())

    def test_fbx_slots(self):
        data = (BUILD/"PaleDragon.fbx").read_bytes()
        self.assertTrue(data.startswith(b"Kaydara FBX Binary"))
        for material in [b"Silver",b"Lacquer",b"Ivory",b"Jade",b"Onyx",b"Gold",b"Pewter"]:
            self.assertIn(material,data)
