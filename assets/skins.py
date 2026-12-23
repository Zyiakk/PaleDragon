"""Pale Dragon's skins: data only. Colours linear RGB; metal, rough 0..1; kind = a finish of tools/finish.py.
Zones: see design.ZONES. Original = today's PALETTE with a little lacquer depth and carving relief."""
from design import PALETTE, ZONES

SIZE = 2048      # MainTex, NormalTex, baked maps
SIZE_M = 1024    # MetallicTex (AO, roughness, metal, glow): half size, hardly visible, ~45 MB less pak


def f(kind, color, metal, rough, **kw):
    return dict(kind=kind, color=tuple(color), metal=metal, rough=rough, **kw)


def _original():
    z = {name: f("plain", c, m, r) for name, (c, m, r) in PALETTE.items()}
    z["Lacquer"] = f("lacquer", *PALETTE["Lacquer"])
    z["Ivory"] = f("plain", *PALETTE["Ivory"], cavity=.35, grime=(.45, .33, .18))
    return z


# Maki-e gold scrolls on the stock sides, (x, z) in metres, kept clear of the dragon (see finish._scroll)
_MAKIE_SCROLLS = (
    dict(a=(-.285, -.032), b=(-.228, -.022), waves=1.5, amp=.003, r1=.005, side1=1),                  # wave under the tail
    dict(a=(-.281, .045), b=(-.25, .047), waves=1, amp=.0015, r0=.004, side0=-1, r1=.0045, side1=-1),   # cloud above it
    dict(a=(-.1, .014), b=(-.07, .005), waves=1.2, amp=.0025, r0=.005, side0=1, r1=0),                 # cloud behind the head
    dict(a=(-.098, -.01), b=(-.066, -.019), waves=1, amp=.002, r1=.0035, side1=-1),
)

