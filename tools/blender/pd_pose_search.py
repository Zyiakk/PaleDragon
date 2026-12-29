# blender -b --factory-startup --python tools/blender/pd_pose_search.py -- <pose> [rounds]
"""Build aid only (never part of the build): searches a body pose of scripts/paledragon/poses.py against pd_anims.py's checks on the
frames that use it. <pose>: RLD (the reload pose: the gun's frame and the left arm, checked on the reload's key frames), AIM, IDLE,
CROUCH (the gun's frame and the left arm, checked on the hold). Coordinate descent; prints the best values as Python."""
import math, sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import pd_anims as A
from pd_anims import PO, AR, Vector, bpy

WHICH = A.ARGS[0] if A.ARGS else "RLD"
SHELL = WHICH == "SHELL"          # the shell grip (poses.SHELL_GRIP) together with the reload pose, on the frames the hand holds the shells
BELT = WHICH == "BELT"            # the shells' place on her belt (poses.FREE_BELT), the pose fixed, on the frames the hand is there
LPATH = WHICH == "LPATH"          # the left hand's wait (poses.WAIT) and its ways around the weapon (poses.PATH_*), the pose fixed
if SHELL or BELT or LPATH: WHICH = "RLD"
ROUNDS = int(A.ARGS[1]) if len(A.ARGS) > 1 else 3   # 0: only print the cost of the pose as it is


def butt_of(gun): return PO.gun_point(gun, PO.BUTT)


