"""Check the packed mod in isolation, including the absence of replacement assets."""
import os, sys, tempfile, subprocess
from pathlib import Path
root = Path(__file__).resolve().parents[1]
tools = Path(os.environ["ALTUI_DEV"])/"scripts"
sys.path[:0] = [str(tools),str(root/"assets"),str(root/"assets/gen")]
from design import PALETTE, SOCKETS, game_space
from gen_paledragon import ROW, GUN, PICKUP, WEAPON, ITEM
from uasset_props import dump, read_summary


def verify(folder):
    expected = {"TKA_Mod_Table","Mod_ExtraItemTable","Mod_ExtraWeaponTable","SM_PaleDragon",
                "T_PD_Icon",Path(WEAPON).name,Path(ITEM).name} | {"M_PD_"+m for m in PALETTE}
    found = {f.stem for f in folder.rglob("*") if f.is_file()}
    assert found == expected, found ^ expected

    def row(table):
        rows = dump(str(folder/(table+".uasset")))[table]["rows"]
        assert set(rows)=={ROW}, rows.keys()
        return {k.split("_")[0]:v for k,v in rows[ROW].items()}

    item = row("Mod_ExtraItemTable")
    gun = row("Mod_ExtraWeaponTable")
    assert item["Caption"]["text"]=="Pale Dragon",item
    assert item["Flag"]==2 and item["UnequipWeapon"] and item["DefaultShortcutGroup"]==0,item
    assert item["Icon"]=="import:T_PD_Icon (Texture2D)"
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
            assert {"Get Weapon Name","show static mesh","Reset Default Attributes","Create Ballistic"} <= {e[0] for e in exports}
            # The parent calls must reach the shotgun's pellets, not the single bullet of Weapon_Gun_Base.
            owner = {i[3]:imports[-i[2]-1][3] for i in imports if i[1]=="Function"}
            assert owner["Create Ballistic"]=="Weapon_Shotgun_C",owner
            assert owner["Reset Default Attributes"]=="Weapon_Gun_Base_C",owner
    data = dump(str(folder/"SM_PaleDragon.uasset"))
    assert data["BodySetup_0"]["props"].get("AggGeom")
    props = data["SM_PaleDragon"]["props"]
    mats = {v["MaterialInterface"].split()[0].split(":")[-1] for v in props["StaticMaterials"]}
    assert mats=={"M_PD_"+m for m in PALETTE},mats
    sockets = {v["props"]["SocketName"]:v["props"]["RelativeLocation"] for v in data.values()
               if "SocketName" in v["props"]}
    for name,pt in SOCKETS.items():
        assert all(abs(sockets[name].get(k,0)-v)<.01 for k,v in zip("xyz",game_space(pt))),(name,sockets[name])
    print("Pale Dragon verified",len(expected),"assets")


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable,str(tools/"pak11_extract.py"),sys.argv[1],tmp,"."],
                       check=True,stdout=subprocess.DEVNULL)
        verify(Path(tmp))
