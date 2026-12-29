# blender -b --factory-startup --python-exit-code 1 --python tools/blender/pd_anims.py -- <fbx out dir> [--sheets <png dir>] [--only g,..] [--draft]
"""Jodi's Pale Dragon animations, posed by numbers (scripts/paledragon/poses.py) on her kit rig: no animation of the game or of a mod
goes in. Copied 2026-12-27 from SniperAX's tools/blender/ax_anims.py (prone, magazine and bolt left out; the break action, the shells
and the additive shot added). The rig is read at build time from AltUI's kit export ($EXTRACTED/kit/female.fbx, never in this repo);
what is written is our own keys as animation FBX files (armature only, the root never keyed): <out>/A_PD_<clip>.fbx for every
poses.CLIPS entry, and anims_check.json.

The weapon hangs on Prop_R1 (Weapon_Shotgun.Attach to Hand: K2_AttachToComponent(Mesh, "Prop_R1", SnapToTarget x3)): the weapon frame
is the bone's frame. In Blender the kit bones are the UE bones mirrored in y (AltUI animlib), and so are the weapon FBX files
(build/PaleDragon.fbx, PD_Barrels.fbx, PD_Shell.fbx: Blender = game with y negated), so a weapon point p (game cm) sits at
PoseBone(Prop_R1).matrix @ (p.x, -p.y, p.z) in armature space. Every frame keys Prop_R1 and Prop_R to poses.gun_point's frame and
Prop_R_IK on her left wrist (the game's AnimBP pulls hand_l onto Prop_R_IK, TwoBoneIK, alpha = curve "Left Hand IK"), and in the
reload Prop_L where her left hand holds the shells (the weapon hangs its hand shells there).

Checks (each stops the build unless --draft): right wrist within WRIST_TOL of the grip wrist; left palm on its fore-end target wherever
the hand holds the fore-end, in every clip, its skin on the fore-end (palm, finger pads, thumb) and nowhere inside the weapon; left
wrist and forearm twist in range; the weapon not in her head or trunk; in the reload the left elbow low and the arm out of her trunk;
the elbows never flip from one frame to the next; the FBX round trip (joints within 0.5 cm, root unmoved, frame count, 30 fps).
--sheets renders the hold poses from six sides with close-ups of both hands, the shot and the reload as frame strips, close-ups of
the left hand and a comparison of the hold poses with the game's (the game's animations only read locally from $EXTRACTED/anim/psa
for that picture, never written anywhere). Prints PDANIMS OK clips=<n>."""
import json, math, os, sys
import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "scripts")); sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from paledragon import poses as PO
from paledragon.paths import altui_dev, extracted
sys.path[:0] = [os.path.join(altui_dev(), "assets", "anim", "blender"), os.path.join(altui_dev(), "assets", "anim")]
import animlib
import pd_rig as AR
from pd_rig import R

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in ARGS
ONLY = ARGS[ARGS.index("--only") + 1].split(",") if "--only" in ARGS else None
WRIST_TOL = 3.0                      # cm
BODY_TOL = {"head": 0.5, "trunk": 1.0}
# Accepted after the pose searches of 2026-12-27/28 (tools/blender/pd_pose_search.py, internal design notes); every other
# check keeps SniperAX's limit:
ARM_UPPER_R_TOL = 2.1    # cm the stock may press into her right upper arm: not aiming (and on the reload's way) it is clamped under that arm
DEV_MAX_RELOAD = 35.0    # deg left wrist deviation in the reload: the hand passes between fore-end, belt and chambers (worst 33 there)
ARM_FRONT_RELOAD = 0.5   # cm the left arm keeps off the front of her trunk in the reload (worst 0.5 on the way back to the hold)
ELBOW_FLOOR = 4.0
ELBOW_UP, ELBOW_BACK, ARM_IN, ARM_FRONT, ARM_FROM = -8.0, 6.0, 1.0, 3.0, 16.0
ELBOW_STEP, ELBOW_STEP_RELOAD = 15.0, 35.0
POLE_SEARCH = 180
ELBOW_SIDE = 7.0                     # cm the left elbow stays out to her side of the shoulder in the elbow search (pd_rig)
FLEX_MAX, DEV_MAX = 45.0, 20.0
TWIST_RANGE = (-130.0, 40.0)
PALM_NEAR, PALM_PATCH, PALM_SHARE = 0.4, 0.6, 0.3
TIP_Z_MAX, SPREAD_MAX, CURL_STEP_MAX, SLANT_MAX = 4.6, 15.0, 35.0, 24.0   # tips at most up to the barrels' centre line (z 4.72): they
# may rest on the barrels' flank; parallel fingers; graded; ~20 deg forward
PAD_NEAR, SKIN_IN = 0.6, 0.2
# the finger pads on the low, rounded fore-end (3.4 cm high, its side a curve): graded fingers cannot all lie within 0.5 cm without the
# long middle finger's middle pad pressing ~3 mm into the lacquer (grip search 2026-12-27, restarts included); skin gives that much
PAD_IN = 0.35
INSIDE_TOL = 0.5
LAMP_BOX = ((-3.14, 0.30), (23.65, 33.16), (-1.75, 2.05))   # weapon space: the game's lamp at Socket Flashlight (bounds as SniperAX read them,
# turned by design.SOCKET_ROT: lamp x -> weapon +y, y -> +z, z -> +x): along the fore-end's lower right side, y 23.7..33.2
MG = Matrix.Diagonal((1.0, -1.0, 1.0, 1.0))
B_M = Matrix.Diagonal((0.01, -0.01, 0.01, 1.0))
S100 = Matrix.Diagonal((100.0, 100.0, 100.0, 1.0))
FINGERS = ("index", "middle", "ring", "pinky")
FACES = []
REF_BONES = ("pelvis", "hand_r", "hand_l", "foot_r", "foot_l", "head", "calf_l", "Prop_R1", "Prop_R", "Prop_R_IK", "Prop_L")
ON = 1e-4


def V3(t): return Vector((t[0], t[1], t[2]))


def euler_q(pitch, yaw, roll): return R((0, 0, 1), yaw) @ R((1, 0, 0), pitch) @ R((0, 1, 0), roll)


def gun_matrix(gun):
    cx, cy, cz = PO.gun_dir(gun, (1, 0, 0)), PO.gun_dir(gun, (0, -1, 0)), PO.gun_dir(gun, (0, 0, 1))
    m = Matrix.Identity(4)
    for i in range(3): m[i][0], m[i][1], m[i][2], m[i][3] = cx[i], cy[i], cz[i], gun[i]
    return m


