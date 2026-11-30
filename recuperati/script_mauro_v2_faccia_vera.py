"""Mauro boss, standing, built with MPFB (MakeHuman for Blender) + hand-made outfit."""
import bpy, bmesh, sys, math, random
import numpy as np
from mathutils import Vector, Matrix, noise, kdtree
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--")+1:]
OUT_GLB, OUT_BLEND, OUTDIR, REF, OUT_HEAD = argv[:5]
TARGET_H = 1.60
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService

# ---------------------------------------------------------------- human
macro = TargetService.get_default_macro_info_dict()
macro.update(gender=1.0, age=0.82, muscle=0.45, weight=0.95, height=0.30, proportions=0.45)
macro["race"] = {"asian": 0.0, "caucasian": 1.0, "african": 0.0}
body = HumanService.create_human(macro_detail_dict=macro)
TargetService.bake_targets(body)
body.name = "Mauro_Corpo"
_bg = body.vertex_groups["body"].index
_zs = [v.co.z for v in body.data.vertices if any(g.group == _bg for g in v.groups)]
_h = max(_zs) - min(_zs)
body.scale = (TARGET_H / _h,) * 3
with bpy.context.temp_override(object=body, active_object=body, selected_objects=[body], selected_editable_objects=[body]):
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
print("HEIGHT", _h, "->", body.dimensions.z)

def vg_center(obj, name):
    gi = obj.vertex_groups[name].index
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
    return sum(pts, Vector()) / len(pts)

eye_l = vg_center(body, "helper-l-eye"); eye_r = vg_center(body, "helper-r-eye")
rig = HumanService.add_builtin_rig(body, "default")
rig.name = "Mauro_Rig"

def ctx(obj):
    return bpy.context.temp_override(object=obj, active_object=obj, selected_objects=[obj], selected_editable_objects=[obj])

# drop helper geometry for good
for m in list(body.modifiers):
    if m.type == 'MASK':
        with ctx(body): bpy.ops.object.modifier_apply(modifier=m.name)

bpy.context.view_layer.update()
front_sign = -1.0 if (eye_l.y + eye_r.y) / 2 < 0 else 1.0     # direction the face looks along Y
FRONT = Vector((0, front_sign, 0))
print("FRONT", front_sign, "eyes", eye_l, eye_r)

# ---------------------------------------------------------------- relaxed standing pose -> new rest pose
pb = rig.pose.bones
def rotate_world(bone, axis, ang):
    pbn = pb[bone]; head = (rig.matrix_world @ pbn.matrix).to_translation()
    R = Matrix.Translation(head) @ Matrix.Rotation(ang, 4, axis) @ Matrix.Translation(-head)
    pbn.matrix = rig.matrix_world.inverted() @ R @ rig.matrix_world @ pbn.matrix
    bpy.context.view_layer.update()

for side, sgn in (("L", 1), ("R", -1)):
    b = pb[f"upperarm01.{side}"]
    d = (b.tail - b.head).normalized()
    cur = math.atan2(abs(d.x), -d.z)                 # angle from straight down
    target = math.radians(13)
    sx = 1 if d.x > 0 else -1
    rotate_world(f"upperarm01.{side}", Vector((0, 1, 0)), sx * (cur - target))
    rotate_world(f"lowerarm01.{side}", Vector((1, 0, 0)), front_sign * -math.radians(8))   # slight elbow bend

arm_mod = next(m for m in body.modifiers if m.type == 'ARMATURE')
with ctx(body): bpy.ops.object.modifier_apply(modifier=arm_mod.name)
bpy.context.view_layer.objects.active = rig; rig.select_set(True)
bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.select_all(action='SELECT')
bpy.ops.pose.armature_apply(selected=False); bpy.ops.object.mode_set(mode='OBJECT')
am = body.modifiers.new("Armature", 'ARMATURE'); am.object = rig
bpy.context.view_layer.update()

# ---------------------------------------------------------------- body regions from bone weights
bones = rig.data.bones
def under(bname, root):
    b = bones.get(bname)
    while b:
        if b.name == root: return True
        b = b.parent
    return False
def region_of(bname):
    if any(under(bname, r) for r in ("wrist.L", "wrist.R")): return "hand"
    if any(under(bname, r) for r in ("foot.L", "foot.R")): return "foot"
    if any(under(bname, r) for r in ("neck01",)): return "head"
    if any(under(bname, r) for r in ("upperleg01.L", "upperleg01.R")): return "leg"
    if any(under(bname, r) for r in ("clavicle.L", "clavicle.R")): return "arm"
    return "torso"

gname = {g.index: g.name for g in body.vertex_groups}
bone_names = set(b.name for b in bones)
me = body.data
vreg = []
for v in me.vertices:
    best = max((g for g in v.groups if gname[g.group] in bone_names), key=lambda g: g.weight, default=None)
    vreg.append(region_of(gname[best.group]) if best else "torso")

