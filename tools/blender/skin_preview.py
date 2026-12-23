"""Renders of Pale Dragon's skins from build/PaleDragon.blend and build/skins/<id>/T_PD_<id>_{D,N,M}.png (Cycles):
tile (inventory pose, transparent), preview, close-up of the stock dragon; Original also build/Icon.png, Preview.png, Profile.png.
Usage: blender -b --factory-startup --python tools/blender/skin_preview.py -- [skin id ...]"""
import math, os, sys, shutil
import bpy
from mathutils import Vector, Quaternion
root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')); out = root + '/build'
sys.path.insert(0, root + '/assets')
import skins
bpy.ops.wm.open_mainfile(filepath=out + '/PaleDragon.blend')
sc = bpy.context.scene; obj = bpy.data.objects['SM_PaleDragon']; mesh = obj.data
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'
world = bpy.data.worlds.new('Studio'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (.35, .37, .4, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = .5
for name, loc, energy, size in (('Key', (.3, -1.2, 1.4), 18, 1.2), ('Rim', (-.6, 1.0, .9), 10, 1.0), ('Fill', (.1, -.3, -1.2), 4, 1.5)):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size
    o = bpy.data.objects.new(name, l); o.location = loc; sc.collection.objects.link(o)
    o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'


def skin_material(sid):
    """One material, as M_PD_Skin in Unreal: MainTex colour, NormalTex (DirectX, green flipped back for Blender), MetallicTex."""
    m = bpy.data.materials.new('Skin_' + sid); m.use_nodes = True; nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    def tex(suffix, color):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load('%s/skins/%s/T_PD_%s_%s.png' % (out, sid, sid, suffix))
        t.image.colorspace_settings.name = 'sRGB' if color else 'Non-Color'; return t
    d, n, mm = tex('D', True), tex('N', False), tex('M', False)
    nt.links.new(d.outputs['Color'], bsdf.inputs['Base Color'])
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(mm.outputs['Color'], sep.inputs[0])
    nt.links.new(sep.outputs['Green'], bsdf.inputs['Roughness']); nt.links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
    ns = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(n.outputs['Color'], ns.inputs[0])
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
    nt.links.new(ns.outputs['Green'], inv.inputs[1])
    nc = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(ns.outputs['Red'], nc.inputs[0]); nt.links.new(inv.outputs[0], nc.inputs[1])
    nt.links.new(ns.outputs['Blue'], nc.inputs[2])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(nc.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bsdf.inputs['Normal'])
    glow = nt.nodes.new('ShaderNodeMath'); glow.operation = 'MULTIPLY'; glow.inputs[1].default_value = 6
    nt.links.new(mm.outputs['Alpha'], glow.inputs[0])
    nt.links.new(d.outputs['Color'], bsdf.inputs['Emission Color']); nt.links.new(glow.outputs[0], bsdf.inputs['Emission Strength'])
    return m


def shot(path, direction, width, w, h, angle, transparent, target=(.084, 0, .006)):
    v = Vector(direction).normalized(); cam.location = Vector(target) + v * 2
    cam.rotation_euler = ((-v).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), angle)).to_euler()
    cam.data.ortho_scale = width; sc.render.resolution_x = w; sc.render.resolution_y = h
    sc.render.film_transparent = transparent; sc.render.filepath = path; bpy.ops.render.render(write_still=True)


want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
for s in skins.SKINS:
    sid = s['id']
    if want and sid not in want: continue
    mat = skin_material(sid); mesh.materials.clear(); mesh.materials.append(mat)
    for p in mesh.polygons: p.material_index = 0
    d = '%s/skins/%s/' % (out, sid)
    shot(d + 'T_PD_%s_Tile.png' % sid, (0, 1, 0), .88, 320, 224, math.radians(29), True)
    shot(d + 'Preview.png', (.47, -1, .39), .825, 1440, 520, .055, False)
    shot(d + 'Closeup.png', (.25, -1, .3), .2, 720, 520, 0, False, target=(-.2, -.02, .015))
    if sid == 'Original':
        shutil.copy(d + 'T_PD_Original_Tile.png', out + '/Icon.png'); shutil.copy(d + 'Preview.png', out + '/Preview.png')
        shot(out + '/Profile.png', (0, -1, 0), .88, 1280, 300, 0, False)
print('SKIN PREVIEWS OK')