def frame_q(f0, n0, f1, n1):
    def basis(f, n):
        f = f.normalized(); n = (n - f * n.dot(f)).normalized(); return Matrix((f, n, f.cross(n))).transposed()
    return (basis(f1, n1) @ basis(f0, n0).inverted()).to_quaternion()


def barrel_game(bopen):
    """The barrel group's turn about the hinge in weapon space (game cm), as poses.barrel_point."""
    h = Vector(PO.HINGE)
    return Matrix.Translation(h) @ Matrix.Rotation(math.radians(-PO.open_deg(bopen)), 4, "X") @ Matrix.Translation(-h)


def shell_seat(bopen, chamber="ChamberR", back=0.0):
    """A shell's frame in weapon space (game cm): in `chamber` of the gun broken open by bopen, `back` cm out along the bore."""
    return barrel_game(bopen) @ Matrix.Translation(V3(PO.CHAMBER[chamber])) @ Matrix.Translation((0.0, -back, 0.0))


def on_fore(p): return p["lfree"] < ON and p["lshell"] < ON


class Hands:
    """Rest geometry of both hands: wrist, palm point (on the palm's skin), finger direction, palm normal (rig space)."""

    def __init__(self, rig, body, dom):
        self.rig = rig; h = rig.h; rest = [body.matrix_world @ v.co * 100.0 for v in body.data.vertices]
        self.g = {}
        for s in "lr":
            w = h["hand_" + s]; f = (h["middle_01_" + s] - w).normalized()
            side = (h["index_01_" + s] - h["pinky_01_" + s]).normalized()
            n = f.cross(side).normalized()
            thumb = h["thumb_02_" + s] - (w + h["middle_01_" + s]) / 2
            if n.dot(thumb) < 0: n = -n
            mid = w + (h["middle_01_" + s] - w) * 0.55
            pts = [p for p, d in zip(rest, dom) if d == "hand_" + s and ((p - mid) - n * (p - mid).dot(n)).length < 2.0]
            depth = max((p - mid).dot(n) for p in pts) if pts else 1.5
            self.g[s] = (w.copy(), mid + n * depth, f, n)
            if s == "l": self.samples(rest, dom, h, mid, n, depth)

    def samples(self, rest, dom, h, mid, n, depth):
        self.palm_idx = [i for i, (p, d) in enumerate(zip(rest, dom)) if d == "hand_l" and (p - mid).dot(n) > depth - 0.8
                         and ((p - mid) - n * (p - mid).dot(n)).length < 3.2]
        self.pads = {}
        for fn in FINGERS:
            for j in ("01", "02", "03"):
                b = "%s_%s_l" % (fn, j); idx = [i for i, d in enumerate(dom) if d == b]
                c = sum((rest[i] for i in idx), Vector()) / len(idx); top = max((rest[i] - c).dot(n) for i in idx)
                pad = [i for i in idx if (rest[i] - c).dot(n) > 0.45 * top]
                if j == "01":
                    a0, a1 = h["%s_01_l" % fn], h["%s_02_l" % fn]; ax = a1 - a0
                    pad = [i for i in pad if (rest[i] - a0).dot(ax) / ax.length_squared >= 0.4]
                self.pads[(fn, j)] = pad
        self.tips = {fn: [i for i, d in enumerate(dom) if d == fn + "_03_l"] for fn in FINGERS}
        idx = [i for i, d in enumerate(dom) if d in ("thumb_02_l", "thumb_03_l")]
        c = sum((rest[i] for i in idx), Vector()) / len(idx); dirn = ((h["index_01_l"] - h["thumb_02_l"]).normalized() + n).normalized()
        top = max((rest[i] - c).dot(dirn) for i in idx)
        self.thumb_idx = [i for i in idx if (rest[i] - c).dot(dirn) > 0.45 * top]

    def target(self, s, pt, fd, pn):
        w0, p0, f0, n0 = self.g[s]; q = frame_q(f0, n0, fd, pn)
        return pt - q @ (p0 - w0), q

    def palm(self, s, res):
        w0, p0, _, _ = self.g[s]; pos, q = res["hand_" + s]; return pos + q @ (p0 - w0)