def bh(name): return (rig.matrix_world @ bones[name].head_local)
z_neck = bh("neck01").z
z_hip = bh("upperleg01.L").z
z_knee = bh("lowerleg01.L").z
wrists = [bh("wrist.L"), bh("wrist.R")]
z_top = max(v.co.z for v in me.vertices)
scalp = body.vertex_groups["scalp"].index
ears_g = body.vertex_groups["ears"].index
print("Z neck/hip/knee/top", z_neck, z_hip, z_knee, z_top)

# ---------------------------------------------------------------- materials
def mat(name, rgb, metal=0.0, rough=0.6, vcol=False, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    if vcol:
        n = m.node_tree.nodes.new("ShaderNodeVertexColor"); n.layer_name = "Col"
        m.node_tree.links.new(n.outputs["Color"], b.inputs["Base Color"])
    m.diffuse_color = (*rgb, 1)
    return m
M = dict(
    skin=mat("Pelle", (0.72, 0.50, 0.40), rough=0.55),
    hair=mat("Capelli_grigi", (0.55, 0.53, 0.52), rough=0.9),
    shirt=mat("Camicia_nera", (0.025, 0.025, 0.03), rough=0.7),
    pants=mat("Pantaloni_neri", (0.02, 0.02, 0.02), rough=0.8),
    shoes=mat("Scarpe", (0.01, 0.01, 0.01), rough=0.25),
    fur=mat("Pelliccia", (0.90, 0.85, 0.75), rough=1.0, vcol=True),
    gold=mat("Oro", (1.0, 0.72, 0.28), metal=1.0, rough=0.22),
    pink=mat("Rosa_occhiali", (0.90, 0.04, 0.38), rough=0.35),
    lens=mat("Lenti", (0.01, 0.01, 0.015), metal=0.6, rough=0.05),
)
me.materials.clear()
order = ["skin", "hair", "shirt", "pants", "shoes"]
for k in order: me.materials.append(M[k])
for p in me.polygons:
    regs = [vreg[i] for i in p.vertices]; r = max(set(regs), key=regs.count)
    c = p.center
    if r in ("head", "hand"):
        k = "skin"
        behind = (c.y - eye_l.y) * front_sign < -0.085
        if r == "head" and behind and eye_l.z - 0.035 < c.z < z_top - 0.045 and not all(any(g.group == ears_g for g in me.vertices[i].groups) for i in p.vertices):
            k = "hair"
    elif r == "foot": k = "shoes"
    elif r == "leg": k = "pants"
    elif r == "torso" and c.z < z_hip + 0.10: k = "pants"
    else: k = "shirt"
    p.material_index = order.index(k)

# ---------------------------------------------------------------- FACE FROM THE PHOTO: project + bake
photo = bpy.data.images.load(REF); PW, PH = photo.size
ppx = np.array(photo.pixels[:], np.float32).reshape(PH, PW, photo.channels)[::-1, :, :3]   # row 0 = top, sRGB values
def photo_avg(x0, x1, y0, y1): return ppx[y0:y1, x0:x1].reshape(-1, 3).mean(axis=0)
SKIN_C = photo_avg(222, 232, 174, 184) * 0.5 + photo_avg(270, 280, 176, 184) * 0.5
HAIR_C = photo_avg(246, 266, 90, 97)
print("SKIN", SKIN_C, "HAIR", HAIR_C)

W = np.array([list(body.matrix_world @ v.co) for v in me.vertices])
NRM = np.array([list((body.matrix_world.to_3x3() @ v.normal).normalized()) for v in me.vertices])
head_idx = np.array([i for i, r in enumerate(vreg) if r == "head"])
fdot = W @ np.array(FRONT)
def pick(mask, key): ii = head_idx[mask[head_idx]]; return ii[np.argmax(key[ii])]
lips_g = body.vertex_groups["lips"].index
mouth = sum((W[v.index] for v in me.vertices if any(g.group == lips_g and g.weight > 0.5 for g in v.groups)), np.zeros(3))
mouth = mouth / sum(1 for v in me.vertices if any(g.group == lips_g and g.weight > 0.5 for g in v.groups))
midline = np.abs(W[:, 0]) < 0.007
nose = W[pick(midline & (W[:, 2] < eye_l.z - 0.01) & (W[:, 2] > eye_l.z - 0.08), fdot)]
chin_cands = midline & (W[:, 2] < mouth[2] - 0.02) & (fdot > mouth @ np.array(FRONT) - 0.035)
chin = W[pick(chin_cands, -W[:, 2])]
top = W[pick(np.ones(len(W), bool), W[:, 2])]
L3 = np.array([list(eye_r), list(eye_l), nose, mouth, chin, top])
L2 = np.array([[230, 152], [271, 161], [247, 172], [251, 186], [252, 206], [255, 92]], float)
Amat = np.c_[L3[:, 0], L3[:, 2], np.ones(len(L3))]
WT = np.array([6.0, 6.0, 2.5, 2.5, 1.0, 0.4])[:, None]          # eyes matter most (glasses sit there)
AFF, *_ = np.linalg.lstsq(Amat * WT, L2 * WT, rcond=None)
print("LANDMARK residual px", np.round(np.abs(Amat @ AFF - L2).max(axis=1), 1))
PXY = np.c_[W[:, 0], W[:, 2], np.ones(len(W))] @ AFF            # photo pixel of every vertex

# fallback colours + mask
def hair_w(i):
    back = -((W[i] - np.array(list(eye_l))) @ np.array(FRONT))
    t = np.clip((back - 0.045) / 0.05, 0, 1)
    t *= np.clip((W[i][2] - (eye_l.z - 0.05)) / 0.03, 0, 1)
    return t
ears = set(v.index for v in me.vertices if any(g.group == ears_g for g in v.groups))
fb = np.zeros((len(W), 3)); mask = np.zeros(len(W))
z_chin = chin[2]
for i, r in enumerate(vreg):
    if r in ("head", "hand"):
        hw = hair_w(i) if (r == "head" and i not in ears) else 0.0
        fb[i] = SKIN_C * (1 - hw) + HAIR_C * hw
    else:
        fb[i] = (0.02, 0.02, 0.02)
    if r == "head" and W[i][2] > z_chin - 0.012:
        fr = np.clip((NRM[i] @ np.array(FRONT) - 0.20) / 0.40, 0, 1)
        py = PXY[i, 1]
        rxe = 46 if py < 172 else 46 - (py - 172) * 0.45      # narrower round the jaw (chains in photo)
        e = ((PXY[i, 0] - 252) / max(rxe, 20)) ** 2 + ((py - 150) / 64) ** 2
        mask[i] = fr * np.clip((1.10 - e) / 0.3, 0, 1)
a_fb = me.color_attributes.new("fb", 'BYTE_COLOR', 'POINT')
for i in range(len(W)): a_fb.data[i].color_srgb = (*fb[i], 1)
a_m = me.attributes.new("mask", 'FLOAT', 'POINT'); a_m.data.foreach_set("value", mask.astype(np.float32))
base_uv = me.uv_layers[0].name
uvp = me.uv_layers.new(name="proj")
uvdata = np.zeros(len(me.loops) * 2, np.float32)
lv = np.array([l.vertex_index for l in me.loops])
uvdata[0::2] = PXY[lv, 0] / PW; uvdata[1::2] = 1 - PXY[lv, 1] / PH
uvp.data.foreach_set("uv", uvdata)
me.uv_layers.active = me.uv_layers[base_uv]; me.uv_layers[base_uv].active_render = True

TEX = bpy.data.images.new("Mauro_Pelle_Tex", 2048, 2048, alpha=False)
bake = bpy.data.materials.new("bake"); bake.use_nodes = True; nt = bake.node_tree
for n_ in list(nt.nodes): nt.nodes.remove(n_)
out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'
afb = nt.nodes.new("ShaderNodeAttribute"); afb.attribute_name = "fb"
amk = nt.nodes.new("ShaderNodeAttribute"); amk.attribute_name = "mask"
uvn = nt.nodes.new("ShaderNodeUVMap"); uvn.uv_map = "proj"
pim = nt.nodes.new("ShaderNodeTexImage"); pim.image = photo; pim.extension = 'EXTEND'
nt.links.new(uvn.outputs[0], pim.inputs[0])
nt.links.new(amk.outputs["Fac"], mix.inputs[0])
nt.links.new(afb.outputs["Color"], mix.inputs[6]); nt.links.new(pim.outputs["Color"], mix.inputs[7])
nt.links.new(mix.outputs[2], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])
tgt_node = nt.nodes.new("ShaderNodeTexImage"); tgt_node.image = TEX; nt.nodes.active = tgt_node; tgt_node.select = True
orig_mats = [m for m in me.materials]
for i in range(len(me.materials)): me.materials[i] = bake
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'
sc.render.bake.margin = 12
for o in bpy.context.scene.objects: o.select_set(False)
body.select_set(True); bpy.context.view_layer.objects.active = body
bpy.ops.object.bake(type='EMIT', margin=12, use_clear=True)
for i, m in enumerate(orig_mats): me.materials[i] = m
TEX.filepath_raw = OUTDIR + "/mauro_pelle_texture.png"; TEX.file_format = 'PNG'; TEX.save(); TEX.pack()
print("BAKED")
# final skin material uses the baked texture on the normal UVs
skin_tex = bpy.data.materials.new("Pelle_Mauro"); skin_tex.use_nodes = True
bs = skin_tex.node_tree.nodes["Principled BSDF"]; bs.inputs["Roughness"].default_value = 0.6
tn = skin_tex.node_tree.nodes.new("ShaderNodeTexImage"); tn.image = TEX
skin_tex.node_tree.links.new(tn.outputs["Color"], bs.inputs["Base Color"])
me.materials[order.index("skin")] = skin_tex; me.materials[order.index("hair")] = skin_tex
me.color_attributes.remove(me.color_attributes["fb"]); me.uv_layers.remove(me.uv_layers["proj"]); me.attributes.remove(me.attributes["mask"])
FACE = dict(eye_r=Vector(L3[0]), eye_l=Vector(L3[1]), nose=Vector(nose), chin=Vector(chin))

