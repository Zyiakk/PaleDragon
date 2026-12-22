"""Pale Dragon. Build a single original mesh and render its inventory portrait."""
import math, os, sys
import bpy
from mathutils import Matrix, Vector
from math import sin, cos, pi
root = os.path.abspath(os.path.join(os.path.dirname(__file__),'../..'))
sys.path.insert(0,root+'/assets')
from design import PALETTE
out=root+'/build'
os.makedirs(out,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
verts,faces,slots,smooth=[],[],[],[]
white,silver,ivory,steel,black,gold,jade=range(7)

def face(indices,mat,soft=True):
    faces.append(indices)
    slots.append(mat)
    smooth.append(soft)

def loft(rings,mat,cap=True):
    n=len(rings[0])
    offset=len(verts)
    for i,ring in enumerate(rings):
        verts.extend(tuple(a*.01 for a in v) for v in ring)
        if not i: continue
        for j in range(n):
            a=offset+(i-1)*n+j
            b=offset+(i-1)*n+(j+1)%n
            face((a,b,b+n,a+n),mat)
    if cap:
        face(list(reversed(range(offset,offset+n))),mat,False)
        face(list(range(len(verts)-n,len(verts))),mat,False)

def body(rows,mat,shape=.48,y=0,n=24):
    def power(x): return math.copysign(abs(x)**shape,x)
    loft([[(x,y+w*power(cos(2*pi*i/n)),z+h*power(sin(2*pi*i/n))) for i in range(n)]
          for x,z,w,h in rows],mat)

def tube(points,r,mat,n=8):
    rings=[]
    pts=list(map(Vector,points))
    up=Vector((0,1,0))
    for i,p in enumerate(pts):
        tangent=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        if abs(tangent.dot(up))>.97: up=Vector((1,0,0))
        v=tangent.cross(up).normalized()
        up=v.cross(tangent)
        radius=r[i] if isinstance(r,list) else r
        rings.append([p+radius*(cos(2*pi*j/n)*up+sin(2*pi*j/n)*v) for j in range(n)])
    loft(rings,mat)

def pearl(x,y,z,r,mat):
    body([(x+r*sin(t),z,r*cos(t),r*cos(t)) for t in [-1.52,-1,-.5,0,.5,1,1.52]],mat,1,y,12)

# Swept comb, wrist and butt plate.
body([(-29.6,.6,2.1,5),(-29,.6,2.24,5.25),(-26,.95,2.13,5.05),
      (-17,1.95,1.94,4.1),(-12,2.22,1.77,3.55),(-9,1.53,1.63,2.9),
      (-7,-.15,1.55,3.4),(-6,-1.34,1.47,3.5),(-4,-1.74,1.48,3.37),
      (-1,.65,1.54,3.02),(1,2.6,1.75,2.54),(3,3,1.94,2.6)],white,.72)
body([(-30.8,.6,1.92,4.83),(-30.58,.6,2.16,5.14),(-29.75,.6,2.22,5.2)],steel)
body([(-29.8,.6,2.24,5.21),(-29.57,.6,2.26,5.22)],gold)
body([(-29.57,.6,2.27,5.22),(-29.15,.62,2.29,5.27)],silver)
body([(-6.1,-4.58,1.18,.39),(-5.6,-4.75,1.38,.47),(-4,-4.91,1.46,.39),(-3.3,-4.65,1.16,.29)],steel)
# Sculpted receiver with raised silver borders.
body([(1.3,3.05,1.76,2.54),(2.3,3.11,2.24,2.9),(5,3.15,2.72,3.11),
      (12.7,3.15,3.04,3.16),(14,3.41,3,2.87)],steel,.39)
for x,w in [(2.6,2.42),(12.65,3.1),(13.6,3.09)]:
    body([(x-.14,3.18,w-.05,3.09),(x,3.18,w,3.18),(x+.18,3.18,w-.04,3.09)],silver)
tube([(1,0,.72),(.85,0,-1.52),(1.6,0,-2.62),(4.36,0,-2.7),(6.1,0,-2.3),(7.4,0,-.8),(7.6,0,.4)],.29,silver,12)
tube([(3.7,0,.37),(3.25,0,-.55),(3.35,0,-1.32),(4.04,0,-1.82)],[.33,.24,.16,.09],gold)
# Matched barrels with a raked silver lip, inset dark bore and bridge.
for s in (-1,1):
    y=s*1.52
    def rings(profile,mat):
        loft([[(x+rake*sin(t),y+r*cos(t),4.72+r*sin(t)) for t in [2*pi*j/40 for j in range(40)]]
              for x,r,rake in profile],mat,False)
    rings([(13.5,1.52,0),(16,1.51,0),(39,1.4,0),(45.5,1.41,.4),(46.8,1.46,.64),
           (47,1.42,.65),(47,1.1,.51),(46.82,1.05,.48)],silver)
    rings([(46.82,1.05,.48),(43,1.04,0),(42.99,.001,0)],black)
    for x in (14.2,15,44.5):
        rings([(x,1.43,0),(x+.08,1.54,0),(x+.32,1.54,0),(x+.4,1.43,0)],gold if x==15 else steel)
body([(14,5.8,.45,.37),(44.8,5.81,.36,.33),(46.7,5.8,.29,.31)],steel)
for x in range(17,45,3):
    body([(x,6.12,.35,.05),(x+.37,6.12,.35,.05)],silver)
pearl(45.7,0,6.33,.29,gold)
body([(13.5,1.98,2.52,1.66),(15,2.08,2.78,1.87),(23,2.15,2.7,1.72),
      (30.4,2.28,2.45,1.5),(32.2,2.6,2.15,1.12),(33,2.86,1.7,.76)],white,.62)
# Relief dragons face the muzzles. Dark recessed outline, ivory spine,
# raised scallops, backward horns, split jaw, whiskers and jade cabochons.
def dragon(side,x0,z0,k,depth):
    def p(x,z,h=0):
        return (x0+x*k,side*(depth(x)+h*k),z0+z*k)
    def line(path,width,mat=ivory,h=.16):
        tube([p(x,z,h) for x,z in path],[v*k for v in width] if isinstance(width,list) else width*k,mat)
    spine=[(i*.25,1.44*sin(i*.25*.565-1.6)*(1-.022*i*.25)) for i in range(53)]
    widths=[.04+.57*sin(pi*.64*i/52) for i in range(53)]
    line(spine,[v+.125 for v in widths],steel,-.055)
    line(spine,widths,ivory,.085)
    for i in range(6,50,3):
        x,z=spine[i]; w=widths[i]
        line([(x-.57,z+w*1.86),(x+.03,z+w*.9),(x+.36,z+w*.6)],[.018,.16,.11],gold,.11)
        line([(x-.15,z+w*.67),(x+.18,z),(x-.14,z-w*.63)],.046,gold,w+.075)
    for x,z,sign in [(5.5,1.4,1),(10,-.93,-1)]:
        line([(x,z),(x+.77,z+sign*.82),(x+1.6,z+sign*.68)],[.36,.24,.15])
        for a in (-1,0,1):
            line([(x+1.55,z+sign*.68),(x+2.03,z+sign*(.73+.32*a))],[.145,.01],gold)
    for i in range(4):
        line([(13.85,1.12-i*.28),(12.4,1.44-i*.47),(11.3,2.02-i*.71)],[.46,.32,.018])
    line([(12.85,.1),(13.56,.84),(14.43,1.17),(15.26,.78),(16.52,.62),(16.88,.97)],[.55,.97,.94,.61,.41,.26])
    line([(13.5,.1),(14.95,-.22),(15.88,-.5),(16.44,-.25)],[.55,.3,.2,.04])
    line([(14.06,1.7),(13.14,2.52),(11.71,2.68),(10.47,3.38)],[.33,.21,.115,.008],gold)
    line([(12.94,2.51),(12.81,3.12),(12.2,3.55)],[.18,.12,.01])
    line([(15.77,.49),(15.67,.04)],[.15,.006],ivory,.42)
    line([(16.5,.6),(17.65,.18),(17.85,-.56),(17.14,-1.28),(15.95,-1.48),(15.31,-2.11)],[.105,.09,.08,.063,.045,.009],gold,.38)
    line([(13.5,1.75),(14.24,1.62),(15.09,1.18)],[.1,.24,.04],gold,1.04)
    for x,z,h,r,m in [(14.58,1.08,1.02,.27,black),(14.6,1.1,1.21,.17,jade),(16.54,.9,.51,.1,black)]:
        pearl(*p(x,z,h),r*k,m)
for s in (-1,1):
    dragon(s,-28,.96,.93,lambda x:2.08-.033*x)
    dragon(s,3.22,2.87,.52,lambda x:2.44+.034*x)
    for x in (3.45,11.86):
        pearl(x,s*(2.43+.05*x),1.2,.23,silver)
    for i in range(14):
        x=15.4+i*1.06
        y=s*(2.82-.022*(x-15))
        tube([(x,y*.93,1.16),(x+.41,y,2.16),(x+1,y*.96,3.02)],[.04,.113,.035],ivory)
    tube([(14,s*2.39,1),(23,s*2.39,1.05),(30,s*2.13,1.36),(32,s*1.97,1.94)],.088,gold)
    for x in (15,31): pearl(x,s*(2.78 if x==15 else 2.4),2.27,.28,silver)

mesh=bpy.data.meshes.new('SM_PaleDragon')
mesh.from_pydata(verts,[],faces)
mesh.update()
obj=bpy.data.objects.new(mesh.name,mesh)
sc.collection.objects.link(obj)
for name,(color,metal,rough) in PALETTE.items():
    material=bpy.data.materials.new(name)
    material.diffuse_color=(*color,1)
    material.metallic=metal
    material.roughness=rough
    mesh.materials.append(material)
for poly,slot,soft in zip(mesh.polygons,slots,smooth):
    poly.material_index=slot
    poly.use_smooth=soft
mesh.validate()
bpy.context.view_layer.objects.active=obj
obj.select_set(True)
# Modelled with the muzzle along +X. The game's shotgun points its muzzle along Unreal +Y (Blender -Y),
# so the exported mesh is turned a quarter to the right. The renders below use the modelling pose.
TURN=Matrix.Rotation(-pi/2,4,'Z')
mesh.transform(TURN)
bpy.ops.export_scene.fbx(filepath=out+'/PaleDragon.fbx',use_selection=True,bake_space_transform=True,
                         bake_anim=False,mesh_smooth_type='FACE',add_leaf_bones=False)
mesh.transform(TURN.inverted())
print('PALE DRAGON',len(verts),'vertices',len(faces),'faces')
sc.render.engine='BLENDER_WORKBENCH'
sc.display.shading.light='STUDIO'
sc.display.shading.color_type='MATERIAL'
sc.display.shading.show_cavity=True
sc.display.shading.cavity_type='BOTH'
sc.display.shading.show_specular_highlight=True
sc.world=bpy.data.worlds.new('Slate')
sc.world.color=(.026,.041,.065)
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
sc.collection.objects.link(cam)
sc.camera=cam
cam.data.type='ORTHO'
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGBA'
def shot(name,direction,width,w,h,angle):
    v=Vector(direction).normalized()
    cam.location=Vector((.084,0,.006))+v*2
    cam.rotation_euler=((-v).to_track_quat('-Z','Y') @ __import__('mathutils').Quaternion((0,0,1),angle)).to_euler()
    cam.data.ortho_scale=width
    sc.render.resolution_x=w
    sc.render.resolution_y=h
    sc.render.filepath=out+'/'+name+'.png'
    bpy.ops.render.render(write_still=True)
shot('Preview',(.47,-1,.39),.825,1440,520,.055)
shot('Profile',(0,-1,0),.88,1280,300,0)
sc.render.film_transparent=True
shot('Icon',(0,1,0),.88,320,224,math.radians(29))
