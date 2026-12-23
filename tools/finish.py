"""Finishes for Pale Dragon's skins: per texel (object position P in metres, modelling pose, muzzle along +X; object normal N;
baked AO; Cycles pointiness curv, 0.5 = flat, higher = convex edge) -> linear base colour, metal, roughness, height (for the
normal map) and glow mask. Everything is computed here from seeds; nothing is read from anywhere."""
import numpy as np

KINDS = {"plain", "lacquer", "wood", "worn_metal", "damascus", "carbon", "ceramic", "glow_lines", "frost", "charred",
         "rust", "chipped_paint", "urushi", "jade", "gilded", "pearl", "tape", "engraved", "patina"}


def _hash(ix, iy, iz, seed):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791) ^ ((seed * 2654435761) & 0xFFFFFFFF)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFFFF) / float(0xFFFFFF)


def noise(P, freq, seed):
    """Trilinear value noise in [0, 1] at points P (n, 3)."""
    q = P * freq; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return out


def fbm(P, freq, seed, octaves=4):
    out, amp, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        out = out + amp * noise(P, freq * 2 ** o, seed + 17 * o); tot += amp; amp *= .5
    return out / tot


def cells(P, freq, seed):
    """Cellular noise: (distance to nearest feature point, distance to second nearest), cell units."""
    q = P * freq; i = np.floor(q).astype(np.int64); d1 = np.full(len(P), 9.0); d2 = np.full(len(P), 9.0)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = i + (dx, dy, dz)
                fp = np.stack([_hash(c[:, 0], c[:, 1], c[:, 2], seed + k) for k in (1, 2, 3)], 1)
                d = np.linalg.norm(c + fp - q, axis=1)
                d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
    return d1, d2


