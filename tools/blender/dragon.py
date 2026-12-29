"""Pale Dragon. Build a single original mesh and render its inventory portrait."""
import math, os, sys
import bpy
from mathutils import Matrix, Vector
from math import sin, cos, pi
root = os.path.abspath(os.path.join(os.path.dirname(__file__),'../..'))
sys.path.insert(0,root+'/assets')
from design import PALETTE, BARREL_X, HINGE, OPEN_DEG, CHAMBERS, SHELL_LEN, SHELL_R, SHELL_RIM_R, SHELL_HEAD_LEN
out=root+'/build'
os.makedirs(out,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
verts,faces,slots,smooth,in_dragon,in_barrel=[],[],[],[],[],[]
DRAGON=[False]   # True while dragon() builds: its faces are baked into build/maps/dragon.npy
BARREL=[False]   # True while loft() builds a piece of the barrel group (design.BARREL_X)
FORCE=[None]     # True / False: the next lofts go to that group whatever their start
CHAMBER_FACES=[] # the chamber discs' faces: unwrapped on their own (together with the bores they bent the bores' islands)
white,silver,ivory,steel,black,gold,jade=range(7)

def face(indices,mat,soft=True):
    faces.append(indices)
    in_dragon.append(DRAGON[0])
    in_barrel.append(BARREL[0])
    slots.append(mat)
    smooth.append(soft)

def loft(rings,mat,cap=True):
    """Rings counter-clockwise seen from the loft direction: faces point outward. mat: one zone or one per segment."""
    mats=mat if isinstance(mat,list) else [mat]*(len(rings)-1)
    n=len(rings[0])
    # the break action: a loft starting at or beyond BARREL_X belongs to the barrel group (one piece = one loft, never split)
    BARREL[0]=FORCE[0] if FORCE[0] is not None else min(v[0] for ring in rings for v in ring)>=BARREL_X
    offset=len(verts)
    for i,ring in enumerate(rings):
        verts.extend(tuple(a*.01 for a in v) for v in ring)
        if not i: continue
        for j in range(n):
            a=offset+(i-1)*n+j
            b=offset+(i-1)*n+(j+1)%n
            face((a,b,b+n,a+n),mats[i-1])
    if cap:
        face(list(reversed(range(offset,offset+n))),mats[0],False)
        face(list(range(len(verts)-n,len(verts))),mats[-1],False)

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
    def rings(profile,mat,cap=False):
        loft([[(x+rake*sin(t),y+r*cos(t),4.72+r*sin(t)) for t in [2*pi*j/40 for j in range(40)]]
              for x,r,rake in profile],mat,cap)
    # one closed solid per barrel (silver outside and lip, dark bore): it hides what is buried in it (check_and_drop_hidden)
    rings([(13.5,1.52,0),(16,1.51,0),(39,1.4,0),(45.5,1.41,.4),(46.8,1.46,.64),
           (47,1.42,.65),(47,1.1,.51),(46.82,1.05,.48),(43,1.04,0),(42.99,.001,0)],[silver]*7+[black]*2,True)
    for x in (14.2,15,44.5):
        rings([(x,1.43,0),(x+.08,1.54,0),(x+.32,1.54,0),(x+.4,1.43,0)],gold if x==15 else steel)
# chamber openings: a flat dark disc just behind each breech face, facing back (seen only with the gun broken open; closed it sits in
# the receiver). One face, no rim: a thin rim band stretched its texels (tests/test_export.py Maps.test_uv_stretch)
BARREL[0]=True
for name,(cx,cy,cz) in CHAMBERS.items():
    o=len(verts); verts.extend(((cx-.06)*.01,(cy+1.06*cos(2*pi*j/24))*.01,(cz+1.06*sin(2*pi*j/24))*.01) for j in range(24))
    face(list(reversed(range(o,o+24))),black,False); CHAMBER_FACES.append(len(faces)-1)
BARREL[0]=False
body([(14,5.8,.45,.37),(44.8,5.81,.36,.33),(46.7,5.8,.29,.31)],steel)
for x in range(17,45,3):
    body([(x,6.12,.35,.05),(x+.37,6.12,.35,.05)],silver)
pearl(45.7,0,6.33,.29,gold)
body([(13.5,1.98,2.52,1.66),(15,2.08,2.78,1.87),(23,2.15,2.7,1.72),
      (30.4,2.28,2.45,1.5),(32.2,2.6,2.15,1.12),(33,2.86,1.7,.76)],white,.62)
# Relief dragons face the muzzles. Dark recessed outline, ivory spine,
# raised scallops, backward horns, split jaw, whiskers and jade cabochons.
def dragon(side,x0,z0,k,depth):
    DRAGON[0]=True
    try: _dragon(side,x0,z0,k,depth)
    finally: DRAGON[0]=False
NECK_CHEV=1
def _dragon(side,x0,z0,k,depth):
    def p(x,z,h=0):
        return (x0+x*k,side*(depth(x)+h*k),z0+z*k)
    def line(path,width,mat=ivory,h=.16):
        tube([p(x,z,h) for x,z in path],[v*k for v in width] if isinstance(width,list) else width*k,mat)
    spine=[(i*.25,1.44*sin(i*.25*.565-1.6)*(1-.022*i*.25)) for i in range(53)]
    widths=[.04+.57*sin(pi*.64*i/52) for i in range(53)]
    # neck: the spine sweeps on in a curve (quadratic Bezier, tangent-continuous) under the cheek into the lower jaw,
    # tapering; the dark edge-shadow tube follows it, so no cut end shows between body and head
    (ax,az),(bx,bz)=spine[-1],(14.3,-.05)
    slope=(spine[-1][1]-spine[-2][1])/.25
    cx=ax+(bz-az)/slope; neck=[]
    for t in (.2,.4,.6,.8,1):
        neck.append(((1-t)**2*ax+2*t*(1-t)*cx+t*t*bx,(1-t)**2*az+2*t*(1-t)*bz+t*t*bz))
    neck_w=[.53,.49,.44,.38,.31]
    line(spine+neck,[v+.125 for v in widths]+[v+e for v,e in zip(neck_w,(.12,.1,.07,.03,0))],steel,-.055)
    line(spine+neck,widths+neck_w,ivory,.085)
    def chevron(x,z,w,a=0,sc=1):
        def r(dx,dz): dx*=sc; return (x+dx*cos(a)-dz*sin(a),z+dx*sin(a)+dz*cos(a))
        line([r(-.57,w*1.86),r(.03,w*.9),r(.36,w*.6)],[.018,.16,.11],gold,.11)
        line([r(-.15,w*.67),r(.18,0),r(-.14,-w*.63)],.046,gold,w+.075)
    for i in range(6,50,3):
        chevron(*spine[i],widths[i])
    # onward along the neck curve: one more chevron, one regular step (arc length between the last two body
    # chevrons, spine[45]..spine[48]) after the last body chevron, rotated to the tangent, scaled to the neck width
    arc=lambda pts:sum(math.hypot(x2-x1,z2-z1) for (x1,z1),(x2,z2) in zip(pts,pts[1:]))
    path=spine[48:]+neck; pw=widths[48:]+neck_w; acc=[0]
    for (x1,z1),(x2,z2) in zip(path,path[1:]): acc.append(acc[-1]+math.hypot(x2-x1,z2-z1))
    step=arc(spine[45:49])
    for n in range(1,NECK_CHEV+1):
        d=n*step; j=max(m for m in range(len(acc)) if acc[m]<=d)
        if j>=len(path)-1: break
        u=(d-acc[j])/(acc[j+1]-acc[j])
        x=path[j][0]+u*(path[j+1][0]-path[j][0]); z=path[j][1]+u*(path[j+1][1]-path[j][1])
        w=pw[j]+u*(pw[j+1]-pw[j]); a=math.atan2(path[j+1][1]-path[j][1],path[j+1][0]-path[j][0])
        chevron(x,z,w,a,min(1,w/.5))
    # Four legs in a walking stride, ivory, four gold claws. Hind pair at the rear third: one reaching forward above
    # the body, one back below it. Front pair behind the neck: both reach forward (feet and claws ahead of the
    # shoulder, towards the head), one above the body (clear of the mane), one below it (clear of the beard).
    for path in [[(4.55,1.1),(4.1,2.3),(5.15,2.82),(5.62,2.8)],
                 [(5.4,.95),(6.05,-.12),(5.1,-.62),(4.62,-.64)],
                 [(9.0,-.35),(9.2,.95),(10.15,1.4),(10.6,1.4)],
                 [(10.5,-1.3),(10.6,-2.2),(11.4,-2.5),(11.8,-2.5)]]:
        line(path,[.27,.21,.16,.14])
        (ax,az),(bx,bz)=path[-2],path[-1]
        a0=math.atan2(bz-az,bx-ax)
        for a in (-.75,-.25,.25,.75):
            line([(bx,bz),(bx+.5*cos(a0+a),bz+.5*sin(a0+a)),(bx+.72*cos(a0+a*1.45),bz+.72*sin(a0+a*1.45))],[.13,.075,.01],gold)
    for i in range(4):
        line([(13.85,1.12-i*.28),(12.4,1.44-i*.47),(11.3,2.02-i*.71)],[.46,.32,.018])
    line([(12.85,.1),(13.56,.84),(14.43,1.17),(15.26,.78),(16.52,.62),(16.88,.97)],[.55,.97,.94,.61,.41,.26])
    line([(13.5,.1),(14.95,-.22),(15.88,-.5),(16.44,-.25)],[.55,.3,.2,.04])
    line([(14.06,1.7),(13.14,2.52),(11.71,2.68),(10.47,3.38)],[.33,.21,.115,.008],gold)
    line([(13.58,2.13),(13.45,2.86),(12.88,3.32)],[.18,.12,.01])
    line([(15.77,.49),(15.67,.04)],[.15,.006],ivory,.42)
    # chin beard: from the front of the lower jaw, one strand back-down, one forward-down
    for path in [[(15.85,-.5),(15.6,-1.1),(15.05,-1.65),(14.45,-2.0)],
                 [(15.95,-.5),(16.18,-1.1),(16.7,-1.6),(17.35,-1.85)]]:
        line(path,[.14,.11,.065,.008],gold,.38)
    line([(13.5,1.75),(14.24,1.62),(15.09,1.18)],[.1,.24,.04],gold,1.04)
    for x,z,h,r,m in [(14.58,1.08,1.02,.27,black),(14.6,1.1,1.21,.17,jade),(16.54,.9,.51,.1,black)]:
        pearl(*p(x,z,h),r*k,m)
for s in (-1,1):
    dragon(s,-28,1.95,.93,lambda x:2.08-.033*x)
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
# per-face flag "dragon" (1 = built inside dragon()); bmesh keeps it through the hidden-face removal
mesh.attributes.new('dragon','FLOAT','FACE').data.foreach_set('value',[float(f) for f in in_dragon])
# per-face flag "barrel" (1 = the barrel group, SM_PD_Barrels): kept through the hidden-face removal like "dragon"
mesh.attributes.new('barrel','FLOAT','FACE').data.foreach_set('value',[float(f) for f in in_barrel])
mesh.attributes.new('chamber','FLOAT','FACE').data.foreach_set('value',[float(i in CHAMBER_FACES) for i in range(len(faces))])
mesh.validate()
import bmesh
from mathutils.bvhtree import BVHTree
def pieces_of(bm):
    """Connected pieces (one per loft) as lists of faces."""
    seen=set(); out=[]
    for f0 in bm.faces:
        if f0.index in seen: continue
        stack=[f0]; seen.add(f0.index); fs=[]
        while stack:
            f=stack.pop(); fs.append(f)
            for v in f.verts:
                for g in v.link_faces:
                    if g.index not in seen: seen.add(g.index); stack.append(g)
        out.append(fs)
    return out
def check_and_drop_hidden(mesh):
    """Winding guard: every closed piece must enclose positive volume (faces point outward); the open barrel
    pieces face their bore on purpose. Then delete faces whose front is solid everywhere (inside another closed
    piece): end caps buried in the receiver, the butt plate rings, embedded tube ends. They can never be seen,
    only waste texture space and bake black AO."""
    bm=bmesh.new(); bm.from_mesh(mesh); bm.faces.ensure_lookup_table()
    grp=bm.faces.layers.float.get('barrel'); group=lambda f: f[grp]>.5
    parts=pieces_of(bm); closed=[]
    for fs in parts:
        edges={e for f in fs for e in f.edges}
        if not all(len(e.link_faces)==2 for e in edges): continue
        vs={v for f in fs for v in f.verts}; c=sum((v.co for v in vs),Vector())/len(vs)
        vol=sum((f.verts[0].co-c).dot((f.verts[i].co-c).cross(f.verts[i+1].co-c)) for f in fs for i in range(1,len(f.verts)-1))
        assert vol>0, ('inward piece', list(PALETTE)[fs[0].material_index], c)
        idx={v:i for i,v in enumerate(vs)}
        tree=BVHTree.FromPolygons([v.co for v in vs],[[idx[v] for v in f.verts] for f in fs])
        lo=Vector([min(v.co[k] for v in vs) for k in range(3)]); hi=Vector([max(v.co[k] for v in vs) for k in range(3)])
        closed.append((set(f.index for f in fs),tree,lo,hi,group(fs[0])))
    dirs=[Vector(d).normalized() for d in ((.31,.52,.79),(-.67,.23,-.7),(.4,-.88,.25))]
    def inside(tree,p):
        votes=0
        for d in dirs:
            n=0; o=p.copy()
            for _ in range(64):
                loc,_,_,_=tree.ray_cast(o,d)
                if loc is None: break
                n+=1; o=loc+d*1e-7
            votes+=n%2
        return votes>=2
    hidden=[]; area={}
    for f in bm.faces:
        c=f.calc_center_median()
        pts=[c]+[v.co+(c-v.co)*.02 for v in f.verts]
        pts=[p+f.normal*5e-5 for p in pts]                   # just in front of the face
        # only a solid of the face's own group hides it: barrels and receiver come apart when the gun is broken open
        def solid(p):
            return any(g==group(f) and lo.x<=p.x<=hi.x and lo.y<=p.y<=hi.y and lo.z<=p.z<=hi.z and f.index not in own and inside(tree,p)
                       for own,tree,lo,hi,g in closed)
        if all(solid(p) for p in pts):
            hidden.append(f); area[f.material_index]=area.get(f.material_index,0)+f.calc_area()
    total={}
    for f in bm.faces: total[f.material_index]=total.get(f.material_index,0)+f.calc_area()
    for i,name in enumerate(PALETTE):
        print('HIDDEN %-8s %4d faces  %5.1f %% of the zone surface'%(name,sum(f.material_index==i for f in hidden),100*area.get(i,0)/total[i]))
    print('WINDING OK',len(closed),'closed pieces outward,',len(parts)-len(closed),'open; hidden faces dropped',len(hidden))
    bmesh.ops.delete(bm,geom=hidden,context='FACES')
    bm.to_mesh(mesh); bm.free(); mesh.update()
check_and_drop_hidden(mesh)
bpy.context.view_layer.objects.active=obj
obj.select_set(True)
from skins import SIZE
# UVs: smart project, detail zones scaled up, tight concave pack with a margin of ~2.5 texels at 2048 (dilate fills the rest).
# The big body zones (stock and fore-end lofts, receiver, barrels) at 66 deg: at 90 deg smart_project merged the stock
# side with faces almost edge-on to the island's projection direction, which collapsed them to lines (texel rows that
# repeat one position, horizontal streaks in every finish; tests/test_export.py Maps.test_uv_stretch). The small detail
# zones keep 90 deg (fewer, larger islands, no visible stretch there).
UNWRAP=((66,{white,silver,steel},False),(90,{ivory,black,gold,jade},False))
bpy.ops.object.mode_set(mode='EDIT')
for angle,zones,disc in UNWRAP+((90,{black},True),):   # the chamber discs last, on their own (CHAMBER_FACES)
    bm=bmesh.from_edit_mesh(mesh); ch=bm.faces.layers.float['chamber']
    for f in bm.faces: f.select_set(f.material_index in zones and (f[ch]>.5)==disc)
    bmesh.update_edit_mesh(mesh)
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle),island_margin=.0012,area_weight=0.0,correct_aspect=True,scale_to_bounds=False)
# each smart_project call scaled its own islands to the unit square: one texel density for all islands again
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.average_islands_scale()
# Detail zones get more texel density: scale their islands up around their own centres (pack_islands keeps relative scale)
from bpy_extras.bmesh_utils import bmesh_linked_uv_islands
DENSITY={ivory:2.5,gold:2.0,jade:3.0,black:1.5}
bm=bmesh.from_edit_mesh(mesh); uvl=bm.loops.layers.uv.active; bm.faces.ensure_lookup_table()
for isl in bmesh_linked_uv_islands(bm,uvl):
    k=DENSITY.get(isl[0].material_index)    # zones never share a smart_project island with another zone? take the face majority
    if k is None: continue
    loops=[l for f in isl for l in f.loops]
    cx=sum(l[uvl].uv.x for l in loops)/len(loops); cy=sum(l[uvl].uv.y for l in loops)/len(loops)
    for l in loops:
        l[uvl].uv.x=cx+(l[uvl].uv.x-cx)*k; l[uvl].uv.y=cy+(l[uvl].uv.y-cy)*k
