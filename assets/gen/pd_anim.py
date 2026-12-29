"""Pale Dragon's own animations in the weapon (spec internal design notes): the break action
(SM_PD_Barrels on socket Hinge, the shells), the hold poses, the shot without pump, the break-action reload and the page's switch
"Own animations" (OwnAnims in BP_PD_Settings / SG_PD, default on; off: everything as the game's shotgun). Pattern: SniperAX's
gen_sniperax.py (hold poses, reload montage, a part following the montage's position).

The game's shotgun (bytecode 2026-12-27): Fire sets "bullet shell need eject", Fire does nothing while it is set, on Tick calls Pump once
Jodi may play a montage (Female_Shotgun_Pump, its Chamber notify clears it); the reload montage's MagIn calls New Mag Installed, which
adds one shell and plays the montage again from section Insert while shells are missing. Ours: Pump only clears the flag (a double
barrel has nothing to pump); our reload montage carries one MagIn per shell and New Mag Installed adds one without replaying."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.environ["ALTUI_DEV"], "assets", "gen"), os.path.join(HERE, "..", "..", "scripts"), os.path.join(HERE, "..")]
from bpdsl import G, fn, param, var, montage, segment, section, notify, K_SYS, K_GS, E_ACTOR, SK_FEMALE, P_CPB, P_GUN, P_WEAPON, P_PICKABLE
from pd_expr import X, num, E_CHAR, E_SKMC, E_ANIMI
from paledragon import poses as PO, anims as AN
import design as D

MOD = "/Game/Mod/PaleDragon"
WEAPON = MOD + "/Weapon_PD_PaleDragon"
SETTINGS = MOD + "/BP_PD_Settings"
SHOTGUN = "/Game/Project/Actors/Weapons/Weapon_Shotgun"
E_SMC = "/Script/Engine.StaticMeshComponent"
E_SCENE = "/Script/Engine.SceneComponent"
E_PRIM = "/Script/Engine.PrimitiveComponent"
MONTAGE = "object:/Script/Engine.AnimMontage"
ANIMSEQ = "object:/Script/Engine.AnimSequence"
FLASH = "/Game/Project/Actors/Misc/Flashlight"
MESH_BARRELS = MOD + "/SM_PD_Barrels.SM_PD_Barrels"
MESH_SHELL = MOD + "/SM_PD_Shell.SM_PD_Shell"
MAT_HULL = MOD + "/M_PD_ShellHull.M_PD_ShellHull"
MAT_BRASS = MOD + "/M_PD_ShellBrass.M_PD_ShellBrass"

OWN_KEY = OWN_VAR = "OwnAnims"          # page key and the settings variable (BP_PD_Settings, SG_PD), default on
OWN = "PD Own Anims"                    # the weapon's pure getter
FOLLOW, TICK, WALL = "PD Follow Skin", "PD Reload Tick", "PD Wall Tick"
STEP, FOLLOW_STEP, WALL_STEP = 0.02, 0.5, 0.05     # s
ROLL_OPEN = 1.0                         # Unreal roll +deg turns +Y (the muzzle) towards -Z: the barrels drop (checked in scripts/import_mesh.py)
# the weapon's own components (made once in show static mesh) and its reload state
BARRELS, SHELLS, HANDS = "PDBarrels", ("PDShellR", "PDShellL"), ("PDHandR", "PDHandL")
CHAMBERS = ("ChamberR", "ChamberL")
MONT, NEED, SPENT = "PDReloadMont", "PDNeed", "PDSpent"
WALL_ON, WALL_MONT = "PDWallOn", "PDWallMont"
HAND_L_OFS = PO.CHAMBER["ChamberL"][0] - PO.CHAMBER["ChamberR"][0]     # the second hand shell beside the first (weapon x, cm)
MONTAGE_IN, MONTAGE_OUT = [param("montage name", "name")], [param("montage", MONTAGE)]
ANIMS_OUT = [param(n, ANIMSEQ) for n in ("close to wall", "Idle", "Aim", "Crouching Walk")]


def classname(path): return path + "." + path.rsplit("/", 1)[1] + "_C"


def obj(path): return path if "." in path.rsplit("/", 1)[1] else path + "." + path.rsplit("/", 1)[1]


# ---- kit stand-ins (signatures as knowledge/api; nothing of these is packed)
def stub_weapon_functions():
    """What Weapon_Base declares (knowledge/api/Weapon_Base.txt) and our overrides / calls need."""
    return [fn("Get Player Montage", MONTAGE_IN, MONTAGE_OUT), fn("New Mag Installed"),
            fn("Get Ammo Count", outputs=[param("count", "int")], pure=True), fn("Get Ammo Name", outputs=[param("ammo name", "name")], pure=True)]


def stub_gun_functions():
    """Weapon_Gun_Base: its overrides of Weapon_Base's (a child's parent call of these binds to Gun_Base) and what it declares itself.
    Reload is declared here as in SniperAX's stand-in (the shared kit has it on Gun_Base already; on Weapon_Base too it would collide)."""
    return [fn("Reload"), fn("New Mag Installed", override=True),
            fn("Get Ammo Count", outputs=[param("count", "int")], pure=True, override=True),
            fn("Get Ammo Name", outputs=[param("ammo name", "name")], pure=True, override=True),
            fn("Get Animations for AnimBlueprint", outputs=ANIMS_OUT), fn("Change Ammo Count", [param("increment", "int")])]


