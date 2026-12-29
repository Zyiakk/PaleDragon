"""Jodi's Pale Dragon animations as numbers (spec internal design notes): four hold
poses, the shot (an additive recoil against its first frame) and the break-action reload. Pure Python (no Blender):
tools/blender/pd_anims.py poses her kit rig from these numbers, the tests read them, scripts/paledragon/anims.py writes the BPGen spec.
Everything here is authored by hand; no value comes from the game. Pattern and solver: SniperAX's scripts/sniperax/poses.py (copied
2026-12-27, the prone clips, magazine and bolt left out, the break action added).

Spaces. Rig space = Blender armature space of her kit rig, cm: she faces -Y, +X is her left, +Z up, the floor at z 0. Weapon space =
the game's weapon coordinates (design.game_space of the modelling pose): muzzle +Y, Z up, the weapon's right = -X. Weapon_Shotgun's
Attach to Hand hangs the weapon on the bone Prop_R1 of her right hand (bytecode 2026-12-27), so the weapon origin and axes are those
of Prop_R1; `gun` places that frame in rig space (gun_point()), the build keys Prop_R1 (and Prop_R) there; her right hand holds the
grip with Prop_R1 at its rest offset from hand_r (as the game's shotgun poses: 1.5 cm / 3.8 deg off). The left hand: a palm point
with finger direction and palm normal under the fore-end (L_FORE, in the barrel group's frame, so it goes along when the gun breaks
open), blended towards a free target in rig space (`lfree*`, weight `lfree`) and towards the shells at the chamber mouths (`lshell`,
the shells `sback` cm back along the bore).

Pose keys (BASE): pel pelvis head (rig); prot pelvis (yaw, pitch, roll) deg; spine (yaw, pitch, roll) shared over spine_01..03; neck
(yaw, pitch); head (yaw, pitch, roll); clav_<s> (elevation, protraction); elb_<s> elbow pole in the chest's frame (own side); ankle_<s>
ankle in rig space (own side); knee_<s> knee pole in the pelvis' frame (own side); foot_<s> (pitch, yaw, roll), frel_<s>; gun (x, y,
z, yaw, pitch, roll): yaw > 0 muzzle to her left, pitch > 0 muzzle up, roll > 0 top to her left; bopen 0..1 of design.OPEN_DEG (the
barrels broken open); lfree, lfree_pt/lfree_fd/lfree_pn; lshell, sback; curl_<s> (index, middle, ring, pinky) deg at the knuckle,
fan_<s>, cshape_<s> (middle, end) joint curl as a share of it per finger (8 values), thumb_<s> (curl, turn y, turn x)."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets"))
import design as D

FPS = 30
ROOT = "/Game/Mod/PaleDragon/Anim"
SKELETON = "/Game/Project/Character/Jodi/Body/Female_Skeleton"
CLIPS = [("HoldIdle", 2, "hold"), ("HoldAim", 2, "hold"), ("HoldCrouch", 2, "hold"), ("HoldWall", 2, "hold"),
         ("Fire", 16, "once"), ("Reload", 79, "once")]
HOLDS = ("HoldIdle", "HoldAim", "HoldCrouch", "HoldWall")
ADDITIVE = ("Fire",)                 # imported as additive against frame 0 (BPGen animimport "additive": "frame0")
WEAPON_BONES = ("Prop_R1", "Prop_R")  # the shotgun's attach bone first; Prop_R (the rifles') keyed the same


def anim_path(name): return ROOT + "/A_PD_" + name


def frames_of(name): return dict((n, f) for n, f, _ in CLIPS)[name]


def W(p):
    """A modelling-pose point (design.py, cm) in weapon space."""
    return D.game_space(p)


# ------------------------------------------------------------------------------------------------ the break action (weapon space)
HINGE = W(D.HINGE)
CHAMBER = {k: W(v) for k, v in D.CHAMBERS.items()}


def open_deg(bopen): return D.OPEN_DEG * bopen


def barrel_point(p, bopen):
    """A weapon-space point of the barrel group (closed) with the gun broken open by bopen: turned about the hinge's X axis (the
    modelling Y axis), muzzle down."""
    a = math.radians(open_deg(bopen)); y, z = p[1] - HINGE[1], p[2] - HINGE[2]
    return (p[0], HINGE[1] + y * math.cos(a) + z * math.sin(a), HINGE[2] - y * math.sin(a) + z * math.cos(a))


def barrel_dir(d, bopen):
    a = math.radians(open_deg(bopen)); return (d[0], d[1] * math.cos(a) + d[2] * math.sin(a), -d[1] * math.sin(a) + d[2] * math.cos(a))


# Left hand under the fore-end (owner 2026-12-27: further back towards her than the game's hand at the muzzle end, on the fore-end):
# the fore-end (white lacquer) runs y 13.5..33, x +-2.7, its bottom z ~0.4 around y 22, its top meets the barrels (z 3.2). Palm up under
# it, fingers across to the weapon's right and round its right side, thumb up the left side. The game's lamp fills the fore-end's
# lower right side from y 23.7 forward (pd_anims.LAMP_BOX): the hand stays behind it.
L_FORE = ((1.0, 19.24, 0.505), (-0.899, 0.438, 0.0), (0.056, 0.116, 0.992))
# shells in the left hand: Prop_L carries the shell of the right chamber (the second one beside it at +x, design.CHAMBERS); the hand
# lies on both from the barrels' top side (which faces up towards her when the gun is broken open), palm onto them, fingers along
# them towards the chambers: palm point, finger dir, palm normal in the right shell's frame (axis +y into the chamber)
SHELL_GRIP = ((0.0, -1.4, 7.4), (-0.93, 0.302, 0.208), (-0.198, 0.064, -0.978))


# ------------------------------------------------------------------------------------------------ weapon frame
def _rx(v, d):
    a = math.radians(d); c, s = math.cos(a), math.sin(a); return (v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c)


def _ry(v, d):
    a = math.radians(d); c, s = math.cos(a), math.sin(a); return (v[0] * c + v[2] * s, v[1], -v[0] * s + v[2] * c)


def _rz(v, d):
    a = math.radians(d); c, s = math.cos(a), math.sin(a); return (v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2])


BUTT = W((-30.2, 0.0, 0.6))        # middle of the butt plate (weapon space)


def gun_at(butt, yaw, pitch, roll=0.0):
    """The weapon frame with the butt plate's middle at `butt` (rig space) and the given yaw / pitch / roll."""
    r = gun_dir((0.0, 0.0, 0.0, yaw, pitch, roll), BUTT)
    return (butt[0] - r[0], butt[1] - r[1], butt[2] - r[2], yaw, pitch, roll)