bmesh.update_edit_mesh(mesh)
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.pack_islands(rotate=True,rotate_method='AXIS_ALIGNED',margin_method='FRACTION',margin=.0012,shape_method='CONCAVE')
# texel density per zone (texels per m2 of surface), printed for the log
bm=bmesh.from_edit_mesh(mesh); uvl=bm.loops.layers.uv.active
area3={}; area2={}
for f in bm.faces:
    uv=[l[uvl].uv for l in f.loops]
    a2=abs(sum(uv[i].x*uv[(i+1)%len(uv)].y-uv[(i+1)%len(uv)].x*uv[i].y for i in range(len(uv))))/2
    area3[f.material_index]=area3.get(f.material_index,0)+f.calc_area(); area2[f.material_index]=area2.get(f.material_index,0)+a2
for i,name in enumerate(PALETTE):
    if i in area3: print('DENSITY %-10s uv_area %.4f  surface %.3f m2  texels/m2 %.0f'%(name,area2[i],area3[i],area2[i]*SIZE*SIZE/area3[i]))
bpy.ops.object.mode_set(mode='OBJECT')
# Bake the maps the texture generator works from (modelling pose: muzzle along +X), margin 0: tools/finish.dilate fills outside
sc.render.engine='CYCLES'
sc.cycles.device='CPU'
sc.render.bake.margin=0
# AO only from nearby parts: the world's AO distance (default 10 m) would grey every surface near another part of a 0.8 m gun
sc.world=bpy.data.worlds.new('Bake'); sc.world.light_settings.distance=.03
os.makedirs(out+'/maps',exist_ok=True)
import numpy as np
img=bpy.data.images.new('Bake',SIZE,SIZE,alpha=True,float_buffer=True)
img.colorspace_settings.name='Non-Color'
for m in mesh.materials:
    m.use_nodes=True
    t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=img; m.node_tree.nodes.active=t