def stub_gun_vars(): return [var("Current MagSize", "int")]


def stub_shotgun_functions():
    """Weapon_Shotgun's overrides (declaring them binds a child's parent call to Weapon_Shotgun_C) and its own Pump."""
    return [fn("Get Player Montage", MONTAGE_IN, MONTAGE_OUT, override=True), fn("Reload", override=True),
            fn("New Mag Installed", override=True), fn("Pump")]


def stub_shotgun_vars(): return [var("bullet shell need eject", "bool")]


def stub_cpb_functions():
    return [fn("Count Weapon Ammo", [param("weapon", "object:/Game/Project/Actors/Weapons/Weapon_Base")], [param("num", "int")], pure=True),
            fn("Consume Item", [param("item name", "name"), param("num", "int"), param("destroy weapon", "bool")],
               [param("successed", "bool"), param("count", "int")])]


def stub_weapon_vars(): return [var("Owner Character", "object:" + P_CPB)]


def stub_cpb_vars(): return [var("in hand weapon", "object:" + P_WEAPON), var("Wanna Aim", "bool")]


# ---- montages (main manifest; the sequences come from the first BPGen run over build/anim/manifest.txt)
def montages():
    out = []
    for name, slot, blend_in, blend_out in AN.MONTAGES:
        notes = [notify(n["time"], n["class"], values=n["values"], track=n["track"]) for n in AN.montage_notifies(name)]
        m = montage(AN.montage_path(name), SK_FEMALE, slot, [segment(PO.anim_path(name), 0.0, AN.end(name))],
                    sections=[section("Default", 0)], notifies=notes, blend_in=blend_in, blend_out=blend_out)
        # the game's skeleton has the slot "Additive" (Female_Shotgun_Fire plays there), the kit's stand-in not: BPGen adds it there
        if slot == "Additive": m["add_slot"] = True
        out.append(m)
    return out


# ---- the weapon
def weapon_vars():
    return ([var(BARRELS, "object:" + E_SMC)] + [var(v, "object:" + E_SMC) for v in SHELLS + HANDS] +
            [var(MONT, MONTAGE), var(NEED, "int"), var(SPENT, "int"), var(WALL_ON, "bool"), var(WALL_MONT, MONTAGE)])


def own_fn():
    """PD Own Anims: the page's "Own animations" from the level's BP_PD_Settings; without one (no Blueprint Loader) on."""
    g = G(); x = X(g, "oa")
    g.call("ga", K_GS, "GetActorOfClass", inp={"ActorClass": classname(SETTINGS)})
    g.cast("cs", SETTINGS, "@ga.ReturnValue", pure=True)
    have = x.br(x.call(K_SYS, "IsValid", Object="@cs.AsBP_PD_Settings"))
    g.chain("entry", "ga", have)
    g.chain(have + ":then", x.ret(on=x.var(OWN_VAR, cls=SETTINGS, obj="@cs.AsBP_PD_Settings")))
    g.chain(have + ":else", x.ret(on="true"))
    return fn(OWN, outputs=[param("on", "bool")], pure=True, graph=g)