def gun_dir(gun, d):
    """A weapon-space direction in rig space (Blender's weapon-local axes are the game's with y negated)."""
    return _rz(_rx(_ry((d[0], -d[1], d[2]), gun[5]), -gun[4]), gun[3])


def gun_point(gun, p):
    r = gun_dir(gun, p)
    return (gun[0] + r[0], gun[1] + r[1], gun[2] + r[2])


# ------------------------------------------------------------------------------------------------ poses
GRIP_R = (38.0, 62.0, 66.0, 70.0)            # around the grip; the index finger straighter along the trigger guard
THUMB_GRIP_R = (18.0, 10.0, -20.0)
FORE_L = (56.0, 60.0, 63.728, 64.0)             # knuckle bend: the fingers wrap the fore-end's right side (it is low: 3.4 cm)
SHAPE_FORE = (0.9, 0.72, 0.9, 0.752, 0.595, 0.87, 0.81, 0.72)
FAN_FORE = -3.24
THUMB_FORE_L = (-6.2, 52.0, 135.0)
FREE_PT = (16.0, -14.0, 92.0)

BASE = {
    "pel": (0.0, -2.01, 88.5), "prot": (0.0, 0.0, 0.0), "spine": (0.0, 0.0, 0.0), "neck": (0.0, 0.0), "head": (0.0, 0.0, 0.0),
    "clav_l": (0.0, 0.0), "clav_r": (0.0, 0.0), "elb_l": (0.3, 0.2, -1.0), "elb_r": (0.8, 0.2, -0.6),
    "ankle_l": (14.46, 5.15, 7.41), "ankle_r": (14.46, 5.15, 7.41), "knee_l": (0.0, -1.0, 0.0), "knee_r": (0.0, -1.0, 0.0),
    "foot_l": (0.0, 0.0, 0.0), "foot_r": (0.0, 0.0, 0.0), "frel_l": 0.0, "frel_r": 0.0,
    "gun": (-10.4, -24.4, 124.6, 0.0, 0.0, 0.0), "bopen": 0.0,
    "lfree": 0.0, "lfree_pt": FREE_PT, "lfree_fd": (0.0, -0.3, -1.0), "lfree_pn": (-1.0, 0.0, 0.0), "lshell": 0.0, "sback": 0.0,
    "lrelax": 0.0, "lpath": (0.0, 0.0, 0.0),
    "curl_l": FORE_L, "curl_r": GRIP_R, "thumb_l": THUMB_FORE_L, "thumb_r": THUMB_GRIP_R,
    "cshape_l": SHAPE_FORE, "cshape_r": (1.2, 0.8) * 4, "fan_l": FAN_FORE, "fan_r": 0.0,
}