def _mix(a, b, t):
    """Values only: a, b scalars or (n,), t scalar or (n,). Never adds an axis."""
    t = np.clip(t, 0, 1)
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def _mixc(a, b, t):
    """Colours: a, b (3,) or (n,3), t scalar or (n,)."""
    t = np.clip(t, 0, 1)
    if np.ndim(t) == 1: t = t[:, None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def _edge(curv, start, width=.08):
    return np.clip((curv - start) / width, 0, 1)


def _smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _scroll(a, b, waves=1.0, amp=.003, r0=0.0, r1=.005, side0=1, side1=1, turns=1.4, n=90):
    """Polyline (k, 2) in (x, z) of a stylised maki-e cloud/wave line: a gently waving stroke from a to b that rolls up
    into a spiral at b (radius r1, side +1 = to the left) and, if r0 > 0, also at a. Plus a width factor per point
    (thin at the free ends and in the spiral centres)."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.hypot(*d); tg = d / L; nl = np.array((-tg[1], tg[0]))
    t = np.linspace(0, 1, n); pts = a + t[:, None] * d + nl * (amp * np.sin(waves * np.pi * t))[:, None]
    wid = np.ones(n)

    def spiral(p, tang, r, side):
        tang = tang / np.hypot(*tang); c = p + side * r * np.array((-tang[1], tang[0])); th0 = np.arctan2(*(p - c)[::-1])
        u = np.linspace(0, 1, int(60 * turns))[1:]; th = th0 + side * u * 2 * np.pi * turns; rho = r * (1 - .72 * u)
        return c + rho[:, None] * np.stack([np.cos(th), np.sin(th)], 1), 1 - .6 * u

    if r1 > 0:
        s, w = spiral(pts[-1], pts[-1] - pts[-2], r1, side1); pts = np.vstack([pts, s]); wid = np.concatenate([wid, w])
    else:
        wid[-(n // 6):] *= np.linspace(1, .35, n // 6)                  # free end tapers
    if r0 > 0:
        s, w = spiral(pts[0], pts[0] - pts[1], r0, side0); pts = np.vstack([s[::-1], pts]); wid = np.concatenate([w[::-1], wid])
    else:
        wid[:n // 6] *= np.linspace(.35, 1, n // 6)                     # free start tapers
    return pts, wid


def _motif_dist(P, motifs, width):
    """Distance (m) from each texel (x, z) to the nearest motif stroke edge (< 0 inside)."""
    q = P[:, [0, 2]]; out = np.full(len(P), 9.0)
    for m in motifs:
        pts, wid = _scroll(**m); lo = pts.min(0) - .01; hi = pts.max(0) + .01
        sel = np.all((q > lo) & (q < hi), 1)
        if not sel.any(): continue
        x = q[sel]; best = np.full(len(x), 9.0)
        for i in range(len(pts) - 1):
            p0, p1 = pts[i], pts[i + 1]; v = p1 - p0; vv = max(v @ v, 1e-12)
            h = np.clip(((x - p0) @ v) / vv, 0, 1); dd = np.hypot(*(x - p0 - h[:, None] * v).T)
            best = np.minimum(best, dd - width * (wid[i] * (1 - h) + wid[i + 1] * h))
        out[sel] = np.minimum(out[sel], best)
    return out


def shade(spec, P, N, ao, curv, seed, dragon=None):
    """dragon: optional (n,) baked map, 1 on the relief dragons' texels (build/maps/dragon.npy), default zeros.
    spec dragon_glow=False: this zone does not glow on the dragons (it keeps its glow on the rest of the gun)."""
    n = len(P); dragon = np.zeros(n) if dragon is None else np.asarray(dragon, float); k = spec["kind"]; col = np.array(spec["color"], float)
    base = np.tile(col, (n, 1)); metal = np.full(n, float(spec["metal"])); rough = np.full(n, float(spec["rough"]))
    height = np.zeros(n); glow = np.zeros(n); s = seed
    alt = np.array(spec.get("alt", spec["color"]), float)       # second colour of the finish
    if k == "plain":
        rough = rough + (fbm(P, 60, s) - .5) * .06
    elif k == "lacquer":                                        # smooth gloss: a whisper of orange peel, a little depth
        height = (noise(P, 140, s) - .5) * .012 + (noise(P, 55, s + 2) - .5) * .008
        rough = rough + (noise(P, 90, s + 1) - .5) * .03
        base = _mixc(base, base * .92, 1 - ao)
        if spec.get("depth"):                                   # candy: slow swells of a deeper tint under the clear coat
            base = base * (1 - spec["depth"] * (fbm(P, 7, s + 3) - .5) * 2)[:, None]
    elif k == "wood":                                           # straight grain along X, figure, flame bands, pores, wear
        # The stock's UVs are coarse along X (up to ~15 mm per texel beside the dragon), fine along Z (~0.3 mm):
        # everything here varies fast only across the grain (Z), along X only on a scale of several centimetres.
        fq = spec.get("freq", 400); Q = P * (.03, 1, 1)
        g = (P[:, 2] + .35 * P[:, 1] + (fbm(P, 6, s) - .5) * spec.get("warp", .004)
             + (fbm(P * (.25, 1, 1), 30, s + 7) - .5) * spec.get("figure", .002)) * fq
        g = g + (fbm(Q, 120, s + 10) - .5) * 3                                # uneven ring widths
        if spec.get("runout"):                                  # grain drifts slightly off the axis now and then
            g = g + P[:, 0] * fq * spec["runout"] * (fbm(P, 4, s + 16, 2) - .5) * 2
        line = (np.sin(g * 2 * np.pi) * .5 + .5) ** spec.get("sharp", 2.0)
        line = line * (.45 + .55 * noise(P * (.15, 1, 1), 60, s + 8))         # late wood varies in strength
        streak = noise(Q, 1600, s + 9) - .5                                    # fine fibres
        tone = fbm(P * (.2, 1, 1), 14, s + 11) - .5                            # broad heart/sap streaks
        base = _mixc(col, alt, line * spec.get("contrast", .7)) * (1 + streak * .1 + tone * spec.get("tone", .3))[:, None]
        pores = _smooth(noise(Q, 2600, s + 5), .8, .92)
        base = base * (1 - pores * .2)[:, None]
        height = -line * .004 - pores * .006
        rough = rough + line * .04 + pores * .05
        if spec.get("flame"):                                   # flame/curl figure: broken, patchy shimmer across the grain
            # No sine bands: short ridged-noise dashes, narrow along the grain and a few times longer across it, whose
            # direction wanders (orientation jitter) and whose spacing is random; they show only in irregular patches
            # and break up along the grain. Mostly colour and roughness shimmer, hardly any relief.
            ff = spec.get("flame_freq", 90); x, z = P[:, 0], P[:, 2]
            ang = (fbm(P, 9, s + 3, 2) - .5) * 1.4                                          # local lean, +-0.35 rad
            u = x * np.cos(ang) + z * np.sin(ang) + (fbm(P, 25, s + 13) - .5) * 3 / ff       # along the grain, warped
            v = z * np.cos(ang) - x * np.sin(ang)
            Q = np.stack([u * ff, P[:, 1] * ff * .3, v * ff * .3], 1)
            r1 = 1 - np.abs(2 * fbm(Q, 1, s + 20, 3) - 1)                                   # ridges at random spacing
            r2 = 1 - np.abs(2 * fbm(Q * (1.9, 1.3, 1.3), 1, s + 21, 2) - 1)                 # finer curl in between
            band = _smooth(r1, .55, .95) * .8 + _smooth(r2, .6, .95) * .35 - .3
            patch = _smooth(fbm(P * (1, 1.6, 1.6), 9, s + 4), .36, .6)                      # strong here, gone there
            fibre = .45 + .55 * noise(P * (.06, 1, 1), 420, s + 12)                         # broken along the grain
            band = band * spec["flame"] * patch * fibre
            base = base * (1 + band * .42)[:, None]
            base = _mixc(base, base * np.array((.94, .91, .87)), np.clip(-band, 0, 1) * .8)  # dark sides a touch warmer
            rough = rough - band * .16; height = height + band * .002
        if spec.get("wear"):                                    # handling wear: finish rubbed off on the edges, lighter wood
            e = _edge(curv, spec["wear"], .05) * _smooth(fbm(P, 35, s + 6), .35, .6)
            base = _mixc(base, base * 1.6 + .01, e); rough = rough + e * .2
    elif k == "worn_metal":                                     # base metal, bright edges, scratches along X
        e = _edge(curv, spec.get("edge", .56)) * (fbm(P, 70, s) > .35)
        sc = (noise(P * (8, 300, 300), 1, s + 2) > .93).astype(float)
        base = _mixc(col, alt, np.maximum(e, sc * .6)); rough = rough - e * .2 + sc * .1; metal = np.maximum(metal, e)
        height = -sc * .3
    elif k == "damascus":
        w = np.sin((P[:, 0] * 90 + fbm(P, 25, s) * 9 + np.hypot(P[:, 1], P[:, 2]) * 300) * 2 * np.pi) * .5 + .5
        base = _mixc(col, alt, w ** 1.5); rough = rough + (w - .5) * .12; height = (w - .5) * .2
    elif k == "carbon":                                         # twill weave, triplanar on the dominant axis
        a = np.argmax(np.abs(N), 1); u = np.where(a == 0, P[:, 1], P[:, 0]); v = np.where(a == 2, P[:, 1], P[:, 2])
        t = ((np.floor(u * 400) + np.floor(v * 400)) % 2).astype(float)
        base = _mixc(col, alt, t); rough = rough + t * .05; height = (t - .5) * .1
    elif k == "ceramic":                                        # matte shells with panel seams every `gap` metres
        # panel lines: horizontal ones (constant Z) frame a strip (lo None = open below); vertical ones every `gap` outside it
        g = spec.get("gap", .06); w = spec.get("seam", .0004); lo, hi = spec.get("strip", (-.014, .047))
        d = np.abs(((P[:, 0] / g) + .5) % 1 - .5) * g
        vert = np.clip(1.5 - d / w, 0, 1) * ((P[:, 2] > hi + .002) | ((lo is not None) & (P[:, 2] < (lo or 0) - .002)))
        horiz = np.clip(1.5 - np.abs(P[:, 2] - hi) / w, 0, 1)
        if lo is not None: horiz = np.maximum(horiz, np.clip(1.5 - np.abs(P[:, 2] - lo) / w, 0, 1))
        seam = np.maximum(vert, horiz)
        base = _mixc(col, alt, seam * .85); height = -seam * .06; rough = rough + seam * .15
    elif k == "glow_lines":                                     # only the ridges (convex edges) glow, crisp
        line = _edge(curv, spec.get("edge", .53), spec.get("width", .02))
        if spec.get("dragon_glow", True) is False: line = line * (1 - np.clip(dragon, 0, 1))   # no lines on the dragons
        base = _mixc(col, alt, line); glow = line
    elif k == "frost":                                          # clear ice body, crystalline rime creeping from edges and crevices
        deep = np.array(spec.get("deep", col * .45)); cl = fbm(P, 14, s + 2)
        base = _mixc(deep, col, _smooth(cl, .3, .7))                                    # depth in the ice
        S = P * (spec.get("stretch", 1), 1, 1)                                         # < 1: features long along X
        c1, c2 = cells(S, 70, s + 3); crackle = np.clip(1 - (c2 - c1) / .05, 0, 1) * _smooth(fbm(P, 20, s + 5), .45, .6)
        base = _mixc(base, col * 1.5 + .1, crackle * .6)                                # fine white fractures inside
        cover = _edge(curv, spec.get("edge", .53), .05) * 1.1 + (1 - ao) * spec.get("ao", 1.6) + (fbm(S, 22, s + 1) - .5) * 1.1
        vein = 1 - np.abs(fbm(S, 160, s + 4, 3) * 2 - 1)                                # dendritic feathers
        d1, d2 = cells(S, 380, s); facet = np.clip((d2 - d1) * 5, 0, 1)
        rime = _smooth(cover + vein * .5, .9, .98)
        feather = _smooth(cover, .25, .6) * _smooth(vein, .9, .96) * (1 - rime)
        f = np.clip(rime * (.85 + .15 * facet) + feather * .9, 0, 1)
        base = _mixc(base, alt, f); rough = _mix(rough, .6, f); metal = metal * (1 - f)
        height = rime * (.05 + facet * .04) + feather * .03
    elif k == "charred":                                        # shou sugi ban: alligator char cells, deep cracks, some embers
        # cells long along the grain (X), irregular through a domain warp and a second, smaller cell set in patches
        sz = spec.get("freq", 70); sx = sz * spec.get("stretch", .4)
        W = P + np.stack([(fbm(P, 30, s + 20 + j) - .5) * .007 for j in range(3)], 1)
        d1, d2 = cells(W * (sx, sz, sz), 1, s); e = d2 - d1
        cw = spec.get("crack", .07) * (.6 + .8 * noise(P, 45, s + 32))                     # crack width varies
        crack = _smooth(cw - e, -.006, .012); core = _smooth(cw * .5 - e, -.004, .01)
        dome = _smooth(e, cw * .9, cw * 1.7)                                                # raised, rounded cell tops
        # fine wood grain still visible on the tops
        gr = np.sin((P[:, 2] * 420 + (fbm(P * (.1, 1, 1), 40, s + 33) - .5) * 8 + (fbm(P, 8, s + 35) - .5) * 6)
                    * 2 * np.pi) * .5 + .5
        gr = gr * (.4 + .6 * noise(P * (.08, 1, 1), 300, s + 36))
        tops = _mixc(np.array(spec.get("sheen", (.032, .031, .03))), col * 2, gr ** 2 * .7)
        tops = tops * (.7 + .6 * fbm(P, 30, s + 3))[:, None]
        base = _mixc(col, tops, dome)
        hot = _smooth(fbm(P, 8, s + 4), .46, .62) * _smooth(noise(P * (.4, 1, 1), 60, s + 34), .25, .65) if spec.get("glow") else 0
        base = _mixc(base, np.zeros(3) + .002, crack)
        base = _mixc(base, np.asarray(alt) * .25, core * hot)
        rough = _mix(rough, spec.get("top_rough", .34), dome * (1 - gr * .6)) + crack * .1
        height = -crack * .12 + dome * .045 - gr * dome * .02 + (fbm(P, 220, s + 2) - .5) * .015
        if spec.get("glow"): glow = core * hot
    elif k == "rust":
        r = np.clip((fbm(P, 25, s) - .45) * 4 + (1 - ao) * 1.5, 0, 1)
        base = _mixc(col, alt, r); rough = _mix(rough, .9, r); metal = metal * (1 - r); height = r * (fbm(P, 400, s + 3) - .5) * .5
    elif k == "chipped_paint":                                  # paint over primer, chips at edges and patches
        chip = ((fbm(P, 45, s) + _edge(curv, .54) * .6) > .72).astype(float)
        base = _mixc(col, alt, chip); metal = np.where(chip > 0, spec.get("under_metal", 0.0), metal)
        rough = rough + chip * .15; height = -chip * .5
    elif k == "urushi":                                         # maki-e: black gloss, nashiji gold dust in drifting clouds, gold scrolls
        side = _smooth(np.abs(N[:, 1]), .4, .7)                                         # motifs only on the stock sides
        d = _motif_dist(P, spec.get("motifs", ()), spec.get("wire", .0009))
        line = _smooth(-d, -.00012, .00012) * side
        halo = np.exp(-np.maximum(d, 0) / .003) * side                                  # dust gathers along the strokes
        cloud = _smooth(fbm(P * (.4, 1, 1), 22, s + 2), .55, .72) ** 1.5                        # drifting clouds, fading out
        rim = _smooth(curv, .528, .558)                                                 # denser towards the edges
        dens = np.clip(spec.get("dust", .012) + cloud * .65 + rim * .55 + halo * .35, 0, .92)
        g = np.floor(P * spec.get("grain", 2600)).astype(np.int64)                       # one fleck per ~0.4 mm cell
        r1, r2, r3 = (_hash(g[:, 0], g[:, 1], g[:, 2], s + j) for j in (40, 41, 42))
        fleck = (r1 < dens).astype(float); tint = .55 + .65 * r2                         # each fleck catches light its own way
        solid = _smooth(dens, .75, .92) * .35                                            # densest clouds nearly close up
        gold = np.clip(np.maximum.reduce([fleck * np.minimum(tint, 1), line, solid]), 0, 1)
        tone_ = np.where(line > .5, 1.0, .6 + .4 * tint)
        base = _mixc(col, np.asarray(alt) * tone_[:, None], np.clip(gold, 0, 1))
        metal = _mix(metal, 1.0, np.clip(gold, 0, 1))
        rough = _mix(rough, .12 + .25 * r3, fleck * (1 - line)); rough = _mix(rough, .3, line)
        height = fleck * (1 - line) * (r3 - .5) * .03 + line * .02
    elif k == "jade":
        v = fbm(P, 18, s, 5); base = _mixc(col, alt, np.clip((v - .4) * 2.2, 0, 1)); rough = rough + (v - .5) * .05
    elif k == "gilded":                                         # polished gold, a few thin raised wire rings, fine engraved lines
        x = P[:, 0]; ring = np.zeros(len(P)); line = np.zeros(len(P)); w = spec.get("wire", .0005)
        for r in spec.get("rings", ()):
            ring = np.maximum(ring, np.clip(1.5 - np.abs(x - r) / w, 0, 1))
            for o in (-.004, .004): line = np.maximum(line, np.clip(1.2 - np.abs(x - r - o) / (w * .5), 0, 1))
        brush = noise(P * (.04, 1, 1), 900, s) - .5
        base = base * (1 + brush * .05 - line * .35)[:, None]; rough = rough + brush * .04 + line * .15 - ring * .05
        height = ring * .05 - line * .03
    elif k == "pearl":                                          # mother of pearl: hue drift in layers
        t = fbm(P, 40, s) ; hue = np.stack([.5 + .5 * np.sin(t * 9 + o) for o in (0, 2.1, 4.2)], 1)
        base = _mixc(col, col * .7 + hue * .3, .7); height = (t - .5) * .2
    elif k == "tape":                                           # cloth tape wraps on the trim
        stripe = (np.sin((P[:, 0] * 260 + np.arctan2(P[:, 2], P[:, 1]) * 3) * 2 * np.pi) > 0).astype(float)
        base = _mixc(col, alt, stripe * .5 + fbm(P, 200, s) * .3); height = stripe * .3
    elif k == "patina":                                         # bronze: polished highs, dark recesses, verdigris in between
        hi = _edge(curv, spec.get("edge", .57), .04); lo = np.clip(1 - ao, 0, 1)
        vg = _smooth(lo * 1.4 + (fbm(P, 45, s) - .5) * 1.2, .25, .55) * (1 - hi)
        base = _mixc(col, np.array(spec["light"]), hi); base = _mixc(base, alt, vg * .9)
        base = _mixc(base, np.array(spec.get("dark", (.015, .012, .008))), _smooth(lo, .35, .8) * (1 - vg * .5))
        metal = _mix(metal, 0, vg); rough = _mix(_mix(rough, .25, hi), .9, vg); height = vg * (fbm(P, 400, s + 2) - .5) * .05
    elif k == "engraved":                                       # metal with dark cavities
        base = _mixc(alt, col, ao ** 2); rough = rough + (1 - ao) * .2
    if spec.get("dragon_glow", True) is False:
        glow = glow * (1 - np.clip(dragon, 0, 1))
    if spec.get("cavity", 0):                                   # grime in the depths, any finish
        base = _mixc(base, np.array(spec.get("grime", (.02, .018, .015))), (1 - ao) * spec["cavity"])
    return (np.clip(base, 0, 1), np.clip(metal, 0, 1), np.clip(rough, .02, 1), height, np.clip(glow, 0, 1))


def to_srgb(lin):
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= .0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - .055)


def _shift(a, dy, dx):
    """Shifts by (dy, dx) without wrap-around; vacated texels are 0."""
    out = np.zeros_like(a)
    H, W = a.shape[:2]
    out[max(dy, 0):H + min(dy, 0), max(dx, 0):W + min(dx, 0)] = a[max(-dy, 0):H + min(-dy, 0), max(-dx, 0):W + min(-dx, 0)]
    return out


def dilate(img, mask, steps):
    """Pushes the colours of masked texels outward by `steps` texels (8 neighbours, mean of the filled ones)."""
    img = img.astype(float).copy(); m = mask.copy()
    for _ in range(steps):
        acc = np.zeros_like(img); cnt = np.zeros(m.shape)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx or dy:
                    acc += _shift(img * m[..., None], dy, dx); cnt += _shift(m.astype(float), dy, dx)
        new = (~m) & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; m = m | new
    return img


def normal_from_height(h, mask, strength):
    """Tangent-space normal map from a height image. DirectX convention as Unreal expects:
    green = +dH/dv, where v = up in the image (row 0 = top), i.e. green = -dH/drow; red = -dH/du (u = right).
    Texels outside `mask` are filled by dilating the height (4 steps) so UV-island borders make no cliff;
    texels still unfilled stay 0."""
    h = dilate(np.asarray(h, float)[..., None], mask, 4)[..., 0]
    dhdu = np.gradient(h, axis=1); dhdv = -np.gradient(h, axis=0)
    n = np.dstack((-dhdu * strength, dhdv * strength, np.ones_like(h)))
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return np.uint8(np.round((n * .5 + .5) * 255))
