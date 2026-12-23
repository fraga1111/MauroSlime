# ESPORTAZIONE PER IL GIOCO (--esporta). Scrive in StanzaFPS/mappe/<zona>/:
#   <zona>.glb        tutta la grafica (i nomi degli oggetti dicono al gioco cosa è solido: SOLIDI in mappa_reale.gd)
#   punti_gioco.json  comparsa del giocatore, nemici, graffette, macchinina, aeroplanino, bordo
# Coordinate nel json già in metri di GIOCO con gli assi di Godot: x = est, y = su, z = SUD (= -nord).
# I punti si scelgono tra quelli LIBERI (non in palazzi, auto, alberi... = OSTACOLI) dentro l'area giocabile.
from mappa.base import *


def g(v, h=0.3):
    """Punto (x est, y nord) -> [x, altezza, z] di Godot."""
    from mappa.terreno import quota                      # terreno vero (quote_suolo.json)
    return [round(v[0], 2), round(h + quota(v[0], v[1]), 2), round(-v[1], 2)]


def yaw(d):
    """Direzione (x, y) -> rotazione in gradi attorno all'asse su di Godot."""
    return round(math.degrees(math.atan2(-d.x, d.y)), 1)


def libero(pt, extra=1.0):
    if in_edificio(pt) or any(dentro(tuple(pt), sp) for sp in SPECIALI_POLI): return False
    if any((Vector(pt) - Vector((ox, oy))).length < r + extra for ox, oy, r in OSTACOLI): return False
    return a_terra(tuple(pt), 1.8) and dal_mare(pt) > 1.8      # non in mare né sui pilastrini del lungomare


def sparsi(lista, n, lontano_da, minimo):
    """n punti della lista il più lontani possibile tra loro e da lontano_da (almeno 'minimo' metri)."""
    scelti = []
    for _ in range(n):
        best, bd = None, -1.0
        for q in lista:
            dmin = min([(q[0] - v).length for v in lontano_da + [s[0] for s in scelti]] or [1e9])
            if dmin > bd and dmin >= minimo: best, bd = q, dmin
        if best is None: break
        scelti.append(best)
    return scelti


CELLA = 80.0          # metri di lato dei quadretti
MIN_TRI = 3000        # oggetti più piccoli di così restano interi