# ---------------------------------------------------------------- helpers
def body_world_bvh():
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(body.matrix_world)
    t = BVHTree.FromBMesh(bm); bm.free(); return t
BVH = body_world_bvh()
KD = kdtree.KDTree(len(me.vertices))
for i, v in enumerate(me.vertices): KD.insert(body.matrix_world @ v.co, i)
KD.balance()

def skin_to_body(obj, force_bone=None):
    """copy bone weights from nearest body vertex, add armature modifier"""
    for b in bones:
        if b.name not in obj.vertex_groups: obj.vertex_groups.new(name=b.name)
    if force_bone:
        obj.vertex_groups[force_bone].add(range(len(obj.data.vertices)), 1.0, 'REPLACE')
    else:
        for v in obj.data.vertices:
            _, idx, _ = KD.find(obj.matrix_world @ v.co)
            for g in me.vertices[idx].groups:
                n = gname[g.group]
                if n in bone_names and g.weight > 0.01:
                    obj.vertex_groups[n].add([v.index], g.weight, 'REPLACE')
    md = obj.modifiers.new("Armature", 'ARMATURE'); md.object = rig
    obj.parent = rig

def new_obj(name, mesh):
    o = bpy.data.objects.new(name, mesh); bpy.context.scene.collection.objects.link(o); return o