def own(x): return x.self_fn(OWN, out="on")


def pickable(x):
    pk = x.call(E_ACTOR, "GetComponentByClass", self=x.me(), ComponentClass=P_PICKABLE)
    c = x.nid("pc"); x.g.cast(c, E_SMC, pk, pure=True)
    return "@%s.AsStatic Mesh Component" % c


def new_part(x, mesh, parent, socket, store=None, hidden=False):
    """Exec steps: a new StaticMeshComponent with `mesh`, no collision, snapped onto parent's socket; kept in `store`."""
    g = x.g
    al = x.nid("al"); g.call(al, E_ACTOR, "AddComponentByClass", inp={"self": x.me(), "Class": E_SMC, "bManualAttachment": "true",
        "RelativeTransform": x.m("MakeTransform", Location="(X=0,Y=0,Z=0)", Scale="(X=1,Y=1,Z=1)"), "bDeferredFinish": "false"})
    ac = x.nid("ac"); g.cast(ac, E_SMC, "@%s.ReturnValue" % al, pure=True)
    comp = "@%s.AsStatic Mesh Component" % ac
    steps = [al]
    if store: steps.append(x.setv(store, comp)); comp = x.var(store)
    steps += [x.do(E_SMC, "SetStaticMesh", self=comp, NewMesh=mesh),
              x.do(E_PRIM, "SetCollisionProfileName", self=comp, InCollisionProfileName="NoCollision", bUpdateOverlaps="true"),
              x.do(E_SCENE, "K2_AttachToComponent", self=comp, Parent=parent, SocketName=socket, LocationRule="SnapToTarget",
                   RotationRule="SnapToTarget", ScaleRule="KeepWorld", bWeldSimulatedBodies="false")]
    if hidden: steps.append(x.do(E_SCENE, "SetVisibility", self=comp, bNewVisibility="false", bPropagateToChildren="false"))
    return steps


def show_parts(g, after):
    """show static mesh, after the model is set (`after`: the exec pin to continue from): the barrel group on socket Hinge, the chamber
    shells on its chamber sockets and the hand shells (hidden), once; then PD Follow Skin every FOLLOW_STEP."""
    x = X(g, "sp")
    have = x.br(x.call(K_SYS, "IsValid", Object=x.var(BARRELS)))
    steps = new_part(x, MESH_BARRELS, pickable(x), "Hinge", BARRELS)
    for v, ch in zip(SHELLS, CHAMBERS): steps += new_part(x, MESH_SHELL, x.var(BARRELS), ch, v, hidden=True)
    for v in HANDS: steps += new_part(x, MESH_SHELL, pickable(x), "Hinge", v, hidden=True)
    steps += [x.do_self(FOLLOW), x.timer(FOLLOW, FOLLOW_STEP, loop=True), x.timer(WALL, WALL_STEP, loop=True)]
    g.chain(after, have); g.chain(have + ":else", *steps)


def pickup_parts(g, after):
    """The pickup lying in the world: the barrel group on its pickable too (no state)."""
    x = X(g, "pp")
    steps = new_part(x, MESH_BARRELS, pickable(x), "Hinge")
    g.chain(after, *steps)


