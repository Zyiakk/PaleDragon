import sys, unittest
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"assets"), str(ROOT/"tools")]
import finish, skins


def sample(n=4000, seed=1):
    r = np.random.default_rng(seed)
    P = r.uniform(-.3, .47, (n, 3)); N = r.normal(size=(n, 3)); N /= np.linalg.norm(N, axis=1, keepdims=True)
    return P, N, r.uniform(.4, 1, n), r.uniform(.3, .8, n)


class Finish(unittest.TestCase):
    def test_every_kind_of_every_skin_gives_valid_ranges(self):
        P, N, ao, curv = sample()
        for s in skins.SKINS:
            for zone, spec in s["zones"].items():
                base, metal, rough, height, glow = finish.shade(spec, P, N, ao, curv, seed=7)
                for a in (base, metal, rough, glow):
                    self.assertTrue(np.all(np.isfinite(a)) and a.min() >= 0 and a.max() <= 1, (s["id"], zone, spec["kind"]))
                self.assertEqual(base.shape, (len(P), 3))
                self.assertTrue(metal.shape == rough.shape == height.shape == glow.shape == (len(P),), (s["id"], zone, spec["kind"]))
                self.assertTrue(np.all(np.isfinite(height)))
                if not s["glow"]: self.assertEqual(glow.max(), 0, (s["id"], zone))

    def test_dragon_gate(self):
        P, N, ao, curv = sample()
        spec = skins.by_id("NeonWyrm")["zones"]["Ivory"]; d = (np.arange(len(P)) % 2).astype(float)
        free = finish.shade(spec, P, N, ao, curv, seed=7)[4]; gated = finish.shade(spec, P, N, ao, curv, seed=7, dragon=d)[4]
        self.assertGreater(free[d > 0].max(), 0)
        self.assertEqual(gated[d > 0].max(), 0)
        self.assertTrue(np.array_equal(gated[d == 0], free[d == 0]))

    def test_three_texels_keep_shapes(self):
        P, N, ao, curv = (a[:3] for a in sample(3))
        for s in skins.SKINS:
            for zone, spec in s["zones"].items():
                base, metal, rough, height, glow = finish.shade(spec, P, N, ao, curv, seed=7)
                self.assertEqual(base.shape, (3, 3), (s["id"], zone, spec["kind"]))
                for a in (metal, rough, height, glow):
                    self.assertEqual(a.shape, (3,), (s["id"], zone, spec["kind"]))

    def test_deterministic(self):
        P, N, ao, curv = sample()
        spec = skins.by_id("Ashwood")["zones"]["Lacquer"]
        a = finish.shade(spec, P, N, ao, curv, seed=3); b = finish.shade(spec, P, N, ao, curv, seed=3)
        for x, y in zip(a, b): np.testing.assert_array_equal(x, y)

    def test_normal_directx_convention(self):
        h = np.tile(np.linspace(0, 1, 64), (64, 1))          # rises to the right (+u)
        n = finish.normal_from_height(h, np.ones((64, 64), bool), 4.0)
        self.assertLess(n[32, 32, 0], 128)                     # surface tilts away from +u
        v = np.tile(np.linspace(1, 0, 64)[:, None], (1, 64))   # rises upward in the image (+v)
        n = finish.normal_from_height(v, np.ones((64, 64), bool), 4.0)
        self.assertGreater(n[32, 32, 1], 128)                  # DirectX: green = +dH/dv
        self.assertGreater(n[32, 32, 2], 200)

    def test_normal_flat_at_mask_border(self):
        m = np.zeros((32, 32), bool); m[:, :16] = True
        n = finish.normal_from_height(np.ones((32, 32)), m, 4.0)
        for c in (14, 15):
            self.assertTrue(np.all(np.abs(n[8:24, c].astype(int) - (128, 128, 255)) <= 1), n[16, c])

    def test_dilate_does_not_wrap(self):
        img = np.zeros((16, 16, 3)); m = np.zeros((16, 16), bool); m[0, 0] = True; img[0, 0] = 1
        out = finish.dilate(img, m, 3)
        self.assertEqual(out[15, 15].sum(), 0); self.assertEqual(out[0, 15].sum(), 0); self.assertEqual(out[15, 0].sum(), 0)
        self.assertGreater(out[3, 3].sum(), 0)

    def test_dilate_fills_outside_only(self):
        img = np.zeros((16, 16, 3)); m = np.zeros((16, 16), bool); m[8, 8] = True; img[8, 8] = (1, .5, .25)
        out = finish.dilate(img, m, 3)
        np.testing.assert_array_equal(out[8, 8], (1, .5, .25)); np.testing.assert_array_equal(out[8, 10], (1, .5, .25))
        self.assertEqual(out[0, 0].sum(), 0)

    def test_srgb(self):
        self.assertAlmostEqual(float(finish.to_srgb(np.array([.5]))[0]), .7354, places=3)


if __name__ == "__main__":
    unittest.main()
