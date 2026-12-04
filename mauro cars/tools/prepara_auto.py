"""MACCHINE DA BLENDER -> GIOCO: prende i modelli della cartella "auto/" (quelli che fa o trova l'utente, fatti
ognuno a modo suo) e li prepara tutti allo stesso modo per Mauro Cars:

- muso verso -Z nel gioco (in Blender +Y), ruote a terra (z = 0), centro a metà tra i due assi, metri veri;
- le 4 ruote diventano RuotaAS / RuotaAD / RuotaPS / RuotaPD (Anteriore/Posteriore, Sinistra/Destra) col perno al
  centro della ruota: nel gioco girano e sterzano. Tutto il resto si unisce in "Carrozzeria" (meno disegni);
- un Empty "Sedile" dove va l'anca di chi guida;
- i materiali delle luci diventano "freni ..." e "fari ..." (nel gioco si accendono frenando e coi fari, tasto L);
- se ha troppi triangoli si alleggerisce (la scheda video di casa è una GT 710);
- esporta gioco/modelli/auto/<id>.glb (texture WebP: Godot non legge i JPEG scritti da Blender 5.3) e scrive le
  misure (lunghezza, larghezza, passo, ruota, sedile) in tools/auto_misure.json: vanno in scripts/dati/macchine.gd;
- con --foto: due foto di prova per macchina in tools/shots/auto_<id>_*.png, con un manichino seduto al posto
  del pilota (per vedere se ci sta sotto il tetto).

Uso (cartella "mauro cars"):
  "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python tools/prepara_auto.py -- [--solo=f40,corsara] [--foto]

Nuova macchina: un blocco in AUTO qui sotto (file, verso del muso, scala), poi lo script, poi la voce in macchine.gd.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

QUI = Path(__file__).resolve().parent.parent            # cartella "mauro cars"
SORGENTI = QUI / "auto"
USCITA = QUI / "gioco" / "modelli" / "auto"
MISURE = QUI / "tools" / "auto_misure.json"
FOTO = QUI / "tools" / "shots"

## Le macchine. Per ognuna:
##   file       il .glb nella cartella auto/
##   avanti     dove guarda il MUSO appena importato in Blender: "+X", "-X", "+Y" o "-Y"
##   lunghezza  (facoltativo) lunghezza vera in metri: il modello si ingrandisce/rimpicciolisce fino a lì
##   scala      (facoltativo) oppure un fattore di scala diretto
##   triangoli  quanti triangoli al massimo (sopra si alleggerisce)
##   ruote      False = niente ruote che girano (cingoli)
##   sedile     dove sta l'ANCA di chi guida, nel gioco: (x: - = a sinistra, y: altezza da terra, z: + = indietro dal
##              centro tra gli assi)
##   incl       quanto è sdraiato all'indietro chi guida (gradi): nelle macchine basse la testa sennò esce dal tetto
##   vernice    materiali della carrozzeria: nel gioco prendono il COLORE scelto nel menu (senza: colori propri)
##   freni/fari nomi (o inizio dei nomi) dei materiali delle luci di dietro / dei fari
##   centro_su  (senza ruote) pezzi su cui centrare il modello (cingoli), invece che su tutto
##   misure_senza  pezzi che non contano per l'ingombro (fiamme, vele): restano nel modello ma non nella collisione
##   ruote_mat  materiali delle GOMME: le ruote si trovano da lì (modelli in un pezzo solo, dove non si vedono i pezzi)
AGILA_LUCI = {"freni": ["vehiclelights128.001"], "fari": ["vehiclelights128"]}
## Solo le macchine "in vista" nelle cartelle di auto/ (le versioni vecchie stanno in old/ e oldcar/ e non si usano).
## Ogni macchina si chiama come la sua CARTELLA (nomi scelti dall'utente): id = cartella in minuscolo.
AUTO = {
    "parente_agile": {"file": "Parente Agile/Opel-Agila-Tigre-18-Fluo.glb", "avanti": "+Y", "triangoli": 60000,
                           "sedile": (-0.36, 0.52, 0.08), "incl": 10, **AGILA_LUCI},
    "broksvagen": {"file": "Broksvagen/Ferrari-F40-Nera-11.glb", "avanti": "-Y", "lunghezza": 4.36, "triangoli": 70000,
                   "sedile": (-0.38, 0.20, -0.05), "incl": 32},
    "corsara_maurillo": {"file": "CorsaraMaurillo/Corsara_Neon.glb", "avanti": "+X", "scala": 0.62, "triangoli": 60000,
                     "ruote": False, "centro_su": ["Cingolo"], "sedile": (0.0, 0.74, 0.35), "incl": 0,
                     "misure_senza": ["Fiamma", "Randa", "Alberatura"]},
    # tutto in un pezzo solo (ruote comprese, facce tutte staccate) e grande 7,6 m: ruote trovate dalle gomme; 4,7 m (a 5,68 m veri non passa nei vicoli)
    "jsntruck": {"file": "Jsntruck/cybertruck_leopard.glb", "avanti": "-X", "lunghezza": 4.7, "triangoli": 60000,
                   "ruote_mat": ["matWheelRubber"], "sedile": (-0.36, 0.6, 0.2), "incl": 5,
                   "freni": ["matRearLights"], "fari": ["matFrontLights"]},
}

GIRO = {"+Y": 0.0, "-X": -90.0, "+X": 90.0, "-Y": 180.0}     # gradi intorno a Z per portare il muso su +Y


def argomenti():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    solo = None
    for x in a:
        if x.startswith("--solo="):
            solo = [s for s in x.split("=", 1)[1].split(",") if s]
    return solo, "--foto" in a


def pulisci():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mesh_obj():
    return [o for o in bpy.data.objects if o.type == "MESH"]


def triangoli(o) -> int:
    return sum(len(p.vertices) - 2 for p in o.data.polygons)


def vertici(o) -> np.ndarray:
    n = len(o.data.vertices)
    a = np.empty(n * 3, dtype=np.float64)
    o.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def scatola(o):
    v = vertici(o)
    if len(v) == 0:
        return None, None
    return v.min(0), v.max(0)


def con(o, fn, *args, **kw):
    """Chiama un operatore di Blender su un oggetto solo (attivo e selezionato)."""
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o], selected_editable_objects=[o]):
        return fn(*args, **kw)


def importa(cfg):
    bpy.ops.import_scene.gltf(filepath=str(SORGENTI / cfg["file"]))
    # pezzi indipendenti, senza genitori, trasformazioni "dentro" la mesh
    for o in bpy.data.objects:
        o.select_set(True)
    bpy.ops.object.make_single_user(object=True, obdata=True)
    for o in list(bpy.data.objects):
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            bpy.data.objects.remove(o)
    for o in mesh_obj():
        o.data.transform(o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
        if o.data.shape_keys:
            o.shape_key_clear()


def orienta(cfg):
    """Muso su +Y, scala, ruote a terra, centrata in x. Ritorna il fattore di scala usato."""
    rz = Matrix.Rotation(math.radians(GIRO[cfg["avanti"]]), 4, "Z")
    for o in mesh_obj():
        o.data.transform(rz)
    lo, hi = estremi(mesh_obj())
    s = float(cfg.get("scala", 1.0))
    if "lunghezza" in cfg:
        s = float(cfg["lunghezza"]) / (hi[1] - lo[1])
    if abs(s - 1.0) > 1e-6:
        for o in mesh_obj():
            o.data.transform(Matrix.Scale(s, 4))
    lo, hi = estremi(mesh_obj())
    centro = [o for o in mesh_obj() if any(n in o.name for n in cfg.get("centro_su", []))]
    clo, chi = estremi(centro) if centro else (lo, hi)
    sposta(Vector((-(clo[0] + chi[0]) / 2.0, -(clo[1] + chi[1]) / 2.0, -lo[2])))
    return s


def estremi(oggetti):
    lo = np.full(3, np.inf)
    hi = np.full(3, -np.inf)
    for o in oggetti:
        a, b = scatola(o)
        if a is not None:
            lo = np.minimum(lo, a)
            hi = np.maximum(hi, b)
    return lo, hi


def sposta(d: Vector):
    for o in mesh_obj():
        o.data.transform(Matrix.Translation(d))


# ---------------------------------------------------------------- ruote
def trova_ruote(cfg):
    """Le 4 gomme: pezzi tondi (alti quanto lunghi, 0,45-0,95 m), stretti, appoggiati a terra, sui lati.
    Ritorna {"AS": (centro, raggio, mezza larghezza), ...} o None."""
    if cfg.get("ruote_mat"):
        return _ruote_da_materiale(cfg["ruote_mat"])
    cand = []
    for o in mesh_obj():
        a, b = scatola(o)
        if a is None:
            continue
        d = b - a
        c = (a + b) / 2.0
        if 0.06 <= d[0] <= 0.5 and 0.42 <= d[2] <= 0.95 and abs(d[1] - d[2]) < 0.12 and a[2] < 0.08 \
                and abs(c[0]) > 0.3:
            cand.append((o, c, d))
    ruote = {}
    for o, c, d in cand:
        k = ("A" if c[1] > 0 else "P") + ("S" if c[0] < 0 else "D")
        if k not in ruote or d[2] > ruote[k][1] * 2:
            ruote[k] = (Vector((c[0], c[1], d[2] / 2.0)), d[2] / 2.0, d[0] / 2.0)
    return ruote if len(ruote) == 4 else None


def _ruote_da_materiale(nomi):
    """Ruote dalle facce col materiale delle gomme: divise nei 4 angoli (davanti/dietro, sinistra/destra)."""
    v = []
    for o in mesh_obj():
        mat = [m.name if m else "" for m in o.data.materials]
        for p in o.data.polygons:
            if p.material_index < len(mat) and any(mat[p.material_index].startswith(n) for n in nomi):
                v.extend(o.data.vertices[i].co[:] for i in p.vertices)
    if not v:
        return None
    v = np.array(v)
    ruote = {}
    for k, sel in (("AS", (v[:, 1] > 0) & (v[:, 0] < 0)), ("AD", (v[:, 1] > 0) & (v[:, 0] > 0)),
                   ("PS", (v[:, 1] < 0) & (v[:, 0] < 0)), ("PD", (v[:, 1] < 0) & (v[:, 0] > 0))):
        if not sel.any():
            return None
        a, b = v[sel].min(0), v[sel].max(0)
        r = (b[2] - a[2]) / 2.0
        ruote[k] = (Vector(((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0, a[2] + r)), r, (b[0] - a[0]) / 2.0)
    return ruote


def dentro_ruota(v: np.ndarray, centro: Vector, r: float, mezza: float) -> np.ndarray:
    """Per ogni vertice: sta dentro il cilindro della ruota?"""
    rad = np.hypot(v[:, 1] - centro.y, v[:, 2] - centro.z)
    return (rad <= r * 1.03 + 0.01) & (np.abs(v[:, 0] - centro.x) <= mezza + 0.08)


def stacca_ruote(ruote):
    """Ogni pezzo staccato (componente connessa) che sta tutto dentro il cilindro di una ruota va a quella ruota."""
    pezzi = {k: [] for k in ruote}
    for o in list(mesh_obj()):
        v = vertici(o)
        if len(v) == 0:
            continue
        lo, hi = v.min(0), v.max(0)
        tocca = [k for k, (c, r, m) in ruote.items()
                 if lo[0] <= c.x + m + 0.08 and hi[0] >= c.x - m - 0.08 and lo[1] <= c.y + r and hi[1] >= c.y - r
                 and lo[2] <= c.z + r]
        if not tocca:
            continue
        # tutto dentro una ruota: si prende intero
        for k in tocca:
            c, r, m = ruote[k]
            if dentro_ruota(v, c, r, m).all():
                pezzi[k].append(o)
                break
        else:
            _dividi(o, ruote, tocca, pezzi)
    for k, lista in pezzi.items():
        if not lista:
            continue
        c, r, m = ruote[k]
        ruota = lista[0]
        if len(lista) > 1:
            with bpy.context.temp_override(object=ruota, active_object=ruota, selected_objects=lista,
                                           selected_editable_objects=lista):
                bpy.ops.object.join()
        ruota.name = "Ruota" + k
        ruota.data.name = "Ruota" + k
        ruota.data.transform(Matrix.Translation(-c))
        ruota.location = c


def _dividi(o, ruote, tocca, pezzi):
    """Separa da o le componenti connesse che stanno dentro una ruota (dischi, cerchi uniti ad altri pezzi)."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    visto = set()
    gruppi = {k: [] for k in tocca}
    for f in bm.faces:
        if f.index in visto:
            continue
        comp = []
        pila = [f]
        visto.add(f.index)
        while pila:
            g = pila.pop()
            comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in visto:
                        visto.add(h.index)
                        pila.append(h)
        vs = np.array([v.co[:] for g in comp for v in g.verts])
        for k in tocca:
            c, r, m = ruote[k]
            if dentro_ruota(vs, c, r, m).all():
                gruppi[k].append([g.index for g in comp])
                break
    bm.free()
    if not any(gruppi.values()):
        return
    for k, comps in gruppi.items():
        if not comps:
            continue
        idx = {i for comp in comps for i in comp}
        nuovo = o.copy()
        nuovo.data = o.data.copy()
        bpy.context.scene.collection.objects.link(nuovo)
        _tieni(nuovo, idx)
        pezzi[k].append(nuovo)
    tutti = {i for comps in gruppi.values() for comp in comps for i in comp}
    _togli(o, tutti)