def follow_fn():
    """PD Follow Skin: AltUI puts a skin on slot 0 of every mesh component of the weapon when it dresses it; the barrel group takes the
    pickable's slot 0 (the skin, or M_PD_Skin for Original) when it differs, the shells get their own materials back (AltUI's skin would
    paint them); the game's lamp (spawned by Weapon_Base on the pickable's Socket Flashlight) is moved onto the barrel group's socket of
    that name, so it rides on the fore-end when the gun breaks open. A Sequence: one pin per object, each checked with IsValid first."""
    g = G(); x = X(g, "fs")
    objs = [BARRELS] + list(SHELLS + HANDS) + ["Flashlight"]
    sq = x.seq(len(objs)); g.chain("entry", sq)
    for i, v in enumerate(objs):
        b = x.br(x.call(K_SYS, "IsValid", Object=x.var(v))); g.chain(sq + ":then_%d" % i, b)
        if v == BARRELS:
            body = x.call(E_PRIM, "GetMaterial", self=pickable(x), ElementIndex="0")
            d = x.br(x.m("NotEqual_ObjectObject", A=x.call(E_PRIM, "GetMaterial", self=x.var(BARRELS), ElementIndex="0"), B=body))
            g.chain(b + ":then", d); g.chain(d + ":then", x.do(E_PRIM, "SetMaterial", self=x.var(BARRELS), ElementIndex="0", Material=body))
        elif v == "Flashlight":
            root = x.call(E_ACTOR, "K2_GetRootComponent", self=x.var("Flashlight"))
            d = x.br(x.and_(x.call(K_SYS, "IsValid", Object=x.var(BARRELS)),
                            x.m("NotEqual_ObjectObject", A=x.call(E_SCENE, "GetAttachParent", self=root), B=x.var(BARRELS))))
            g.chain(b + ":then", d)
            g.chain(d + ":then", x.do(E_ACTOR, "K2_AttachToComponent", self=x.var("Flashlight"), Parent=x.var(BARRELS), SocketName="Socket Flashlight",
                                      LocationRule="SnapToTarget", RotationRule="SnapToTarget", ScaleRule="KeepWorld", bWeldSimulatedBodies="false"))
        else:
            g.chain(b + ":then", x.do(E_PRIM, "SetMaterial", self=x.var(v), ElementIndex="0", Material=MAT_HULL),
                    x.do(E_PRIM, "SetMaterial", self=x.var(v), ElementIndex="1", Material=MAT_BRASS))
    return fn(FOLLOW, graph=g)


def animations_fn():
    """Own: our four hold poses (Jodi_Anim reads them when the weapon in her hand changes); off: Weapon_Gun_Base's (the shotgun's
    class defaults)."""
    g = G(); x = X(g, "an")
    b = x.br(own(x)); g.chain("entry", b)
    a = lambda clip: obj(PO.anim_path(clip))
    g.chain(b + ":then", x.ret(**{"close to wall": a("HoldWall"), "Idle": a("HoldIdle"), "Aim": a("HoldAim"), "Crouching Walk": a("HoldCrouch")}))
    g.n("sup", "call_parent", function="Get Animations for AnimBlueprint", cls=P_GUN)
    g.chain(b + ":else", "sup", x.ret(**{k: "@sup." + k for k in ("close to wall", "Idle", "Aim", "Crouching Walk")}))
    return fn("Get Animations for AnimBlueprint", outputs=ANIMS_OUT, graph=g, override=True)


def player_montage_fn():
    """Own: "Reload" AM_PD_Reload, "Attack" AM_PD_Fire; everything else (Equip, Unequip, the stock hit) and everything when off: the
    shotgun's."""
    g = G(); x = X(g, "pm")
    is_name = lambda n: x.m("EqualEqual_NameName", A="@entry.montage name", B=n)
    o = x.br(own(x)); rel = x.br(is_name("Reload")); att = x.br(is_name("Attack"))
    g.n("sup", "call_parent", function="Get Player Montage", cls=SHOTGUN, inp={"montage name": "@entry.montage name"})
    g.chain("entry", o); g.chain(o + ":then", rel); g.chain(rel + ":then", x.ret(montage=obj(AN.montage_path("Reload"))))
    g.chain(rel + ":else", att); g.chain(att + ":then", x.ret(montage=obj(AN.montage_path("Fire"))))
    g.chain(att + ":else", "sup"); g.chain(o + ":else", "sup"); g.chain("sup", x.ret(montage="@sup.montage"))
    return fn("Get Player Montage", MONTAGE_IN, MONTAGE_OUT, graph=g, override=True)


def pump_fn():
    """Own: nothing to pump on a double barrel, only the shotgun's lock after a shot cleared (its Chamber() would do that at the end of
    the pump montage); off: the shotgun's pump."""
    g = G(); x = X(g, "pu")
    b = x.br(own(x)); g.n("sup", "call_parent", function="Pump", cls=SHOTGUN)
    g.chain("entry", b); g.chain(b + ":then", x.setv("bullet shell need eject", False)); g.chain(b + ":else", "sup")
    return fn("Pump", graph=g, override=True)


