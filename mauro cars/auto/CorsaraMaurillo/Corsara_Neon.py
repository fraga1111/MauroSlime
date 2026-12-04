"""Blender 4.5+/5.x. Run in a fresh Blender session:
blender -b -P Corsara.py -- /path/to/output
This generator resets the current scene. All dimensions are in metres.
"""
import bpy, math, os, sys, struct, zlib, tempfile
from mathutils import Vector
from math import sin, cos, pi
from pathlib import Path

args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
out = Path(args[0] if args else bpy.path.abspath("//")).resolve()
out.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'

def collection(name):
    c=bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

def material(name, rgb, metal=0, rough=.5, glow=0):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    for key,value in [('Base Color',(*rgb,1)),('Metallic',metal),('Roughness',rough),('Emission Color',(*rgb,1)),('Emission Strength',glow)]:
        p.inputs[key].default_value=value
    return m

black=material('01 | Vernice nero opaco',(.018,.022,.028),.48,.42)
edge=material('02 | Grafite satinata',(.058,.070,.083),.68,.34)
rubber=material('03 | Gomma al carbone',(.012,.015,.018),.04,.78)
steel=material('04 | Titanio brunito',(.19,.215,.22),.82,.32)
yellow=material('05 | Limone elettrico',(.74,.94,.001),.15,.31,.85)
pink=material('06 | Fucsia',(.96,.001,.26),.18,.32,2.1)
green=material('07 | Verde acido',(.067,1,.10),.16,.30,.65)
heat=material('08 | Fiamma solare',(1,.47,.002),0,.55,1.15)
core=material('09 | Cuore incandescente',(1,.95,.22),0,.45,1.6)
hull=collection('01  Scafo')
deck=collection('02  Abitacolo')
rig=collection('03  Vela e sartiame')
engine=collection('06  Turbina')
fx=collection('07  Fiamma')
studio=collection('08  Studio')

def assign(o,name,m,c):
    o.name=name
    for old in list(o.users_collection): old.objects.unlink(o)
    c.objects.link(o)
    o.data.materials.append(m)
    return o

def mesh(name,v,f,m,c):
    d=bpy.data.meshes.new(name)
    d.from_pydata(v,[],f)
    d.update()
    return assign(bpy.data.objects.new(name,d),name,m,c)

def bevel(o,w):
    mod=o.modifiers.new('Smusso lavorato','BEVEL')
    mod.width=w
    mod.segments=2
    mod=o.modifiers.new('Normali','WEIGHTED_NORMAL')
    return o

def box(name,p,size,m,c,w=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p)
    o=assign(bpy.context.object,name,m,c)
    for v in o.data.vertices:
        for i in range(3): v.co[i]*=size[i]
    if w: bevel(o,min(w,min(size)*.40))
    return o

def rod(name,a,b,r,m,c,r2=None,n=12):
    a,b=Vector(a),Vector(b)
    bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=r,radius2=r if r2 is None else r2,depth=(b-a).length,location=(a+b)/2)
    o=assign(bpy.context.object,name,m,c)
    o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler()
    return o

def pipe(name,points,r,m,c):
    for a,b in zip(points,points[1:]): rod(name,a,b,r,m,c,n=8)

def bridge(name,rings,m,c,close=False):
    n=len(rings[0])
    f=[]
    for k in range(len(rings) if close else len(rings)-1):
        a=k*n
        b=((k+1)%len(rings))*n
        for i in range(n):
            j=(i+1)%n
            f.append((a+i,a+j,b+j,b+i))
    return mesh(name,sum(rings,[]),f,m,c)