def _tieni(o, idx):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in idx], context="FACES")
    bm.to_mesh(o.data)
    bm.free()


def _togli(o, idx):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index in idx], context="FACES")
    bm.to_mesh(o.data)
    bm.free()


# ---------------------------------------------------------------- alleggerire, unire, materiali
def alleggerisci(massimo: int):
    tot = sum(triangoli(o) for o in mesh_obj())
    if tot <= massimo:
        return tot
    for soglia in (1500, 400, 150):
        grandi = [o for o in mesh_obj() if triangoli(o) > soglia]
        piccoli = tot - sum(triangoli(o) for o in grandi)
        r = max(0.08, (massimo - piccoli) / max(1, tot - piccoli))
        for o in grandi:
            m = o.modifiers.new("alleggerisci", "DECIMATE")
            m.ratio = r
            m.use_collapse_triangulate = True
            con(o, bpy.ops.object.modifier_apply, modifier=m.name)
        tot = sum(triangoli(o) for o in mesh_obj())
        if tot <= massimo * 1.05:
            break
    return tot


def unisci_carrozzeria():
    resto = [o for o in mesh_obj() if not o.name.startswith("Ruota") and len(o.data.polygons) > 0]
    for o in mesh_obj():
        if len(o.data.polygons) == 0:
            bpy.data.objects.remove(o)
    if not resto:
        return
    base = max(resto, key=triangoli)
    if len(resto) > 1:
        with bpy.context.temp_override(object=base, active_object=base, selected_objects=resto,
                                       selected_editable_objects=resto):
            bpy.ops.object.join()
    base.name = "Carrozzeria"
    base.data.name = "Carrozzeria"