def ours(x):
    """Our reload montage is the one kept and it plays on Jodi (pure)."""
    oc = x.var("Owner Character")
    anim = x.call(E_SKMC, "GetAnimInstance", self=x.var("Mesh", cls=E_CHAR, obj=oc))
    return x.and_(x.call(K_SYS, "IsValid", Object=x.var(MONT)), x.m("EqualEqual_ObjectObject", A=x.var(MONT), B=obj(AN.montage_path("Reload"))),
                  x.call(K_SYS, "IsValid", Object=anim), x.call(E_ANIMI, "Montage_IsPlaying", self=anim, Montage=x.var(MONT)))


def reload_fn():
    """The montage Get Player Montage("Reload") gives kept in PDReloadMont, the shells spent (magazine size - loaded) and the shells to load
    (as many as are spent and she carries); then the shotgun's Reload (it plays the montage); with ours the hand shells onto her Prop_L,
    the shells' materials, and PD Reload Tick every STEP."""
    g = G(); x = X(g, "rl")
    g.n("gm", "call_self", function="Get Player Montage", inp={"montage name": "Reload"})
    oc = lambda: x.var("Owner Character")
    spent = x.subi(x.var("Current MagSize"), x.call(P_GUN, "Get Ammo Count", out="count", self=x.me()))
    have = x.call(P_CPB, "Count Weapon Ammo", out="num", self=oc(), weapon=x.me())
    steps = ["gm", x.setv(MONT, "@gm.montage"), x.setv(SPENT, spent), x.setv(NEED, x.m("Min", A=x.var(SPENT), B=have))]
    g.n("sup", "call_parent", function="Reload", cls=SHOTGUN)
    is_ours = x.br(x.and_(x.call(K_SYS, "IsValid", Object=oc()), x.call(K_SYS, "IsValid", Object=x.var(HANDS[0])),
                          x.m("EqualEqual_ObjectObject", A=x.var(MONT), B=obj(AN.montage_path("Reload")))))
    mesh = x.var("Mesh", cls=E_CHAR, obj=oc())
    att = [x.do(E_SCENE, "K2_AttachToComponent", self=x.var(h), Parent=mesh, SocketName="Prop_L", LocationRule="SnapToTarget",
                RotationRule="SnapToTarget", ScaleRule="KeepWorld", bWeldSimulatedBodies="false") for h in HANDS]
    att.append(x.do(E_SCENE, "K2_SetRelativeLocation", self=x.var(HANDS[1]), NewLocation=x.vec(HAND_L_OFS, 0, 0), bSweep="false", bTeleport="true"))
    g.chain("entry", *steps, "sup", is_ours)
    g.chain(is_ours + ":then", *att, x.do_self(FOLLOW), x.timer(TICK, STEP, loop=True))
    return fn("Reload", graph=g, override=True)


def new_mag_fn():
    """MagIn. Our montage: one shell into the gun (Change Ammo Count(1), Consume Item(ammo, 1)) while it is not full and she carries one;
    no replay (our montage has one MagIn per shell). Otherwise the shotgun's (one shell, then the montage again from Insert)."""
    g = G(); x = X(g, "nm")
    b = x.br(ours(x)); g.n("sup", "call_parent", function="New Mag Installed", cls=SHOTGUN)
    room = x.br(x.and_(x.lti(x.call(P_GUN, "Get Ammo Count", out="count", self=x.me()), x.var("Current MagSize")),
                       x.gti(x.call(P_CPB, "Count Weapon Ammo", out="num", self=x.var("Owner Character"), weapon=x.me()), 0)))
    add = x.do(P_GUN, "Change Ammo Count", self=x.me(), increment="1")
    use = x.do(P_CPB, "Consume Item", self=x.var("Owner Character"), **{"item name": x.call(P_GUN, "Get Ammo Name", out="ammo name", self=x.me()),
                                                                        "num": "1", "destroy weapon": "false"})
    g.chain("entry", b); g.chain(b + ":then", room); g.chain(room + ":then", add, use); g.chain(b + ":else", "sup")
    return fn("New Mag Installed", graph=g, override=True)


