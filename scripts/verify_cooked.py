"""Check the packed mod in isolation, including the absence of replacement assets."""
import os, sys, json, tempfile, subprocess
from pathlib import Path
root = Path(__file__).resolve().parents[1]
tools = Path(os.environ["ALTUI_DEV"])/"scripts"
sys.path[:0] = [str(tools),str(root/"assets"),str(root/"assets/gen")]
from design import SOCKETS, SOCKET_ROT, BARREL_SOCKETS, game_space, barrel_local
from gen_paledragon import ROW, GUN, PICKUP, WEAPON, ITEM, SETTINGS, SG, LIGHT_KEY, skin_row
from uasset_props import dump, read_summary
import pd_anim as PA


def verify(folder):
    import skins
    # a pak with one folder mounts at that folder, so the files come out flat
    gun = folder if (folder/"TKA_Mod_Table.uasset").exists() else next(p for p in folder.rglob("PaleDragon") if p.is_dir())
    expected = {"TKA_Mod_Table","Mod_ExtraItemTable","Mod_ExtraWeaponTable","Mod_WeaponSkin","AltUI_Entries","AltUI_Fields","SM_PaleDragon","SM_PD_Barrels","SM_PD_Shell","M_PD_ShellHull","M_PD_ShellBrass","M_PD_Skin",
                "T_PD_Icon","T_PD_Hud","SP_PD_Hud",Path(WEAPON).name,Path(ITEM).name,
                Path(SETTINGS).name,Path(SG).name,"TKA_BlueprintLoader"} \
               | {"T_PD_%s_%s" % (s["id"], x) for s in skins.SKINS for x in ("D","N","M","Tile")}
    found = {f.stem for f in gun.iterdir() if f.is_file()}
    assert found == expected, found ^ expected
    others = [s["id"] for s in skins.SKINS if s["id"] != "Original"]
    for stem in ["T_PD_%s_D" % s["id"] for s in skins.SKINS]:
        base = gun / stem
        big = sum(p.stat().st_size for p in base.parent.glob(stem + ".u*"))
        assert big > 2_000_000, (stem, big)      # a 2048² BC1 with mips is ~2.8 MB; 1024² would be ~0.7 MB (M is 1024² on purpose)
    frows = dump(str(gun/"AltUI_Fields.uasset"))["AltUI_Fields"]["rows"]
    assert set(frows) == {"PD_Skin", "PD_Light", "PD_Own", "PD_GiveGun", "PD_GiveAmmo"}, list(frows)
    own = {k.split("_")[0]: v for k, v in frows["PD_Own"].items()}
    assert own["Type"] == "Toggle" and own["Key"] == PA.OWN_KEY, own
    # the animations (spec 2026-12-27): sequences A_PD_*, montages AM_PD_* in Mod/PaleDragon/Anim
    from paledragon import poses as PO, anims as AN
    anim = gun / "Anim"
    want = {"A_PD_" + n for n, _, _ in PO.CLIPS} | {"AM_PD_" + n for n, _, _, _ in AN.MONTAGES}
    have = {f.stem for f in anim.iterdir() if f.suffix == ".uasset"}
    assert have == want, have ^ want
    for name, slot, _, _ in AN.MONTAGES:
        m = dump(str(anim / ("AM_PD_" + name + ".uasset")))
        mp = m["AM_PD_" + name]["props"]
        assert [t["SlotName"] for t in mp["SlotAnimTracks"]] == [slot], (name, mp["SlotAnimTracks"])
        events = sorted(v["props"].get("Event") for k, v in m.items() if k.startswith("CharacterEvent_Notify_C"))
        assert events == sorted(e for e, _ in AN.EVENTS[name]), (name, events)
    fire = dump(str(anim / "A_PD_Fire.uasset"))["A_PD_Fire"]["props"]
    assert "AAT_LocalSpaceBase" in str(fire.get("AdditiveAnimType")), fire.get("AdditiveAnimType")
    for k in ("PD_GiveGun", "PD_GiveAmmo"):
        b = {x.split("_")[0]: v for x, v in frows[k].items()}
        assert b["Type"] == "Button" and b["Key"] == k[3:], b
    field = {k.split("_")[0]: v for k, v in frows["PD_Skin"].items()}
    assert field["Type"] == "WeaponSkin", field
    light = {k.split("_")[0]: v for k, v in frows["PD_Light"].items()}
    assert light["Type"] == "Toggle" and light["Key"] == LIGHT_KEY and light["Order"] > field["Order"], light
    erow = json.dumps(dump(str(gun/"AltUI_Entries.uasset"))["AltUI_Entries"]["rows"], default=str)
    assert Path(SETTINGS).name + "_C" in erow, erow          # the entry's Actor
    lrow = json.dumps(dump(str(gun/"TKA_BlueprintLoader.uasset")), default=str)
    assert Path(SETTINGS).name + "_C" in lrow, "loader row does not name BP_PD_Settings"
    _, snames, simports, sexports, _ = read_summary(str(gun/(Path(SETTINGS).name+".uasset")))
    assert "BPI_AltUIMod_C" in {i[3] for i in simports}, "BP_PD_Settings without BPI_AltUIMod"
    assert {"Get AltUI Value", "Save", "Push"} <= {e[0] for e in sexports}, [e[0] for e in sexports]
    assert "PD Apply Light" in snames and LIGHT_KEY in snames
    assert {"Got A Gun", "Put Item to Bag", "ShotgunAmmo", "GiveGun", "GiveAmmo"} <= set(snames), "page buttons"
    rows = dump(str(gun/"Mod_WeaponSkin.uasset"))["Mod_WeaponSkin"]["rows"]
    assert list(rows) == [skin_row(i) for i in others], list(rows)
    for i in others:
        r = {k.split("_")[0]: v for k, v in rows[skin_row(i)].items()}
        assert r["Weapon"] == ROW and r["MainTex"] == "import:T_PD_%s_D (Texture2D)" % i, r
        assert r["Icon"] == "import:T_PD_%s_Tile (Texture2D)" % i, r
    _, mnames, _, _, _ = read_summary(str(gun/"M_PD_Skin.uasset"))
    assert {"MainTex","NormalTex","MetallicTex","GlowStrength"} <= set(mnames), "M_PD_Skin parameters"
    folder = gun

    def row(table):
        rows = dump(str(folder/(table+".uasset")))[table]["rows"]
        assert set(rows)=={ROW}, rows.keys()
        return {k.split("_")[0]:v for k,v in rows[ROW].items()}

    item = row("Mod_ExtraItemTable")
    gun = row("Mod_ExtraWeaponTable")
    assert item["Caption"]["text"]=="Pale Dragon",item
    assert item["Flag"]==2 and item["UnequipWeapon"] and item["DefaultShortcutGroup"]==0,item
    assert item["Icon"]=="import:T_PD_Icon (Texture2D)"
    assert gun["Icon"]=="import:SP_PD_Hud (PaperSprite)",gun   # score screen (StatisticRow_Weapon) reads it
    assert gun["Ammo"]=="ShotgunAmmo" and gun["DefaultMagSize"]==2 and gun["Flag"]==1,gun
    for field, asset, parent in [("ActorClass",ITEM,PICKUP),("InteractiveClass",WEAPON,GUN)]:
        name = Path(asset).name
        assert item[field]=="import:"+name+"_C (BlueprintGeneratedClass)",item[field]
        _,names,imports,exports,_ = read_summary(str(folder/(name+".uasset")))
        own = next(e for e in exports if e[0]==name+"_C")
        sup = imports[-own[2]-1]
        assert sup[3]==Path(parent).name+"_C" and imports[-sup[2]-1][3]==parent,sup
        assert "SM_PaleDragon" in {i[3] for i in imports}
        assert ROW in names
        if asset==WEAPON:
            assert {"Get Weapon Name","Get Weapon Icon","show static mesh","Reset Default Attributes","Create Ballistic",
                    "Has Flashlight","Try to Switch Flashlight Power","Set Visible","PD Light On","PD Apply Light"} <= {e[0] for e in exports}
            # The parent calls must reach the shotgun's pellets, not the single bullet of Weapon_Gun_Base.
            owner = {i[3]:imports[-i[2]-1][3] for i in imports if i[1]=="Function"}
            assert owner["Create Ballistic"]=="Weapon_Shotgun_C",owner
            assert owner["Reset Default Attributes"]=="Weapon_Gun_Base_C",owner
            # the weapon light: the game's versions on Weapon_Base, the game's lamp class (Flashlight_C) and BP_PD_Settings
            pairs = {(i[3],imports[-i[2]-1][3]) for i in imports if i[1]=="Function"}
            assert {("Set Visible","Weapon_Base_C"),("Try to Switch Flashlight Power","Weapon_Base_C")} <= pairs,sorted(pairs)
            assert {"Flashlight","Switch Power","Is Power On","PDLitWhenOff","GetActorOfClass"} <= set(names), "weapon light names"   # calls on the lamp go by name
            assert Path(SETTINGS).name+"_C" in {i[3] for i in imports}, "weapon light without BP_PD_Settings"
            assert "SP_PD_Hud" in {i[3] for i in imports}, "Get Weapon Icon without our sprite"
            # own animations: the overrides and their parents (the shotgun's where it has one)
            assert {"Get Animations for AnimBlueprint", "Get Player Montage", "Pump", "Reload", "New Mag Installed", PA.OWN, PA.FOLLOW,
                    PA.TICK} <= {e[0] for e in exports}, [e[0] for e in exports]
            for f_, cls in (("Get Player Montage", "Weapon_Shotgun_C"), ("Pump", "Weapon_Shotgun_C"), ("Reload", "Weapon_Shotgun_C"),
                            ("New Mag Installed", "Weapon_Shotgun_C"), ("Get Animations for AnimBlueprint", "Weapon_Gun_Base_C")):
                assert owner.get(f_) == cls, (f_, owner.get(f_))
            assert {"AM_PD_Reload", "AM_PD_Fire", "A_PD_HoldAim", "SM_PD_Barrels", "SM_PD_Shell"} <= {i[3] for i in imports}, "own animation assets"
            assert {"Hinge", "ChamberR", "ChamberL", "Prop_L", "bullet shell need eject"} <= set(names)
    data = dump(str(folder/"SM_PaleDragon.uasset"))
    assert data["BodySetup_0"]["props"].get("AggGeom")
    props = data["SM_PaleDragon"]["props"]
    mats = {v["MaterialInterface"].split()[0].split(":")[-1] for v in props["StaticMaterials"]}
    assert mats=={"M_PD_Skin"},mats
    sockets = {v["props"]["SocketName"]:v["props"]["RelativeLocation"] for v in data.values()
               if "SocketName" in v["props"]}
    for name,pt in SOCKETS.items():
        assert all(abs(sockets[name].get(k,0)-v)<.01 for k,v in zip("xyz",game_space(pt))),(name,sockets[name])
    turns = {v["props"]["SocketName"]:v["props"].get("RelativeRotation",{}) for v in data.values() if "SocketName" in v["props"]}
    for name,(p,y,r) in SOCKET_ROT.items():   # as the game's SM_Shotgun: the flashlight snaps to this socket
        got = tuple(round(turns[name].get(k,0)) % 360 for k in ("pitch","yaw","roll"))
        assert got==(p%360,y%360,r%360),(name,got)
    bdata = dump(str(folder/"SM_PD_Barrels.uasset"))
    bsock = {v["props"]["SocketName"]:v["props"]["RelativeLocation"] for v in bdata.values() if "SocketName" in v["props"]}
    for name,pt in BARREL_SOCKETS.items():
        assert all(abs(bsock[name].get(k,0)-v)<.01 for k,v in zip("xyz",game_space(barrel_local(pt)))),(name,bsock[name])
    smats = {v["MaterialInterface"].split()[0].split(":")[-1] for v in dump(str(folder/"SM_PD_Shell.uasset"))["SM_PD_Shell"]["props"]["StaticMaterials"]}
    assert smats=={"M_PD_ShellHull","M_PD_ShellBrass"},smats
    sprite = dump(str(folder/"SP_PD_Hud.uasset"))["SP_PD_Hud"]["props"]
    assert sprite.get("BakedSourceDimension")=={"x":266.0,"y":80.0},sprite.get("BakedSourceDimension")
    print("Pale Dragon verified",len(expected),"assets,",len(rows),"skin rows")


if __name__=="__main__":
    from pak11_extract import Pak
    pak = Pak(sys.argv[1])
    # one pak = one mod = one folder: the game reads only /Game/Mod/<pak name>/TKA_Mod_Table
    outside = [f for f in ((pak.mount + f).replace("//", "/") for f in pak.files) if "/Content/Mod/PaleDragon/" not in f]
    assert not outside, outside[:5]
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable,str(tools/"pak11_extract.py"),sys.argv[1],tmp,"."],
                       check=True,stdout=subprocess.DEVNULL)
        verify(Path(tmp))
