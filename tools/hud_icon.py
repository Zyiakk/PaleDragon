"""The HUD weapon sprite's texture (T_PD_Hud): Pale Dragon's side view (build/HudRaw.png from tools/blender/dragon.py) as a flat
white silhouette on transparent, trimmed and fitted into 266 x 80 like the game's own weapon sprites (icon_hk416: 266 x 80,
white). Writes build/T_PD_Hud.png."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

W, H, PAD = 266, 80, 2


def silhouette(raw, w, h, pad):
    a = np.asarray(raw.convert("RGBA"))[:, :, 3]
    ys, xs = np.nonzero(a > 8)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    k = min((w - 2 * pad) / a.shape[1], (h - 2 * pad) / a.shape[0])
    sw, sh = max(1, round(a.shape[1] * k)), max(1, round(a.shape[0] * k))
    small = Image.fromarray(a).resize((sw, sh), Image.LANCZOS)
    out = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    white = Image.new("RGBA", (sw, sh), (255, 255, 255, 255)); white.putalpha(small)
    out.paste(white, ((w - sw) // 2, (h - sh) // 2))
    return out


def main(build):
    silhouette(Image.open(Path(build) / "HudRaw.png"), W, H, PAD).save(Path(build) / "T_PD_Hud.png")
    print("HUD ICON OK")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parents[1] / "build"))