def a_quadretti(ob):
    """Spezza la mesh in un oggetto per quadretto (dal centro di ogni triangolo); l'origine di ogni pezzo è al
    centro del suo quadretto (serve alla distanza di visibilità in Godot). Ritorna i nuovi oggetti."""
    import numpy as np
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    nf = len(me.polygons)
    # i dettagli delle auto si spezzano sempre: sparsi per la città, da interi avrebbero il centro lontanissimo e il
    # gioco (VICINI in mappa_reale.gd) li nasconderebbe
    if nf < MIN_TRI and not ob.name.startswith("q_auto"): return [ob]
    liscia = np.empty(nf, bool); me.polygons.foreach_get("use_smooth", liscia)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    lv = np.empty(nf * 3, np.int64); me.polygons.foreach_get("vertices", lv); lv = lv.reshape(-1, 3)
    uvs = []
    for layer in me.uv_layers:
        u = np.empty(nf * 6, np.float32); layer.data.foreach_get("uv", u); uvs.append((layer.name, u.reshape(-1, 3, 2)))
    cen = co[lv].mean(1)
    ci = np.floor(cen[:, 0] / CELLA).astype(np.int64); cj = np.floor(cen[:, 1] / CELLA).astype(np.int64)
    chiave = (ci + 1000) * 10000 + (cj + 1000)
    celle = np.unique(chiave)
    if len(celle) == 1: return [ob]
    nome = ob.name; mat = me.materials[0] if me.materials else None
    out = []
    for k in celle:
        sel = np.nonzero(chiave == k)[0]
        usati, inv = np.unique(lv[sel].ravel(), return_inverse=True)
        i, j = int(k // 10000) - 1000, int(k % 10000) - 1000
        cx, cy = (i + 0.5) * CELLA, (j + 0.5) * CELLA
        v = co[usati] - np.array([cx, cy, 0.0], np.float32)
        m2 = bpy.data.meshes.new(f"{nome}_{i}_{j}")
        m2.vertices.add(len(v)); m2.vertices.foreach_set("co", v.ravel())
        m2.loops.add(len(sel) * 3); m2.loops.foreach_set("vertex_index", inv.astype(np.int32))
        m2.polygons.add(len(sel))
        m2.polygons.foreach_set("loop_start", np.arange(0, len(sel) * 3, 3, dtype=np.int32))
        m2.polygons.foreach_set("loop_total", np.full(len(sel), 3, np.int32))
        for nm, u in uvs:
            l2 = m2.uv_layers.new(name=nm); l2.data.foreach_set("uv", u[sel].ravel())
        m2.polygons.foreach_set("use_smooth", liscia[sel])      # piatte, tranne le chiome
        m2.update(); m2.validate()
        if mat: m2.materials.append(mat)
        o2 = bpy.data.objects.new(f"{nome}_{i}_{j}", m2); o2.location = (cx, cy, 0.0)
        scn.collection.objects.link(o2); out.append(o2)
    bpy.data.objects.remove(ob)
    return out


def esporta(oggetti):
    c, angoli = bordo()

    cand = []            # (punto, direzione, tipo): ogni 5 m sulle strade, ogni 6 m sulla passeggiata
    for l in STRADE:
        p = l["p"]
        for i in range(len(p) - 1):
            a, b = Vector(p[i]), Vector(p[i + 1]); d = b - a
            if d.length < 1: continue
            for k in range(int(d.length // 5) + 1):
                cand.append((a + d.normalized() * k * 5, d.normalized(), "strada"))
    for t in range(int(T0), int(T1) + 1, 6):
        cand.append((lungo(t, 4.6), dirv, "passeggiata"))
    cand = [q for q in cand if nel_bordo(q[0]) and libero(q[0])]

    giocatore = min(cand, key=lambda q: (q[0] - Vector(Z.SPAWN_VICINO_A)).length)
    # nemici, graffette e veicoli solo entro Z.RAGGIO_PUNTI dal giocatore (la mappa è grande: niente nemici a 500 m)
    raggio = getattr(Z, "RAGGIO_PUNTI", 1e9)
    cand = [q for q in cand if (q[0] - giocatore[0]).length <= raggio]
    nemici = sparsi(cand, 8, [giocatore[0]], 25.0)
    graffette = sparsi(cand, 8, [giocatore[0]] + [q[0] for q in nemici], 10.0)
    strade_ok = [q for q in cand if q[2] == "strada" and libero(q[0], 3.0) and (q[0] - giocatore[0]).length > 8]
    auto_q = min(strade_ok, key=lambda q: (q[0] - giocatore[0]).length)
    aereo_q = min([q for q in cand if q[2] == "passeggiata"], key=lambda q: (q[0] - giocatore[0]).length)

    os.makedirs(USCITA, exist_ok=True)
    punti = {
        "zona": ZONA,
        "giocatore": g(giocatore[0]),
        "nemici": [g(q[0]) for q in nemici],
        "graffette": [g(q[0], 0.15) for q in graffette],
        "macchinina": g(auto_q[0], 0.05), "macchinina_yaw": yaw(auto_q[1]),
        "aeroplanino": g(aereo_q[0], 0.15), "aeroplanino_yaw": yaw(aereo_q[1]),
        "bordo": [g(v, 0.0) for v in angoli],
        "nord_gradi": 0.0,
    }
    json.dump(punti, open(os.path.join(USCITA, "punti_gioco.json"), "w", encoding="utf-8"), indent=1)
    print("candidati liberi:", len(cand), "nemici:", len(nemici), "graffette:", len(graffette))

    # QUADRETTI (27/11/2026, misurato con --fps_prove sulla GT 710): un oggetto per materiale grande come tutta la
    # mappa si disegna SEMPRE tutto (anche dietro la telecamera, anche nelle ombre). Spezzati in quadretti da
    # CELLA metri, Godot scarta quelli che non si vedono. I nomi restano "<materiale>_<i>_<j>": SOLIDI e OMBRE del
    # gioco guardano solo l'inizio del nome.
    finali = []
    for nome, ob in oggetti.items():
        if nome == "bordo" or not ob or ob.type != "MESH": continue
        finali += a_quadretti(ob)
    for ob in list(scn.objects):
        if ob.name.startswith("q_") and ob.type == "MESH": finali += a_quadretti(ob)
    print("oggetti esportati (a quadretti):", len(finali))
    bpy.ops.object.select_all(action="DESELECT")
    for ob in finali: ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(USCITA, f"{ZONA}.glb"), export_format="GLB",
                              use_selection=True, export_apply=True, export_yup=True,
                              export_image_format="WEBP")   # Godot non legge i JPEG di Blender 5.3
    print("esportato:", os.path.join(USCITA, f"{ZONA}.glb"))