def luci(cfg):
    for m in bpy.data.materials:
        for chi in ("vernice", "freni", "fari"):
            if any(m.name.startswith(n) for n in cfg.get(chi, [])):
                m.name = chi + " " + m.name


# ---------------------------------------------------------------- misure, sedile, esporta
def misure(cfg, ruote):
    senza = cfg.get("misure_senza", [])
    contano = [o for o in mesh_obj() if not any(s in o.get("nome_originale", "") for s in senza)]
    v = np.concatenate([vertici(o) + np.array(o.location) for o in contano])
    lung = float(v[:, 1].max() - v[:, 1].min())
    alto = float(np.percentile(v[:, 2], 99.95))
    basso = v[(v[:, 2] > 0.15) & (v[:, 2] < min(0.8, 0.62 * alto))]        # sotto gli specchietti
    larg = float(np.abs(basso[:, 0]).max() * 2.0)
    if ruote:
        passo = float(ruote["AS"][0].y - ruote["PS"][0].y)
        raggio = float(sum(r for _, r, _ in ruote.values()) / 4.0)
    else:
        passo, raggio = lung * 0.62, 0.3
    return {"lunghezza": round(lung, 2), "larghezza": round(larg, 2), "altezza": round(alto, 2),
            "passo": round(passo, 2), "ruota": round(raggio, 3), "sedile": list(cfg["sedile"]),
            "dietro": round(float(-v[:, 1].min()), 2), "davanti": round(float(v[:, 1].max()), 2),
            "incl": cfg.get("incl", 0), "vernice": bool(cfg.get("vernice"))}