# Continuous shell, with coaming and a recessed cockpit floor.
outline=[(-2.47,-.84),(-1.97,-1.12),(.78,-1.19),(1.91,-.89),(2.68,-.45),(3.21,0),(2.68,.45),(1.91,.89),(.78,1.19),(-1.97,1.12),(-2.47,.84)]
def rise(x): return .052*max(0,x-.65)**1.8
def ring(sx,sy,h): return [(x*sx,y*sy,h+rise(x)) for x,y in outline]
rings=[ring(.78,.48,.53),ring(.96,.86,1.03),ring(1,1,1.56),ring(.97,.96,1.62),ring(.79,.76,1.57),ring(.72,.65,1.08)]
o=bridge('Scafo • monoscocca con pozzetto',rings,black,hull)
n=len(outline)
bm=o.data
faces=[tuple(p.vertices) for p in bm.polygons]+[tuple(reversed(range(n))),tuple(range(5*n,6*n))]
verts=[tuple(v.co) for v in bm.vertices]
bm.clear_geometry()
bm.from_pydata(verts,[],faces)
bm.materials.append(edge)
for p in bm.polygons[2*n:4*n]: p.material_index=1
bevel(o,.021)
# Faceted bulwarks and continuous open safety rail.
for s in (-1,1):
    side=[(x,s*abs(y),1.62+rise(x)) for x,y in outline[:6]]
    rail=[(x*1.006,y*1.015,z+.26) for x,y,z in side]
    pipe('Corrimano',rail,.032,edge,hull)
    for a,b in zip(side,side[1:]):
        for t in (0,.5):
            foot=Vector(a).lerp(Vector(b),t)
            top=foot+Vector((.075,.01*s,.26))
            rod('Candeliere',foot,top,.022,black,hull)
    pipe('Luce di cinta',[(x,y*1.003,z-.119) for x,y,z in side],.018,pink,hull)
    pipe('Profilo della ruota di prua',[(3.20,0,1.55+rise(3.2)),(2.84,0,1.12+rise(3.2)),(2.53,0,.54+rise(3.2))],.016,yellow,hull) if s==1 else None
    box('Carenatura poppiera',(-2.14,s*.60,1.60),(.64,.40,.39),black,hull,.08)
    beam=box('Lama di luce',(-2.14,s*.81,1.63),(.33,.023,.04),yellow,hull,.008)
    pipe('Profilo carena', [(-2.14,s*1.012,1.27),(-1.95,s*1.052,1.29),(-.25,s*1.09,1.30)],.016,pink,hull)
    pipe('Luce rail prodiero',rail[-3:],.012,yellow,hull)
rod('Antenna di poppa',(-2.12,.61,1.77),(-2.12,.61,2.30),.021,edge,hull)
rod('Luce di via',(-2.12,.61,2.30),(-2.12,.61,2.37),.047,yellow,hull)
for i in range(12):
    x=-1.66+i*.25
    box('Pagliolo antiscivolo',(x,0,1.106+rise(x)),(.23,1.32,.04),rubber,deck,.012)
box('Panca • seduta',(-.82,0,1.32),(.61,.93,.15),rubber,deck,.065)
box('Panca • schienale',(-1.15,0,1.53),(.13,.97,.51),black,deck,.05).rotation_euler.y=-.13
for y in [-.37,.37]: box('Supporto seduta',(-.83,y,1.18),(.39,.07,.18),edge,deck)
box('Console',(.08,0,1.41),(.26,.69,.43),edge,deck,.045)
for y in [-.19,0,.19]: box('Spia console',(.07,y,1.633),(.09,.09,.013),green,deck,.008)

# Capsule path for the two independent tracked units.
def belt(t):
    a,r=1.63,.49
    if t<2*a: return (-a+t,r,0)
    t-=2*a
    if t<pi*r:
        q=t/r
        return (a+r*sin(q),r*cos(q),q)
    t-=pi*r
    if t<2*a: return (a-t,-r,pi)
    q=(t-2*a)/r+pi
    return (-a+r*sin(q),r*cos(q),q)
length=6.52+pi*.98
for s,idx,side in [(-1,4,'Dritta'),(1,5,'Sinistra')]:
    c=collection(f'0{idx}  Cingolo {side}')
    y=s*1.10
    rows=[]
    for i in range(60):
        x,z,q=belt(length*i/60)
        rows.append([(x+d*sin(q),y+dy,.584+z+d*cos(q)) for d,dy in [(-.06,-.27),(.015,-.27),(.015,.27),(-.06,.27)]])
    bridge('Nastro continuo '+side,rows,rubber,c,True)
    for i in range(46):
        x,z,q=belt(length*i/46)
        for label,dy,dims,d,m in [('Maglia',0,(.18,.62,.09),.046,black),('Costola',0,(.061,.52,.035),.10,edge)]:
            o=box(label,(x+d*sin(q),y+dy,.584+z+d*cos(q)),dims,m,c,.012)
            o.rotation_euler.y=q
    for i,x in enumerate([-1.63,-1.11,-.68,-.24,.22,.68,1.11,1.63]):
        end=i in (0,7)
        radius=.427 if end else .19
        z=.584 if end else .31
        def wheel(label,d1,d2,r,m):
            return rod(label,(x,y+s*d1,z),(x,y+s*d2,z),r,m,c,n=24)
        wheel('Ruota gommata',-.245,.245,radius,rubber)
        wheel('Corona',.245,.264,radius*.86,yellow if end else edge)
        wheel('Cerchio incavato',.264,.277,radius*(.76 if end else .64),black)
        wheel('Disco mozzo',.277,.29,radius*.41,edge)
        wheel('Perno',.29,.31,radius*.21,black)
    for x in [-.87,0,.87]:
        rod('Rullo di rinvio',(x,y,.78),(x,y+s*.23,.78),.14,black,c,n=16)
        pts=[(x-.37,.255),(x-.20,.49),(x+.23,.51),(x+.34,.29)]
        pipe('Bilanciere',[(a,y+s*.31,b) for a,b in pts],.027,edge,c)
    rod('Guida fucsia',(-1.28,y+s*.284,.174),(1.28,y+s*.284,.174),.014,pink,c,n=6)
    rod('Indicatore verde',(-.60,y+s*.249,.85),(.87,y+s*.249,.85),.019,green,c,n=6)
    box('Longherone sospensione',(-.08,y-s*.22,.75),(3.9,.22,.33),edge,c,.08)

