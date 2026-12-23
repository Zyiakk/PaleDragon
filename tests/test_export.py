import unittest
from pathlib import Path
import sys
import numpy as np
from PIL import Image

BUILD = Path(__file__).resolve().parents[1]/"build"


class Export(unittest.TestCase):
    @unittest.skipUnless((BUILD/"T_PD_Hud.png").exists(), "run tools/hud_icon.py first")
    def test_hud_sprite(self):
        with Image.open(BUILD/"T_PD_Hud.png") as hud:
            self.assertEqual(hud.size,(266,80))
            r,g,b,a = hud.split()
            self.assertEqual((r.getextrema(),g.getextrema(),b.getextrema()),((255,255),)*3)
            left,top,right,bottom = a.getbbox()
            self.assertGreaterEqual(right-left,260)   # fitted to the width: the gun is long and flat


sys.path.insert(0, str(BUILD.parent/"assets"))
import design, skins

MAPS = BUILD/"maps"


@unittest.skipUnless((MAPS/"mask.npy").exists(), "run Blender first")
class Maps(unittest.TestCase):
    def test_shapes_and_coverage(self):
        m = np.load(MAPS/"mask.npy")
        self.assertEqual(m.shape, (skins.SIZE, skins.SIZE))
        self.assertTrue(.5 < (m > .5).mean() < .85, (m > .5).mean())     # atlas used, margins left
        for name, ch in (("pos", 3), ("nrm", 3)):
            self.assertEqual(np.load(MAPS/(name + ".npy")).shape, (skins.SIZE, skins.SIZE, ch))

    def test_zones_all_present(self):
        z = np.load(MAPS/"zone.npy"); m = np.load(MAPS/"mask.npy") > .5
        ids = set(np.unique(np.floor(z[m] * 8).astype(int)))
        self.assertEqual(ids, set(range(len(design.ZONES))))

    def test_ao_light_on_surfaces(self):
        # crevices may be dark, surfaces not (hidden faces dropped, short AO distance in tools/blender/dragon.py).
        # Lower floors: the relief tubes (Ivory, Gold) stay partly buried in the stock, ~60 % / ~30 % of their texels
        # are under other parts (visible texels: median ~.84 / ~.73); Onyx is mostly the deep bores. Before the fix: 0.
        floor = dict(Ivory=.2, Gold=.35, Onyx=.08)
        m = np.load(MAPS/"mask.npy") > .5; z = np.floor(np.load(MAPS/"zone.npy") * 8).astype(int); ao = np.load(MAPS/"ao.npy")
        for i, name in enumerate(design.ZONES):
            self.assertGreaterEqual(np.median(ao[m & (z == i)]), floor.get(name, .5), name)

    def test_positions_inside_the_gun(self):
        p = np.load(MAPS/"pos.npy")[np.load(MAPS/"mask.npy") > .5]
        self.assertTrue(-.32 < p[:, 0].min() and p[:, 0].max() < .49)

    def test_dragon_map(self):
        # 1 on the faces built by dragon() (tools/blender/dragon.py), 0 elsewhere; only in the relief's zones
        m = np.load(MAPS/"mask.npy") > .5; z = np.floor(np.load(MAPS/"zone.npy") * 8).astype(int)
        d = np.load(MAPS/"dragon.npy") > .5
        self.assertEqual(d.shape, (skins.SIZE, skins.SIZE))
        self.assertGreater((d & m).sum(), 10000)
        allowed = [design.ZONES.index(n) for n in ("Ivory", "Gold", "Pewter", "Jade", "Onyx")]
        self.assertFalse((d & m & ~np.isin(z, allowed)).any(), set(np.unique(z[d & m])))

    def test_uv_stretch(self):
        # per texel the 3D step to the right and lower neighbour (both in the mask, same zone). A collapsed island
        # (one 3D value repeated along a texel row, the old smart_project 90 deg stock) has tiny or very uneven steps.
        for name, share in stretch().items():
            self.assertLess(share, .05, (name, round(share, 4)))


def stretch():
    """Share of bad texels per zone: a step < 0.2x the zone's median step, or right/lower step ratio > 4."""
    m = np.load(MAPS/"mask.npy") > .5; z = np.floor(np.load(MAPS/"zone.npy") * 8).astype(int); p = np.load(MAPS/"pos.npy")
    ok = m[:-1, :-1] & m[:-1, 1:] & m[1:, :-1] & (z[:-1, :-1] == z[:-1, 1:]) & (z[:-1, :-1] == z[1:, :-1])
    right = np.linalg.norm(p[:-1, 1:] - p[:-1, :-1], axis=-1); down = np.linalg.norm(p[1:, :-1] - p[:-1, :-1], axis=-1)
    zz = z[:-1, :-1]; out = {}
    for i, name in enumerate(design.ZONES):
        sel = ok & (zz == i); r, d = right[sel], down[sel]
        med = np.median(np.concatenate([r, d]))
        bad = (np.minimum(r, d) < .2 * med) | (np.maximum(r, d) > 4 * np.maximum(np.minimum(r, d), 1e-12))
        out[name] = bad.mean()
    return out


@unittest.skipUnless((BUILD/"PaleDragon.fbx").exists(), "run Blender first")
class Fbx(unittest.TestCase):
    def test_one_slot(self):
        data = (BUILD/"PaleDragon.fbx").read_bytes()
        self.assertTrue(data.startswith(b"Kaydara FBX Binary"))
        self.assertIn(b"Skin", data)
        for old in (b"Lacquer", b"Ivory", b"Jade"): self.assertNotIn(old, data)


from PIL import Image as _I