def curve_to_mesh(name, pts, radius, cyclic=False, mat_=None, flat=1.0, res=6):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = radius; cu.bevel_resolution = 2; cu.resolution_u = res
    sp = cu.splines.new('NURBS' if False else 'POLY'); sp.points.add(len(pts)-1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    sp.use_cyclic_u = cyclic
    tmp = bpy.data.objects.new(name+"_c", cu); bpy.context.scene.collection.objects.link(tmp)
    if flat != 1.0: tmp.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    o = new_obj(name, mesh)
    if mat_: mesh.materials.append(mat_)
    return o

def smooth_path(pts, it=3):
    pts = [Vector(p) for p in pts]
    for _ in range(it):
        pts = [pts[0]] + [(pts[i-1] + pts[i]*2 + pts[i+1]) / 4 for i in range(1, len(pts)-1)] + [pts[-1]]
    return pts

def furrify(obj, base=0.030, amp=0.016, subdiv=1, seed=0.0, vcol=True):
    """push outward along normals with clumpy noise, paint shading into vertex colour"""
    bm = bmesh.new(); bm.from_mesh(obj.data)
    if subdiv: bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=subdiv, use_grid_fill=True)
    bm.normal_update()
    disp = []
    for v in bm.verts:
        p = v.co * 1.0 + Vector((seed, seed, seed))
        n1 = noise.noise(p * 18.0); n2 = noise.noise(p * 55.0); n3 = noise.noise(Vector((p.x*90, p.y*90, p.z*25)))
        d = base + amp * (0.55*n1 + 0.30*n2 + 0.35*max(n3, 0))
        disp.append(d)
    for v, d in zip(bm.verts, disp): v.co += v.normal * d
    bm.to_mesh(obj.data); bm.free(); obj.data.validate()
    if vcol:
        a = obj.data.color_attributes.new("Col", 'BYTE_COLOR', 'POINT')
        lo, hi = min(disp), max(disp)
        base_c = Vector((0.97, 0.93, 0.85))
        for i, d in enumerate(disp):
            t = (d - lo) / max(hi - lo, 1e-6)
            k = 0.74 + 0.26 * t
            c = base_c * k
            a.data[i].color_srgb = (c.x, c.y, c.z, 1) if hasattr(a.data[i], "color_srgb") else (c.x, c.y, c.z, 1)
        obj.data.color_attributes.active_color = a
    for p in obj.data.polygons: p.use_smooth = True

# ---------------------------------------------------------------- coat: torso + sleeves (copied from body, open in front)
def open_w(z):   # half width of the front opening
    t = min(max((z_neck - z) / max(z_neck - z_knee, 1e-3), 0), 1)
    return 0.085 + 0.05 * t
bm = bmesh.new(); bm.from_mesh(me); bm.transform(body.matrix_world)
reg_ok = {"torso", "arm"}
cy_chest = sum(v.co.y for v in bm.verts if abs(v.co.z - (z_neck - 0.2)) < 0.03) / max(1, sum(1 for v in bm.verts if abs(v.co.z - (z_neck - 0.2)) < 0.03))
kill = []
for f in bm.faces:
    regs = [vreg[v.index] for v in f.verts]; r = max(set(regs), key=regs.count)
    c = f.calc_center_median()
    keep = r in reg_ok and c.z > z_hip + 0.02
    if keep and any((c - w).length < 0.075 for w in wrists): keep = False
    if keep and r == "torso" and c.z > z_neck - 0.035: keep = False
    if keep and r == "torso" and abs(c.x) < open_w(c.z) and (c.y - cy_chest) * front_sign > 0: keep = False
    if not keep: kill.append(f)