def tetto(cfg):
    """Dove mettere il numero di gara sul tetto: (altezza, z) dietro la testa di chi guida."""
    z = cfg["sedile"][2] + 0.25
    dg = bpy.context.evaluated_depsgraph_get()
    ok, loc, *_ = bpy.context.scene.ray_cast(dg, Vector((0.0, -z, 8.0)), Vector((0.0, 0.0, -1.0)))
    return [round(loc.z, 3), round(z, 2)] if ok else None


def sedile(cfg):
    x, y, z = cfg["sedile"]
    e = bpy.data.objects.new("Sedile", None)
    e.empty_display_size = 0.15
    e.location = (x, -z, y)                         # gioco (x, su, indietro) -> Blender (x, avanti, su)
    bpy.context.scene.collection.objects.link(e)


def esporta(id_):
    USCITA.mkdir(parents=True, exist_ok=True)
    for o in bpy.data.objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(USCITA / (id_ + ".glb")), export_format="GLB", export_yup=True,
                              export_apply=True, export_image_format="WEBP", export_image_quality=88,
                              export_cameras=False, export_lights=False, use_selection=False)


# ---------------------------------------------------------------- foto di prova
def foto(id_, cfg, mis):
    """Due foto (3/4 davanti e fianco) con un manichino seduto: busto, testa e gambe di una persona di 1,80 m."""
    x, y, z = cfg["sedile"]
    perno = bpy.data.objects.new("anca", None)
    bpy.context.scene.collection.objects.link(perno)
    perno.location = (x, -z, y)
    perno.rotation_euler = (math.radians(cfg.get("incl", 0)), 0.0, 0.0)     # + = sdraiato all'indietro
    pelle = bpy.data.materials.new("manichino")
    pelle.diffuse_color = (1.0, 0.35, 0.1, 1.0)
    def pezzo(o, pos, dim=None):
        o.location = pos
        if dim:
            o.scale = dim
        o.data.materials.append(pelle)
        o.parent = perno
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    pezzo(bpy.context.active_object, (0, 0.02, 0.36), (0.38, 0.24, 0.62))     # busto
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12)
    pezzo(bpy.context.active_object, (0, 0.0, 0.83))                          # testa (cima a anca + 0,95)
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    pezzo(bpy.context.active_object, (0, 0.25, 0.0), (0.34, 0.5, 0.16))       # cosce in avanti
    scena = bpy.context.scene
    scena.render.engine = "BLENDER_WORKBENCH"
    scena.display.shading.light = "STUDIO"
    scena.display.shading.color_type = "TEXTURE"
    scena.display.shading.show_shadows = True
    scena.render.resolution_x, scena.render.resolution_y = 900, 520
    scena.world = bpy.data.worlds.new("cielo")
    scena.world.color = (0.55, 0.6, 0.68)
    bpy.ops.mesh.primitive_plane_add(size=40.0, location=(0, 0, 0))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scena.collection.objects.link(cam)
    scena.camera = cam
    cam.data.lens = 50
    lung = mis["lunghezza"]
    for nome, pos, guarda in (("34", Vector((-lung * 1.05, lung * 1.15, 1.9)), Vector((0, 0, 0.6))),
                              ("fianco", Vector((-lung * 1.9, 0, 0.75)), Vector((0, 0, 0.62)))):
        cam.location = pos
        cam.rotation_euler = (guarda - pos).to_track_quat("-Z", "Y").to_euler()
        scena.render.filepath = str(FOTO / ("auto_%s_%s.png" % (id_, nome)))
        bpy.ops.render.render(write_still=True)


