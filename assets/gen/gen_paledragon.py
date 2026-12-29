"""Generate two independent item classes and the AltUI extra weapon and skin tables (all in /Game/Mod/PaleDragon)."""
import os, sys
sys.path.insert(0,os.path.join(os.environ["ALTUI_DEV"],"assets","gen"))
sys.path[:0] = [os.path.join(os.environ["ALTUI_DEV"],"scripts"),os.path.join(os.path.dirname(__file__),"..")]
import weapon_skins as ws
import skins
from bpdsl import (G, blueprint, fn, param, var, datatable, write, E_ACTOR, P_ITEM_S, K_SYS, K_MATH, K_GS,
                   P_WEAPONTBL_S, P_GUN, P_WEAPON, P_PICKABLE, P_PICKABLE_ACTOR, P_CPB, P_GUN_S)
import modui as mu
import pd_anim as PA
MOD = "/Game/Mod/PaleDragon"
ROW = "PD_PaleDragon"
GUN = "/Game/Project/Actors/Weapons/Weapon_Shotgun"
PICKUP = "/Game/Project/Actors/Items/Item_Shotgun"
WEAPON = MOD+"/Weapon_"+ROW
ITEM = MOD+"/Item_"+ROW
MODEL = MOD+"/SM_PaleDragon.SM_PaleDragon"
ICON = MOD+"/T_PD_Icon.T_PD_Icon"
HUD_SPRITE = MOD+"/SP_PD_Hud.SP_PD_Hud"   # white silhouette (tools/hud_icon.py) as PaperSprite
SPRITE = "object:/Script/Paper2D.PaperSprite"
ICON_FN = "Get Weapon Icon"
SHOW = "show static mesh"
VISIBLE = [param("visible","bool")]
# The game's shotgun: Weapon Damage 1.0, one load = 9 pellets in an 8 degree cone plus a straight
# penetrating slug (damage + 0.2). Pale Dragon has only two shells, so it hits twice as hard per pellet
# and fires one load per barrel.
DAMAGE = 2.0
LOADS = 2
RESET = "Reset Default Attributes"
BALLISTIC = "Create Ballistic"
BALLISTIC_IN = [param("forward","struct:/Script/CoreUObject.Vector"),param("Muzzle Location","struct:/Script/CoreUObject.Vector")]
# Weapon light (mod page toggle "Weapon light"). Weapon_Base.Init spawns the game's lamp (WeaponLight_C, a Flashlight_C) into
# the variable Flashlight on "Socket Flashlight" for Jodi; Jodi's "use flashlight" asks the gun Has Flashlight (while aiming) and
# Try to Switch Flashlight Power (successed: the gun's lamp is used, else her hand flashlight). Signatures as in the game.
FLASH = "/Game/Project/Actors/Misc/Flashlight"          # the game's Flashlight_C (the kit has an empty stand-in)
HAS, TRY, SETVIS, ISVIS = "Has Flashlight", "Try to Switch Flashlight Power", "Set Visible", "is visible"
TRY_IN = [param("power on","bool"),param("sound","bool")]
TRY_OUT = [param("successed","bool")]
LIGHT_ON, APPLY = "PD Light On", "PD Apply Light"       # own functions of the gun
LIT = "PDLitWhenOff"   # the lamp was lit when the setting went off: Jodi still counts it as her light in use
SETTINGS = MOD+"/BP_PD_Settings"                        # the page's actor (Blueprint Loader), keeps LightOn in SG_PD
SG = MOD+"/SG_PD"
SLOT = "PaleDragon"
LIGHT_KEY = "WeaponLight"
LIGHT_VAR = "LightOn"
# Page buttons (as Ragnarök): a Pale Dragon (Jodi's Got A Gun, the game equips it as any new gun) and AMMO_GIFT shells of the
# game's shotgun ammo into the backpack (Put Item to Bag)
GIVE_GUN, GIVE_AMMO = "GiveGun", "GiveAmmo"
AMMO = "ShotgunAmmo"
AMMO_GIFT = 30
BUTTONS = [(GIVE_GUN, "Get Pale Dragon"), (GIVE_AMMO, "Get %d shells" % AMMO_GIFT)]
BPL_STRUCT = "/Game/Mod/TKA_BlueprintLoader/BlueprintToLoad_Struct"   # the Blueprint Loader's row structure (kit stand-in)