bmesh.ops.delete(bm, geom=kill, context='FACES')
cm = bpy.data.meshes.new("Pelliccia"); bm.to_mesh(cm); bm.free()
coat = new_obj("Mauro_Pelliccia", cm)
for p in cm.polygons: p.material_index = 0
cm.materials.append(M["fur"])
furrify(coat, base=0.034, amp=0.02, subdiv=1, seed=1.3)

# ---------------------------------------------------------------- shoes + trousers (shells over the body)
def shell(name, pick, offset, material, smooth_it=0, zcap=None):
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(body.matrix_world)
    kill = []
    for f in bm.faces:
        regs = [vreg[v.index] for v in f.verts]; r = max(set(regs), key=regs.count)
        if not pick(r, f.calc_center_median()): kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.normal_update()
    for _ in range(smooth_it):
        bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=0.6, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    for v in bm.verts: v.co += v.normal * offset
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free(); m.validate()
    for p in m.polygons: p.use_smooth = True
    o = new_obj(name, m); m.materials.append(material); return o
z_ankle = bh("foot.L").z
def shoe_hull():
    bm = bmesh.new()
    for sx in (1, -1):
        pts = [body.matrix_world @ v.co for v in me.vertices if vreg[v.index] == "foot" and v.co.x * sx > 0 and v.co.z < z_ankle + 0.03]
        new = [bm.verts.new(p) for p in pts]
        res = bmesh.ops.convex_hull(bm, input=new)
        bm.verts.ensure_lookup_table()
        for g in res.get("geom_interior", []) + res.get("geom_unused", []):
            if isinstance(g, bmesh.types.BMVert) and g.is_valid: bm.verts.remove(g)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
    for _ in range(4):
        bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * 0.006
        v.co.z = max(v.co.z, 0.0)
    m = bpy.data.meshes.new("Mauro_Scarpe"); bm.to_mesh(m); bm.free(); m.validate()
    for p in m.polygons: p.use_smooth = True
    o = new_obj("Mauro_Scarpe", m); m.materials.append(M["shoes"]); return o
shoes = shoe_hull()
pants = shell("Mauro_Pantaloni", lambda r, c: (r == "leg" and c.z > z_ankle + 0.035) or (r == "torso" and c.z < z_hip + 0.12), 0.011, M["pants"], smooth_it=2)

# ---------------------------------------------------------------- coat skirt (hip -> knee, open in front)
band = [body.matrix_world @ v.co for v in me.vertices if abs(v.co.z - (z_hip + 0.04)) < 0.02 and vreg[v.index] in ("torso", "leg")]
rx0 = max(abs(p.x) for p in band) + 0.045
ys = [p.y for p in band]; cy = (max(ys) + min(ys)) / 2; ry0 = (max(ys) - min(ys)) / 2 + 0.05
z0 = z_hip + 0.08; z1 = z_knee - 0.03
rows, cols = 14, 56
verts, faces = [], []
for i in range(rows + 1):
    t = i / rows; z = z0 + (z1 - z0) * t
    rx = rx0 + 0.11 * t ** 1.2; ry = ry0 + 0.07 * t ** 1.2
    half = math.asin(min(open_w(z) / rx, 0.95))
    front_ang = math.atan2(front_sign, 0)          # angle pointing to the front
    for j in range(cols + 1):
        a = front_ang + half + (2 * math.pi - 2 * half) * j / cols
        verts.append((math.cos(a) * rx, cy + math.sin(a) * ry, z))
for i in range(rows):
    for j in range(cols):
        a = i * (cols + 1) + j; b = a + cols + 1
        faces.append((a, a + 1, b + 1, b))
sm = bpy.data.meshes.new("Gonna"); sm.from_pydata(verts, [], faces); sm.update()
bm = bmesh.new(); bm.from_mesh(sm); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
# make normals point outward
c0 = Vector((0, cy, (z0 + z1) / 2))
if sum((f.normal.dot(f.calc_center_median() - c0) for f in bm.faces)) < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
bm.to_mesh(sm); bm.free()
skirt = new_obj("Mauro_Pelliccia_Gonna", sm); sm.materials.append(M["fur"])
furrify(skirt, base=0.012, amp=0.02, subdiv=1, seed=4.2)

# ---------------------------------------------------------------- collar + front borders (big fluffy fur)
def surf_front(x, z, off):
    hit = BVH.ray_cast(Vector((x, front_sign * 1.0, z)), Vector((0, -front_sign, 0)))
    if hit[0] is None: return None
    return hit[0] + FRONT * off
neck_band = [body.matrix_world @ v.co for v in me.vertices if abs(v.co.z - (z_neck - 0.01)) < 0.015]
nrx = max(abs(p.x) for p in neck_band) + 0.035
nys = [p.y for p in neck_band]; ncy = (max(nys) + min(nys)) / 2; nry = (max(nys) - min(nys)) / 2 + 0.04
collar_pts = []
front_ang = math.atan2(front_sign, 0)
for j in range(41):
    a = front_ang + 0.55 + (2 * math.pi - 1.1) * j / 40
    collar_pts.append(Vector((math.cos(a) * nrx * 1.25, ncy + math.sin(a) * nry * 1.1, z_neck - 0.045 + 0.02 * abs(math.cos(a)))))
