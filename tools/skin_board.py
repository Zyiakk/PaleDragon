#!/usr/bin/env python3
"""build/skins/board.png: every skin in a row – preview and close-up with its caption – for the owner's approval."""
import os, sys
from PIL import Image, ImageDraw
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "assets"))
import skins
B = os.path.join(ROOT, "build", "skins"); W, H = 1440 + 720, 520
board = Image.new("RGB", (W // 2, (H // 2 + 30) * len(skins.SKINS)), (24, 24, 28)); draw = ImageDraw.Draw(board)
for i, s in enumerate(skins.SKINS):
    y = i * (H // 2 + 30)
    draw.text((8, y + 6), "%d  %s" % (i, s["caption"]), fill=(230, 230, 230))
    for x, name, w in ((0, "Preview.png", 720), (720, "Closeup.png", 360)):
        with Image.open(os.path.join(B, s["id"], name)) as im: board.paste(im.convert("RGB").resize((w, H // 2)), (x, y + 28))
board.save(os.path.join(B, "board.png")); print("BOARD OK")