# standing hold poses (as SniperAX: aiming uses the whole pose; not aiming the game takes only her arms on top of its idle)
# head and gun: SniperAX's head was down 28 deg and tilted 14 (one eye at the scope), too much for a shotgun (owner, 2026-12-29); only
# turning it upright left her right eye 11 cm beside and 17 cm above the bore: she looked past the gun (owner screenshots 04:10, 05:30).
# Now the gun comes up to the face (a shotgun mount): the comb at her cheek, the right shoulder raised under the butt, the head only a
# little down and onto the stock; her right eye 4 cm left of and 7 cm above the bore axis, the face 4 deg right of the barrels
# (measured in Blender on bones Eye_R and head; the left arm checked on the recoil too)
AIM = {"pel": (0.0, -1.0, 86.8), "prot": (-30.0, 4.0, 0.0), "spine": (-12.0, 6.0, -3.0), "neck": (23.0, 12.8), "head": (17.6, 3.6, 2.2),
       "clav_r": (26.0, -4.0), "clav_l": (21.92, 0.0), "elb_r": (1.0, 0.0, -0.45), "elb_l": (2.0, -0.47, -8.16),
       "ankle_l": (10.0, -12.0, 7.41), "ankle_r": (18.0, 16.0, 7.41), "knee_l": (0.15, -1.0, 0.0), "knee_r": (0.25, -1.0, 0.0),
       "foot_l": (0.0, -20.0, 0.0), "foot_r": (0.0, -40.0, 0.0),
       "gun": (-9.528, -36.529, 135.545, 6.0, -0.1, 14.0)}
IDLE = {"pel": (0.0, -2.01, 88.3), "spine": (0.0, 0.92, 0.0), "neck": (0.0, 4.0), "head": (0.0, 4.0, 0.0),
        "elb_r": (1.4, 0.4, -0.4), "elb_l": (0.9, 0.2, -1.0), "clav_l": (-10.0, 24.0), "clav_r": (2.0, -4.0),
        "gun": gun_at((-20.5, 0.0, 113.0), 47.0, -12.0, -28.0)}
CROUCH = {"pel": (0.0, 4.0, 58.0), "prot": (-10.0, 18.0, 0.0), "spine": (8.0, 14.0, 0.0), "neck": (2.0, -10.0), "head": (0.0, -8.0, 0.0),
          "ankle_l": (13.0, -14.0, 7.41), "ankle_r": (15.0, 22.0, 9.0), "knee_l": (0.1, -1.0, 0.2), "knee_r": (0.2, -1.0, -0.4),
          "foot_r": (-30.0, -10.0, 0.0),
          "elb_r": (1.4, 0.2, -0.5), "elb_l": (0.3, 0.0, -1.0), "clav_l": (-10.0, 30.0),
          "gun": gun_at((-18.5, -13.0, 86.0), 34.0, -20.0, -18.0)}