# ------------------------------------------------------------------------------------------------------------- pose -> rig
class Poser:
    def __init__(self, rig, hands):
        self.rig = rig; self.hands = hands; r0 = rig.r0
        bl = rig.arm.data.bones
        self.l_grip = bl["hand_r"].matrix_local.inverted() @ bl["Prop_R1"].matrix_local      # Prop_R1 in hand_r's frame at rest
        self.r0_hand = r0["hand_r"].to_quaternion()
        self.shell_rel = None

    def grip_hand(self, wm):
        h = wm @ self.l_grip.inverted()
        return h.to_translation(), (h.to_3x3().to_quaternion() @ self.r0_hand.inverted()).normalized()

    def targets(self, p):
        wm = gun_matrix(p["gun"]); gp = lambda v: V3(PO.gun_point(p["gun"], v)); gd = lambda v: V3(PO.gun_dir(p["gun"], v))
        rw, rq = self.grip_hand(wm)
        rest = max(0.0, 1.0 - p["lfree"] - p["lshell"])
        # the fore-end target goes along with the barrels while the hand holds it; letting go (lfree) it stays where the closed fore-end
        # was (the hand leaves as the barrels fall, it does not follow them round)
        pt, fd, pn = PO.L_FORE; b = p["bopen"] * max(0.0, 1.0 - 5.0 * p["lfree"])
        tg = [(rest, gp(PO.barrel_point(pt, b)), gd(PO.barrel_dir(fd, b)), gd(PO.barrel_dir(pn, b)))]
        tg.append((p["lfree"], V3(p["lfree_pt"]), V3(p["lfree_fd"]), V3(p["lfree_pn"])))
        seat = shell_seat(b, back=p["sback"]); spt, sfd, spn = PO.SHELL_GRIP
        sp = (seat @ V3(spt)).to_tuple(); sf = (seat.to_3x3() @ V3(sfd)).to_tuple(); sn = (seat.to_3x3() @ V3(spn)).to_tuple()
        tg.append((p["lshell"], gp(sp), gd(sf), gd(sn)))
        # palm points blended linearly, the hand's turns by slerp (an average of finger directions and palm normals passed through
        # skewed in-between hands from the belt to the chambers: the wrist deviated 40 deg halfway)
        tg = [v for v in tg if v[0] > 1e-6]
        tw = sum(v[0] for v in tg)
        lp = sum((v[1] * v[0] for v in tg), Vector()) / tw + V3(p["lpath"])     # lpath: the ways around the weapon (poses.PATH_*)
        lq, acc = None, 0.0
        for w, pt_, fd_, pn_ in tg:
            q = self.hands.target("l", pt_, fd_, pn_)[1]
            lq = q if lq is None else lq.slerp(q, w / (acc + w)); acc += w
        w0, p0, _, _ = self.hands.g["l"]; lw = lp - lq @ (p0 - w0)
        return wm, rw, rq, lw, lq, lp

    def params(self, p):
        wm, rw, rq, lw, lq, lp = self.targets(p); self.last_lw = lw
        Pm = {"pos": V3(p["pel"]), "elbow_floor": ELBOW_FLOOR}
        yaw, pitch, roll = p["prot"]; Pm["body"] = R((0, 0, 1), yaw) @ R((1, 0, 0), pitch) @ R((0, 1, 0), roll)
        sy, sp, sr = p["spine"]; Pm["spine"] = [(sp * w, sr * w, sy * w) for w in AR.SPINE_SHARE]
        Pm["neck"] = (p["neck"][1], 0.0, p["neck"][0]); hy, hp, hr = p["head"]; Pm["head"] = (hp, hr, hy)
        for k in ("clav", "hand_chest", "hand_abs", "hand_w", "pole", "roll", "flex", "fingers", "thumb", "ankle", "kpole", "foot_q",
                  "ball_q", "foot_rel", "hand_q"):
            Pm[k] = {}
        for s, sg, wr, qq in (("l", 1.0, lw, lq), ("r", -1.0, rw, rq)):
            Pm["clav"][s] = p["clav_" + s]; Pm["hand_chest"][s] = Vector((0, 0, 0)); Pm.setdefault("palm_n", {})[s] = self.hands.g[s][3]
            # the left elbow turns for the most natural wrist on the weapon (fore-end, shells); away from it (the belt) it stays at its pole
            pw = max(0.0, 1.0 - 2.0 * p["lfree"]) if s == "l" else 0.0
            Pm.setdefault("pole_search", {})[s] = POLE_SEARCH if pw > 1e-4 else 0; Pm.setdefault("pole_w", {})[s] = pw
            if s == "l": Pm.setdefault("neutral_w", {})["l"] = min(1.0, max(p["lrelax"], p["lfree"] ** 0.5));   # away from the gun a relaxed wrist (as SniperAX) Pm.setdefault("elbow_side", {})["l"] = ELBOW_SIDE
            Pm["hand_abs"][s] = Vector((wr.x * sg, wr.y, wr.z)); Pm["hand_w"][s] = 1.0; Pm["hand_q"][s] = qq
            Pm["pole"][s] = V3(p["elb_" + s]); Pm["roll"][s] = 0.0; Pm["flex"][s] = 0.0
            c = p["curl_" + s]; k = p["cshape_" + s]
            Pm["fingers"][s] = dict({fn: (c[i], c[i] * k[2 * i], c[i] * k[2 * i + 1]) for i, fn in enumerate(FINGERS)}, thumb=(0.0, 0.0, 0.0))
            Pm["thumb"][s] = p["thumb_" + s]; Pm.setdefault("fan", {})[s] = p["fan_" + s]
            Pm["ankle"][s] = V3(p["ankle_" + s]); Pm["kpole"][s] = V3(p["knee_" + s])
            fq = euler_q(*p["foot_" + s]); Pm["foot_q"][s] = fq; Pm["ball_q"][s] = fq; Pm["foot_rel"][s] = p["frel_" + s]
        return Pm, wm, rw, lp

    def hand_l(self, res):
        pos, q = res["hand_l"]; return Matrix.Translation(pos) @ (q.to_matrix() @ self.rig.r0["hand_l"]).to_4x4()

    def set_shells(self, p_seat):
        """Prop_L follows her left hand with the grip it has on the seated shell (right chamber) in pose p_seat (the first MagIn): the
        weapon's hand shells hang on Prop_L and land exactly where its chamber shells appear."""
        Pm, _, _, _ = self.params(p_seat); res = self.rig.solve(Pm)
        seat = gun_matrix(p_seat["gun"]) @ MG @ shell_seat(p_seat["bopen"]) @ MG
        self.shell_rel = self.hand_l(res).inverted() @ seat

    def key(self, p, f):
        Pm, wm, rw, lp = self.params(p)
        res = self.rig.solve(Pm)
        Pm["extra"] = {b: (wm.to_translation(), (wm.to_3x3().to_quaternion() @ self.rig.r0[b].to_quaternion().inverted()).normalized())
                       for b in PO.WEAPON_BONES}
        Pm["extra"]["Prop_R_IK"] = (res["hand_l"][0].copy(), Pm["extra"]["Prop_R"][1])
        if self.shell_rel is not None:
            ml = self.hand_l(res) @ self.shell_rel
            Pm["extra"]["Prop_L"] = (ml.to_translation(), (ml.to_3x3().to_quaternion() @ self.rig.r0["Prop_L"].to_quaternion().inverted()).normalized())
        res = self.rig.key(Pm, f)
        return res, wm, rw, lp


# ------------------------------------------------------------------------------------------------------------- the weapon
def import_part(name):
    path = os.path.join(REPO, "build", name + ".fbx")
    if not os.path.exists(path): raise RuntimeError("the weapon model is missing: %s (tools/blender/dragon.py)" % path)
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]; ob = next(o for o in new if o.type == "MESH")
    for o in new:
        if o is not ob: bpy.data.objects.remove(o, do_unlink=True)
    ob.parent = None; bpy.context.view_layer.update(); ob["m0"] = [list(r) for r in ob.matrix_world]
    return ob


