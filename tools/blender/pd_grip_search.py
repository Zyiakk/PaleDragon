# blender -b --factory-startup --python tools/blender/pd_grip_search.py -- [rounds]
"""Build aid only (never part of the build): searches the left hand's grip under the fore-end (poses.L_FORE, FORE_L, SHAPE_FORE,
FAN_FORE, THUMB_FORE_L) against the contact checks of pd_anims.py, on the aim pose (the grip is the same in every hold, relative to
the weapon). Coordinate descent over the palm point, the finger direction, the palm's tilt and the finger and thumb curls; prints
the best values as Python to paste into scripts/paledragon/poses.py. As SniperAX's grip search (its notes: "Suchskript, nur Bauhilfe")."""
import math, sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
sys.argv = [a for a in sys.argv if a != "--"] + ["--", "/tmp/unused", "--draft"] if "--" not in sys.argv else sys.argv
import pd_anims as A
from pd_anims import PO, AR, Vector, bpy

ROUNDS = int(A.ARGS[0]) if A.ARGS and A.ARGS[0].isdigit() else 4
RESTARTS = int(A.ARGS[1]) if len(A.ARGS) > 1 else 0      # random jumps from the best found, each followed by a short descent


def vec_from(yaw, tilt):
    """Finger direction (weapon space): across to the right (-x) turned `yaw` deg forward (+y); palm normal: up, rolled `tilt` deg
    about the finger direction (> 0: the palm faces the weapon's left)."""
    a = math.radians(yaw); fd = Vector((-math.cos(a), math.sin(a), 0.0))
    t = math.radians(tilt); up = Vector((0, 0, 1)); side = fd.cross(up).normalized()
    pn = (up * math.cos(t) + side * math.sin(t)).normalized()
    return tuple(fd), tuple(pn)