WALL = {"pel": (0.0, -2.01, 88.3), "prot": (0.0, 0.0, 0.0), "spine": (0.0, 2.0, 0.0), "neck": (0.0, 4.0), "head": (0.0, 4.0, 0.0),
        "elb_r": (1.0, 0.2, -0.6), "elb_l": (0.6, 0.0, -1.0), "clav_l": (-4.0, 22.0),
        "gun": gun_at((-13.0, -12.0, 96.0), 10.0, 76.0, 2.0)}

FREE_STAND = {"lfree_pt": (17.0, -10.0, 96.0)}


def full(ov, base=None):
    d = dict(base or BASE); d.update(ov); return d


def pose(*parts):
    d = dict(BASE)
    for p in parts: d.update(p)
    return d


def _d(base, **ov): return full(ov, base)


def _add(base, **dv):
    d = dict(base)
    for k, v in dv.items():
        d[k] = tuple(x + y for x, y in zip(base[k], v)) if isinstance(v, tuple) else base[k] + v
    return d


P_AIM, P_IDLE, P_CROUCH, P_WALL = pose(AIM, FREE_STAND), pose(IDLE), pose(CROUCH), pose(WALL)
# Near a wall, holding (not aiming), the gun goes up (A_PD_HoldWall as a montage in UpperBody; the game uses its wall pose only while
# aiming, pd-test-5 1.5, as SniperAX's ax-test-7 1.4). Tested with a line along the gun of HoldIdle in her actor's frame (X forward,
# Y right, Z up from the capsule centre, the floor 83 below): from socket Mag to socket Muzzle (tests/test_anims.py derives both). Up when
# the line hits within WALL_ON past the muzzle, down again when nothing is hit up to WALL_OFF past it.
WALL_FROM, WALL_TO = (24.5, -6.2, 21.7), (53.4, -34.0, 17.5)
WALL_ON, WALL_OFF = 3.0, 18.0
WALL_BLEND = 0.3                                        # s in and out

# ------------------------------------------------------------------------------------------------ the shot (additive against frame 0)
# from the aim pose: the kick (muzzle up, the gun back into the shoulder, the shoulders and head going with it) peaks at frame 2 and
# settles by frame 12. Only the difference to frame 0 counts in the game (additive), so on the hip pose it kicks the same way.
def butt_of(gun): return gun_point(gun, BUTT)


def kick(g, back, up, pitch):
    """The aim pose's gun pitched up by `pitch` about its butt (the shoulder), the butt `back` cm towards her and `up` cm higher."""
    b = butt_of(g); return gun_at((b[0], b[1] + back, b[2] + up), g[3], g[4] + pitch, g[5])


KICK = _d(P_AIM, gun=kick(P_AIM["gun"], 0.6, 0.8, 6.0))
KICK = _add(KICK, spine=(0.0, -2.5, 0.0), neck=(0.0, -2.0), head=(0.0, -3.0, 0.0),
            clav_r=(1.5, -2.0), clav_l=(1.0, -1.5))
SETTLE = _add(_d(P_AIM, gun=kick(P_AIM["gun"], 0.1, 0.2, 1.2)), spine=(0.0, -0.5, 0.0))
FIRE_KEYS = [(0, P_AIM), (2, KICK), (6, SETTLE), (12, P_AIM), (15, P_AIM)]
FIRE_EVENTS = (("ShakeBody", 0.033), ("ShakeBody", 0.3))     # as the game's Female_Shotgun_Fire (CharacterEvent_Notify "Event")