def main():
    solo, con_foto = argomenti()
    tutte = json.loads(MISURE.read_text(encoding="utf-8")) if MISURE.exists() else {}
    for id_, cfg in AUTO.items():
        if solo and id_ not in solo:
            continue
        pulisci()
        importa(cfg)
        for o in mesh_obj():
            o["nome_originale"] = o.name
        prima = sum(triangoli(o) for o in mesh_obj())
        s = orienta(cfg)
        ruote = trova_ruote(cfg) if cfg.get("ruote", True) else None
        if ruote:
            # centro a metà tra i due assi
            cy = (ruote["AS"][0].y + ruote["PS"][0].y) / 2.0
            sposta(Vector((0, -cy, 0)))
            ruote = {k: (c - Vector((0, cy, 0)), r, m) for k, (c, r, m) in ruote.items()}
        tri = alleggerisci(int(cfg.get("triangoli", 60000)))
        if ruote:
            stacca_ruote(ruote)
        elif cfg.get("ruote", True):
            print("ATTENZIONE %s: ruote non trovate (le macchina va, ma le ruote non girano)" % id_)
        mis = misure(cfg, ruote)
        unisci_carrozzeria()
        mis["tetto"] = tetto(cfg)
        mis["ruote_triangoli"] = {o.name: triangoli(o) for o in mesh_obj() if o.name.startswith("Ruota")}
        luci(cfg)
        sedile(cfg)
        esporta(id_)
        tutte[id_] = mis
        print("AUTO %-22s scala %.3f  triangoli %d -> %d  ruote %s  %s" % (
            id_, s, prima, tri, "sì" if ruote else "NO", json.dumps(mis)))
        if con_foto:
            FOTO.mkdir(parents=True, exist_ok=True)
            foto(id_, cfg, mis)
    MISURE.write_text(json.dumps(tutte, indent=1, ensure_ascii=False), encoding="utf-8")
    print("misure ->", MISURE)


main()