class Gun:
    """The receiver, the barrel group and the shells, placed on the rig per frame; BVHs in Blender weapon-local cm (barrels closed)."""
    COLORS = {"Skin": (.86, .87, .88), "Hull": (.55, .05, .03), "Brass": (.8, .6, .25)}

    def __init__(self):
        self.parts = {}
        for key, name in (("body", "PaleDragon"), ("barrels", "PD_Barrels"), ("shR", "PD_Shell"), ("shL", "PD_Shell"),
                          ("hR", "PD_Shell"), ("hL", "PD_Shell")):
            ob = import_part(name)
            for sl in ob.material_slots:
                if sl.material: sl.material.diffuse_color = (*self.COLORS.get(sl.material.name.split(".")[0], (.4, .4, .4)), 1)
            self.parts[key] = ob
        self.bvh = {"body": self.local_bvh("body"), "barrels": self.local_bvh("barrels")}
        self.body_pts = [self.local("body") @ v.co for v in self.parts["body"].data.vertices][::7] + \
                        [self.local("barrels") @ v.co for v in self.parts["barrels"].data.vertices][::7]

    def m0(self, key): return Matrix([list(r) for r in self.parts[key]["m0"]])

    def local(self, key, game=Matrix.Identity(4)):
        """Blender weapon-local cm matrix of a part placed by `game` (weapon space, game cm); the barrels sit at the hinge."""
        base = Matrix.Translation(V3(PO.HINGE)) if key == "barrels" else Matrix.Identity(4)
        return S100 @ B_M @ game @ base @ B_M.inverted() @ self.m0(key)

    def local_bvh(self, key):
        ob = self.parts[key]; m = self.local(key)
        return BVHTree.FromPolygons([m @ v.co for v in ob.data.vertices], [list(p.vertices) for p in ob.data.polygons])

    def place(self, rig, wm, p, shells=None, hand=None):
        """shells: {chamber key: back cm or None (gone)}; hand: Prop_L's armature matrix for the hand shells, or None."""
        aw = rig.arm.matrix_world; b = p["bopen"]
        self.parts["body"].matrix_world = aw @ wm @ self.local("body")
        self.parts["barrels"].matrix_world = aw @ wm @ self.local("barrels", barrel_game(b))
        for key, ch in (("shR", "ChamberR"), ("shL", "ChamberL")):
            back = (shells or {}).get(ch); ob = self.parts[key]; ob.hide_render = back is None or b < 0.05
            if back is not None: ob.matrix_world = aw @ wm @ S100 @ B_M @ shell_seat(b, ch, back) @ B_M.inverted() @ self.m0(key)
        for key, ofs in (("hR", 0.0), ("hL", PO.CHAMBER["ChamberL"][0] - PO.CHAMBER["ChamberR"][0])):
            ob = self.parts[key]; ob.hide_render = hand is None
            if hand is not None: ob.matrix_world = aw @ hand @ S100 @ MG @ B_M @ Matrix.Translation((ofs, 0.0, 0.0)) @ B_M.inverted() @ self.m0(key)

    def to_closed(self, p_local, bopen):
        """A weapon-local (Blender cm) point taken into the closed barrel group's frame."""
        return MG @ barrel_game(bopen).inverted() @ MG @ p_local

    def inside(self, pts_local, names=None, lamp=True, bopen=0.0):
        worst, where = 0.0, ""
        for i, p in enumerate(pts_local):
            tag = (lambda k: k + ("/" + names[i] if names else "") + " at (%.1f, %.1f, %.1f)" % (p.x, -p.y, p.z))
            for k, bvh in self.bvh.items():
                q = self.to_closed(p, bopen) if k == "barrels" else p
                loc, nrm, _, dist = bvh.find_nearest(q)
                if loc is not None and (q - loc).dot(nrm) < 0 and dist > worst and self.parity(bvh, q): worst, where = dist, tag(k)
            g = self.to_closed(p, bopen); g = Vector((g.x, -g.y, g.z)); (x0, x1), (y0, y1), (z0, z1) = LAMP_BOX
            if lamp and x0 < g.x < x1 and y0 < g.y < y1 and z0 < g.z < z1:
                d = min(g.x - x0, x1 - g.x, g.y - y0, y1 - g.y, g.z - z0, z1 - g.z)
                if d > worst: worst, where = d, tag("lamp")
        return worst, where

    def signed(self, p, bopen=0.0):
        """Signed distance (cm) of a weapon-local point to the barrel group (fore-end): negative inside."""
        bvh = self.bvh["barrels"]; q = self.to_closed(p, bopen); loc, nrm, _, dist = bvh.find_nearest(q)
        if loc is None: return 99.0
        return -dist if (q - loc).dot(nrm) < 0 and self.parity(bvh, q) else dist

    @staticmethod
    def parity(bvh, p):
        n = 0; o = p.copy(); d = Vector((0.0013, 0.0021, 1.0)).normalized()
        for _ in range(64):
            loc, _, _, _ = bvh.ray_cast(o, d)
            if loc is None: break
            n += 1; o = loc + d * 1e-4
        return n % 2 == 1


# ------------------------------------------------------------------------------------------------------------- build
def new_action(rig, name):
    act = bpy.data.actions.new(name); rig.arm.animation_data_create(); rig.arm.animation_data.action = act
    return act


def use(rig, act):
    rig.arm.animation_data.action = act
    if act.slots: rig.arm.animation_data.action_slot = act.slots[0]
    sc = bpy.context.scene; r = act.frame_range; sc.frame_start, sc.frame_end = int(r[0]), int(r[1])


def magin_frame(): return int(round(dict(PO.RELOAD_EVENTS)["MagIn"] * PO.FPS))


def build(rig, poser):
    acts, info = {}, {}
    for name, n, kind in PO.CLIPS:
        act = new_action(rig, "A_PD_" + name); rows = []
        poser.shell_rel = None
        if name == "Reload": poser.set_shells(PO.clip(name)[magin_frame()])
        rig.pole_path = {}; costs = []
        for f, p in enumerate(PO.clip(name)):
            rig.pole_costs = {}; poser.key(p, f); costs.append(rig.pole_costs.get("l"))
        path = AR.pole_path(costs, kind == "loop")
        for f, p in enumerate(PO.clip(name)):
            rig.pole_path = {"l": path[f]} if costs[f] is not None else {}
            res, wm, rw, lp = poser.key(p, f)
            rows.append({"wm": wm.copy(), "rw": rw.copy(), "lp": lp.copy(), "lw": poser.last_lw.copy(), "wrist": tuple(rig.wrist.get("l", (0, 0, 0))),
                         "res": {k: (v[0].copy(), v[1].copy()) for k, v in res.items()}})
        acts[name] = act; info[name] = rows
    return acts, info


# ------------------------------------------------------------------------------------------------------------- checks
def groups(dom):
    hand = lambda d, s: d.lower().endswith("_" + s) and d.split("_")[0] in ("hand", "index", "middle", "ring", "pinky", "thumb")
    out = {"lhand": [i for i, d in enumerate(dom) if hand(d, "l")], "rhand": [i for i, d in enumerate(dom) if hand(d, "r")]}
    out["head"] = [i for i, d in enumerate(dom) if d in ("head", "neck_01", "Eye_L", "Eye_R", "Mouth")]
    out["trunk"] = [i for i, d in enumerate(dom) if d in ("spine_02", "spine_03", "Breast_L", "Breast_R", "clavicle_l", "clavicle_r", "upperarm_r",
                                                         "upperarm_twist_01_r")]
    out["dom"] = dom
    trunk = set(("spine_01", "spine_02", "spine_03", "Breast_L", "Breast_R", "pelvis", "Morph_Waist"))
    out["larm"] = [i for i, d in enumerate(dom) if d in ("lowerarm_l", "lowerarm_twist_01_l", "hand_l")]
    out["luarm"] = [i for i, d in enumerate(dom) if d in ("upperarm_l", "upperarm_twist_01_l")]
    out["trunk_faces"] = [list(f) for f in FACES if all(dom[v] in trunk for v in f)]
    return out


