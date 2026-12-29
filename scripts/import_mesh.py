"""Run in the Unreal editor. Import only Pale Dragon's own geometry, icons and skin textures."""
import os, sys, unreal
W = os.environ["PALEDRAGON_DEV"]
sys.path.insert(0, os.path.join(W,"assets"))
from design import SOCKETS, SOCKET_ROT, BARREL_SOCKETS, game_space, barrel_local
import skins
ROOT = "/Game/Mod/PaleDragon"
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
P = unreal.MaterialProperty
TS = unreal.TextureCompressionSettings


def task(path, name, opts=None):
    t = unreal.AssetImportTask()
    for key,value in dict(filename=os.path.join(W,"build",path),destination_path=ROOT,
                          destination_name=name,automated=True,save=False,replace_existing=True).items():
        t.set_editor_property(key,value)
    if opts: t.set_editor_property("options",opts)
    return t


def tex_task(sid, suffix):
    return task(os.path.join("skins", sid, "T_PD_%s_%s.png" % (sid, suffix)), "T_PD_%s_%s" % (sid, suffix))


def skin_material():
    """M_PD_Skin: what AltUI's skins set (MainTex, NormalTex, MetallicTex on slot 0); defaults = Original.
    MetallicTex: R AO, G roughness, B metal, A glow mask (emissive = MainTex * A * GlowStrength)."""
    m = AT.create_asset("M_PD_Skin", ROOT, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("used_with_static_lighting", False)
    def param(name, suffix, sampler, y):
        e = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -700, y)
        e.set_editor_property("parameter_name", name); e.set_editor_property("sampler_type", sampler)
        e.set_editor_property("texture", EAL.load_asset("%s/T_PD_Original_%s" % (ROOT, suffix))); return e
    ST = unreal.MaterialSamplerType
    d = param("MainTex", "D", ST.SAMPLERTYPE_COLOR, 0); n = param("NormalTex", "N", ST.SAMPLERTYPE_NORMAL, 300)
    o = param("MetallicTex", "M", ST.SAMPLERTYPE_MASKS, 600)
    for node, pin, prop in ((d, "RGB", P.MP_BASE_COLOR), (n, "RGB", P.MP_NORMAL), (o, "R", P.MP_AMBIENT_OCCLUSION),
                            (o, "G", P.MP_ROUGHNESS), (o, "B", P.MP_METALLIC)):
        assert MEL.connect_material_property(node, pin, prop), prop
    g = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 900)
    g.set_editor_property("parameter_name", "GlowStrength"); g.set_editor_property("default_value", 6.0)
    m1 = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -350, 700)
    m2 = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -200, 750)
    assert MEL.connect_material_expressions(d, "RGB", m1, "A") and MEL.connect_material_expressions(o, "A", m1, "B")
    assert MEL.connect_material_expressions(m1, "", m2, "A") and MEL.connect_material_expressions(g, "", m2, "B")
    assert MEL.connect_material_property(m2, "", P.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m); assert EAL.save_loaded_asset(m); return m


ui = unreal.FbxImportUI()
for key,value in dict(import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False).items():
    ui.set_editor_property(key,value)
d = ui.static_mesh_import_data
d.set_editor_property("auto_generate_collision", True)
d.set_editor_property("generate_lightmap_u_vs", False)
d.set_editor_property("combine_meshes", True)
d.set_editor_property("normal_import_method",unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
HUD_W, HUD_H = 266, 80   # the game's weapon sprites (icon_hk416 266 x 80)
AT.import_asset_tasks([task("PaleDragon.fbx","SM_PaleDragon",ui),task("PD_Barrels.fbx","SM_PD_Barrels",ui),task("PD_Shell.fbx","SM_PD_Shell",ui),task("Icon.png","T_PD_Icon"),task("T_PD_Hud.png","T_PD_Hud")]
                      + [tex_task(s["id"], x) for s in skins.SKINS for x in ("D","N","M","Tile")])
for s in skins.SKINS:
    for suffix, comp, srgb in (("D", TS.TC_DEFAULT, True), ("N", TS.TC_NORMALMAP, False), ("M", TS.TC_MASKS, False), ("Tile", TS.TC_EDITOR_ICON, True)):
        t = EAL.load_asset("%s/T_PD_%s_%s" % (ROOT, s["id"], suffix)); assert t, (s["id"], suffix)
        t.set_editor_property("compression_settings", comp); t.set_editor_property("srgb", srgb)
        if suffix == "Tile":
            t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI); t.set_editor_property("never_stream", True)
        assert EAL.save_loaded_asset(t, only_if_is_dirty=False)