def main():
    arm, body = A.animlib.load_jodi(os.path.join(A.extracted(), "kit", "female.fbx"))
    rig = AR.Rig(arm, A.animlib); dom = AR.dominant(body)
    hands = A.Hands(rig, body, dom); poser = A.Poser(rig, hands); gun = A.Gun(); grp = A.groups(dom)
    A.new_action(rig, "search")
    base = dict(PO.P_AIM)
    x = {"px": PO.L_FORE[0][0], "py": PO.L_FORE[0][1], "pz": PO.L_FORE[0][2], "yaw": math.degrees(math.atan2(PO.L_FORE[1][1], -PO.L_FORE[1][0])), "tilt": 7.4,
         "c0": PO.FORE_L[0], "c1": PO.FORE_L[1], "c2": PO.FORE_L[2], "c3": PO.FORE_L[3], "fan": PO.FAN_FORE,
         **{"m%d" % i: PO.SHAPE_FORE[2 * i] for i in range(4)}, **{"e%d" % i: PO.SHAPE_FORE[2 * i + 1] for i in range(4)},
         "tc": PO.THUMB_FORE_L[0], "ty": PO.THUMB_FORE_L[1], "tx": PO.THUMB_FORE_L[2]}
    steps = {"px": .4, "py": .6, "pz": .3, "yaw": 5.0, "tilt": 6.0, "c0": 8.0, "c1": 8.0, "c2": 8.0, "c3": 8.0, **{"m%d" % i: .15 for i in range(4)}, **{"e%d" % i: .15 for i in range(4)},
             "fan": 1.0, "tc": 8.0, "ty": 8.0, "tx": 8.0}

    def cost(v, verbose=False):
        fd, pn = vec_from(v["yaw"], v["tilt"])
        PO.L_FORE = ((v["px"], v["py"], v["pz"]), fd, pn)
        p = dict(base, curl_l=(v["c0"], v["c1"], v["c2"], v["c3"]), cshape_l=tuple(x for i in range(4) for x in (v["m%d" % i], v["e%d" % i])), fan_l=v["fan"], thumb_l=(v["tc"], v["ty"], v["tx"]))
        res, wm, rw, lp = poser.key(p, 0); bpy.context.scene.frame_set(0)
        pts = AR.skin(body); inv = wm.inverted()
        m, fail = A.contact(hands, gun, pts, inv, 0.0, rig.arm.pose.bones)
        sd = lambda i: gun.signed(inv @ pts[i])
        c = 0.0
        palm = [sd(i) for i in hands.palm_idx]; near = [d for d in palm if d >= -A.SKIN_IN]
        c += 10 * max(0.0, (min(near) if near else 2.0) - A.PALM_NEAR) + 20 * max(0.0, m["palm_in"] - A.SKIN_IN) + 20 * max(0.0, A.PALM_SHARE - m["palm_patch"])
        for (fn, j), idx in hands.pads.items():
            d = [sd(i) for i in idx]; gap = min((y for y in d if y >= -A.SKIN_IN), default=2.0)
            c += 5 * max(0.0, gap - A.PAD_NEAR) + 10 * max(0.0, -min(d) - A.PAD_IN)
        d = [sd(i) for i in hands.thumb_idx]; gap = min((y for y in d if y >= -A.SKIN_IN), default=2.0)
        c += 5 * max(0.0, gap - A.PAD_NEAR) + 10 * max(0.0, -min(d) - A.SKIN_IN)
        c += 5 * max(0.0, m["tip_z"] - A.TIP_Z_MAX) + 0.5 * max(0.0, m["spread"] - A.SPREAD_MAX) + 0.5 * max(0.0, abs(m["slant"]) - A.SLANT_MAX)
        depth, where = gun.inside([inv @ pts[i] for i in grp["lhand"]], [grp["dom"][i] for i in grp["lhand"]])
        c += 10 * max(0.0, depth - A.INSIDE_TOL)
        cc = [v["c0"], v["c1"], v["c2"], v["c3"]]                       # graded index -> pinky (pd_anims checks)
        c += sum(0.5 * max(0.0, a - b) for a, b in zip(cc, cc[1:])) + 0.5 * max(0.0, cc[3] - cc[0] - A.CURL_STEP_MAX)
        fl, dv, tw = rig.wrist.get("l", (0, 0, 0))
        c += 0.2 * max(0.0, abs(fl) - A.FLEX_MAX) + 0.2 * max(0.0, abs(dv) - A.DEV_MAX)
        if verbose: print("GRIP cost %.3f fails %d %s | inside %.2f %s | wrist %.0f %.0f %.0f" % (c, len(fail), fail[:6], depth, where, fl, dv, tw))
        return c

    best = cost(x, True)
    for rnd in range(ROUNDS):
        for k in list(x):
            for sgn in (1, -1):
                while True:
                    y = dict(x); y[k] += sgn * steps[k]
                    cy = cost(y)
                    if cy < best - 1e-4: x, best = y, cy
                    else: break
        print("GRIP round %d cost %.3f" % (rnd, best)); cost(x, True)
        steps = {k: v * 0.6 for k, v in steps.items()}
    import random
    random.seed(7)
    step0 = {"px": .4, "py": .6, "pz": .3, "yaw": 5.0, "tilt": 6.0, "c0": 8.0, "c1": 8.0, "c2": 8.0, "c3": 8.0, "fan": 1.0, "tc": 8.0, "ty": 8.0,
             "tx": 8.0, **{"m%d" % i: .15 for i in range(4)}, **{"e%d" % i: .15 for i in range(4)}}
    for rs in range(RESTARTS):
        y = {k: v + random.uniform(-1, 1) * step0[k] * 1.5 for k, v in x.items()}; cy = cost(y); st = dict(step0)
        for rnd in range(2):
            for k in list(y):
                for sgn in (1, -1):
                    while True:
                        z = dict(y); z[k] += sgn * st[k]; cz = cost(z)
                        if cz < cy - 1e-4: y, cy = z, cz
                        else: break
            st = {k: v * 0.5 for k, v in st.items()}
        print("GRIP restart %d cost %.3f (best %.3f)" % (rs, cy, best))
        if cy < best: x, best = y, cy; cost(x, True)
    fd, pn = vec_from(x["yaw"], x["tilt"])
    r = lambda t: tuple(round(a, 3) for a in t)
    print("GRIP RESULT")
    print("L_FORE = (%s, %s, %s)" % (r((x["px"], x["py"], x["pz"])), r(fd), r(pn)))
    print("FORE_L = %s" % (r((x["c0"], x["c1"], x["c2"], x["c3"])),))
    print("SHAPE_FORE = %s" % (r(tuple(y for i in range(4) for y in (x["m%d" % i], x["e%d" % i]))),))
    print("FAN_FORE = %.2f" % x["fan"])
    print("THUMB_FORE_L = %s" % (r((x["tc"], x["ty"], x["tx"])),))


main()