def finger_shape(hands, pts, inv, pbones, bopen):
    to = lambda v: MG @ barrel_game(bopen).inverted() @ MG @ (inv @ v)      # into the closed barrel frame, Blender local
    tips = {fn: max(to(pts[i]).z for i in hands.tips[fn]) for fn in FINGERS}
    dirs = []
    for fn in FINGERS:
        a, b = to(pbones[fn + "_01_l"].head), to(pbones[fn + "_02_l"].head)
        dirs.append((b - a).normalized())
    spread = max(math.degrees(d1.angle(d2)) for i, d1 in enumerate(dirs) for d2 in dirs[i + 1:])
    m = sum(dirs, Vector()).normalized()
    slant = math.degrees(math.atan2(-m.y, max(abs(m.z), abs(m.x), 1e-6)))
    return tips, spread, slant


def contact(hands, gun, pts, inv, bopen, pbones=None):
    sd = lambda i: gun.signed(inv @ pts[i], bopen)
    palm = [sd(i) for i in hands.palm_idx]
    m = {"palm_min": min(abs(d) for d in palm), "palm_in": max(0.0, -min(palm)),
         "palm_patch": sum(1 for d in palm if -SKIN_IN <= d <= PALM_PATCH) / float(len(palm))}
    fail = []
    near = [d for d in palm if d >= -SKIN_IN]
    if not near or min(near) > PALM_NEAR: fail.append("palm %s off the weapon" % ("inside" if not near else "%.2f cm" % min(near)))
    if m["palm_in"] > SKIN_IN: fail.append("palm %.2f cm inside" % m["palm_in"])
    if m["palm_patch"] < PALM_SHARE: fail.append("palm patch %.0f%% within %.1f cm" % (100 * m["palm_patch"], PALM_PATCH))
    worst_pad = 0.0
    for (fn, j), idx in hands.pads.items():
        d = [sd(i) for i in idx]; deep = max(0.0, -min(d))
        gap = min((x for x in d if x >= -SKIN_IN), default=None)
        if gap is None or gap > PAD_NEAR: fail.append("%s %s pad %s off the weapon" % (fn, j, "inside" if gap is None else "%.2f cm" % gap))
        if deep > PAD_IN: fail.append("%s %s pad %.2f cm inside" % (fn, j, deep))
        worst_pad = max(worst_pad, gap if gap is not None else 9.9, deep)
    d = [sd(i) for i in hands.thumb_idx]; gap = min((x for x in d if x >= -SKIN_IN), default=None)
    tx = sum((MG @ barrel_game(bopen).inverted() @ MG @ (inv @ pts[i])).x for i in hands.thumb_idx) / len(hands.thumb_idx)
    if gap is None or gap > PAD_NEAR: fail.append("thumb pad %s off the weapon" % ("inside" if gap is None else "%.2f cm" % gap))
    if max(0.0, -min(d)) > SKIN_IN: fail.append("thumb %.2f cm inside" % -min(d))
    if tx < -1.0: fail.append("thumb on the right side (x %.1f)" % tx)
    m["pad_worst"] = worst_pad; m["thumb_gap"] = gap if gap is not None else -1.0
    if pbones is not None:
        tips, spread, slant = finger_shape(hands, pts, inv, pbones, bopen)
        m["tip_z"] = max(tips.values()); m["spread"] = spread; m["slant"] = slant
        for fn, z in tips.items():
            if z > TIP_Z_MAX: fail.append("%s tip at z %.1f (above the barrels' centre line: %.1f)" % (fn, z, TIP_Z_MAX))
        if spread > SPREAD_MAX: fail.append("fingers fan out %.0f deg (limit %.0f)" % (spread, SPREAD_MAX))
        if abs(slant) > SLANT_MAX: fail.append("fingers slant %.0f deg (limit %.0f)" % (slant, SLANT_MAX))
    return m, fail


def arm_in_trunk(pts, grp, shoulder):
    bvh = BVHTree.FromPolygons(pts, grp["trunk_faces"])
    inside = front = 0.0
    for i in grp["larm"] + [i for i in grp["luarm"] if (pts[i] - shoulder).length > ARM_FROM]:
        loc, nrm, _, dist = bvh.find_nearest(pts[i])
        if loc is None: continue
        s = (pts[i] - loc).dot(nrm)
        if s < 0: inside = max(inside, dist)
        if nrm.y < -0.5:
            v = ARM_FRONT - (s if s > 0 else -dist)
            if v > front: front, wi = v, (i, loc)
    if os.environ.get("PD_ARM_DEBUG") and front > 0:
        i, loc = wi; print("PDARM worst", grp["dom"][i], round((pts[i] - shoulder).length, 1), tuple(round(x, 1) for x in pts[i]), "face", tuple(round(x, 1) for x in loc), grp["dom"][min(range(len(pts)), key=lambda k: (pts[k] - loc).length)])
    return inside, front