SKINS = [
    dict(id="Original", caption="Original", glow=False, zones=_original()),
    dict(id="Fieldworn", caption="Fieldworn", glow=False, zones=dict(
        Lacquer=f("wood", (.1, .045, .018), 0, .42, alt=(.025, .011, .005), freq=430, warp=.006, figure=.006, sharp=2.2,
                  contrast=.8, tone=.35, wear=.535, cavity=.5),
        Silver=f("worn_metal", (.035, .04, .05), .85, .35, alt=(.55, .56, .58), edge=.55, cavity=.6),
        Ivory=f("engraved", (.42, .40, .37), .9, .4, alt=(.06, .055, .05)),
        Pewter=f("worn_metal", (.05, .055, .06), .85, .4, alt=(.5, .5, .52), cavity=.6),
        Onyx=f("plain", (.01, .01, .01), .3, .6),
        Gold=f("worn_metal", (.35, .25, .1), .8, .55, alt=(.6, .45, .2), cavity=.5),
        Jade=f("plain", (.05, .06, .05), .2, .5))),
    # Neon Wyrm: on the dragons only the gold parts glow (dragon_glow=False: no lines, no glow on body and eyes);
    # the gun's trim keeps glowing
    dict(id="NeonWyrm", caption="Neon Wyrm", glow=True, zones=dict(
        Lacquer=f("ceramic", (.85, .86, .88), 0, .7, alt=(.12, .12, .13), gap=.06, seam=.0007, strip=(None, .0545)),
        Silver=f("carbon", (.02, .02, .025), .1, .35, alt=(.05, .05, .06)),
        Ivory=f("glow_lines", (.05, .06, .07), .2, .3, alt=(.0, .85, 1.0), edge=.585, width=.02, dragon_glow=False),
        Pewter=f("plain", (.08, .085, .09), .95, .3),
        Onyx=f("plain", (.005, .005, .006), .1, .3),
        Gold=f("glow_lines", (.1, .1, .11), .6, .3, alt=(.0, .7, 1.0), edge=.5),
        Jade=f("glow_lines", (.0, .6, .9), 0, .2, alt=(.3, 1.0, 1.0), edge=.0, dragon_glow=False))),
    dict(id="Eclipse", caption="Eclipse", glow=False, zones=dict(
        Lacquer=f("lacquer", (.012, .012, .014), 0, .55),
        Silver=f("plain", (.02, .02, .022), 1, .12),
        Ivory=f("plain", (.008, .008, .01), .2, .08),
        Pewter=f("worn_metal", (.015, .015, .017), .9, .3, alt=(.08, .08, .085), edge=.6),
        Onyx=f("plain", (.003, .003, .003), .1, .4),
        Gold=f("plain", (.03, .03, .032), 1, .25),
        Jade=f("plain", (.03, .025, .02), .1, .08))),
    dict(id="Ashwood", caption="Ashwood", glow=False, zones=dict(
        Lacquer=f("wood", (.66, .5, .32), 0, .5, alt=(.4, .26, .13), freq=300, warp=.003, figure=.0015, sharp=2.5,
                  contrast=.55, tone=.15, flame=1.0, flame_freq=75, runout=.03),
        Silver=f("worn_metal", (.6, .6, .61), .95, .38, alt=(.75, .75, .76), edge=.6),
        Ivory=f("plain", (.8, .74, .62), 0, .5, cavity=.5, grime=(.3, .22, .12)),
        Pewter=f("plain", (.55, .55, .56), .9, .4),
        Onyx=f("plain", (.02, .015, .01), .2, .6),
        Gold=f("plain", (.75, .58, .3), .9, .35),
        Jade=f("jade", (.7, .35, .05), 0, .15, alt=(.9, .55, .12)))),
    dict(id="BloodOath", caption="Blood Oath", glow=False, zones=dict(
        Lacquer=f("lacquer", (.35, .005, .008), .25, .1, depth=.25, cavity=.7, grime=(.04, .0, .002)),
        Silver=f("plain", (.07, .07, .075), .95, .3),
        Ivory=f("plain", (.72, .3, .22), 1, .18, cavity=.6, grime=(.08, .0, .0)),
        Pewter=f("plain", (.06, .055, .055), .9, .32),
        Onyx=f("plain", (.02, .0, .0), .2, .4),
        Gold=f("plain", (.6, .2, .12), 1, .22),
        Jade=f("plain", (.25, .0, .01), .1, .08))),
    dict(id="JadeEmperor", caption="Jade Emperor", glow=False, zones=dict(
        Lacquer=f("jade", (.02, .3, .12), 0, .12, alt=(.25, .6, .4)),
        Silver=f("gilded", (.8, .58, .22), 1, .16, rings=(.16, .3, .44), wire=.0005),
        Ivory=f("plain", (.85, .62, .25), 1, .18, cavity=.4),
        Pewter=f("plain", (.7, .48, .15), .95, .25),
        Onyx=f("plain", (.01, .03, .02), .2, .3),
        Gold=f("plain", (.9, .68, .3), 1, .2),
        Jade=f("jade", (.85, .88, .82), 0, .1, alt=(.95, .96, .92)))),
    dict(id="Frostbite", caption="Frostbite", glow=False, zones=dict(
        Lacquer=f("frost", (.2, .45, .78), 0, .12, alt=(.92, .96, 1.0), deep=(.04, .14, .35), stretch=.25, ao=.8),
        Silver=f("frost", (.55, .66, .8), 1, .18, alt=(.92, .96, 1.0), deep=(.35, .45, .6), edge=.56),
        Ivory=f("plain", (.6, .8, .95), .1, .03, cavity=.75, grime=(.03, .12, .35)),
        Pewter=f("plain", (.78, .8, .83), 1, .22),
        Onyx=f("plain", (.02, .04, .08), .3, .3),
        Gold=f("plain", (.85, .86, .88), 1, .18),
        Jade=f("plain", (.6, .85, 1.0), 0, .05))),
    dict(id="EmberDamascus", caption="Ember Damascus", glow=True, zones=dict(
        Lacquer=f("charred", (.006, .005, .005), 0, .8, alt=(1.0, .22, .015), freq=100, stretch=.22, crack=.05, glow=True),
        Silver=f("damascus", (.12, .12, .13), .95, .35, alt=(.5, .5, .52)),
        Ivory=f("worn_metal", (.8, .38, .2), 1, .28, alt=(.98, .62, .42), edge=.585, cavity=.85, grime=(.015, .006, .003)),
        Pewter=f("damascus", (.08, .08, .085), .9, .4, alt=(.35, .35, .37)),
        Onyx=f("plain", (.01, .008, .006), .2, .6),
        Gold=f("plain", (.5, .2, .08), .95, .3),
        Jade=f("plain", (1.0, .35, .05), 0, .3))),
    dict(id="Makie", caption="Maki-e", glow=False, zones=dict(
        Lacquer=f("urushi", (.008, .006, .006), 0, .08, alt=(.85, .62, .22), motifs=_MAKIE_SCROLLS),
        Silver=f("plain", (.2, .12, .06), .9, .35),
        Ivory=f("pearl", (.85, .85, .88), 0, .15, cavity=.3),
        Pewter=f("plain", (.15, .09, .05), .9, .35),
        Onyx=f("plain", (.005, .004, .004), .1, .2),
        Gold=f("plain", (.85, .62, .22), 1, .22),
        Jade=f("plain", (.8, .22, .15), 0, .25))),
    dict(id="Scavenger", caption="Scavenger", glow=False, zones=dict(
        Lacquer=f("chipped_paint", (.08, .11, .05), 0, .7, alt=(.35, .22, .15), cavity=.6),
        Silver=f("rust", (.15, .15, .16), .8, .5, alt=(.25, .08, .02), cavity=.5),
        Ivory=f("patina", (.28, .17, .07), .85, .45, alt=(.1, .26, .18), light=(.62, .42, .2), dark=(.012, .01, .006), edge=.585),
        Pewter=f("plain", (.45, .46, .47), .7, .6, cavity=.6),
        Onyx=f("plain", (.01, .01, .01), .2, .7),
        Gold=f("tape", (.12, .12, .11), 0, .85, alt=(.2, .19, .17)),
        Jade=f("plain", (.25, .08, .02), .3, .6))),
]
assert [s["id"] for s in SKINS][0] == "Original" and all(set(s["zones"]) == set(ZONES) for s in SKINS)


def by_id(skin_id):
    return next(s for s in SKINS if s["id"] == skin_id)