lapel = {}
for sx in (1, -1):
    pts = []
    n = 30
    for i in range(n + 1):
        z = (z_neck - 0.04) + (z1 - (z_neck - 0.04)) * i / n
        x = sx * (open_w(z) + 0.01)
        if z > z0 - 0.02:
            p = surf_front(x, z, 0.03)
            if p is None: continue
        else:
            t = (z - z0) / (z1 - z0)
            rx = rx0 + 0.11 * t ** 1.2; ry = ry0 + 0.07 * t ** 1.2
            half = math.asin(min(open_w(z) / rx, 0.95))
            a = front_ang + (half if sx > 0 else -half) * (1 if front_sign > 0 else -1)
            a = front_ang + half if (math.cos(front_ang + half) * sx) > 0 else front_ang - half
            p = Vector((math.cos(a) * rx, cy + math.sin(a) * ry, z)) + FRONT * 0.012
        pts.append(p)
    lapel[sx] = smooth_path(pts, 4)
# join: right lapel bottom->top, collar around back, left lapel top->bottom
first = lapel[-1][::-1]; last = lapel[1]
cpts = collar_pts if (collar_pts[0] - first[-1]).length < (collar_pts[-1] - first[-1]).length else collar_pts[::-1]
border = smooth_path(first + cpts + last, 3)
fb = curve_to_mesh("Mauro_Pelliccia_Bordo", border, 0.042, mat_=M["fur"], res=2)
bm = bmesh.new(); bm.from_mesh(fb.data)
for v in bm.verts:
    if v.co.z > z_neck - 0.12:               # fatter collar around shoulders
        k = 1.0 + 0.6 * min((v.co.z - (z_neck - 0.12)) / 0.08, 1)
        v.co = Vector((v.co.x * (1 + 0.04*(k-1)), v.co.y, v.co.z))
bm.to_mesh(fb.data); bm.free()
furrify(fb, base=0.006, amp=0.022, subdiv=1, seed=8.8)

# ---------------------------------------------------------------- gold chains + medallion
def chain_mesh(name, path, link_len, wire, cyclic=True):
    """real interlocking chain links (alternating 90 deg) along a closed path"""
    P = [Vector(p) for p in path] + ([Vector(path[0])] if cyclic else [])
    seg = [(P[i+1] - P[i]).length for i in range(len(P) - 1)]
    total = sum(seg); n = max(8, int(total / link_len)); step = total / n
    verts, faces = [], []
    SEG, SIDES = 10, 5
    acc, si = 0.0, 0
    for k in range(n):
        d = k * step
        while si < len(seg) - 1 and acc + seg[si] < d: acc += seg[si]; si += 1
        t = (d - acc) / max(seg[si], 1e-9); pos = P[si].lerp(P[si+1], t)
        tan = (P[si+1] - P[si]).normalized()
        out = (pos - Vector((0, ncy, pos.z))); out.z = 0
        out = (out - tan * out.dot(tan)).normalized() if out.length > 1e-6 else FRONT
        side = tan.cross(out).normalized()
        nrm = out if k % 2 == 0 else side            # plane normal alternates
        ax = tan; ay = nrm.cross(ax).normalized()
        R, r = link_len * 0.62, wire
        base = len(verts)
        for a in range(SEG):
            th = 2 * math.pi * a / SEG
            cx, cy_ = math.cos(th) * R * 1.35, math.sin(th) * R
            for b in range(SIDES):
                ph = 2 * math.pi * b / SIDES
                rad = Vector((math.cos(th), math.sin(th), 0))
                o_ = Vector((cx, cy_, 0)) + rad * (math.cos(ph) * r) + Vector((0, 0, math.sin(ph) * r))
                verts.append(pos + ax * o_.x + ay * o_.y + nrm * o_.z)
        for a in range(SEG):
            for b in range(SIDES):
                i0 = base + a * SIDES + b; i1 = base + ((a + 1) % SEG) * SIDES + b
                faces.append((i0, i1, base + ((a + 1) % SEG) * SIDES + (b + 1) % SIDES, base + a * SIDES + (b + 1) % SIDES))
    m = bpy.data.meshes.new(name); m.from_pydata(verts, [], faces); m.update()
    for p in m.polygons: p.use_smooth = True
    o = new_obj(name, m); m.materials.append(M["gold"]); return o