def checks(rig, body, acts, info, poser, gun, grp):
    bad, res = [], {}
    for name, n, kind in PO.CLIPS:
        use(rig, acts[name]); rows = info[name]; clip = PO.clip(name)
        out = {"wrist": 0.0, "palm": 0.0, "inside_l": 0.0, "inside_r": 0.0}
        step = 1
        frames = sorted(set(range(0, n, step)) | {n - 1})
        for f in frames:
            p, row = clip[f], rows[f]; r = row["res"]; b = p["bopen"]
            d = (r["hand_r"][0] - row["rw"]).length; out["wrist"] = max(out["wrist"], d)
            if d > WRIST_TOL: bad.append("%s %d: right wrist %.1f cm off the grip" % (name, f, d))
            fl, dv, tw = row["wrist"]
            for k, v, lim in (("flex", fl, FLEX_MAX), ("dev", dv, DEV_MAX_RELOAD if name == "Reload" else DEV_MAX)):
                out[k] = max(out.get(k, 0.0), abs(v))
                if abs(v) > lim: bad.append("%s %d: left wrist %s %.0f deg (limit %.0f)" % (name, f, k, v, lim))
            if not TWIST_RANGE[0] <= tw <= TWIST_RANGE[1]: bad.append("%s %d: left forearm twist %.0f deg (range %.0f..%.0f)" % ((name, f, tw) + TWIST_RANGE))
            bpy.context.scene.frame_set(f); pts = AR.skin(body); inv = row["wm"].inverted()
            if on_fore(p):
                d = (poser.hands.palm("l", r) - row["lp"]).length; out["palm"] = max(out["palm"], d)
                if d > 0.5: bad.append("%s %d: left palm %.1f cm off its place (out of reach)" % (name, f, d))
                m, fail = contact(poser.hands, gun, pts, inv, b, rig.arm.pose.bones)
                c = p["curl_l"]
                if any(y < x - 1e-6 for x, y in zip(c, c[1:])) or c[3] > c[0] + CURL_STEP_MAX:
                    fail.append("finger curls %s not graded index -> pinky" % (tuple(round(x) for x in c),))
                for k, v in m.items(): out[k] = max(out.get(k, -9.0), v) if k != "palm_patch" else min(out.get(k, 9.0), v)
                bad += ["%s %d: left hand: %s" % (name, f, x) for x in fail]
            # every frame, also on the ways between fore-end, belt and chambers (pd-test-5: hand through the barrels)
            depth, where = gun.inside([inv @ pts[i] for i in grp["lhand"]], [grp["dom"][i] for i in grp["lhand"]], bopen=b)
            out["inside_l"] = max(out["inside_l"], depth)
            if depth > INSIDE_TOL: bad.append("%s %d: left hand %.2f cm inside %s" % (name, f, depth, where))
            depth, where = gun.inside([inv @ pts[i] for i in grp["rhand"]], lamp=False, bopen=b); out["inside_r"] = max(out["inside_r"], depth)
            if name == "Reload":
                sh, el = r["upperarm_l"][0], r["lowerarm_l"][0]
                up_, back_ = el.z - sh.z, el.y - sh.y
                out["elbow_up"] = max(out.get("elbow_up", -99.0), up_); out["elbow_back"] = max(out.get("elbow_back", -99.0), back_)
                if up_ > ELBOW_UP: bad.append("%s %d: left elbow %.1f cm over the shoulder" % (name, f, up_))
                if back_ > ELBOW_BACK: bad.append("%s %d: left elbow %.1f cm behind the shoulder" % (name, f, back_))
                d, fr = arm_in_trunk(pts, grp, sh)
                out["arm_in"] = max(out.get("arm_in", 0.0), d); out["arm_front"] = max(out.get("arm_front", 0.0), fr)
                if d > ARM_IN: bad.append("%s %d: left arm %.1f cm inside her trunk" % (name, f, d))
                if fr > ARM_FRONT - ARM_FRONT_RELOAD: bad.append("%s %d: left arm %.1f cm too close in front of her (needs %.1f)" % (name, f, fr - ARM_FRONT + ARM_FRONT_RELOAD, ARM_FRONT_RELOAD))
            for g in ("head", "trunk"):
                idx = [i for i in grp[g] if g != "trunk" or not grp["dom"][i].startswith("upperarm_")]
                depth, where = gun.inside([inv @ pts[i] for i in idx], [grp["dom"][i] for i in idx], lamp=False, bopen=b)
                out["in_" + g] = max(out.get("in_" + g, 0.0), depth)
                if depth > BODY_TOL[g]: bad.append("%s %d: weapon %.2f cm into her %s (%s)" % (name, f, depth, g, where))
            idx = [i for i in grp["trunk"] if grp["dom"][i].startswith("upperarm_")]
            depth, where = gun.inside([inv @ pts[i] for i in idx], [grp["dom"][i] for i in idx], lamp=False, bopen=b)
            out["in_upperarm_r"] = max(out.get("in_upperarm_r", 0.0), depth)
            if depth > ARM_UPPER_R_TOL: bad.append("%s %d: weapon %.2f cm into her right upper arm (%s)" % (name, f, depth, where))
        for f in range(1, n):
            for sd in "lr":
                a, b2 = rows[f - 1]["res"], rows[f]["res"]
                def swing(r):
                    sh, el, wr = r["upperarm_" + sd][0], r["lowerarm_" + sd][0], r["hand_" + sd][0]
                    ax = (wr - sh).normalized(); v = (el - sh) - ax * (el - sh).dot(ax); return ax, v.normalized()
                (ax, va), (_, vb) = swing(a), swing(b2)
                d = math.degrees(math.atan2(va.cross(vb).dot(ax), va.dot(vb)))
                out["elb_step_" + sd] = max(out.get("elb_step_" + sd, 0.0), abs(d))
                if abs(d) > (ELBOW_STEP_RELOAD if name == "Reload" else ELBOW_STEP): bad.append("%s %d: %s elbow swings %.0f deg in one frame" % (name, f, sd, d))
        res[name] = out
        print("PDANIMS CHECK %-10s %s" % (name, " ".join("%s=%.2f" % kv for kv in sorted(out.items()))))
        print("PDANIMS WRIST %-10s flex %.0f..%.0f dev %.0f..%.0f twist %.0f..%.0f" % ((name,) + tuple(
            x for k in range(3) for x in (min(rows[f]["wrist"][k] for f in frames), max(rows[f]["wrist"][k] for f in frames)))))
    for b in bad[:600]: print("PDANIMS BAD " + b)
    if bad and not DRAFT: raise RuntimeError("%d pose checks failed, first: %s" % (len(bad), bad[0]))
    return res, bad


# ------------------------------------------------------------------------------------------------------------- sheets
def sheet(files, cols, path):
    import numpy as np
    tiles = []
    for f in files:
        im = bpy.data.images.load(f); w, h = im.size
        a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); tiles.append(a.reshape(h, w, 4)[::-1]); bpy.data.images.remove(im)
    h, w = tiles[0].shape[:2]; rows = (len(tiles) + cols - 1) // cols
    out = np.ones((rows * h + (rows - 1) * 6, cols * w + (cols - 1) * 6, 4), np.float32)
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols); out[r * (h + 6):r * (h + 6) + h, c * (w + 6):c * (w + 6) + w] = t
    im = bpy.data.images.new("sheet", out.shape[1], out.shape[0], alpha=True)
    im.pixels.foreach_set(out[::-1].ravel()); im.filepath_raw = path; im.file_format = "PNG"; im.save()
    bpy.data.images.remove(im)