def classname(path):
    return path+"."+path.rsplit("/",1)[1]+"_C"


def name_fn():
    # Gun_Base decides the ammunition and capacity before it shows the gun.
    g = G()
    g.lit_name("nm",ROW)
    g.link("nm.ReturnValue","return.name")
    return fn("Get Weapon Name",outputs=[param("name","name")],pure=True,graph=g,override=True)


def icon_fn():
    # HUD bottom right (PlayingHud) and the weapon wheel: our white silhouette instead of the shotgun's.
    g = G()
    g.n("r","return",inp={"WeaponIcon":HUD_SPRITE})
    g.chain("entry","r")
    return fn(ICON_FN,outputs=[param("WeaponIcon",SPRITE)],pure=True,graph=g,override=True)


def display(gun):
    g = G()
    g.self_("me")
    g.call("cs",E_ACTOR,"K2_GetComponentsByClass",inp={"self":"@me.self","ComponentClass":P_PICKABLE})
    g.foreach("fe","@cs.ReturnValue")
    g.cast("cp",P_PICKABLE,"@fe.Array Element",pure=False,miss="ignore")
    comp = "@cp.AsItem Comp Pickable"
    g.set("sn","Item Name",cls=P_PICKABLE,inp={"self":comp,"Item Name":ROW})
    g.call("sm","/Script/Engine.StaticMeshComponent","SetStaticMesh",inp={"self":comp,"NewMesh":MODEL})
    if gun:
        # Keep the inherited animation component for gameplay sockets. Its
        # visuals stay hidden even when the game requests the animated gun.
        g.n("sup","call_parent",function=SHOW,cls=P_GUN,inp={"visible":"true"})
    else:
        g.n("sup","call_parent",function="on Begin Play",cls=P_PICKABLE_ACTOR)
    g.chain("entry","sup","fe")
    g.chain("fe","cp","sn","sm")
    # the break action (pd_anim.py): the barrel group on socket Hinge (and the gun's shells, its skin follower)
    (PA.show_parts if gun else PA.pickup_parts)(g, "fe:Completed")
    return fn(SHOW if gun else "on Begin Play",inputs=VISIBLE if gun else (),graph=g,override=True)


def damage_fn():
    # Apply Extra Attributes calls this first, then current weapon damage = extra damage + Weapon Damage.
    g = G()
    g.n("sup","call_parent",function=RESET,cls=GUN)
    g.set("wd","Weapon Damage",inp={"Weapon Damage":repr(DAMAGE)})
    g.chain("entry","sup","wd")
    return fn(RESET,graph=g,override=True)


def loads_fn():
    # One shotgun load per barrel: the game's own Create Ballistic, LOADS times.
    g = G()
    ids = ["load%d" % i for i in range(LOADS)]
    for i in ids:
        g.n(i,"call_parent",function=BALLISTIC,cls=GUN,
            inp={"forward":"@entry.forward","Muzzle Location":"@entry.Muzzle Location"})
    g.chain("entry",*ids)
    return fn(BALLISTIC,inputs=BALLISTIC_IN,graph=g,override=True)


def light_on_fn():
    """PD Light On: the page's setting from the level's BP_PD_Settings; without one (no Blueprint Loader) on, as the game."""
    g = G()
    g.call("ga", K_GS, "GetActorOfClass", inp={"ActorClass": classname(SETTINGS)})
    g.cast("cs", SETTINGS, "@ga.ReturnValue", pure=True)
    g.call("iv", K_SYS, "IsValid", inp={"Object": "@cs.AsBP_PD_Settings"})
    g.branch("b", "@iv.ReturnValue")
    g.get("gl", LIGHT_VAR, cls=SETTINGS); g.link("cs.AsBP_PD_Settings", "gl.self")
    g.n("r", "return", inp={"on": "@gl." + LIGHT_VAR})
    g.n("r2", "return_new", inp={"on": "true"})
    g.chain("entry", "ga", "b"); g.chain("b:then", "r"); g.chain("b:else", "r2")   # GetActorOfClass is an exec node in BPGen
    return fn(LIGHT_ON, outputs=[param("on","bool")], pure=True, graph=g)


