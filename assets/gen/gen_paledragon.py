"""Generate two independent item classes and the AltUI extra weapon tables."""
import os, sys
sys.path.insert(0,os.path.join(os.environ["ALTUI_DEV"],"assets","gen"))
from bpdsl import (G, blueprint, fn, param, var, datatable, write, E_ACTOR, P_ITEM_S,
                   P_WEAPONTBL_S, P_GUN, P_WEAPON, P_PICKABLE, P_PICKABLE_ACTOR)
MOD = "/Game/Mod/PaleDragon"
ROW = "PD_PaleDragon"
GUN = "/Game/Project/Actors/Weapons/Weapon_Shotgun"
PICKUP = "/Game/Project/Actors/Items/Item_Shotgun"
WEAPON = MOD+"/Weapon_"+ROW
ITEM = MOD+"/Item_"+ROW
MODEL = MOD+"/SM_PaleDragon.SM_PaleDragon"
ICON = MOD+"/T_PD_Icon.T_PD_Icon"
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


def classname(path):
    return path+"."+path.rsplit("/",1)[1]+"_C"


def name_fn():
    # Gun_Base decides the ammunition and capacity before it shows the gun.
    g = G()
    g.lit_name("nm",ROW)
    g.link("nm.ReturnValue","return.name")
    return fn("Get Weapon Name",outputs=[param("name","name")],pure=True,graph=g,override=True)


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


def build():
    item = dict(Caption="Pale Dragon",Description="A silver double-barrel shotgun with ivory dragons on white lacquer. Holds two shells.",
                Weight=180,IsConsumable=False,NumberOfPick=1,ItemClass="NewEnumerator3",Flag=2,Icon=ICON,
                HyperBoxGroup="Weapon",Tag="None",ActorClass=classname(ITEM),InteractiveClass=classname(WEAPON),
                UnequipWeapon=True,DefaultShortcutGroup=0,Price=920,Level=0)
    gun = dict(Ammo="ShotgunAmmo",DefaultMagSize=2,Flag=1,AmmoBoxSize=30)
    return [
        # Editor-only signatures. The game supplies the implementations.
        blueprint(P_WEAPON,mode="augment",variables=[var("Weapon Damage","float")]),
        blueprint(P_GUN,mode="augment",functions=[fn(SHOW,inputs=VISIBLE),fn(RESET),fn(BALLISTIC,inputs=BALLISTIC_IN)]),
        # Declaring the shotgun's own Create Ballistic binds the parent call to Weapon_Shotgun_C (9 pellets + slug),
        # not to Weapon_Gun_Base_C (one bullet). Reset Default Attributes the shotgun does not override.
        blueprint(GUN,P_GUN,functions=[fn(BALLISTIC,inputs=BALLISTIC_IN,override=True)]),
        blueprint(PICKUP,P_PICKABLE_ACTOR),
        blueprint(WEAPON,GUN,functions=[name_fn(),display(True),damage_fn(),loads_fn()]),
        blueprint(ITEM,PICKUP,functions=[display(False)]),
        datatable(MOD+"/TKA_Mod_Table","/Game/Project/Tables/DLC_Struct",
                  rows={"PaleDragon":dict(Caption="Pale Dragon",Desc="A two-shot shotgun with carved ivory dragons",Version=.1,Tables=[])}),
        datatable(MOD+"/Mod_ExtraItemTable",P_ITEM_S,rows={ROW:item}),
        datatable(MOD+"/Mod_ExtraWeaponTable",P_WEAPONTBL_S,rows={ROW:gun})]


if __name__=="__main__":
    write(os.path.join(os.path.dirname(__file__),"..","92_paledragon.json"),build())