class Studio:
    def __init__(self, body, out, size=400):
        sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"
        sc.display.shading.color_type = "MATERIAL"; sc.display.shading.show_cavity = True; sc.display.shading.show_shadows = True
        sc.render.resolution_x, sc.render.resolution_y = size, size
        sc.world = bpy.data.worlds.new("w"); sc.world.color = (0.55, 0.6, 0.66)
        clay = bpy.data.materials.new("clay"); clay.diffuse_color = (0.8, 0.62, 0.52, 1); body.data.materials.clear(); body.data.materials.append(clay)
        gm = bpy.data.materials.new("ground"); gm.diffuse_color = (0.42, 0.42, 0.4, 1)
        bpy.ops.mesh.primitive_plane_add(size=8.0); self.ground = bpy.context.active_object; self.ground.data.materials.append(gm)
        self.cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(self.cam); sc.camera = self.cam
        self.views = os.path.join(out, "views"); os.makedirs(self.views, exist_ok=True)

    def shot(self, tag, tgt, az, el=12.0, dist=2.6, lens=40, clip=None):
        sc = bpy.context.scene; t = Vector(tgt); a, e = math.radians(az), math.radians(el)
        self.cam.location = t + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
        self.cam.rotation_euler = (t - self.cam.location).to_track_quat("-Z", "Y").to_euler(); self.cam.data.lens = lens
        self.cam.data.clip_start = clip if clip else 0.01
        f = os.path.join(self.views, tag + ".png"); sc.render.filepath = f; bpy.ops.render.render(write_still=True)
        return f


def reload_shells(f):
    """What the weapon shows in the reload at frame f (both chambers spent and full, as an empty gun): the chamber shells' `back`
    (None = gone) and whether the hand holds shells, from poses.EJECT / RELOAD_EVENTS (as PD Reload Tick)."""
    t = f / float(PO.FPS); ev = [e for e in PO.RELOAD_EVENTS]; t_new = dict(ev)["NewMag"]; t_in = [tt for e, tt in ev if e == "MagIn"][0]
    a, b = PO.EJECT
    if t < a: back = 0.0
    elif t < b: back = PO.SHELL_OUT * (t - a) / (b - a)
    else: back = None
    if t >= t_in: back = 0.0
    return {"ChamberR": back, "ChamberL": back}, (t_new <= t < t_in)


def show(rig, gun, name, f, info):
    bpy.context.scene.frame_set(f); p = PO.clip(name)[f]; wm = info[name][f]["wm"]
    shells, hand = reload_shells(f) if name == "Reload" else ({}, False)
    gun.place(rig, wm, p, shells, rig.arm.pose.bones["Prop_L"].matrix.copy() if hand else None)
    return wm


def wpt(rig, wm, game_pt):
    return rig.arm.matrix_world @ (wm @ Vector((game_pt[0], -game_pt[1], game_pt[2])))


def sheets(rig, body, acts, info, gun, out):
    st = Studio(body, out); made = []
    want = lambda g: ONLY is None or g in ONLY
    six = ((0, 10), (45, 12), (90, 10), (180, 10), (-90, 10), (-45, 30))
    if want("holds"):
        for name in PO.HOLDS:
            use(rig, acts[name]); wm = show(rig, gun, name, 0, info)
            files = [st.shot("%s_%03d" % (name, az % 360), (0, 0, 1.0 if name != "HoldCrouch" else 0.7), az, el, 2.8) for az, el in six]
            lh = rig.arm.matrix_world @ info[name][0]["lp"]; rh = rig.arm.matrix_world @ info[name][0]["res"]["hand_r"][0]
            files += [st.shot("%s_lh_%d" % (name, az), lh, az, el, 0.45, 50) for az, el in ((60, -25), (-60, -30), (100, 20))]
            files += [st.shot("%s_rh_%d" % (name, az), rh, az, el, 0.45, 50) for az, el in ((-90, 5), (-30, 20), (100, 10))]
            made.append(os.path.join(out, name + ".png")); sheet(files, 6, made[-1])
    if want("fire"):
        use(rig, acts["Fire"]); files = []
        for az, el in ((-90, 6), (-35, 15)):
            for f in (0, 2, 4, 6, 9, 12):
                show(rig, gun, "Fire", f, info); files.append(st.shot("Fire_%02d_%d" % (f, az), (0, -0.1, 1.2), az, el, 1.6, 45))
        made.append(os.path.join(out, "Fire.png")); sheet(files, 6, made[-1])
    if want("reload"):
        use(rig, acts["Reload"]); T = PO.T
        frs = [int(round(t * PO.FPS)) for t in (T["low"], T["opened"], 0.7, T["pouch"], T["over"], T["seated"], T["swing"], T["closed"], T["fore"])]
        if os.environ.get("PD_RELOAD_FRAMES"): frs = [int(x) for x in os.environ["PD_RELOAD_FRAMES"].split(",")]
        files = []
        for az, el, d in ((-40, 12, 1.3), (60, 25, 1.2), (150, 25, 1.3), (0, 30, 2.6)):
            for f in frs:
                wm = show(rig, gun, "Reload", f, info)
                tgt = wpt(rig, wm, (0.0, 8.0, 3.0)) if d < 2 else (0, 0, 1.0)
                files.append(st.shot("Reload_%02d_%d" % (f, az), tgt, az, el, d, 50 if d < 2 else 40))
        made.append(os.path.join(out, "Reload.png")); sheet(files, len(frs), made[-1])
    if want("hands"): made += hand_closeups(rig, gun, acts, info, st, out)
    if want("compare"): made += compare(rig, gun, acts, info, st, out)
    print("PDANIMS SHEETS " + " ".join(made))


def hand_closeups(rig, gun, acts, info, st, out):
    """The left hand close, from the weapon's left, right, below and front (a section 2 mm in front of the camera's focus from the front)."""
    made = []; st.ground.hide_render = True; sc = bpy.context.scene
    for name, n, kind in PO.CLIPS:
        if name == "Fire": continue
        frs = (0,) if kind == "hold" else (0, int(round(PO.T["opened"] * PO.FPS)), int(round(PO.T["seated"] * PO.FPS)), int(round(PO.T["fore"] * PO.FPS)) + 2)
        use(rig, acts[name]); files = []
        for f in frs:
            wm = show(rig, gun, name, f, info); aw = rig.arm.matrix_world; p = PO.clip(name)[f]
            lp = aw @ info[name][f]["lp"] if on_fore(p) else aw @ rig.arm.pose.bones["hand_l"].head
            rot = aw.to_3x3() @ wm.to_3x3() @ (MG @ barrel_game(p["bopen"]) @ MG).to_3x3()
            ax = lambda v: (rot @ Vector(v)).normalized()
            up = ax((0, 0, 1))
            for tag, d, upv in (("left", ax((1, 0, 0)), up), ("right", ax((-1, 0, 0)), up), ("below", ax((0, 0, -1)), ax((0, -1, 0))),
                                ("front", ax((0, -1, 0)), up)):
                dist = 0.32; st.cam.location = lp + d * dist
                m = (-d).to_track_quat("-Z", "Y"); st.cam.rotation_euler = m.to_euler()
                cm = st.cam.rotation_euler.to_matrix(); y = cm.col[1]; wv = (upv - d * upv.dot(d)).normalized()
                ang = math.atan2(cm.col[0].dot(wv), y.dot(wv)); st.cam.rotation_euler = (m @ Quaternion((0, 0, 1), -ang)).to_euler()
                st.cam.data.lens = 70; st.cam.data.clip_start = dist - 0.002 if tag == "front" else (dist - 0.08 if tag == "below" else 0.01)
                fp = os.path.join(st.views, "hand_%s_%02d_%s.png" % (name, f, tag)); sc.render.filepath = fp
                bpy.ops.render.render(write_still=True); files.append(fp)
        st.cam.data.clip_start = 0.01
        made.append(os.path.join(out, "hand_%s.png" % name)); sheet(files, 4, made[-1])
    st.ground.hide_render = False
    return made