def reload_tick_fn():
    """Every STEP while our reload plays, from the montage's position t: the barrel group turned open by poses.bopen_at(t) (OPEN_PHASES,
    smoothstep per phase, as the clip); chamber shell i (R 0, L 1) shown until the ejection, a spent one (i < PDSpent) sliding SHELL_OUT
    back over EJECT and gone, back from the first MagIn on when loaded (i < PDNeed); hand shell i shown from NewMag to the first MagIn when
    one is loaded. When the montage no longer plays (over, blending out, broken off): closed, shells hidden, the timer off."""
    g = G(); x = X(g, "rt")
    oc = lambda: x.var("Owner Character")
    anim = lambda: x.call(E_SKMC, "GetAnimInstance", self=x.var("Mesh", cls=E_CHAR, obj=oc()))
    play = x.br(x.and_(x.call(K_SYS, "IsValid", Object=oc()), x.call(K_SYS, "IsValid", Object=x.var(BARRELS)), ours(x)))
    t = lambda: x.call(E_ANIMI, "Montage_GetPosition", self=anim(), Montage=x.var(MONT))
    def smooth(a, b):
        u = x.maprc(t(), a, b, 0, 1); return x.mul(x.mul(u, u), x.sub(3.0, x.mul(2.0, u)))
    bopen = None
    for a, b, v0, v1 in PO.OPEN_PHASES:
        term = x.mul(smooth(a, b), v1 - v0); bopen = term if bopen is None else x.add(bopen, term)
    rot = lambda deg: x.m("MakeRotator", Roll=deg, Pitch="0.0", Yaw="0.0")
    turn = x.do(E_SCENE, "K2_SetRelativeRotation", self=x.var(BARRELS), NewRotation=rot(x.mul(bopen, D.OPEN_DEG * ROLL_OPEN)), bSweep="false", bTeleport="true")
    e0, e1 = PO.EJECT; t_new = dict(PO.RELOAD_EVENTS)["NewMag"]; t_in = [tt for e, tt in PO.RELOAD_EVENTS if e == "MagIn"][0]
    steps = [turn]
    for i, (sv, hv) in enumerate(zip(SHELLS, HANDS)):
        spent = x.gti(x.var(SPENT), i); need = x.gti(x.var(NEED), i)
        back = x.sel(x.and_(spent, x.lt(t(), e1)), x.mul(x.maprc(t(), e0, e1, 0, 1), PO.SHELL_OUT), 0.0)
        vis = x.or_(x.lt(t(), e1), x.not_(spent), x.and_(x.ge(t(), t_in), need))
        steps += [x.do(E_SCENE, "K2_SetRelativeLocation", self=x.var(sv), NewLocation=x.vec(0, x.mul(back, -1.0), 0), bSweep="false", bTeleport="true"),
                  x.do(E_SCENE, "SetVisibility", self=x.var(sv), bNewVisibility=vis, bPropagateToChildren="false"),
                  x.do(E_SCENE, "SetVisibility", self=x.var(hv), bNewVisibility=x.and_(x.ge(t(), t_new), x.lt(t(), t_in), need), bPropagateToChildren="false")]
    rest = [x.do(E_SCENE, "K2_SetRelativeRotation", self=x.var(BARRELS), NewRotation=rot("0.0"), bSweep="false", bTeleport="true")]
    for v in SHELLS + HANDS:
        rest.append(x.do(E_SCENE, "SetVisibility", self=x.var(v), bNewVisibility="false", bPropagateToChildren="false"))
    rest.append(x.do(K_SYS, "K2_ClearTimer", Object=x.me(), FunctionName=TICK))
    have = x.br(x.call(K_SYS, "IsValid", Object=x.var(BARRELS)))
    g.chain("entry", play); g.chain(play + ":then", *steps); g.chain(play + ":else", have)
    g.chain(have + ":then", *rest); g.chain(have + ":else", x.do(K_SYS, "K2_ClearTimer", Object=x.me(), FunctionName=TICK))
    return fn(TICK, graph=g)


