#!/usr/bin/env python3
"""Pale Dragon's skin textures from the baked maps (build/maps, tools/blender/dragon.py) and the skin data (assets/skins.py):
build/skins/<id>/T_PD_<id>_D.png (sRGB colour), _N.png (DirectX normal), _M.png (R AO, G roughness, B metal, A glow).
Usage: skin_textures.py [skin id ...]   (none = all)"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(ROOT, "assets"), HERE]
import design, skins, finish

BUILD = os.path.join(ROOT, "build"); PAD = 12; NORMAL_STRENGTH = 6.0


def load():
    m = lambda n: np.load(os.path.join(BUILD, "maps", n + ".npy"))
    mask = m("mask") > .5
    return (mask, m("pos")[mask], m("nrm")[mask], m("ao")[mask], m("curv")[mask], np.floor(m("zone")[mask] * 8).astype(int),
            (m("dragon")[mask] > .5).astype(float))


def make(skin, maps, seed_base=1000):
    mask, P, N, ao, curv, zone, dragon = maps; n = len(P)
    base = np.zeros((n, 3)); metal = np.zeros(n); rough = np.zeros(n); height = np.zeros(n); glow = np.zeros(n)
    for i, name in enumerate(design.ZONES):
        sel = zone == i
        if not sel.any(): continue
        b, me, r, h, g = finish.shade(skin["zones"][name], P[sel], N[sel], ao[sel], curv[sel], seed_base + 31 * i,
                                     dragon[sel])
        base[sel], metal[sel], rough[sel], height[sel], glow[sel] = b, me, r, h, g
    def img(vals, ch):
        a = np.zeros(mask.shape + (ch,)); a[mask] = vals.reshape(n, ch); return finish.dilate(a, mask, PAD)
    d = img(finish.to_srgb(base), 3); h = img(height[:, None], 1)[..., 0]
    grow = finish.dilate(mask[..., None].astype(float), mask, PAD)[..., 0] > 0
    nmap = finish.normal_from_height(h, grow, NORMAL_STRENGTH)
    mm = img(np.stack([ao, rough, metal, glow], 1), 4)
    out = os.path.join(BUILD, "skins", skin["id"]); os.makedirs(out, exist_ok=True)
    stem = os.path.join(out, "T_PD_" + skin["id"] + "_")
    Image.fromarray(np.uint8(np.round(d * 255))).save(stem + "D.png")
    Image.fromarray(nmap).save(stem + "N.png")
    Image.fromarray(np.uint8(np.round(np.clip(half(mm), 0, 1) * 255)), "RGBA").save(stem + "M.png")


def half(a):
    """Box mean down to SIZE_M, per channel in float. (Pillow's RGBA resize premultiplies by alpha = glow: all black.)"""
    k = a.shape[0] // skins.SIZE_M; assert k * skins.SIZE_M == a.shape[0] == a.shape[1]
    return a.reshape(skins.SIZE_M, k, skins.SIZE_M, k, -1).mean((1, 3))


if __name__ == "__main__":
    want = sys.argv[1:] or [s["id"] for s in skins.SKINS]
    maps = load()
    for s in skins.SKINS:
        if s["id"] in want: make(s, maps); print("skin", s["id"], flush=True)
    print("SKIN TEXTURES OK", len(want))