def my_light_on(g, id):
    g.self_(id + "_me"); g.call(id, classname(WEAPON), LIGHT_ON, inp={"self": "@%s_me.self" % id})
    return "@%s.on" % id


def has_fn():
    """Has Flashlight: the game's IsValid(Flashlight), and only while the setting is on (or the lamp was still lit when it went
    off, so that Jodi's next key press can switch it off in her books)."""
    g = G()
    g.get("gf", "Flashlight"); g.call("iv", K_SYS, "IsValid", inp={"Object": "@gf.Flashlight"})
    g.get("gw", LIT); g.call("or", K_MATH, "BooleanOR", inp={"A": my_light_on(g, "lo"), "B": "@gw." + LIT})
    g.call("and", K_MATH, "BooleanAND", inp={"A": "@iv.ReturnValue", "B": "@or.ReturnValue"})
    g.n("r", "return", inp={"yes": "@and.ReturnValue"})
    g.chain("entry", "r")
    return fn(HAS, outputs=[param("yes","bool")], pure=True, graph=g, override=True)


def try_fn():
    """Try to Switch Flashlight Power: the game's while the setting is on. Off: the lamp is already dark and hidden (PD Apply
    Light); switching off succeeds once if it was lit when the setting went off (Jodi's Using Flashlight goes false), anything
    else fails, so Jodi takes her hand flashlight as with a gun without lamp."""
    g = G()
    g.branch("b", my_light_on(g, "lo"))
    g.n("sup", "call_parent", function=TRY, cls=P_WEAPON, inp={"power on": "@entry.power on", "sound": "@entry.sound"})
    g.n("r", "return", inp={"successed": "@sup.successed"})
    g.call("np", K_MATH, "Not_PreBool", inp={"A": "@entry.power on"})
    g.get("gw", LIT); g.call("ok", K_MATH, "BooleanAND", inp={"A": "@np.ReturnValue", "B": "@gw." + LIT})
    g.branch("bo", "@ok.ReturnValue")
    g.set("c1", LIT, inp={LIT: "false"}); g.n("r1", "return_new", inp={"successed": "true"})
    g.set("c2", LIT, inp={LIT: "false"}); g.n("r2", "return_new", inp={"successed": "false"})
    g.chain("entry", "b"); g.chain("b:then", "sup", "r"); g.chain("b:else", "bo")
    g.chain("bo:then", "c1", "r1"); g.chain("bo:else", "c2", "r2")
    return fn(TRY, inputs=TRY_IN, outputs=TRY_OUT, graph=g, override=True)


def set_visible_fn():
    """Set Visible: the game's first (it shows or hides the lamp with the gun), then the setting again; holstered forgets LIT."""
    g = G()
    g.n("sup", "call_parent", function=SETVIS, cls=P_WEAPON, inp={"visible": "@entry.visible"})
    g.get("gw", LIT); g.call("and", K_MATH, "BooleanAND", inp={"A": "@gw." + LIT, "B": "@entry.visible"})
    g.set("sw", LIT, inp={LIT: "@and.ReturnValue"})
    g.self_("me"); g.call("ap", classname(WEAPON), APPLY, inp={"self": "@me.self"})
    g.chain("entry", "sup", "sw", "ap")
    return fn(SETVIS, inputs=VISIBLE, graph=g, override=True)