def wall_fn():
    """PD Wall Tick, every WALL_STEP (pd-test-5 1.5; SniperAX's AX Wall Tick): the game takes its wall pose only while aiming, so held
    (not aiming, standing or crouched) the gun went into the wall. With our animations on, the player holding this weapon and not aiming:
    a line along HoldIdle's gun (poses.WALL_FROM -> WALL_TO, her actor's frame); up (A_PD_HoldWall as a dynamic montage in UpperBody,
    looped, blended in and out over WALL_BLEND) when it hits a wall within WALL_ON past the muzzle, down when nothing is hit up to WALL_OFF
    past it. The game's montages (shot, reload, equip; same slot group) stop it; it comes back when none plays. Otherwise (aiming,
    holstered, off) down; a follower or no owner: nothing."""
    g = G(); x = X(g, "wl")
    oc = lambda: x.var("Owner Character")
    a = lambda: x.call(E_SKMC, "GetAnimInstance", self=x.var("Mesh", cls=E_CHAR, obj=oc()))
    mont = lambda: x.var(WALL_MONT)
    player = x.br(x.and_(x.call(K_SYS, "IsValid", Object=oc()),
                         x.m("EqualEqual_ObjectObject", A=oc(), B=x.call(K_GS, "GetPlayerCharacter", PlayerIndex="0"))))
    in_hand = x.m("EqualEqual_ObjectObject", A=x.var("in hand weapon", cls=P_CPB, obj=oc()), B=x.me())
    ok = x.br(x.and_(own(x), in_hand, x.not_(x.var("Wanna Aim", cls=P_CPB, obj=oc()))))
    tf = x.call(E_ACTOR, "GetTransform", self=oc())
    pt = lambda v: x.m("TransformLocation", T=tf, Location=x.vec(*v))
    fx, fy, fz = PO.WALL_FROM; tx, ty, tz = PO.WALL_TO
    ln = math.sqrt((tx - fx) ** 2 + (ty - fy) ** 2 + (tz - fz) ** 2)
    k = (ln + PO.WALL_OFF) / ln
    end = (fx + (tx - fx) * k, fy + (ty - fy) * k, fz + (tz - fz) * k)
    ti, hit, res = x.trace(pt(PO.WALL_FROM), pt(end), ignore=oc())
    hb = x.hit(res)
    near = x.and_(hit, x.le("@%s.Distance" % hb, ln + PO.WALL_ON))
    up = x.setv(WALL_ON, x.or_(near, x.and_(x.var(WALL_ON), hit)))
    down = x.setv(WALL_ON, False)
    plays = lambda: x.and_(x.call(K_SYS, "IsValid", Object=mont()), x.call(E_ANIMI, "Montage_IsPlaying", self=a(), Montage=mont()))
    b_want = x.br(x.var(WALL_ON))
    b_play = x.br(plays())
    free = x.br(x.not_(x.call(K_SYS, "IsValid", Object=x.call(E_ANIMI, "GetCurrentActiveMontage", self=a()))))
    play = x.do(E_ANIMI, "PlaySlotAnimationAsDynamicMontage", self=a(), Asset=obj(PO.anim_path("HoldWall")), SlotNodeName="UpperBody",
                BlendInTime=num(PO.WALL_BLEND), BlendOutTime=num(PO.WALL_BLEND), InPlayRate="1.0", LoopCount="999999",
                BlendOutTriggerTime="-1.0", InTimeToStartMontageAt="0.0")
    keep = x.setv(WALL_MONT, "@%s.ReturnValue" % play)
    b_stop = x.br(plays())
    stop = x.do(E_ANIMI, "Montage_Stop", self=a(), InBlendOutTime=num(PO.WALL_BLEND), Montage=mont())
    g.chain("entry", player)
    g.chain(player + ":then", ok); g.chain(ok + ":then", ti, up, b_want); g.chain(ok + ":else", down, b_want)
    g.chain(b_want + ":then", b_play); g.chain(b_play + ":else", free); g.chain(free + ":then", play, keep)
    g.chain(b_want + ":else", b_stop); g.chain(b_stop + ":then", stop)
    g.chain(player + ":else", x.setv(WALL_ON, False))
    return fn(WALL, graph=g)


def weapon_functions():
    return [own_fn(), follow_fn(), animations_fn(), player_montage_fn(), pump_fn(), reload_fn(), new_mag_fn(), reload_tick_fn(), wall_fn()]