def main():
    arm, body = A.animlib.load_jodi(os.path.join(A.extracted(), "kit", "female.fbx"))
    rig = AR.Rig(arm, A.animlib); dom = AR.dominant(body)
    hands = A.Hands(rig, body, dom); poser = A.Poser(rig, hands); gun = A.Gun(); grp = A.groups(dom)
    global_faces = [tuple(p.vertices) for p in body.data.polygons]; A.FACES[:] = global_faces; grp = A.groups(dom)
    A.new_action(rig, "search")
    src = getattr(PO, WHICH)
    b = butt_of(src["gun"]); g = src["gun"]
    x = {"bx": b[0], "by": b[1], "bz": b[2], "yaw": g[3], "pitch": g[4], "roll": g[5]}
    for i, k in enumerate("xyz"): x["el" + k] = src.get("elb_l", PO.BASE["elb_l"])[i]
    x["ce"], x["cp"] = src.get("clav_l", PO.BASE["clav_l"])
    sp = src.get("spine", PO.BASE["spine"]); x["sy"], x["sp"] = sp[0], sp[1]
    x["re"], x["rp"] = src.get("clav_r", PO.BASE["clav_r"])
    if SHELL:
        fixed = dict(x); x = {}                  # the pose stays as it is: only the grip moves
        (gx, gy, gz), fd, pn = PO.SHELL_GRIP
        x.update({"gx": gx, "gy": gy, "gz": gz, "fp": math.degrees(math.atan2(fd[2], fd[1])), "fy": 0.0, "fr": 0.0})
    if BELT:
        fixed = dict(x); x = dict(zip(("px", "py", "pz"), PO.FREE_BELT["lfree_pt"]))
    PATHS = (("w", "WAIT"), ("o", "PATH_OFF"), ("u", "PATH_UP"), ("b", "PATH_BACK"))
    if LPATH:
        PO.WAIT0 = PO.WAIT["lfree_pt"]
        fixed = dict(x); x = {}
        for c, name in PATHS:
            v = PO.WAIT["lfree_pt"] if name == "WAIT" else getattr(PO, name)
            x.update({c + "x": v[0], c + "y": v[1], c + "z": v[2]})
    steps = {**{c + a: 2.0 for c in "woub" for a in "xyz"}, "px": 1.5, "py": 1.5, "pz": 1.5, "gx": .5, "gy": .5, "gz": .5, "fp": 10.0, "fy": 10.0, "fr": 12.0, "bx": 2.0, "by": 2.0, "bz": 2.0, "yaw": 5.0, "pitch": 4.0, "roll": 5.0, "elx": .3, "ely": .3, "elz": .3, "ce": 5.0, "cp": 5.0, "sy": 4.0, "sp": 3.0, "re": 4.0, "rp": 4.0}
    T = PO.T; f = lambda t: int(round(t * PO.FPS))
    frames = list(range(f(T["release"]) + 1, f(T["fore"]), 2)) if LPATH else list(range(f(T["release"]), f(T["over"]) + 1, 2)) if BELT else [f(T["grab"]) + 4, f(T["over"]), f(T["seated"]), f(T["letgo"])] if SHELL else [2, 6, 10, 14, 36, 50, 60, 64, 68, f(T["low"]), f(T["release"]) + 2, f(T["ejected"]), f(T["pouch"]), f(T["over"]), f(T["seated"]), f(T["swing"]), f(T["closed"]) + 2,
              f(T["fore"])] if WHICH == "RLD" else [0]

    def apply(v):
        if BELT: PO.FREE_BELT = dict(PO.FREE_BELT, lfree_pt=(v["px"], v["py"], v["pz"]))
        if LPATH:
            for c, name in PATHS:
                t3 = (v[c + "x"], v[c + "y"], v[c + "z"])
                if name == "WAIT": PO.WAIT = dict(PO.WAIT, lfree_pt=t3)
                else: setattr(PO, name, t3)
        if SHELL or BELT or LPATH: v = dict(fixed, **v)
        d = dict(src); d["gun"] = PO.gun_at((v["bx"], v["by"], v["bz"]), v["yaw"], v["pitch"], v["roll"])
        d["elb_l"] = (v["elx"], v["ely"], v["elz"]); d["clav_l"] = (v["ce"], v["cp"])
        d["spine"] = (v["sy"], v["sp"], src.get("spine", PO.BASE["spine"])[2]); d["clav_r"] = (v["re"], v["rp"])
        setattr(PO, WHICH, d)
        if SHELL:
            fp, fy, fr = (math.radians(v[k]) for k in ("fp", "fy", "fr"))
            fd = Vector((0.0, math.cos(fp), math.sin(fp))); n0 = Vector((0.0, -math.sin(fp), math.cos(fp))) * -1.0
            from mathutils import Matrix
            Rz = Matrix.Rotation(fy, 3, "Z"); fd = Rz @ fd; n0 = Rz @ n0
            pn = Matrix.Rotation(fr, 3, fd) @ n0
            PO.SHELL_GRIP = ((v["gx"], v["gy"], v["gz"]), tuple(fd), tuple(pn))
        PO.P_AIM, PO.P_IDLE, PO.P_CROUCH = PO.pose(PO.AIM, PO.FREE_STAND), PO.pose(PO.IDLE), PO.pose(PO.CROUCH)
        PO.P_RLD = PO.pose(PO.IDLE, PO.RLD)
        PO.KEYS["Reload"] = PO._reload_keys(PO.P_IDLE, PO.P_RLD)
        PO.KEYS.update({"HoldIdle": [(0, PO.P_IDLE), (1, PO.P_IDLE)], "HoldAim": [(0, PO.P_AIM), (1, PO.P_AIM)], "HoldCrouch": [(0, PO.P_CROUCH), (1, PO.P_CROUCH)]})
        PO._CACHE.clear()

    clipname = {"RLD": "Reload", "AIM": "HoldAim", "IDLE": "HoldIdle", "CROUCH": "HoldCrouch"}[WHICH]

    def cost(v, verbose=False):
        if LPATH and any(abs(v[cc + a] - r0) > 15.0 for cc, name in PATHS for a, r0 in zip("xyz", PO.WAIT0 if name == "WAIT" else (0.0, 0.0, 0.0))):
            return 1e9       # the ways stay within 15 cm of the straight ones, the wait near where it was
        apply(v); clip = PO.clip(clipname); c = 0.0; notes = []
        if WHICH == "RLD": poser.set_shells(clip[A.magin_frame()])
        else: poser.shell_rel = None
        for fr in frames:
            p = clip[fr]; rig.pole_path = {}
            res, wm, rw, lp = poser.key(p, 0); bpy.context.scene.frame_set(0)
            fl, dv, tw = rig.wrist.get("l", (0, 0, 0))
            e = 2 * max(0.0, abs(fl) - A.FLEX_MAX + 3) + 2 * max(0.0, abs(dv) - A.DEV_MAX + 2) + max(0.0, A.TWIST_RANGE[0] + 5 - tw) + max(0.0, tw - A.TWIST_RANGE[1] + 5)
            pts = AR.skin(body); inv = wm.inverted()
            parts = {"wrist": e}
            if A.on_fore(p):
                parts["reach"] = 10 * max(0.0, (hands.palm("l", res) - lp).length - 0.3); e += parts["reach"]
            sh, el = res["upperarm_l"][0], res["lowerarm_l"][0]
            if WHICH == "RLD":
                e += 2 * max(0.0, el.z - sh.z - A.ELBOW_UP + 1) + 2 * max(0.0, el.y - sh.y - A.ELBOW_BACK + 1)
                parts["elbow"] = 2 * max(0.0, el.z - sh.z - A.ELBOW_UP + 1) + 2 * max(0.0, el.y - sh.y - A.ELBOW_BACK + 1)
                d, fr2 = A.arm_in_trunk(pts, grp, sh); parts["arm"] = 4 * max(0.0, d - A.ARM_IN + 0.3) + 3 * max(0.0, fr2)
                e += parts["arm"]
            for gname in ("head", "trunk"):
                depth, _ = gun.inside([inv @ pts[i] for i in grp[gname]], lamp=False, bopen=p["bopen"])
                e += 5 * max(0.0, depth - A.BODY_TOL[gname] + 0.2); parts[gname] = 5 * max(0.0, depth - A.BODY_TOL[gname] + 0.2)
            depth, _ = gun.inside([inv @ pts[i] for i in grp["lhand"]], bopen=p["bopen"])
            parts["lhand"] = 6 * max(0.0, depth - A.INSIDE_TOL + 0.2); e += parts["lhand"]
            c += e
            if verbose: notes.append("f%d %.1f (w %.0f %.0f %.0f) %s" % (fr, e, fl, dv, tw, {k: round(v, 1) for k, v in parts.items() if v > 0.05}))
        if verbose: print("POSE cost %.2f %s" % (c, " ".join(notes)))
        return c

    best = cost(x, True)
    for rnd in range(ROUNDS):
        for k in list(x):
            for sgn in (1, -1):
                while True:
                    y = dict(x); y[k] += sgn * steps[k]; cy = cost(y)
                    if cy < best - 1e-3: x, best = y, cy
                    else: break
        print("POSE round %d cost %.2f" % (rnd, best)); cost(x, True)
        steps = {k: v * 0.6 for k, v in steps.items()}
    r = lambda t: tuple(round(a, 2) for a in t)
    if LPATH:
        for c, name in PATHS: print("%s = %s" % (name, r((x[c + "x"], x[c + "y"], x[c + "z"]))))
        return
    if BELT: print("FREE_BELT lfree_pt = %s" % (r((x["px"], x["py"], x["pz"])),)); return
    if SHELL: apply(x); print("SHELL_GRIP = (%s, %s, %s)" % tuple(r(t) for t in PO.SHELL_GRIP)); return
    print("POSE RESULT %s" % WHICH)
    print('"clav_r": %s,' % (r((x["re"], x["rp"])),))
    print('"spine": %s, "elb_l": %s, "clav_l": %s, "gun": gun_at(%s, %.1f, %.1f, %.1f)' % (r((x["sy"], x["sp"], src.get("spine", PO.BASE["spine"])[2])), r((x["elx"], x["ely"], x["elz"])), r((x["ce"], x["cp"])),
          r((x["bx"], x["by"], x["bz"])), x["yaw"], x["pitch"], x["roll"]))


main()