# Hand-drawn sail insignia baked into a packed, portable PNG.
def sailcloth():
    N=512
    canvas=bytearray(N*N*3)
    for y in range(N):
        for x in range(N):
            shade=((x*23+y*19+x*y)%7)+ (4 if (x+y//3)%98<2 else 0)
            i=(y*N+x)*3
            canvas[i:i+3]=bytes((36+shade,40+shade,47+shade))
    def fill(pts,col):
        for y in range(max(0,int(min(p[1] for p in pts))),min(N,1+int(max(p[1] for p in pts)))):
            xs=[]
            for a,b in zip(pts,pts[1:]+pts[:1]):
                if min(a[1],b[1])<=y+.5<max(a[1],b[1]):
                    xs.append(a[0]+(y+.5-a[1])*(b[0]-a[0])/(b[1]-a[1]))
            xs.sort()
            for l,r in zip(xs[::2],xs[1::2]):
                l,r=max(0,math.ceil(l)),min(N,math.ceil(r))
                if r>l: canvas[(y*N+l)*3:(y*N+r)*3]=bytes(col)*(r-l)
    # Vector insignia in texture space, including the hat band and teeth.
    light=(222,245,12)
    dark=(28,28,31)
    def ellipse(x,y,rx,ry,color):
        fill([(x+rx*cos(i*pi/32),y+ry*sin(i*pi/32)) for i in range(64)],color)
    def stroke(a,b,w,color):
        dx,dy=b[0]-a[0],b[1]-a[1]
        L=math.hypot(dx,dy)
        nx,ny=-dy*w/(2*L),dx*w/(2*L)
        fill([(a[0]+nx,a[1]+ny),(b[0]+nx,b[1]+ny),(b[0]-nx,b[1]-ny),(a[0]-nx,a[1]-ny)],color)
    for a,b in [((120,289),(243,425)),((243,289),(120,425))]:
        stroke(a,b,8,light)
        stroke(a,b,4,dark)
        for x,y in [a,b]:
            for dx,dy in [(-4,3),(3,-4)]:
                ellipse(x+dx,y+dy,8,8,light)
                ellipse(x+dx,y+dy,5,5,dark)
    ellipse(182,381,25,36,light)
    ellipse(182,379,22,34,dark)
    for x in (168,177,187,196):stroke((x,389),(x,408),2,light)
    stroke((160,399),(204,399),2,light)
    ellipse(182,355,42,41,light)
    ellipse(182,355,39,38,dark)
    for x in (166,198):ellipse(x,357,10,11,light)
    fill([(182,369),(176,379),(187,379)],light)
    fill([(182+38*cos(a*pi/40),332-37*sin(a*pi/40)) for a in range(41)],light)
    fill([(182+35*cos(a*pi/40),332-34*sin(a*pi/40)) for a in range(41)],dark)
    fill([(145,322),(219,322),(222,333),(143,333)],(245,186,12))
    ellipse(182,335,61,7,light)
    ellipse(182,335,55,3,dark)
    for j in range(8):
        y=40+j*56
        fill([(0,y),(42,y+15),(50,y+38),(0,y+18)],(132,18,82))
    def chunk(k,d): return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d)&0xffffffff)
    raw=b''.join(b'\0'+canvas[i:i+N*3] for i in range(0,len(canvas),N*3))
    data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',N,N,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/'Corsara_Insegna.png'
        path.write_bytes(data)
        im=bpy.data.images.load(str(path))
        im.pack()
    m=material('10 | Tela corsara',(.035,.04,.05),0,.91)
    node=m.node_tree.nodes.new('ShaderNodeTexImage')
    node.image=im
    m.node_tree.links.new(node.outputs['Color'],m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    m.use_backface_culling=False
    return m

def sail(u,v):
    # Convex leading edge, hollow leech and shallow belly.
    aft=-1.39+.26*sin(pi*v)-.12*v
    fore=1.78-.92*v-2.32*v**2
    return (aft+(fore-aft)*u,-.21-.31*sin(pi*u)*sin(pi*(.12+.76*v)),2.16+2.64*v+.12*sin(pi*u)*(1-v))
nu,nv=26,24
v=[sail(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)]
f=[(k,k+1,k+nu+2,k+nu+1) for j in range(nv) for i in range(nu) for k in [j*(nu+1)+i]]
o=mesh('Randa curva • pirata col cappello',v,f,sailcloth(),rig)
uv=o.data.uv_layers.new()
for p in o.data.polygons:
    p.use_smooth=True
    for i in p.loop_indices:
        k=o.data.loops[i].vertex_index
        x,y,z=v[k]
        uv.data[i].uv=((x+1.52)/3.32,(z-2.14)/2.68)
rod('Albero',(.05,.0,1.12),(-.05,0,4.94),.067,edge,rig,.038)
rod('Piede albero',(.05,0,1.13),(.04,0,1.56),.16,black,rig,.11)
for j in (0,1):
    pipe('Balumina luminosa',[sail(j,i/nv) for i in range(nv+1)],.013,pink if j==0 else yellow,rig)
pipe('Boma curvo',[sail(i/nu,0) for i in range(nu+1)],.025,pink,rig)
rod('Pennone',sail(.5,1),(-.05,0,4.76),.024,edge,rig)
for y in [-.89,.89]:
    rod('Sartia',(-1.72,y,1.64),(-.05,0,4.77),.008,rubber,rig,n=6)
# Stern nozzle: open shroud, annular collars and cooling ribs.
def nozzle_ring(x,r): return [(x,r*cos(2*pi*i/24),1.18+r*sin(2*pi*i/24)) for i in range(24)]
bridge('Turbina • ugello anulare',[nozzle_ring(x,r) for x,r in [(-2.20,.29),(-2.50,.45),(-2.89,.43),(-3.18,.34),(-3.18,.265),(-2.80,.23),(-2.20,.19)]],edge,engine,True)
for x,r,m in [(-2.59,.455,yellow),(-3.13,.36,yellow)]:
    bridge('Fascia turbina',[nozzle_ring(x+dx,r+dr) for dx,dr in [(0,0),(-.045,0),(-.045,-.018),(0,-.018)]],m,engine,True)
for i in range(12):
    a=i*2*pi/12
    rod('Aletta raffreddamento',(-2.61,.445*cos(a),1.18+.445*sin(a)),(-3.05,.39*cos(a),1.18+.39*sin(a)),.032,black,engine,.019,n=5)
def plume():
    rows=[]
    for j,(x,r,dy,dz) in enumerate([(-3.10,.194,0,0),(-3.31,.24,0,0),(-3.68,.184,.018,.03),(-3.90,.14,-.03,.06),(-4.23,.077,-.045,.065)]):
        rows.append([(x+.045*sin(i*3+j),dy+r*(1+.15*sin(i*4+j))*cos(2*pi*i/9+j*.19),1.18+dz+r*sin(2*pi*i/9+j*.19)) for i in range(9)])
    verts=sum(rows,[])+[(-4.55,-.06,1.33)]
    faces=[tuple(reversed(range(9)))]+[(k*9+i,k*9+(i+1)%9,(k+1)*9+(i+1)%9,(k+1)*9+i) for k in range(4) for i in range(9)]+[(36+i,36+(i+1)%9,45) for i in range(9)]
    o=mesh('Fiamma • getto giallo',verts,faces,heat,fx)
    o.data.materials.append(core)
    for p in o.data.polygons:
        if p.index%9 in (4,5): p.material_index=1
plume()
# Twisting tongues taper independently around the hot central jet.
for i in range(13):
    a=2*pi*i/13
    sections=[]
    for j in range(8):
        t=j/7
        angle=a+.72*t+.21*sin(i+j)
        off=.13+.095*sin(pi*t)+.055*t
        radius=(.054+.029*sin(i)**2)*(1-.965*t)
        x=-3.12-(.88+.53*(.5+.5*sin(i*2.9)))*t
        sections.append([(x,off*cos(angle)+radius*cos(q*pi/3),1.18+off*sin(angle)+radius*sin(q*pi/3)+.05*t) for q in range(6)])
    bridge('Lingua di fuoco',sections,heat if i%3 else core,fx)
# Crown badge on the upper transom.
badge=[(-.18,1.69),(-.13,1.54),(.13,1.54),(.18,1.69),(.07,1.61),(0,1.73),(-.07,1.61),(-.18,1.69)]
box('Stemma di poppa',(-2.48,0,1.63),(.12,.46,.32),black,hull,.035)
pipe('Corona',[(-2.548,y,z) for y,z in badge],.012,yellow,hull)

# Batch rigid pieces by functional component while preserving editable mesh islands.
def batch(c,name,exclude=()):
    objs=[o for o in c.objects if o.type=='MESH' and o not in exclude]
    if not objs:return
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        bpy.context.view_layer.objects.active=o
        for mod in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=mod.name)
        o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.object.join()
    bpy.context.object.name=name