def apply_fn():
    """PD Apply Light: the setting onto the lamp, at once. Off: remember whether it was lit, then the lamp's own Set Visible(false)
    (hidden and powered off). On: the lamp's Set Visible with the gun's visibility, relit if it was lit when it went off."""
    g = G()
    g.get("gf", "Flashlight"); g.call("iv", K_SYS, "IsValid", inp={"Object": "@gf.Flashlight"}); g.branch("b0", "@iv.ReturnValue")
    g.branch("b1", my_light_on(g, "lo"))
    g.self_("me"); g.call("vis", classname(WEAPON), ISVIS, inp={"self": "@me.self"})
    g.call("fon", FLASH, SETVIS, inp={"self": "@gf.Flashlight", "visiible": "@vis.visible"})
    g.get("gw", LIT); g.call("rl", K_MATH, "BooleanAND", inp={"A": "@gw." + LIT, "B": "@vis.visible"}); g.branch("b2", "@rl.ReturnValue")
    g.call("pw", FLASH, "Switch Power", inp={"self": "@gf.Flashlight", "power on": "true", "sound": "false"})
    g.set("c1", LIT, inp={LIT: "false"}); g.set("c2", LIT, inp={LIT: "false"})
    g.call("ip", FLASH, "Is Power On", inp={"self": "@gf.Flashlight"})
    g.get("gw2", LIT); g.call("or", K_MATH, "BooleanOR", inp={"A": "@gw2." + LIT, "B": "@ip.yes"})
    g.set("sl", LIT, inp={LIT: "@or.ReturnValue"})
    g.call("foff", FLASH, SETVIS, inp={"self": "@gf.Flashlight", "visiible": "false"})
    g.chain("entry", "b0"); g.chain("b0:then", "b1")
    g.chain("b1:then", "fon", "b2"); g.chain("b2:then", "pw", "c1"); g.chain("b2:else", "c2")
    g.chain("b1:else", "sl", "foff")
    return fn(APPLY, graph=g)


def weapon_light_fns():
    return [light_on_fn(), has_fn(), try_fn(), set_visible_fn(), apply_fn()]


def settings_value_fn():
    """Get AltUI Value(Key): WeaponLight and OwnAnims 1 or 0; anything else 0."""
    g = G()
    g.get("gl", LIGHT_VAR); g.call("lf", K_MATH, "SelectFloat", inp={"A": "1.0", "B": "0.0", "bPickA": "@gl." + LIGHT_VAR})
    g.get("go", PA.OWN_VAR); g.call("of", K_MATH, "SelectFloat", inp={"A": "1.0", "B": "0.0", "bPickA": "@go." + PA.OWN_VAR})
    g.call("k", K_MATH, "EqualEqual_NameName", inp={"A": "@entry.Key", "B": LIGHT_KEY})
    g.call("ko", K_MATH, "EqualEqual_NameName", inp={"A": "@entry.Key", "B": PA.OWN_KEY})
    g.call("vo", K_MATH, "SelectFloat", inp={"A": "@of.ReturnValue", "B": "0.0", "bPickA": "@ko.ReturnValue"})
    g.call("v", K_MATH, "SelectFloat", inp={"A": "@lf.ReturnValue", "B": "@vo.ReturnValue", "bPickA": "@k.ReturnValue"})
    g.n("r", "return", inp={"Value": "@v.ReturnValue"}); g.chain("entry", "r")
    return fn(mu.GET_VALUE, graph=g)


def settings_save_fn():
    g = G()
    # CreateSaveGameObject returns the class it was given (DeterminesOutputType)
    g.call("mk", K_GS, "CreateSaveGameObject", inp={"SaveGameClass": classname(SG)})
    g.get("gl", LIGHT_VAR); g.set("s", LIGHT_VAR, cls=SG, inp={"self": "@mk.ReturnValue", LIGHT_VAR: "@gl." + LIGHT_VAR})
    g.get("go", PA.OWN_VAR); g.set("so", PA.OWN_VAR, cls=SG, inp={"self": "@mk.ReturnValue", PA.OWN_VAR: "@go." + PA.OWN_VAR})
    g.call("sv", K_GS, "SaveGameToSlot", inp={"SaveGameObject": "@mk.ReturnValue", "SlotName": SLOT, "UserIndex": "0"})
    g.chain("entry", "mk", "s", "so", "sv")
    return fn("Save", graph=g)


def settings_push_fn():
    """Every Pale Dragon in the level applies the setting (PD Apply Light)."""
    g = G()
    g.call("all", K_GS, "GetAllActorsOfClass", inp={"ActorClass": classname(WEAPON)})
    g.foreach("fe", "@all.OutActors")
    g.cast("cw", WEAPON, "@fe.Array Element", pure=False, miss="ignore")
    g.call("ap", classname(WEAPON), APPLY, inp={"self": "@cw.AsWeapon_PD_PaleDragon"})
    g.chain("entry", "all", "fe"); g.chain("fe", "cw", "ap")
    return fn("Push", graph=g)