def emit(build):
    """Every zone material emits what build(nodes, links, zone index) returns (a socket); the old output is replaced."""
    for i,m in enumerate(mesh.materials):
        nt=m.node_tree; o=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
        e=nt.nodes.new('ShaderNodeEmission'); nt.links.new(build(nt,i),e.inputs['Color']); nt.links.new(e.outputs[0],o.inputs['Surface'])
def bake(name,kind='EMIT',channels=3,samples=1):
    img.pixels.foreach_set(np.zeros(SIZE*SIZE*4,np.float32))
    sc.cycles.samples=samples
    bpy.ops.object.bake(type=kind)
    a=np.empty(SIZE*SIZE*4,np.float32); img.pixels.foreach_get(a); a=a.reshape(SIZE,SIZE,4)[::-1]   # row 0 = top (v=1)
    np.save(out+'/maps/'+name+'.npy',a[...,0] if channels==1 else a[...,:3])
def geo(attr):
    return lambda nt,i: nt.nodes.new('ShaderNodeNewGeometry').outputs[attr]
def const(f):
    def b(nt,i):
        v=nt.nodes.new('ShaderNodeRGB'); v.outputs[0].default_value=(*f(i),1); return v.outputs[0]
    return b
emit(const(lambda i:(1,1,1)));           bake('mask',channels=1)
emit(const(lambda i:((i+.5)/8,)*3));     bake('zone',channels=1)
emit(geo('Position'));                   bake('pos')
def attr(name):
    def b(nt,i):
        a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_type='GEOMETRY'; a.attribute_name=name; return a.outputs['Fac']
    return b