# ------------------------------------------------------------------------------------------------ the reload (break action)
# The gun comes down in front of her belly, the muzzle low to her left; the right thumb works the lever (not modelled) and the barrels
# fall open by their weight while the left hand already leaves the fore-end for the shells on the front of her belt (NewMag: they
# appear in her hand, so many as are missing and she has); the spent shells slide out, the hand puts the new ones into the chambers
# (one MagIn each) and lets go, the right hand closes the gun with a short upward swing (the barrels swing up), and the left hand comes
# back under the fore-end as the gun goes back to the hold. The left hand never holds the open fore-end: it hangs in front of her belly
# then, and her arm would lie across it (pd_anims' arm checks). Times (s):
RELOAD_TIME = (frames_of("Reload") - 1) / float(FPS)
T = {"low": 0.25, "release": 0.30, "fall": 0.40, "opened": 0.55, "eject": 0.62, "ejected": 0.78, "pouch": 0.95, "grab": 1.02, "over": 1.38,
     "seated": 1.55, "letgo": 1.62, "swing": 1.72, "closed": 1.80, "fore": 2.02, "hold": 2.5}
RELOAD_EVENTS = (("NewMag", 0.98), ("MagIn", 1.55), ("MagIn", 1.58))
# the barrel group's opening over the clip: (start, end, from, to) phases; pd_anims keys the same through the clip, the weapon's PD Reload
# Tick turns SM_PD_Barrels from these phases (smoothstep between each pair, as the clip's monotone cubic between flat keys)
OPEN_PHASES = ((T["fall"], T["opened"], 0.0, 1.0), (T["letgo"], T["closed"], 1.0, 0.0))
EJECT = (T["eject"], T["ejected"])            # the spent shells slide out of the chambers and are gone
SHELL_OUT = 4.5                              # cm they travel back along the bore before they vanish
SEAT_BACK = 3.2                              # cm the held shells start behind their seat (tips in the chamber mouths)
SWING = 9.0                                  # deg the gun's muzzle comes up in the closing swing
# the reload pose: the gun low in front of her belly, muzzle forward-left and down
RLD = {"spine": (4.0, 7.0, 0.0), "neck": (6.0, 16.0), "head": (8.0, 14.0, 2.0), "clav_l": (-18.0, 46.0), "clav_r": (4.0, 0.0),
       "elb_r": (0.9, 0.6, -0.4), "elb_l": (1.58, -0.78, -0.7),
       "gun": gun_at((-16.1, -5.0, 107.0), 39.0, -12.0, -7.0)}
P_RLD = pose(IDLE, RLD)
# while the shells go in: the muzzle lower and less to her left, the gun canted towards her (her hand comes over the open breech and
# pushes the shells in by their heads; at RLD's angles her hand reached round the barrels below the chambers, pd-test-5). It turns there
# while her hand is at the belt, and back while her hand goes back to the fore-end.
LOAD_GUN = (24.84, -17.0, -14.68)
# shells on the front of her belt, left of the middle: palm towards her belly, fingers down; WAIT: the left hand in front of her belly
# while the gun closes
FREE_BELT = {"lfree_pt": (20.14, -20.0, 95.0), "lfree_fd": (0.35, -0.15, -1.0), "lfree_pn": (0.0, 1.0, 0.0)}
WAIT = {"elb_l": (1.2, 0.0, -0.9), "lfree_pt": (16.0, -14.0, 98.0), "lfree_fd": (0.0, -0.6, -0.7), "lfree_pn": (0.3, 0.7, -0.6)}
# the left hand's ways around the weapon (pd-test-5: the hand went through the barrels and the receiver): cm added to its palm's target
# halfway from the fore-end to the belt (the barrels fall open past it), from the belt to the chambers and from the wait back to the
# fore-end (pd_pose_search.py LPATH)
PATH_OFF = (4.0, 4.0, -4.0)
PATH_UP = (9.12, -0.56, 4.0)
PATH_BACK = (6.0, 4.0, -4.0)
PATH_DROP = (0.0, 6.0, -5.0)       # letting go of the fore-end: the palm first drops away from it, the fingers opening (else her fingers,
DROP_T = 0.08                     # round its right side, are dragged through it as the palm goes to her left)
PATH_LIFT = (0.24, 6.0, 1.92)      # the shells seated: the hand first back off the chambers before it goes to the wait
LIFT_T = 0.06
BACK_U = 0.75                     # where on the way back the open-hand key sits (later: the fingers close later)
OUT = 6.0      # cm the gun is held further out (forward, -y) on the way between the hold and the reload pose: her left arm clear of her belly
OUT_R = 0.0    # cm it goes to her right on that way (5 brought her arm closer, 2026-12-28)
HOLD_SHELLS = dict(curl_l=(0.0, 5.0, 20.0, 35.0), thumb_l=(25.0, 20.0, 30.0), cshape_l=(1.2, 0.8) * 4, fan_l=0.0)
RELAXED = dict(curl_l=(20.0, 24.0, 28.0, 32.0), thumb_l=(15.0, 10.0, 20.0), cshape_l=(1.0, 0.6) * 4, fan_l=0.0)
FORE = dict(lfree=0.0, lshell=0.0, sback=0.0, curl_l=FORE_L, thumb_l=THUMB_FORE_L, cshape_l=SHAPE_FORE, fan_l=FAN_FORE, lrelax=0.0)