for name in ("T_PD_Icon","T_PD_Hud"):
    icon = EAL.load_asset(ROOT+"/"+name)
    icon.set_editor_property("compression_settings",unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    icon.set_editor_property("lod_group",unreal.TextureGroup.TEXTUREGROUP_UI)
    icon.set_editor_property("never_stream",True)
    if name=="T_PD_Hud":
        icon.set_editor_property("mip_gen_settings",unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    assert EAL.save_loaded_asset(icon,only_if_is_dirty=False)
# HUD weapon sprite (Get Weapon Icon): the whole T_PD_Hud as one PaperSprite. PaperSpriteFactory's InitialTexture is not
# exposed to Python: an empty sprite, then its own properties (each set rebakes the render data)
sprite = AT.create_asset("SP_PD_Hud",ROOT,unreal.PaperSprite,unreal.PaperSpriteFactory())
assert sprite, "PaperSprite not created"
sprite.set_editor_property("source_texture",EAL.load_asset(ROOT+"/T_PD_Hud"))
sprite.set_editor_property("source_uv",unreal.Vector2D(0,0))
sprite.set_editor_property("source_dimension",unreal.Vector2D(HUD_W,HUD_H))
sprite.set_editor_property("pixels_per_unreal_unit",1.0)
assert EAL.save_loaded_asset(sprite,only_if_is_dirty=False)
def plain_material(name, color, metal, rough):
    """A constant-colour material (the shell's hull and brass)."""
    m = AT.create_asset(name, ROOT, unreal.Material, unreal.MaterialFactoryNew())
    c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -400, 0)
    c.set_editor_property("constant", unreal.LinearColor(*color, 1.0))
    assert MEL.connect_material_property(c, "", P.MP_BASE_COLOR)
    for v, prop, y in ((metal, P.MP_METALLIC, 200), (rough, P.MP_ROUGHNESS, 300)):
        k = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, y); k.set_editor_property("r", v)
        assert MEL.connect_material_property(k, "", prop)
    MEL.recompile_material(m); assert EAL.save_loaded_asset(m); return m


def sockets(mesh, points, place):
    for name,point in points.items():
        socket = unreal.StaticMeshSocket(mesh)
        socket.set_editor_property("socket_name",name)
        socket.set_editor_property("relative_location",unreal.Vector(*game_space(place(point))))
        socket.set_editor_property("relative_rotation",unreal.Rotator(pitch=SOCKET_ROT.get(name,(0,0,0))[0],yaw=SOCKET_ROT.get(name,(0,0,0))[1],roll=SOCKET_ROT.get(name,(0,0,0))[2]))
        mesh.add_socket(socket)


skin = skin_material()
# the receiver (SM_PaleDragon) and the barrel group (SM_PD_Barrels, origin at the hinge): one material, one atlas
for name, points, place in (("SM_PaleDragon", SOCKETS, lambda p: p), ("SM_PD_Barrels", BARREL_SOCKETS, barrel_local)):
    mesh = EAL.load_asset(ROOT+"/"+name)
    names = [str(x.material_slot_name) for x in mesh.static_materials]
    unreal.log_warning("EDTEST slots %s %s" % (name, names))
    assert names == ["Skin"], names
    mesh.set_material(0, skin)
    sockets(mesh, points, place)
    assert EAL.save_loaded_asset(mesh)
shell = EAL.load_asset(ROOT+"/SM_PD_Shell")
names = [str(x.material_slot_name) for x in shell.static_materials]
unreal.log_warning("EDTEST slots SM_PD_Shell %s" % names)
assert names == ["Hull", "Brass"], names
shell.set_material(0, plain_material("M_PD_ShellHull", (.42, .02, .015), 0.0, 0.45))
shell.set_material(1, plain_material("M_PD_ShellBrass", (.8, .56, .22), 1.0, 0.3))
assert EAL.save_loaded_asset(shell)
# the break action turns SM_PD_Barrels by Roll (assets/gen/pd_anim.py ROLL_OPEN = +1): +roll must take the muzzle (+Y) down
v = unreal.MathLibrary.greater_greater_vector_rotator(unreal.Vector(0, 1, 0), unreal.Rotator(roll=50.0, pitch=0.0, yaw=0.0))
unreal.log_warning("EDTEST roll50 of +Y = %s" % v)
assert v.z < -0.7, v
unreal.log_warning("EDTEST PASS PaleDragon")