batch(hull,'Scafo e falchetta')
batch(deck,'Abitacolo vuoto')
for c in list(scene.collection.children):
    if 'Cingolo' in c.name: batch(c,c.name[4:])
sailobj=next(o for o in rig.objects if o.name.startswith('Randa'))
batch(rig,'Alberatura e sartiame',(sailobj,))
batch(engine,'Turbina di poppa')
batch(fx,'Fiamma • getto giallo')
asset=[o for o in scene.objects if o.type=='MESH']
# Recalculate consistent exterior normals on closed islands; remove no geometry.
import bmesh
for o in asset:
    bm=bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()
    assert not o.data.validate(),o.name
    o.data.calc_loop_triangles()
    assert all(t.area>1e-10 for t in o.data.loop_triangles),o.name
root=bpy.data.objects.new('Corsara Neon',None)
hull.objects.link(root)
for o in asset: o.parent=root
# Origin of detachable flame is the nozzle mouth.
flame=next(iter(fx.objects))
from mathutils import Matrix
pivot=Vector((-3.13,0,1.18))
flame.data.transform(Matrix.Translation(-pivot))
flame.location=pivot
bpy.ops.object.select_all(action='DESELECT')
for o in [root]+asset:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out/'Corsara_Neon.glb'),export_format='GLB',use_selection=True,export_yup=True,export_extras=True)
print('ASSET',len(asset),'meshes',sum(len(o.data.loop_triangles) for o in asset),'triangles')

