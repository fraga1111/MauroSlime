# RENDER in Blender: riquadro rosso dell'area giocabile, cielo e sole, telecamera,
# viste uguali alle foto di Street View (streetview/render_NN.png) e anteprime generali (anteprima_*.png).
from mappa.base import *
import glob, time


def riquadro_bordo():
    """Riquadro rosso a terra (oggetto "bordo": si vede solo in Blender, non va nel gioco)."""
    _, angoli = bordo()
    for i in range(len(angoli)):
        a, b = angoli[i], angoli[(i + 1) % len(angoli)]
        U["bordo"].nastro([tuple(a), tuple(b)], 1.2, 0.0, 0.3)


def luce_e_telecamera():
    world = bpy.data.worlds.new("cielo"); scn.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.45, 0.65, 0.95, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    sole = bpy.data.objects.new("sole", bpy.data.lights.new("sole", "SUN"))
    sole.data.energy = 4.5; sole.data.angle = math.radians(1.5)
    sole.rotation_euler = (math.radians(40), 0, math.radians(150))
    scn.collection.objects.link(sole)

    motori = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scn.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in motori else "BLENDER_EEVEE_NEXT"
    vt = [v.identifier for v in scn.view_settings.bl_rna.properties["view_transform"].enum_items]
    scn.view_settings.view_transform = "AgX" if "AgX" in vt else "Filmic"

    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scn.collection.objects.link(cam)
    scn.camera = cam
    cam.data.clip_end = 3000; cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36
    return cam


def scatta(nome, res=(1600, 1000)):
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.filepath = os.path.join(CART, nome + ".png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"immagine: {scn.render.filepath} ({time.time() - t:.1f} s)", flush=True)


def confronti(cam, oggetti, solo=None):
    """Viste uguali alle foto: stessa posizione e direzione, telecamera a 2,5 m (o z e inclinazione date in CONFRONTI).
    solo = elenco di numeri ("18", "19") per rifare solo quelle."""
    oggetti["bordo"].hide_render = True              # il riquadro rosso a terra disturba il confronto
    for num, v in Z.CONFRONTI.items():
        if solo and num not in solo: continue
        x, y, h = v[:3]; fov = v[3] if len(v) > 3 else 90
        z = v[4] if len(v) > 4 else 2.5; incl = v[5] if len(v) > 5 else 5     # viste dall'alto (Google Earth 3D)
        if len(v) <= 4:                                   # telecamera a terra (Street View): sul terreno vero
            from mappa.terreno import quota; z += quota(x, y)
        cam.location = Vector((x, y, z))
        dv = Vector((math.sin(math.radians(h)), math.cos(math.radians(h)), math.tan(math.radians(incl))))
        cam.rotation_euler = dv.to_track_quat("-Z", "Y").to_euler()
        cam.data.type = "PERSP"; cam.data.lens = 18.0 / math.tan(math.radians(fov / 2))   # sensore da 36 mm
        res = (800, 838)                                   # misura degli screenshot del pannello
        foto = [f for f in glob.glob(os.path.join(CART, "streetview", num + "_*")) if f.endswith((".jpg", ".webp"))]
        if foto:
            fw, fh = bpy.data.images.load(foto[0]).size
            res = (800, int(800 * fh / fw))
        scatta(f"streetview/render_{num}", res)
    oggetti["bordo"].hide_render = False


def anteprime(cam):
    """Viste generali: dall'alto (nord in su), a volo d'uccello, dal mare."""
    c, angoli = bordo()
    lato = max(max(abs(v.x - c.x), abs(v.y - c.y)) for v in angoli) * 2      # misura dell'area giocabile
    k = lato / 200                                                          # le distanze erano per ~200 m

    def guarda(da, a, lente=28, orto=None, nome="vista"):
        cam.location = Vector(da)
        if orto:
            cam.rotation_euler = (0, 0, 0)          # dall'alto: nord in su, come Google Maps
            cam.data.type = "ORTHO"; cam.data.ortho_scale = orto
        else:
            cam.rotation_euler = (Vector(a) - Vector(da)).to_track_quat("-Z", "Y").to_euler()
            cam.data.type = "PERSP"; cam.data.lens = lente
        scatta(f"anteprima_{nome}")

    cen = (c.x, c.y, 0)
    guarda((c.x, c.y, 400), cen, orto=max(max(v.x for v in angoli) - min(v.x for v in angoli),
                                             (max(v.y for v in angoli) - min(v.y for v in angoli)) * 1.6) * 1.1, nome="dall_alto")
    back = -mare_n * 150 * k
    guarda((c.x + back.x - dirv.x * 50 * k, c.y + back.y - dirv.y * 50 * k, 150 * k), cen, lente=24, nome="volo_uccello")
    front = mare_n * 140 * k
    guarda((c.x + front.x + dirv.x * 40 * k, c.y + front.y + dirv.y * 40 * k, 40 * k), cen, lente=24, nome="dal_mare")
