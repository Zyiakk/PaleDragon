"""Run in the Unreal editor. Import only Pale Dragon's own geometry and icon."""
import os, sys, unreal
W = os.environ["PALEDRAGON_DEV"]
sys.path.insert(0, os.path.join(W,"assets"))
from design import PALETTE, SOCKETS, game_space
ROOT = "/Game/Mod/PaleDragon"
AT = unreal.AssetToolsHelpers.get_asset_tools()
MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
P = unreal.MaterialProperty


def task(path, name, opts=None):
    t = unreal.AssetImportTask()
    for key,value in dict(filename=os.path.join(W,"build",path),destination_path=ROOT,
                          destination_name=name,automated=True,save=False,replace_existing=True).items():
        t.set_editor_property(key,value)
    if opts: t.set_editor_property("options",opts)
    return t


def material(name):
    rgb,metal,rough = PALETTE[name]
    m = AT.create_asset("M_PD_"+name,ROOT,unreal.Material,unreal.MaterialFactoryNew())
    m.set_editor_property("used_with_static_lighting", False)
    c = MEL.create_material_expression(m,unreal.MaterialExpressionConstant3Vector,-450,0)
    c.set_editor_property("constant",unreal.LinearColor(*rgb,1))
    assert MEL.connect_material_property(c,"",P.MP_BASE_COLOR)
    for y,prop,value in [(200,P.MP_METALLIC,metal),(350,P.MP_ROUGHNESS,rough)]:
        node = MEL.create_material_expression(m,unreal.MaterialExpressionConstant,-450,y)
        node.set_editor_property("r",value)
        assert MEL.connect_material_property(node,"",prop)
    MEL.recompile_material(m)
    assert EAL.save_loaded_asset(m)
    return m


ui = unreal.FbxImportUI()
for key,value in dict(import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False).items():
    ui.set_editor_property(key,value)
d = ui.static_mesh_import_data
d.set_editor_property("auto_generate_collision", True)
d.set_editor_property("generate_lightmap_u_vs", False)
d.set_editor_property("combine_meshes", True)
d.set_editor_property("normal_import_method",unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
AT.import_asset_tasks([task("PaleDragon.fbx","SM_PaleDragon",ui),task("Icon.png","T_PD_Icon")])
icon = EAL.load_asset(ROOT+"/T_PD_Icon")
icon.set_editor_property("compression_settings",unreal.TextureCompressionSettings.TC_EDITOR_ICON)
icon.set_editor_property("lod_group",unreal.TextureGroup.TEXTUREGROUP_UI)
icon.set_editor_property("never_stream",True)
assert EAL.save_loaded_asset(icon,only_if_is_dirty=False)
mesh = EAL.load_asset(ROOT+"/SM_PaleDragon")
names = [str(m.material_slot_name) for m in mesh.static_materials]
unreal.log_warning("EDTEST slots %s" % names)
assert set(names)==set(PALETTE)
for i,name in enumerate(names):
    mesh.set_material(i,material(name))
for name,point in SOCKETS.items():
    socket = unreal.StaticMeshSocket(mesh)
    socket.set_editor_property("socket_name",name)
    socket.set_editor_property("relative_location",unreal.Vector(*game_space(point)))
    mesh.add_socket(socket)
assert EAL.save_loaded_asset(mesh)
unreal.log_warning("EDTEST PASS PaleDragon")
