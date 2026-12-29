"""Blender: the two-bone solver of Jodi's kit rig, posed by numbers. Copied on 2026-12-27 from SniperAX's tools/blender/ax_rig.py (unchanged
but this note; "SniperAX:" marks what SniperAX added); that file was copied from DeadSk8's tools/blender/ds_rig.py (itself from
an earlier vehicle mod's eh_pilot.py) on 2026-12-25; this repo depends on no other mod's repo at run time. Changes against DeadSk8's file: a hand may
be given an absolute rotation (P["hand_q"][s], a delta rotation in armature space; the forearm's twist bone then takes half of the hand's
twist about the forearm), a finger curl may be given per finger (P["fingers"][s] as {finger: (c1, c2, c3)}), and extra bones may be
keyed with their location (P["extra"]: {bone: (position, delta rotation)}, used for Prop_R / Prop_R_IK, the weapon's bone and the left
hand's IK target). feet() (DeadSk8's shoe logic) stays unused here.

Rig facts (armature space, cm): she faces -Y, +X is her left, +Z up; bones have their UE axes, mirrored on the right; the elbow and
knee hinge is -localZ on both sides. Pose = delta rotation in armature space on top of the rest: a child's head
p = p_parent + Q_parent (r - r_parent). Values "own side" have x towards her own side (mirrored for the right)."""
import math
import bpy
from mathutils import Matrix, Quaternion, Vector

FINGERS = ("index", "middle", "ring", "pinky", "thumb")
SPINE = ("spine_01", "spine_02", "spine_03")
SPINE_SHARE = (0.3, 0.35, 0.35)          # how a trunk turn is shared over the three spine bones
NEUTRAL_TWIST = -45.0                    # SniperAX: the forearm's neutral twist against the kit's rest (A pose: ~45 deg pronated)
POLE_GRID = list(range(-175, 181, 5))    # SniperAX: the elbow turns searched (deg about the shoulder-wrist line, the whole circle)


def pole_jump(d):
    """SniperAX: cost of the elbow turning d deg from one frame to the next: a little per deg, steep beyond 12."""
    d = abs(d); return 0.3 * d + 0.4 * max(0.0, d - 6.0) ** 2


def pole_path(frames, loop=False):
    """SniperAX: the steadiest cheap path through the frames' (costs over POLE_GRID, weight) (None: no search, the pole as given) by
    Viterbi; the step between two frames is the turn actually made (answer x weight; round the circle when both weigh 1). A once-clip
    starts and ends on the frame's own cheapest answer, as the poses it joins (holds, lying); a loop is solved three times over and
    the middle taken, so its end meets its start. -> deg per frame."""
    n = len(frames); k = len(POLE_GRID)
    frames = [(None, 0.0) if fr is None else fr for fr in frames]
    if not loop:
        def pin(fr):
            c, w = fr
            if c is None: return fr
            m = min(range(k), key=c.__getitem__); return ([x if i == m else 1e6 for i, x in enumerate(c)], w)
        frames = [pin(frames[0])] + frames[1:-1] + [pin(frames[-1])]
    seq = frames * 3 if loop else frames
    def jumps(w0, w1):
        if w0 >= 1.0 and w1 >= 1.0:
            return [[pole_jump((POLE_GRID[i] - POLE_GRID[j] + 180) % 360 - 180) for j in range(k)] for i in range(k)]
        return [[pole_jump(POLE_GRID[i] * w1 - POLE_GRID[j] * w0) for j in range(k)] for i in range(k)]
    cache = {}
    c0 = seq[0][0] or [0.0] * k; tot = list(c0); back = []
    for (cp, wp), (c, w) in zip(seq, seq[1:]):
        key = (round(wp, 3), round(w, 3))
        if key not in cache: cache[key] = jumps(wp, w)
        jm = cache[key]; c = c or [0.0] * k; nt, bk = [], []
        for i in range(k):
            row = jm[i]; j = min(range(k), key=lambda j: tot[j] + row[j]); bk.append(j); nt.append(tot[j] + row[j] + c[i])
        tot = nt; back.append(bk)
    i = min(range(k), key=tot.__getitem__); path = [i]
    for bk in reversed(back): i = bk[i]; path.append(i)
    path = [POLE_GRID[i] for i in reversed(path)]
    return path[n:2 * n] if loop else path