GAME_REF = {"HoldIdle": "Female_Shotgun_UnEquip", "HoldAim": "Female_Shotgun_Aim", "HoldCrouch": "Female_Crouch_Shotgun", "HoldWall": "Female_Shotgun_Wall"}


def compare(rig, gun, acts, info, st, out):
    """Own hold poses (row 1) next to the game's (row 2, frame 0, our weapon on its Prop_R1): a local picture only."""
    psa = os.path.join(extracted(), "anim", "psa", "Project", "Character", "Jodi", "Animations")
    if not all(os.path.exists(os.path.join(psa, a + ".psa")) for a in GAME_REF.values()):
        print("PDANIMS compare skipped: run AltUI scripts/anim_extract.sh with ANIMS=\"%s\"" % " ".join(GAME_REF.values())); return []
    files = {k: [] for k in ("own", "game")}; views = ((0, 8), (-90, 8), (-40, 20))
    for name in PO.HOLDS:
        use(rig, acts[name]); show(rig, gun, name, 0, info)
        files["own"] += [st.shot("cmp_own_%s_%d" % (name, az), (0, 0, 1.0 if name != "HoldCrouch" else 0.75), az, el, 2.8) for az, el in views]
    keep = rig.arm.animation_data.action
    for name in PO.HOLDS:
        a = GAME_REF[name]; animlib.apply_psa(rig.arm, os.path.join(psa, a + ".psa"), os.path.join(psa, a + ".config"), action_name="ref_" + a)
        bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
        wm = rig.arm.pose.bones["Prop_R1"].matrix.copy(); gun.place(rig, wm, PO.BASE)
        files["game"] += [st.shot("cmp_game_%s_%d" % (name, az), (0, 0, 1.0 if name != "HoldCrouch" else 0.75), az, el, 2.8) for az, el in views]
    rig.arm.animation_data.action = keep
    bpy.context.scene.render.fps, bpy.context.scene.render.fps_base = PO.FPS, 1.0
    path = os.path.join(out, "compare_game.png"); sheet(files["own"] + files["game"], 12, path)
    return [path]


# ------------------------------------------------------------------------------------------------------------- export
def verify_fbx(path, reference):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before]
    src = next(o for o in new if o.type == "ARMATURE"); sc = bpy.context.scene; worst = 0.0; rng = src.animation_data.action.frame_range
    curves = [c for c in src.animation_data.action.layers[0].strips[0].channelbags[0].fcurves if not c.data_path.startswith("pose.bones")]
    moved = max((abs(c.evaluate(f) - c.evaluate(0)) for c in curves for f in range(int(rng[1]) + 1)), default=0.0)
    for f, row in reference:
        sc.frame_set(f + int(rng[0])); bpy.context.view_layer.update()
        for b, p in row.items():
            q = src.matrix_world @ src.pose.bones[b].head * 100.0 if src.matrix_world.to_scale().x < 0.5 else src.matrix_world @ src.pose.bones[b].head
            worst = max(worst, (q - p).length)
    frames = int(rng[1] - rng[0]) + 1
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
    return worst, moved, frames


def main():
    out = ARGS[0]; os.makedirs(out, exist_ok=True)
    shots = ARGS[ARGS.index("--sheets") + 1] if "--sheets" in ARGS else None
    fbx = os.path.join(extracted(), "kit", "female.fbx")
    if not os.path.exists(fbx): raise RuntimeError("the kit's rig is missing: %s (AltUI's kit export)" % fbx)
    arm, body = animlib.load_jodi(fbx)
    rig = AR.Rig(arm, animlib); dom = AR.dominant(body)
    hands = Hands(rig, body, dom); poser = Poser(rig, hands)
    global FACES; FACES = [tuple(p.vertices) for p in body.data.polygons]
    acts, info = build(rig, poser)
    gun = Gun()
    sc = bpy.context.scene; sc.render.fps, sc.render.fps_base = PO.FPS, 1.0
    res, bad = checks(rig, body, acts, info, poser, gun, groups(dom))
    if shots: os.makedirs(shots, exist_ok=True); sheets(rig, body, acts, info, gun, shots)
    refs = {}
    for name, n, _ in PO.CLIPS:
        use(rig, acts[name]); refs[name] = []
        for f in sorted({0, n // 3, n // 2, (2 * n) // 3, n - 1}):
            sc.frame_set(f); refs[name].append((f, {b: arm.pose.bones[b].matrix.to_translation() for b in REF_BONES}))
    for o in list(bpy.data.objects):
        if o.type == "MESH": bpy.data.objects.remove(o, do_unlink=True)
    trip = {}
    for name, n, _ in PO.CLIPS:
        act = acts[name]; use(rig, act); sc.frame_start, sc.frame_end = 0, n - 1
        sc.render.fps, sc.render.fps_base = PO.FPS, 1.0
        path = os.path.join(out, act.name + ".fbx"); animlib.export_fbx(arm, path)
        if sc.render.fps != PO.FPS: raise RuntimeError("%s exported at %g fps" % (name, sc.render.fps))
        use(rig, act)
        worst, moved, frames = verify_fbx(path, refs[name]); trip[name] = (worst, moved, frames)
        print("PDANIMS TRIP %-10s joints %.4f cm, root %.6f, frames %d" % (name, worst, moved, frames))
        if worst > 0.5 or moved > 1e-3 or frames != n:
            raise RuntimeError("%s FBX round trip: joints off by %.2f cm, root moved %.4f, %d frames (want %d)" % (name, worst, moved, frames, n))
    with open(os.path.join(out, "anims_check.json"), "w") as fh:
        json.dump({"checks": res, "bad": bad, "trip": trip}, fh, indent=1)
    print("PDANIMS OK clips=%d" % len(trip))


if __name__ == "__main__":
    main()