def settings_events():
    """BeginPlay: the saved setting (SG_PD), then pushed (a gun drawn before the loader spawned this actor). On AltUI Changed:
    WeaponLight from the page, saved, pushed."""
    g = G()
    g.event("bp", E_ACTOR, "ReceiveBeginPlay")
    g.call("ex", K_GS, "DoesSaveGameExist", inp={"SlotName": SLOT, "UserIndex": "0"}); g.branch("bex", "@ex.ReturnValue")
    g.call("ld", K_GS, "LoadGameFromSlot", inp={"SlotName": SLOT, "UserIndex": "0"})
    g.cast("csg", SG, "@ld.ReturnValue", pure=False, miss="ignore")
    g.get("lg", LIGHT_VAR, cls=SG); g.link("csg.AsSG_PD", "lg.self"); g.set("ls", LIGHT_VAR, inp={LIGHT_VAR: "@lg." + LIGHT_VAR})
    # OwnAnims: a save from before it existed loads the class default (on)
    g.get("lo", PA.OWN_VAR, cls=SG); g.link("csg.AsSG_PD", "lo.self"); g.set("lso", PA.OWN_VAR, inp={PA.OWN_VAR: "@lo." + PA.OWN_VAR})
    g.self_("me")
    g.call("p1", classname(SETTINGS), "Push", inp={"self": "@me.self"}); g.call("p2", classname(SETTINGS), "Push", inp={"self": "@me.self"})
    g.chain("bp", "ex", "bex"); g.chain("bex:then", "ld", "csg", "ls", "lso", "p1"); g.chain("bex:else", "p2")
    g.event("oc", mu.INTERFACE_CLASS, mu.ON_CHANGED)
    g.call("k", K_MATH, "EqualEqual_NameName", inp={"A": "@oc.Key", "B": LIGHT_KEY}); g.branch("bk", "@k.ReturnValue")
    g.call("gt", K_MATH, "Greater_FloatFloat", inp={"A": "@oc.Value", "B": "0.5"}); g.set("so", LIGHT_VAR, inp={LIGHT_VAR: "@gt.ReturnValue"})
    g.call("sv", classname(SETTINGS), "Save", inp={"self": "@me.self"}); g.call("p3", classname(SETTINGS), "Push", inp={"self": "@me.self"})
    g.chain("oc", "bk"); g.chain("bk:then", "so", "sv", "p3")
    # Own animations: kept and saved; the weapon reads it live (PD Own Anims), the hold poses from the next draw
    g.call("kw", K_MATH, "EqualEqual_NameName", inp={"A": "@oc.Key", "B": PA.OWN_KEY}); g.branch("bw", "@kw.ReturnValue")
    g.call("gw", K_MATH, "Greater_FloatFloat", inp={"A": "@oc.Value", "B": "0.5"}); g.set("sow", PA.OWN_VAR, inp={PA.OWN_VAR: "@gw.ReturnValue"})
    g.call("sv2", classname(SETTINGS), "Save", inp={"self": "@me.self"})
    g.chain("bk:else", "bw"); g.chain("bw:then", "sow", "sv2")
    give_events(g, "bw:else")
    return g


def give_events(g, prev):
    """The page's buttons: Got A Gun with Pale Dragon's Gun_Struct, and AMMO_GIFT shotgun shells into the backpack."""
    g.call("pc", K_GS, "GetPlayerCharacter", inp={"WorldContextObject": "@me.self", "PlayerIndex": "0"})
    g.cast("cp", P_CPB, "@pc.ReturnValue", pure=True)
    jodi = "@cp.AsCharacter Player Base"
    g.call("kg", K_MATH, "EqualEqual_NameName", inp={"A": "@oc.Key", "B": GIVE_GUN}); g.branch("bg", "@kg.ReturnValue")
    g.make("gs", P_GUN_S, GunName=ROW)
    g.call("gun", P_CPB, "Got A Gun", inp={"self": jodi, "Gun Data": "@gs.Gun_Struct"})
    g.call("ka", K_MATH, "EqualEqual_NameName", inp={"A": "@oc.Key", "B": GIVE_AMMO}); g.branch("ba", "@ka.ReturnValue")
    g.call("put", P_CPB, "Put Item to Bag", inp={"self": jodi, "item name": AMMO, "num": str(AMMO_GIFT), "is clothing": "false", "fx": "true"})
    g.chain(prev, "bg"); g.chain("bg:then", "gun"); g.chain("bg:else", "ba"); g.chain("ba:then", "put")