TWIST_SHARE = (0.25, 0.65)               # SniperAX: an absolute hand's forearm twist on lowerarm (elbow end) and lowerarm_twist_01 (middle)


def R(axis, deg): return Quaternion(Vector(axis).normalized(), math.radians(deg))
def E(rx=0.0, ry=0.0, rz=0.0): return R((1, 0, 0), rx) @ R((0, 1, 0), ry) @ R((0, 0, 1), rz)
def mirror(v, s): return Vector((v[0] * s, v[1], v[2]))


class Rig:
    def __init__(self, arm, animlib):
        self.arm = arm; self.pbs = arm.pose.bones; self.r0 = {}; self.h = {}; self.pole_costs = {}; self.pole_path = {}
        for b in arm.data.bones: self.r0[b.name] = b.matrix_local.to_3x3(); self.h[b.name] = b.head_local.copy()
        for pb in self.pbs: pb.rotation_mode = "QUATERNION"
        self.rest_local = {pb.name: animlib.local_rest(pb.bone) for pb in self.pbs}
        self.parent = {pb.name: (pb.parent.name if pb.parent else None) for pb in self.pbs}
        self.len = {}; self.frame0 = {}
        for s in "lr":
            for up, lo, end, kind in (("upperarm_", "lowerarm_", "hand_", "arm"), ("thigh_", "calf_", "foot_", "leg")):
                u, l, e = up + s, lo + s, end + s
                a0, a1 = (self.h[l] - self.h[u]).normalized(), (self.h[e] - self.h[l]).normalized()
                self.len[kind + s] = ((self.h[l] - self.h[u]).length, (self.h[e] - self.h[l]).length)
                self.frame0[u] = self.frame(a0, -self.r0[u].col[2]); self.frame0[l] = self.frame(a1, -self.r0[l].col[2])

    @staticmethod
    def frame(a, h):
        a = a.normalized(); h = (h - a * h.dot(a)).normalized()
        return Matrix((a, h, a.cross(h))).transposed()

    def child(self, res, name, parent, q):
        res[name] = (res[parent][0] + res[parent][1] @ (self.h[name] - self.h[parent]), q)

    def limb(self, res, up, lo, parent, target, pole, lens, straight=176.0):
        """Two-bone IK: the joint bends towards pole in the plane through root and target; returns (Q upper, Q lower)."""
        self.child(res, up, parent, Quaternion()); root = res[up][0]; l1, l2 = lens
        reach = math.sqrt(l1 * l1 + l2 * l2 - 2 * l1 * l2 * math.cos(math.radians(straight)))
        d = target - root; dist = max(min(d.length, reach), abs(l1 - l2) + 1.0); dn = d.normalized()
        bend = (pole - dn * pole.dot(dn)).normalized()
        a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist); hg = math.sqrt(max(l1 * l1 - a * a, 0.0))
        joint = root + dn * a + bend * hg; end = root + dn * dist; hinge = bend.cross(dn).normalized()
        qu = (self.frame(joint - root, hinge) @ self.frame0[up].inverted()).to_quaternion()
        ql = (self.frame(end - joint, hinge) @ self.frame0[lo].inverted()).to_quaternion()
        res[up] = (root, qu); res[lo] = (joint, ql)
        return qu, ql

    @staticmethod
    def twist_part(q_rel, axis):
        p = Vector(q_rel[1:]); proj = axis * p.dot(axis); ang = 2.0 * math.atan2(proj.dot(axis), q_rel.w)
        return math.degrees(math.atan2(math.sin(ang), math.cos(ang)))

    wrist = {}

    def wrist_angles(self, ql, hq, al, n0):
        """(flexion/extension, radial/ulnar deviation, twist) in degrees of the hand against its forearm, from the rest relation: the
        relative delta rotation split into a twist about the forearm (rest axis al) and a swing, whose rotation vector gives flexion
        about the hand's side axis and deviation about its palm normal (rest n0)."""
        rel = ql.inverted() @ hq
        tw = self.twist_part(rel, al)
        swing = rel @ Quaternion(al, math.radians(tw)).inverted()
        if swing.w < 0: swing = -swing
        ang = 2.0 * math.atan2(Vector(swing[1:]).length, swing.w); ax = Vector(swing[1:]).normalized() if ang > 1e-9 else Vector((0, 0, 0))
        v = ax * math.degrees(ang); n = (n0 - al * n0.dot(al)).normalized(); side = al.cross(n).normalized()
        return v.dot(side), v.dot(n), tw

    def solve(self, P):
        """Pose parameters -> armature-space (position, delta rotation) of every driven bone.
        P: pos (pelvis head), body (pelvis rotation), spine (3 eulers), neck, head (eulers, chained);
        per side s: clav (elevation, protraction), hand_chest (offset from the shoulder in the chest's frame, own side), hand_abs (mesh
        space, own side), hand_w (0 chest .. 1 mesh space), pole (elbow pole in the chest's frame, own side), roll, flex, fingers;
        ankle (mesh space, own side), kpole (knee pole in the pelvis' frame, own side), foot_q / ball_q (delta rotations in mesh space),
        foot_rel (0 .. 1: the foot turns with its calf from its rest angle, foot_q then a turn on top in the calf's frame)."""
        res = {"pelvis": (Vector(P["pos"]), P["body"])}; q = P["body"]; prev = "pelvis"
        for name, e in zip(SPINE + ("neck_01", "head"), list(P["spine"]) + [P["neck"], P["head"]]):
            q = q @ E(*e); self.child(res, name, prev, q); prev = name
        chest = res["spine_03"][1]; pelvis_q = P["body"]
        for s, sg in (("l", 1.0), ("r", -1.0)):
            elev, prot = P["clav"][s]
            self.child(res, "clavicle_" + s, "spine_03", chest @ R((0, 0, 1), -sg * prot) @ R((0, 1, 0), -sg * elev))
            sh = res["clavicle_" + s][0] + res["clavicle_" + s][1] @ (self.h["upperarm_" + s] - self.h["clavicle_" + s])
            t_chest = sh + chest @ mirror(P["hand_chest"][s], sg); t_abs = mirror(P["hand_abs"][s], sg); w = P["hand_w"][s]
            target = t_chest * (1.0 - w) + t_abs * w
            pole = chest @ mirror(P["pole"][s], sg)
            al = (self.h["hand_" + s] - self.h["lowerarm_" + s]).normalized()
            hq = P.get("hand_q", {}).get(s); span = P.get("pole_search", {}).get(s, 0)
            if hq is not None and span:   # SniperAX: turn the elbow about the shoulder-wrist line for the most natural wrist
                axis_sw = (target - sh).normalized(); costs = []
                for deg in POLE_GRID:
                    if abs(deg) > span: costs.append(1e6); continue
                    pl = Quaternion(axis_sw, math.radians(deg)) @ pole
                    _, qlc = self.limb(res, "upperarm_" + s, "lowerarm_" + s, "clavicle_" + s, target, pl, self.len["arm" + s])
                    fl, dv, tw = self.wrist_angles(qlc, hq, al, P["palm_n"][s])
                    cost = 0.5 * abs(tw + 45.0) + 4 * max(0.0, abs(fl) - 40) + 4 * max(0.0, abs(dv) - 16) + 0.15 * abs(deg)   # twist from neutral
                    cost += 10 * max(0.0, P.get("elbow_floor", -1e9) - res["lowerarm_" + s][0].z)   # the elbow (joint) above the floor
                    # Pale Dragon: the elbow at least elbow_side cm out to her side of the shoulder (its upper arm off the side of her breast)
                    cost += 2 * max(0.0, P.get("elbow_side", {}).get(s, -1e9) - sg * (res["lowerarm_" + s][0].x - sh.x))
                    costs.append(cost)
                self.pole_costs[s] = (costs, P.get("pole_w", {}).get(s, 1.0))
                # the answer: given per frame (pole_path, a steady path through the clip: two near-equal answers flipped the arm, play
                # test 2026-12-26), else this frame's cheapest; weighted (1: as found, 0: the pole as given)
                deg = self.pole_path[s] if s in self.pole_path else POLE_GRID[min(range(len(costs)), key=costs.__getitem__)]
                pole = Quaternion(axis_sw, math.radians(deg * P.get("pole_w", {}).get(s, 1.0))) @ pole
            else:
                self.pole_costs.pop(s, None)
            qu, ql = self.limb(res, "upperarm_" + s, "lowerarm_" + s, "clavicle_" + s, target, pole, self.len["arm" + s])
            nw = P.get("neutral_w", {}).get(s, 0.0)
            if hq is not None and nw > 0.0:     # SniperAX: away from the weapon the hand turns towards a relaxed wrist (twist NEUTRAL_TWIST)
                hq = hq.slerp(ql @ Quaternion(al, math.radians(NEUTRAL_TWIST)), min(nw, 1.0))
            if hq is not None and "palm_n" in P: self.wrist[s] = self.wrist_angles(ql, hq, al, P["palm_n"][s])
            roll = sg * P["roll"][s]; qr = ql @ Quaternion(al, math.radians(roll))
            a_now = ql @ al
            palm = qr @ (sg * self.r0["hand_" + s].col[1]); axis = a_now.cross(palm).normalized()
            if hq is None:
                self.child(res, "hand_" + s, "lowerarm_" + s, Quaternion(axis, math.radians(P["flex"][s])) @ qr)
                self.child(res, "lowerarm_twist_01_" + s, "lowerarm_" + s, ql @ Quaternion(al, math.radians(roll * 0.5)))
            else:                       # absolute hand: its twist about the forearm spread along it (TWIST_SHARE: elbow, middle; hand full)
                tw = self.twist_part(ql.inverted() @ hq, al); se, sm = TWIST_SHARE
                res["lowerarm_" + s] = (res["lowerarm_" + s][0], ql @ Quaternion(al, math.radians(tw * se)))
                self.child(res, "hand_" + s, "lowerarm_" + s, hq)
                self.child(res, "lowerarm_twist_01_" + s, "lowerarm_" + s, ql @ Quaternion(al, math.radians(tw * sm)))
            au = (self.h["lowerarm_" + s] - self.h["upperarm_" + s]).normalized()
            tw = self.twist_part(res["clavicle_" + s][1].inverted() @ qu, au)
            self.child(res, "upperarm_twist_01_" + s, "upperarm_" + s, qu @ Quaternion(au, math.radians(-0.5 * tw)))
            kpole = pelvis_q @ mirror(P["kpole"][s], sg)
            qt, qc = self.limb(res, "thigh_" + s, "calf_" + s, "pelvis", mirror(P["ankle"][s], sg), kpole, self.len["leg" + s])
            at = (self.h["calf_" + s] - self.h["thigh_" + s]).normalized()
            tw = self.twist_part(pelvis_q.inverted() @ qt, at)
            self.child(res, "thigh_twist_01_" + s, "thigh_" + s, qt @ Quaternion(at, math.radians(-0.5 * tw)))
            fq, bq, rel = P["foot_q"][s], P["ball_q"][s], P["foot_rel"][s]
            if rel > 0.0:
                fq_rel = qc @ fq; bq_rel = fq_rel @ (fq.inverted() @ bq)
                fq, bq = fq.slerp(fq_rel, rel), bq.slerp(bq_rel, rel)
            self.child(res, "foot_" + s, "calf_" + s, fq); self.child(res, "ball_" + s, "foot_" + s, bq)
        for name, (p, q) in P.get("extra", {}).items(): res[name] = (Vector(p), q)
        return res

    def key(self, P, f):
        res = self.solve(P); mats = {}
        for name in self._driven(res):
            p, q = res[name]; par = self.parent[name]
            mats[name] = Matrix.Translation(p) @ (q.to_matrix() @ self.r0[name]).to_4x4()
            basis = self.rest_local[name].inverted() @ (mats[par].inverted() if par else Matrix.Identity(4)) @ mats[name]
            pb = self.pbs[name]; pb.rotation_quaternion = basis.to_quaternion().normalized()
            pb.keyframe_insert("rotation_quaternion", frame=f)
            if name == "pelvis" or name in P.get("extra", {}): pb.location = basis.to_translation(); pb.keyframe_insert("location", frame=f)
        for s in "lr":
            c = P["fingers"][s]; tc, ty, tx = P.get("thumb", {}).get(s, (0.0, 0.0, 0.0))
            for fi, fn in enumerate(FINGERS):
                cf = c[fn] if isinstance(c, dict) else c
                k = 0.45 if fn == "thumb" else 1.0; spread = (fi - 1.5) * 1.5; close = 0.0 if fn == "thumb" else (fi - 1.5) * (2.5 + P.get("fan", {}).get(s, 0.0))   # the rest pose fans the fingers wide
                for j in range(3):
                    pb = self.pbs["%s_%02d_%s" % (fn, j + 1, s)]
                    q = Quaternion((0, 0, 1), math.radians(k * (cf[j] + spread))) @ Quaternion((0, 1, 0), math.radians(close if j == 0 else 0.0))
                    if fn == "thumb":       # DeadSk8 0.2.0: the thumb's own curl on top, and at its root a turn about local y and x
                        q = q @ Quaternion((0, 0, 1), math.radians(tc))
                        if j == 0: q = Quaternion((0, 1, 0), math.radians(ty)) @ Quaternion((1, 0, 0), math.radians(tx)) @ q
                    pb.rotation_quaternion = q
                    pb.keyframe_insert("rotation_quaternion", frame=f)
        return res

    def _driven(self, res):
        if not hasattr(self, "_ord"):
            order = []

            def walk(b):
                if b.name in res: order.append(b.name)
                for c in b.children: walk(c)
            for b in self.arm.data.bones:
                if b.parent is None: walk(b)
            self._ord = order
        return self._ord