chains = []
lowest = None
for i in range(5):
    a = 0.075 + 0.014 * i; drop = 0.06 + 0.045 * i
    pts = []
    for k in range(31):
        t = -1 + 2 * k / 30
        x = a * t * (1.0 + 0.2 * (1 - t * t))
        z = (z_neck - 0.03) - drop * (1 - t * t) ** 0.8
        p = surf_front(x, z, 0.016 + 0.006 * i)
        if p: pts.append(p)
    back = []
    for k in range(1, 16):
        ang = front_ang + 0.9 + (2 * math.pi - 1.8) * k / 16
        back.append(Vector((math.cos(ang) * (nrx - 0.005), ncy + math.sin(ang) * (nry - 0.008), z_neck - 0.02)))
    if (back[0] - pts[-1]).length > (back[-1] - pts[-1]).length: back = back[::-1]
    loop = smooth_path(pts + back, 2)
    chains.append(chain_mesh(f"Mauro_Catena_{i+1}", loop, 0.012 + 0.0025 * i, 0.0028 + 0.0006 * i))
    lowest = pts[len(pts)//2]
med_pos = lowest + Vector((0, 0, -0.028)) + FRONT * 0.004
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.034, depth=0.007, location=med_pos, rotation=(math.pi/2, 0, 0))
med = bpy.context.active_object; med.name = "Mauro_Medaglione"; med.data.materials.append(M["gold"])
bpy.ops.mesh.primitive_torus_add(major_radius=0.030, minor_radius=0.004, location=med_pos + FRONT*0.004, rotation=(math.pi/2, 0, 0))
med_r = bpy.context.active_object; med_r.name = "Mauro_Medaglione_Bordo"; med_r.data.materials.append(M["gold"])
bpy.ops.mesh.primitive_torus_add(major_radius=0.008, minor_radius=0.003, location=med_pos + Vector((0, 0, 0.038)), rotation=(0, math.pi/2, 0))
bail = bpy.context.active_object; bail.name = "Mauro_Medaglione_Gancio"; bail.data.materials.append(M["gold"])

# ---------------------------------------------------------------- bracelets
bracelets = []
for side, w in zip(("L", "R"), wrists):
    d = (rig.matrix_world @ bones[f"wrist.{side}"].tail_local - w).normalized()
    near = [body.matrix_world @ v.co for v in me.vertices if abs((body.matrix_world @ v.co - w).dot(d)) < 0.012 and (body.matrix_world @ v.co - w).length < 0.07]
    rad = max(((p - w) - d * (p - w).dot(d)).length for p in near) + 0.006
    for k in range(3):
        c = w - d * (0.012 + 0.016 * k)
        rot = d.to_track_quat('Z', 'Y').to_euler()
        bpy.ops.mesh.primitive_torus_add(major_radius=rad + 0.002 * k, minor_radius=0.0055, major_segments=40, minor_segments=10, location=c, rotation=rot)
        o = bpy.context.active_object; o.name = f"Mauro_Bracciale_{side}{k+1}"; o.data.materials.append(M["gold"]); bracelets.append(o)

# ---------------------------------------------------------------- sunglasses (cat-eye, gold rim, pink feather wings - like the photo)
glasses = []
brow_y = {}
for e in (eye_l, eye_r):
    hit = surf_front(e.x, e.z + 0.02, 0.0)
    brow_y[e.x > 0] = hit.y if hit else e.y + front_sign * 0.02
lens_y = (brow_y[True] + brow_y[False]) / 2 + front_sign * 0.010
M["gold_thin"] = M["gold"]
for e in (eye_l, eye_r):
    sx = 1 if e.x > 0 else -1; tag = 'L' if sx > 0 else 'R'
    c = Vector((e.x + sx * 0.003, lens_y, e.z - 0.004))
    rx, rz = 0.0250, 0.0195
    ring = []
    for k in range(40):
        a = 2 * math.pi * k / 40
        ox, oz = math.cos(a), math.sin(a)
        # cat-eye: outer-top corner pulled up and out, inner-bottom rounded
        lift = max(0.0, ox) * max(0.0, oz)
        p = c + Vector((sx * ox * rx * (1 + 0.25 * lift), 0, oz * rz + 0.010 * lift ** 1.5 - 0.003 * max(0, -oz) * max(0, -ox)))
        p.y += -front_sign * max(0.0, (p.x - c.x) * sx) * 0.30     # wrap round the face
        ring.append(p)
    lm = bpy.data.meshes.new("lente"); lm.from_pydata([c + Vector((0, -front_sign * 0.003, 0))] + ring, [], [(0, 1 + k, 1 + (k + 1) % 40) for k in range(40)])
    lo = new_obj(f"Mauro_Lente_{tag}", lm); lm.materials.append(M["lens"])
    lo.modifiers.new("s", 'SOLIDIFY').thickness = 0.002
    glasses.append(lo)
    glasses.append(curve_to_mesh(f"Mauro_Montatura_{tag}", ring, 0.0024, cyclic=True, mat_=M["gold"], res=2))
    # pink outer rim on the upper-outer half
    up = [p + Vector((0, 0, 0.0025)) for p, k in zip(ring, range(40)) if k <= 14 or k >= 39]
    up = [ring[k] + Vector((sx * 0.0015, 0, 0.003)) for k in range(0, 15)]
    glasses.append(curve_to_mesh(f"Mauro_Bordo_Rosa_{tag}", up, 0.0032, mat_=M["pink"], res=2))
    # feather wings
    anchor_ks = [1, 3, 5, 7, 9, 11]
    for j, k in enumerate(anchor_ks):
        base = ring[k]
        ang = math.radians(28 + 7 * j)                  # narrow fan, swept up and out
        length = 0.034 + 0.008 * math.sin(j * 1.3) + 0.004 * j
        dirv = Vector((sx * math.cos(ang), -front_sign * 0.35, math.sin(ang))).normalized()
        side = Vector((0, -front_sign, 0)).cross(dirv).normalized()
        wid = 0.0090
        tip = base + dirv * length
        quad = [base + side * wid, base - side * wid, base + dirv * length * 0.55 - side * wid * 0.8, tip, base + dirv * length * 0.55 + side * wid * 0.8]
        fm = bpy.data.meshes.new("piuma"); fm.from_pydata(quad, [], [(0, 1, 2, 4), (4, 2, 3)])
        fo = new_obj(f"Mauro_Piuma_{tag}{j+1}", fm); fm.materials.append(M["pink"])
        fo.modifiers.new("s", 'SOLIDIFY').thickness = 0.0025
        glasses.append(fo)
    outer = ring[0]
    temple = [outer, outer + Vector((sx * 0.010, -front_sign * 0.045, 0.0)), outer + Vector((sx * 0.012, -front_sign * 0.095, -0.012))]
    glasses.append(curve_to_mesh(f"Mauro_Asta_{tag}", temple, 0.0022, mat_=M["pink"], res=3))