emit(attr('dragon'));                    bake('dragon',channels=1)
emit(geo('Normal'));                     bake('nrm')
emit(geo('Pointiness'));                 bake('curv',channels=1)
# AO with the gun broken open: the breech faces, the receiver's front and the fore-end's rear are seen then and must not bake black
# as the closed gun buries them; the closed gun hides those faces, so nothing visible loses its AO
def turn_barrels(deg):
    flags=mesh.attributes['barrel'].data
    vs={v for p,fl in zip(mesh.polygons,flags) if fl.value>.5 for v in p.vertices}
    h=Vector(HINGE)*.01; m=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,'Y')@Matrix.Translation(-h)
    for i in vs: mesh.vertices[i].co=m@mesh.vertices[i].co
    mesh.update()
turn_barrels(OPEN_DEG)
bake('ao',kind='AO',channels=1,samples=64)
turn_barrels(-OPEN_DEG)
# One slot for the game: all faces on material "Skin" (M_PD_Skin in Unreal); the zones stay in the .blend for the previews
bpy.ops.wm.save_as_mainfile(filepath=out+'/PaleDragon.blend')
skin=bpy.data.materials.new('Skin')
mesh.materials.clear(); mesh.materials.append(skin)
for poly in mesh.polygons: poly.material_index=0
# Modelled with the muzzle along +X. The game's shotgun points its muzzle along Unreal +Y (Blender -Y),
# so the exported meshes are turned a quarter to the right. Two meshes (the break action): SM_PaleDragon (stock and receiver) and
# SM_PD_Barrels (the barrel group, origin at the hinge); both keep the one UV atlas.
TURN=Matrix.Rotation(-pi/2,4,'Z')
def export_part(path,barrels):
    me=mesh.copy(); ob=bpy.data.objects.new(os.path.basename(path),me); sc.collection.objects.link(ob)
    bm=bmesh.new(); bm.from_mesh(me); fl=bm.faces.layers.float['barrel']
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if (f[fl]>.5)!=barrels],context='FACES'); bm.to_mesh(me); bm.free()
    if barrels: me.transform(Matrix.Translation(-Vector(HINGE)*.01))
    me.transform(TURN)
    for o in sc.objects: o.select_set(o is ob)
    bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.fbx(filepath=path,use_selection=True,bake_space_transform=True,bake_anim=False,mesh_smooth_type='FACE',add_leaf_bones=False)
    print('PART %s %d faces'%(os.path.basename(path),len(me.polygons)))
    bpy.data.objects.remove(ob,do_unlink=True); bpy.data.meshes.remove(me)