FOOT = None     # the kit's left foot at rest: (skin points of the foot from the ankle, of the toes from the ball joint, ankle -> ball), cm


def setup_feet(rig, body):
    """Reads the left foot's skin at rest for feet() (vertex groups foot* / ball*, strongest weight)."""
    global FOOT
    dom = dominant(body); rest = [body.matrix_world @ v.co * 100.0 for v in body.data.vertices]
    left = lambda kind: [rest[i] for i, d in enumerate(dom) if d.startswith(kind) and d.endswith(("_l", "_L"))]
    FOOT = ([p - rig.h["foot_l"] for p in left("foot")], [p - rig.h["ball_l"] for p in left("ball")], rig.h["ball_l"] - rig.h["foot_l"])
    if not FOOT[0] or not FOOT[1]: raise RuntimeError("the kit's foot skin was not found (vertex groups foot* / ball*)")
    return dom


def feet(ratio, lift, flat_foot, flat_ball, tilt=0.0, yaw=0.0, ball=0.0, slope=0.0):
    """Her foot for a shoe, as rotations from rest in mesh space: the game's own flattening (rest is the highest heel; the foot turned
    by -flat_foot x (1 - ratio) about the lateral axis, the ball by +flat_ball x (1 - ratio)), then the toes tilted down by `tilt` and the
    ball bent up by `ball` (degrees), then the foot turned by `yaw` about the vertical (toes towards +X for positive), then (stage 4)
    tipped by `slope` about the mesh's Y axis (+X side up: the sole flush on a deck tipped about the board's lateral axis). Returns
    (foot, ball, ankle height over the lowest sole point, the foot's skin points from the ankle): her bare sole's lowest point rests
    on the shoe's sole, which is `lift` thick. A right foot uses the same rotations (the lateral axis is the same)."""
    k = 1.0 - ratio
    qf = R((0, 1, 0), -slope) @ R((0, 0, 1), yaw) @ R((1, 0, 0), tilt) @ R((1, 0, 0), -flat_foot * k); qb = R((1, 0, 0), flat_ball * k + ball)
    foot_pts, ball_pts, to_ball = FOOT
    pts = [qf @ p for p in foot_pts] + [qf @ (to_ball + qb @ p) for p in ball_pts]
    low = min(p.z for p in pts)
    return qf, qf @ qb, -low + lift, pts


def dominant(body):
    vg = {g.index: g.name for g in body.vertex_groups}; out = []
    for v in body.data.vertices:
        best = max(v.groups, key=lambda g: g.weight, default=None); out.append(vg[best.group] if best else "")
    return out


def skin(body):
    """Her skin's vertices at the scene's frame, in pose mesh space (cm)."""
    dg = bpy.context.evaluated_depsgraph_get(); ob = body.evaluated_get(dg); me = ob.to_mesh()
    pts = [ob.matrix_world @ v.co * 100.0 for v in me.vertices]; ob.to_mesh_clear()
    return pts