def sig(f):
    return {k: v for k, v in f.items() if k != "graph"}


def settings_classes():
    """First the two classes with signatures only (the gun and BP_PD_Settings call each other), then the save, then the graphs."""
    light = [var(LIGHT_VAR, "bool", default="true"),   # default on: the game's behaviour until the player switches it off
             var(PA.OWN_VAR, "bool", default="true")]  # own animations, default on (owner 2026-12-27)
    actor = lambda fns, eg=None: blueprint(SETTINGS, E_ACTOR, interfaces=[mu.INTERFACE], variables=light, functions=fns, event_graph=eg)
    sfns = [settings_value_fn(), settings_save_fn(), settings_push_fn()]
    return [blueprint(SG, "/Script/Engine.SaveGame", variables=light),
            actor([sig(f) for f in sfns]),
            blueprint(WEAPON, GUN, variables=[var(LIT, "bool")] + PA.weapon_vars(), functions=[sig(light_on_fn()), sig(apply_fn())]),
            actor(sfns, settings_events())]


def tex(skin_id, suffix):
    """The Unreal path of a skin texture: all of them sit with the gun (one pak = one mod = one folder)."""
    name = "T_PD_%s_%s" % (skin_id, suffix)
    return "%s/%s.%s" % (MOD, name, name)


def skin_row(skin_id):
    """Skin row names carry the PD_ prefix: AltUI keys skins by row name alone, across all weapon mods."""
    return "PD_" + skin_id


def skin_tables():
    rows = {skin_row(s["id"]): dict(Weapon=ROW, Caption=s["caption"], MainTex=tex(s["id"], "D"), NormalTex=tex(s["id"], "N"),
                          MetallicTex=tex(s["id"], "M"), Icon=tex(s["id"], "Tile")) for s in skins.SKINS if s["id"] != "Original"}
    return [datatable(MOD+"/"+ws.TABLE_NAME,ws.STRUCT_PATH,rows=rows)]


def page_tables():
    # Mods-tab page: the skin (WeaponSkin, kept by AltUI itself in WeaponSkins) and the toggle "Weapon light", which
    # BP_PD_Settings answers and keeps (spawned in every level by the Blueprint Loader's row)
    return [datatable(MOD+"/"+mu.ENTRIES_TABLE, mu.ENTRY_STRUCT,
                      rows={"PD_Skins": {"Caption": "Pale Dragon", "Actor": classname(SETTINGS), "Order": 0}}),
            datatable(MOD+"/"+mu.FIELDS_TABLE, mu.FIELD_STRUCT,
                      rows=field_rows()),
            datatable(MOD+"/TKA_BlueprintLoader", BPL_STRUCT, rows={"PaleDragon": {"Actor Class": classname(SETTINGS)}})]


def field_rows():
    """Buttons on top (as Ragnarök), then the skin, then the weapon light."""
    rows = {"PD_" + k: {"Entry": "PD_Skins", "Key": k, "Type": "Button", "Label": label, "Order": i} for i, (k, label) in enumerate(BUTTONS)}
    n = len(BUTTONS)
    rows["PD_Skin"] = {"Entry": "PD_Skins", "Key": ROW, "Type": "WeaponSkin", "Label": "Skin", "Order": n, "PicDefault": tex("Original", "Tile")}
    rows["PD_Light"] = {"Entry": "PD_Skins", "Key": LIGHT_KEY, "Type": "Toggle", "Label": "Weapon light", "Order": n + 1}
    rows["PD_Own"] = {"Entry": "PD_Skins", "Key": PA.OWN_KEY, "Type": "Toggle", "Label": "Own animations", "Order": n + 2}
    return rows