export_part(out+'/PaleDragon.fbx',False)
export_part(out+'/PD_Barrels.fbx',True)
bpy.context.view_layer.objects.active=obj; obj.select_set(True)
print('PALE DRAGON',len(verts),'vertices',len(faces),'faces')
# the shell (12 gauge, own model): red ribbed hull with a folded crimp, brass head with rim and primer; origin at the head's rim face,
# axis along modelling +X, turned like the gun. Two slots: Hull, Brass (own plain materials in the editor, not the skin atlas)
def shell():
    sv,sf,sm=[],[],[]
    def ring_loft(profile,mat,n=24):
        o=len(sv)
        for x,r in profile: sv.extend((x*.01,r*cos(2*pi*j/n)*.01,r*sin(2*pi*j/n)*.01) for j in range(n))
        for i in range(1,len(profile)):
            for j in range(n):
                a=o+(i-1)*n+j; b=o+(i-1)*n+(j+1)%n; sf.append((a,b,b+n,a+n)); sm.append(mat)
        sf.append(tuple(reversed(range(o,o+n)))); sm.append(mat); sf.append(tuple(range(len(sv)-n,len(sv)))); sm.append(mat)
    L,R,RR,H=SHELL_LEN,SHELL_R,SHELL_RIM_R,SHELL_HEAD_LEN
    ring_loft([(0,.3),(0,RR),(.12,RR),(.16,R+.02),(H,R+.02),(H+.02,R)],1)          # brass: rim, head (primer = the small rear cap)
    ring_loft([(H,R-.01),(L-.35,R),(L-.1,R*.93),(L,R*.55),(L,.001)],0)                # hull with the folded crimp
    me=bpy.data.meshes.new('SM_PD_Shell'); me.from_pydata(sv,[],sf); me.update()
    for nm,col in (('Hull',(.55,.03,.02,1)),('Brass',(.8,.6,.25,1))):
        m=bpy.data.materials.new(nm); m.diffuse_color=col; me.materials.append(m)
    for p,k in zip(me.polygons,sm): p.material_index=k; p.use_smooth=True
    me.validate(); me.transform(TURN)
    ob=bpy.data.objects.new('SM_PD_Shell',me); sc.collection.objects.link(ob)
    for o in sc.objects: o.select_set(o is ob)
    bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.fbx(filepath=out+'/PD_Shell.fbx',use_selection=True,bake_space_transform=True,bake_anim=False,mesh_smooth_type='FACE',add_leaf_bones=False)
    bpy.data.objects.remove(ob,do_unlink=True)
shell()
bpy.context.view_layer.objects.active=obj
for o in sc.objects: o.select_set(o is obj)
# raw side view for the HUD sprite (tools/hud_icon.py makes the white silhouette): muzzle left as in the game's sprites
sc.render.engine='BLENDER_WORKBENCH'
sc.render.film_transparent=True
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGBA'
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
sc.collection.objects.link(cam); sc.camera=cam; cam.data.type='ORTHO'
v=Vector((0,1,0)); cam.location=Vector((.084,0,.006))+v*2; cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=.88; sc.render.resolution_x=1064; sc.render.resolution_y=320
sc.render.filepath=out+'/HudRaw.png'; bpy.ops.render.render(write_still=True)