# Studio lighting and camera are Blender-only.
floor=material('Studio | Fondale',(.018,.014,.024),.3,.35)
box('Fondale',(0,0,-.12),(200,200,.14),floor,studio)
def point(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,p,energy,size,color):
    d=bpy.data.lights.new(name,'AREA')
    d.energy=energy
    d.shape='DISK'
    d.size=size
    d.color=color
    o=bpy.data.objects.new(name,d)
    studio.objects.link(o)
    o.location=p
    point(o,(0,0,1.8))
light('Softbox',(-3,-5,9),1100,6,(.91,.95,1))
light('Bordo',(3,4,7),1700,5,(.77,.89,1))
light('Riempimento',(-6,3,4),900,4,(1,.12,.54))
cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Camera'))
studio.objects.link(cam)
cam.location=(-7.8,-13.6,5.1)
target=(-.57,0,2.37)
point(cam,target)
cam.data.type='ORTHO'
cam.data.ortho_scale=8.55
scene.camera=cam
scene.world=bpy.data.worlds.new('Studio • ambiente')
scene.world.color=(.36,.36,.36)
scene.render.engine='CYCLES'
scene.view_settings.view_transform='Standard'
scene.view_settings.exposure=-.6
scene.cycles.samples=24
scene.cycles.use_denoising=True
scene.render.resolution_x=1120
scene.render.resolution_y=880
scene.render.resolution_percentage=100
scene.render.filepath=str(out/'Corsara_Neon.png')
for o in studio.objects:o.hide_set(True)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active
        sp.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
        sp.region_3d.view_distance=10.8
        sp.region_3d.view_location=target
        sp.shading.color_type='MATERIAL'
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=root
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Corsara_Neon.blend'))
bpy.ops.render.render(write_still=True)