def _lerp_pose(a, b, t):
    out = {}
    for k in a:
        va, vb = a[k], b[k]
        out[k] = tuple(x + (y - x) * t for x, y in zip(va, vb)) if isinstance(va, tuple) else va + (vb - va) * t
    return out


def _reload_keys(hold, rp):
    f = lambda t: int(round(t * FPS))
    hold, rp = full(FREE_BELT, hold), full(FREE_BELT, rp)
    free = dict(FORE, lfree=1.0, lrelax=1.0, **HOLD_SHELLS)
    shell = lambda back: dict(FORE, lshell=1.0, sback=back, **HOLD_SHELLS)
    wait = dict(FORE, lfree=1.0, lrelax=1.0, **RELAXED)
    g = rp["gun"]; lg = gun_at(PO_butt(g), *LOAD_GUN); swing = gun_at(PO_butt(g), LOAD_GUN[0], LOAD_GUN[1] + SWING, LOAD_GUN[2])
    rl = dict(rp, gun=lg)
    def out(t):      # halfway between the hold and the reload pose, the gun OUT cm further forward
        m = _lerp_pose(hold, rp, 0.5); g = m["gun"]; m["gun"] = (g[0] - OUT_R, g[1] - OUT, g[2]) + tuple(g[3:]); return m
    def via(t, a, b, off, hand=None, u=0.5):     # between two keys (u of the way), the palm's target moved by off (hand: its fingers as there)
        m = _lerp_pose(a, b, u); m["lpath"] = tuple(off)
        if hand: m.update({k: hand[k] for k in ("curl_l", "thumb_l", "cshape_l", "fan_l")})
        return (f(t), m)
    k_rel, k_ej = _d(rp, **FORE), _d(rp, **dict(free, **RELAXED))
    k_grab, k_over = _d(rl, **free), _d(rl, **shell(SEAT_BACK))
    k_closed, k_fore = _d(rl, **wait, **WAIT), _d(rp, **FORE)
    return [(0, _d(hold, **FORE)),
            (f(T["low"] * 0.5), _d(out(0.5), **FORE)),
            (f(T["low"]), _d(rp, **FORE)),
            (f(T["release"]), k_rel),
            (f(T["release"] + DROP_T), dict(_d(rp, **dict(FORE, **RELAXED)), lpath=tuple(PATH_DROP), lfree=0.02, lrelax=0.3)),
            via((T["release"] + T["ejected"]) * 0.5, k_rel, k_ej, PATH_OFF),
            (f(T["ejected"]), k_ej),
            (f(T["pouch"]), _d(rl, **free)),
            (f(T["grab"]), k_grab),
            via((T["grab"] + T["over"]) * 0.5, k_grab, k_over, PATH_UP),
            (f(T["over"]), k_over),
            (f(T["seated"]), _d(rl, **shell(0.0))),
            (f(T["letgo"]), _d(rl, **shell(0.0))),
            (f(T["letgo"] + LIFT_T), dict(_d(rl, **dict(shell(0.0), **RELAXED)), lpath=tuple(PATH_LIFT))),
            (f(T["swing"]), _d(rl, gun=swing, **wait, **WAIT)),
            (f(T["closed"]), k_closed),
            via(T["closed"] + (T["fore"] - T["closed"]) * BACK_U, k_closed, k_fore, PATH_BACK, k_closed, BACK_U),     # open hand until it is there
            (f(T["fore"]), k_fore),
            (f((T["fore"] + T["hold"]) * 0.5), _d(out(0.5), **FORE)),
            (f(T["hold"]), _d(hold, **FORE)),
            (frames_of("Reload") - 1, _d(hold, **FORE))]