def build():
    item = dict(Caption="Pale Dragon",Description="A silver double-barrel shotgun with ivory dragons on white lacquer. Holds two shells.",
                Weight=180,IsConsumable=False,NumberOfPick=1,ItemClass="NewEnumerator3",Flag=2,Icon=ICON,
                HyperBoxGroup="Weapon",Tag="None",ActorClass=classname(ITEM),InteractiveClass=classname(WEAPON),
                UnequipWeapon=True,DefaultShortcutGroup=0,Price=920,Level=0)
    # Icon: the score screen (StatisticRow_Weapon) takes the weapon picture from this WeaponTable row, not from the gun
    gun = dict(Ammo="ShotgunAmmo",DefaultMagSize=2,Flag=1,AmmoBoxSize=30,Icon=HUD_SPRITE)
    return [
        # Editor-only signatures. The game supplies the implementations.
        # remove_functions: a "Reload" an earlier trial put on the kit's Weapon_Base (2026-12-27) collides with the one the shared kit has on
        # Weapon_Gun_Base (SniperAX's stand-in); the kit trap SniperAX's notes describe
        blueprint(P_WEAPON,mode="augment",remove_functions=["Reload"],variables=[var("Weapon Damage","float"),var("Flashlight","object:"+FLASH)]+PA.stub_weapon_vars(),
                  functions=PA.stub_weapon_functions()+[fn(ICON_FN,outputs=[param("WeaponIcon",SPRITE)],pure=True),fn(HAS,outputs=[param("yes","bool")],pure=True),
                             fn(TRY,inputs=TRY_IN,outputs=TRY_OUT),fn(ISVIS,outputs=[param("visible","bool")],pure=True)]),
        blueprint(FLASH,mode="augment",functions=[fn(SETVIS,inputs=[param("visiible","bool")]),fn("Switch Power",inputs=TRY_IN),
                                                  fn("Is Power On",outputs=[param("yes","bool")],pure=True)]),
        blueprint(P_GUN,mode="augment",functions=[fn(SHOW,inputs=VISIBLE),fn(RESET),fn(BALLISTIC,inputs=BALLISTIC_IN)]+PA.stub_gun_functions(),
                  variables=PA.stub_gun_vars()),
        blueprint(P_CPB,mode="augment",functions=PA.stub_cpb_functions(),variables=PA.stub_cpb_vars()),
        # Declaring the shotgun's own Create Ballistic binds the parent call to Weapon_Shotgun_C (9 pellets + slug),
        # not to Weapon_Gun_Base_C (one bullet). Reset Default Attributes the shotgun does not override.
        blueprint(GUN,P_GUN,functions=[fn(BALLISTIC,inputs=BALLISTIC_IN,override=True)]+PA.stub_shotgun_functions(),
                  variables=PA.stub_shotgun_vars()),
        blueprint(PICKUP,P_PICKABLE_ACTOR),
        *PA.montages(),     # the weapon names them
        *settings_classes(),
        blueprint(WEAPON,GUN,variables=[var(LIT,"bool")]+PA.weapon_vars(),
                  functions=[name_fn(),icon_fn(),display(True),damage_fn(),loads_fn(),*weapon_light_fns(),*PA.weapon_functions()]),
        blueprint(ITEM,PICKUP,functions=[display(False)]),
        datatable(MOD+"/TKA_Mod_Table","/Game/Project/Tables/DLC_Struct",
                  rows={"PaleDragon":dict(Caption="Pale Dragon",Desc="A two-shot shotgun with carved ivory dragons",Version=.1,Tables=[])}),
        datatable(MOD+"/Mod_ExtraItemTable",P_ITEM_S,rows={ROW:item}),
        datatable(MOD+"/Mod_ExtraWeaponTable",P_WEAPONTBL_S,rows={ROW:gun}),
        *skin_tables(),
        *page_tables()]


if __name__=="__main__":
    write(os.path.join(os.path.dirname(__file__),"..","92_paledragon.json"),build())