@unittest.skipUnless((BUILD/"skins"/"Original"/"T_PD_Original_M.png").exists(), "run tools/skin_textures.py first")
class Textures(unittest.TestCase):
    def test_all_skins_complete(self):
        for s in skins.SKINS:
            for suffix, mode, size in (("D", "RGB", skins.SIZE), ("N", "RGB", skins.SIZE), ("M", "RGBA", skins.SIZE_M)):
                with _I.open(BUILD/"skins"/s["id"]/("T_PD_%s_%s.png" % (s["id"], suffix))) as im:
                    self.assertEqual((im.size, im.mode), ((size, size), mode), (s["id"], suffix))

    def test_glow_alpha(self):
        for s in skins.SKINS:
            with _I.open(BUILD/"skins"/s["id"]/("T_PD_%s_M.png" % s["id"])) as im:
                a = np.asarray(im)[..., 3]
                self.assertEqual(a.max() > 0, s["glow"], s["id"])

    def test_neon_wyrm_dragon_glows_only_gold(self):
        # on the dragons only the Gold zone glows; the gun's trim keeps its glow (MetallicTex is half size: 2x2 blocks)
        k = skins.SIZE // skins.SIZE_M
        blocks = lambda a: a.reshape(skins.SIZE_M, k, skins.SIZE_M, k).transpose(0, 2, 1, 3).reshape(skins.SIZE_M, skins.SIZE_M, k * k)
        m = blocks(np.load(MAPS/"mask.npy") > .5); z = blocks(np.floor(np.load(MAPS/"zone.npy") * 8).astype(int))
        d = blocks(np.load(MAPS/"dragon.npy") > .5)
        gold = design.ZONES.index("Gold")
        # blocks of dragon texels none of which is Gold (the half-size texel cannot leak glow in from a gold neighbour)
        dark = (d & m).any(-1) & ~(m & (z == gold)).any(-1) & ~(m & ~d).any(-1)
        with _I.open(BUILD/"skins"/"NeonWyrm"/"T_PD_NeonWyrm_M.png") as im: a = np.asarray(im)[..., 3]
        self.assertGreater(dark.sum(), 1000)
        self.assertEqual(a[dark].max(), 0)
        self.assertGreater(a[(d & m & (z == gold)).all(-1)].max(), 128)                 # dragon gold glows
        self.assertGreater(a[(m & ~d & (z == gold)).all(-1)].max(), 128)                # gun trim gold glows

    def test_original_matches_palette(self):
        m = np.load(MAPS/"mask.npy") > .5; z = np.floor(np.load(MAPS/"zone.npy") * 8).astype(int)
        with _I.open(BUILD/"skins"/"Original"/"T_PD_Original_D.png") as im: d = np.asarray(im).astype(float) / 255
        sys.path.insert(0, str(BUILD.parent/"tools")); import finish
        ao = np.load(MAPS/"ao.npy"); zones = skins.SKINS[0]["zones"]
        for i, name in enumerate(design.ZONES):
            sel = m & (z == i); spec = zones[name]
            # the palette colour with Original's intended cavity grime at the real AO (Ivory: buried relief texels are grimy)
            lin = finish._mixc(np.array(design.PALETTE[name][0]), np.array(spec.get("grime", (0, 0, 0))), (1 - ao[sel]) * spec.get("cavity", 0))
            want = np.median(finish.to_srgb(lin), axis=0)
            got = np.median(d[sel], axis=0)
            self.assertTrue(np.all(np.abs(got - want) < .06), (name, got, want))

    def test_original_mask_texture(self):
        # zone of each 2x2 block of the baked maps (MetallicTex is half size), only blocks of one zone, fully covered
        k = skins.SIZE // skins.SIZE_M; blocks = lambda a: a.reshape(skins.SIZE_M, k, skins.SIZE_M, k).transpose(0, 2, 1, 3).reshape(skins.SIZE_M, skins.SIZE_M, k * k)
        m = blocks(np.load(MAPS/"mask.npy") > .5).all(-1); z = blocks(np.floor(np.load(MAPS/"zone.npy") * 8).astype(int))
        one = m & (z.min(-1) == z.max(-1)); z = z[..., 0]
        with _I.open(BUILD/"skins"/"Original"/"T_PD_Original_M.png") as im: mm = np.asarray(im).astype(float) / 255
        for c in range(3): self.assertGreater(mm[..., c].max(), 0, "RGB"[c])
        for i, name in enumerate(design.ZONES):
            _, metal, rough = design.PALETTE[name]; sel = one & (z == i)
            self.assertGreater(sel.sum(), 50, name)
            self.assertLess(abs(np.median(mm[sel, 1]) - rough), .06, (name, "rough"))
            self.assertLess(abs(np.median(mm[sel, 2]) - metal), .06, (name, "metal"))


@unittest.skipUnless((BUILD/"Icon.png").exists() and (BUILD/"skins"/"board.png").exists(), "run the previews first")
class Renders(unittest.TestCase):
    def test_inventory_thumbnail(self):
        with _I.open(BUILD/"Icon.png") as icon:
            self.assertEqual(icon.size, (320, 224))
            a = icon.getchannel("A"); self.assertEqual(a.getextrema(), (0, 255))
            left, top, right, bottom = a.getbbox()
            self.assertGreater(min(left, top, 320 - right, 224 - bottom), 4)
            self.assertTrue(235 <= right - left <= 265); self.assertTrue(135 <= bottom - top <= 200)

    def test_every_skin_has_tile_and_previews(self):
        for s in skins.SKINS:
            d = BUILD/"skins"/s["id"]
            for name, size in (("T_PD_%s_Tile.png" % s["id"], (320, 224)), ("Preview.png", (1440, 520)), ("Closeup.png", (720, 520))):
                with _I.open(d/name) as im: self.assertEqual(im.size, size, (s["id"], name))