def PO_butt(g): return gun_point(g, BUTT)


RELOAD_HOLD = P_IDLE
KEYS = {
    "HoldIdle": [(0, P_IDLE), (1, P_IDLE)],
    "HoldAim": [(0, P_AIM), (1, P_AIM)],
    "HoldCrouch": [(0, P_CROUCH), (1, P_CROUCH)],
    "HoldWall": [(0, P_WALL), (1, P_WALL)],
    "Fire": FIRE_KEYS,
    "Reload": _reload_keys(P_IDLE, P_RLD),
}


def bopen_at(t):
    """The barrels' opening at clip time t, as PD Reload Tick computes it from OPEN_PHASES (smoothstep per phase)."""
    v = 0.0
    for a, b, v0, v1 in OPEN_PHASES:
        u = min(1.0, max(0.0, (t - a) / (b - a))); s = u * u * (3 - 2 * u)
        v += (v1 - v0) * s
    return v


# ------------------------------------------------------------------------------------------------ interpolation
def _slopes(ks, cyclic):
    """Fritsch-Carlson slopes of a monotone cubic through keys [(frame, value)]."""
    n = len(ks); d = [(ks[i + 1][1] - ks[i][1]) / float(ks[i + 1][0] - ks[i][0]) for i in range(n - 1)]
    m = [0.0] * n
    for i in range(n):
        if i == 0 or i == n - 1:
            if cyclic and n > 2: a, b = d[-1], d[0]
            else: m[i] = 0.0; continue
        else: a, b = d[i - 1], d[i]
        m[i] = 0.0 if a * b <= 0 else 2.0 / (1.0 / a + 1.0 / b)
    return m


def _interp(ks, f, cyclic):
    if f <= ks[0][0]: return ks[0][1]
    if f >= ks[-1][0]: return ks[-1][1]
    m = _slopes(ks, cyclic)
    for i in range(len(ks) - 1):
        (f0, v0), (f1, v1) = ks[i], ks[i + 1]
        if f0 <= f <= f1:
            h = float(f1 - f0); t = (f - f0) / h
            h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
            return h00 * v0 + h10 * h * m[i] + h01 * v1 + h11 * h * m[i + 1]


def _clip_from(keys, n, cyclic):
    poses = [full(p) for _, p in keys]; frames = [f for f, _ in keys]
    out = []
    for f in range(n):
        d = {}
        for k, v in BASE.items():
            if isinstance(v, tuple):
                d[k] = tuple(_interp([(fr, p[k][j]) for fr, p in zip(frames, poses)], f, cyclic) for j in range(len(v)))
            else:
                d[k] = _interp([(fr, p[k]) for fr, p in zip(frames, poses)], f, cyclic)
        out.append(d)
    return out


_CACHE = {}


def clip(name):
    """The clip's poses, one per frame. The reload's bopen follows bopen_at() exactly (what the weapon turns the barrels by)."""
    if name not in _CACHE:
        n, kind = dict((c, (f, k)) for c, f, k in CLIPS)[name]
        c = _clip_from(KEYS[name], n, kind == "loop")
        if name == "Reload":
            for f, p in enumerate(c): p["bopen"] = bopen_at(f / float(FPS))
        _CACHE[name] = c
    return _CACHE[name]