inner_r = min((p for p in glasses[1].data.vertices), key=lambda v: abs(v.co.x)).co if False else None
bridge = [Vector((eye_r.x + 0.020, lens_y, eye_r.z + 0.004)), Vector((0, lens_y + 0.002 * front_sign, eye_r.z + 0.008)), Vector((eye_l.x - 0.020, lens_y, eye_l.z + 0.004))]
glasses.append(curve_to_mesh("Mauro_Ponte", bridge, 0.0022, mat_=M["gold"], res=4))

# apply solidify modifiers on glasses
for o in glasses:
    for m in list(o.modifiers):
        with ctx(o): bpy.ops.object.modifier_apply(modifier=m.name)

# ---------------------------------------------------------------- skinning
for o in [coat, skirt, fb, shoes, pants] + chains + [med, med_r, bail] + bracelets:
    skin_to_body(o)
head_bone = "head" if "head" in bone_names else "neck02"
for o in glasses: skin_to_body(o, force_bone=head_bone)
body.parent = rig

# ---------------------------------------------------------------- save + export
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.context.scene.objects:
    if o.type in ('MESH', 'ARMATURE'): o.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format='GLB', use_selection=True, export_apply=False, export_vertex_color='MATERIAL')
print("EXPORTED", OUT_GLB)

# ---------------------------------------------------------------- head only (static) GLB
bm = bmesh.new(); bm.from_mesh(me); bm.transform(body.matrix_world)
z_cut = z_neck - 0.03
bmesh.ops.delete(bm, geom=[f for f in bm.faces if not (max(vreg[v.index] == "head" for v in f.verts) and f.calc_center_median().z > z_cut)], context='FACES')
hm = bpy.data.meshes.new("Testa_Mauro"); bm.to_mesh(hm); bm.free(); hm.validate()
for m_ in me.materials: hm.materials.append(m_)
head_objs = [new_obj("Testa_Mauro", hm)]
for g in glasses:
    o = new_obj(g.name + "_t", g.data.copy()); o.matrix_world = g.matrix_world.copy(); head_objs.append(o)
for o in bpy.context.scene.objects: o.select_set(o in head_objs)
bpy.context.view_layer.objects.active = head_objs[0]
bpy.ops.export_scene.gltf(filepath=OUT_HEAD, export_format='GLB', use_selection=True, export_skins=False)
for o in head_objs: o.hide_render = True
print("EXPORTED HEAD", OUT_HEAD)

# ---------------------------------------------------------------- preview renders
sc = bpy.context.scene
try:
    sc.render.engine = 'BLENDER_EEVEE'
except Exception:
    sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x = 600; sc.render.resolution_y = 900
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.36, 0.40, 1); world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
for rot, en in (((math.radians(50), 0, math.radians(30)), 3.5), ((math.radians(60), 0, math.radians(200)), 1.5)):
    l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); l.data.energy = en; l.rotation_euler = rot; sc.collection.objects.link(l)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 60
tgt = Vector((0, 0, z_top * 0.52))
for name, ang, dist, zt, zoff in (("front", 0, 5.2, tgt.z, 0), ("front34", 35, 5.2, tgt.z, 0), ("back34", 200, 5.2, tgt.z, 0), ("face", 15, 1.3, z_neck + 0.12, 0), ("faccia_fronte", 0, 0.75, z_neck + 0.11, 0), ("faccia_lato", 60, 0.75, z_neck + 0.11, 0)):
    a = math.radians(ang)
    d = Vector((math.sin(a), front_sign * math.cos(a), 0.12))
    tt = Vector((0, 0, zt))
    cam.location = tt + d.normalized() * dist
    cam.rotation_euler = (tt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f"{OUTDIR}/stand_{name}.png"
    bpy.ops.render.render(write_still=True)
print("DONE")
