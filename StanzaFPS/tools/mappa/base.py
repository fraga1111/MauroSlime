# FONDAMENTA comuni a tutti i pezzi della mappa (li importano con `from mappa.base import *`):
#   ARGS, ZONA, Z (impostazioni della zona, tools/mappa/zone/<zona>.py), D (mappa.json), scn
#   mat(), Unione (pezzi uniti per materiale), U (le Unioni: U["pietra"].cubo(...))
#   dentro, dist_seg, area, su_strada, in_edificio            geometria 2D
#   costa: asse, riva, dirv (lungo la costa), mare_n (verso il mare), ang, lungo(t, off), R, T0/T1 (tratto dritto)
#   TERRA (poligoni della terraferma, dalla costa di OSM), a_terra(pt, m)
#   OSTACOLI (x, y, raggio): dove non far comparire nessuno; SPECIALI_POLI: piante dei palazzi rifatti
#   quadro() / fine_quadri(): rettangoli con texture (insegne, serrande) da mappe/<zona>/insegne/
#   BORDO (poligono dell'area giocabile), bordo(), nel_bordo(pt, m), dettagli(pt): vicino all'area giocabile
# Tutte le misure sono in METRI, x = est, y = nord, z = su (Blender).

import bpy, bmesh, json, math, os, sys, random, importlib
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon

ARGS = dict(a.lstrip("-").split("=", 1) if "=" in a else (a.lstrip("-"), "1")
            for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []))
ZONA = ARGS.get("zona", "largo_adua")
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CART = os.path.normpath(os.path.join(TOOLS, "..", "..", "mappe", ZONA))          # dati: mappe/<zona>/
USCITA = os.path.normpath(os.path.join(TOOLS, "..", "mappe", ZONA))              # gioco: StanzaFPS/mappe/<zona>/
D = json.load(open(os.path.join(CART, "mappa.json"), encoding="utf-8"))
Z = importlib.import_module(f"mappa.zone.{ZONA}")

PIAZZA = Vector(Z.PIAZZA)

random.seed(3)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

MATS = {}


def mat(nome, col, rough=0.8, emis=0.0, metal=0.0):
    if nome in MATS: return MATS[nome]
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emis:
        b.inputs["Emission Color"].default_value = (*col, 1)
        b.inputs["Emission Strength"].default_value = emis
    MATS[nome] = m
    return m


# facce di un cubo coi vertici numerati x + 2y + 4z (0 = meno, 1 = più), girate verso fuori
_FACCE_CUBO = ((0, 4, 6, 2), (1, 3, 7, 5), (0, 1, 5, 4), (2, 6, 7, 3), (0, 2, 3, 1), (4, 5, 7, 6))


class Unione:
    """Raccoglie tutti i pezzi dello stesso materiale in un'unica mesh (veloce)."""
    def __init__(self, nome, col, **kw):
        self.bm = bmesh.new(); self.nome = nome; self.m = mat(nome, col, **kw)
        self.tex = None      # metri coperti da una ripetizione della texture (vedi con_texture)

    def poli(self, p, z, vs=None):
        """Poligono piatto (lista di (x, y)) all'altezza z. Oltre 4 lati si divide in triangoli qui
        (tessellate_polygon), perché la triangolazione di bmesh sbaglia con le forme molto concave (la costa)."""
        if vs is None: vs = [self.bm.verts.new((x, y, z)) for x, y in p]
        if len(vs) <= 4:
            try: self.bm.faces.new(vs)
            except ValueError: pass
            return
        for tri in tessellate_polygon([[Vector((x, y, 0)) for x, y in p]]):
            if area([p[i] for i in tri]) < 0: tri = tri[::-1]           # faccia verso l'alto
            try: self.bm.faces.new([vs[i] for i in tri])
            except ValueError: pass

    def prisma(self, p, z0, z1, tetto=None):
        """Poligono estruso da z0 a z1; tetto = Unione dove mettere la faccia di sopra."""
        bot = [self.bm.verts.new((x, y, z0)) for x, y in p]
        top = [self.bm.verts.new((x, y, z1)) for x, y in p]
        n = len(p)
        for i in range(n):
            j = (i + 1) % n
            try: self.bm.faces.new((bot[i], bot[j], top[j], top[i]))
            except ValueError: pass
        if tetto is None:
            self.poli(p, z1, top)
        else:
            tetto.poli(p, z1)

    def pezzo(self, c, s, rz=0.0, rx=0.0):
        """Scatola centrata in c (x, y, z del CENTRO), misure s, ruotata (rx poi rz, radianti)."""
        M = Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(rx, 4, "X") \
            @ Matrix.Diagonal((*s, 1))
        # 8 vertici e 6 facce fatti a mano: bmesh.ops.create_cube diventa sempre più lento quando la mesh
        # è grande (con decine di migliaia di pezzi il build passava da 5 a oltre 15 minuti)
        v = [self.bm.verts.new(M @ Vector((x, y, z))) for z in (-0.5, 0.5) for y in (-0.5, 0.5) for x in (-0.5, 0.5)]
        for f in _FACCE_CUBO:
            self.bm.faces.new([v[i] for i in f])

    def cubo(self, c, s, rot=0.0):
        """Scatola appoggiata: c = centro della BASE."""
        self.pezzo((c[0], c[1], c[2] + s[2] / 2), s, rot)

    def palla(self, c, r, sq=1.0, sub=1):
        ret = bmesh.ops.create_icosphere(self.bm, subdivisions=sub, radius=r)
        bmesh.ops.scale(self.bm, vec=(1, 1, sq), verts=ret["verts"])
        bmesh.ops.translate(self.bm, verts=ret["verts"], vec=c)

    def nastro(self, p, larg, z0, z1=None):
        """Striscia larga 'larg' lungo una linea (strade, marciapiedi, siepi, ringhiere); con z1 = muretto."""
        h = larg / 2
        for i in range(len(p) - 1):
            a, b = Vector(p[i][:2]), Vector(p[i + 1][:2])
            d = b - a
            if d.length < 0.01: continue
            nrm = Vector((-d.y, d.x)).normalized() * h
            e = d.normalized() * (h * 0.9 if z1 is None else 0)
            q = [a - e + nrm, b + e + nrm, b + e - nrm, a - e - nrm]
            if z1 is None: self.poli(q if area(q) > 0 else q[::-1], z0)      # faccia verso l'alto (prima era giù)
            else: self.prisma(q, z0, z1)

    def fine(self):
        if self.tex is None:                                 # tinta unita: texture neutra x colore (Z.TEXTURE_TINTE)
            for k, (png, misura) in getattr(Z, "TEXTURE_TINTE", {}).items():
                if self.nome.startswith(k):
                    if png: con_texture(self, png, misura, True)
                    break
        me = bpy.data.meshes.new(self.nome)
        if BUCHI_SUOLO and self.nome.startswith(SUOLO_BUCABILE): _buca(self.bm)
        if self.nome != "mare" and not self.nome.startswith("tetto"):   # terreno vero: facce grandi tagliate sui
            # triangoli (terreno.py); i tetti no: restano piatti (palazzi.piede_piatto)
            from mappa import terreno; terreno.taglia(self.bm)
        bmesh.ops.triangulate(self.bm, faces=[f for f in self.bm.faces if len(f.verts) > 4])
        if self.tex:
            # UV "dal mondo" (in metri / misura della texture): facce piatte = vista dall'alto,
            # muri = lungo il muro e in altezza. Così la texture ha la misura vera ovunque.
            uv = self.bm.loops.layers.uv.verify(); k = 1.0 / self.tex
            for f in self.bm.faces:
                n = f.normal
                for l in f.loops:
                    v = l.vert.co
                    if abs(n.z) > 0.7: l[uv].uv = (v.x * k, v.y * k)
                    elif abs(n.x) > abs(n.y): l[uv].uv = (v.y * k, v.z * k)
                    else: l[uv].uv = (v.x * k, v.z * k)
        if self.nome.startswith("chioma"):                   # chiome tonde, non sfaccettate
            for f in self.bm.faces: f.smooth = True
        self.bm.to_mesh(me); self.bm.free()
        ob = bpy.data.objects.new(self.nome, me)
        me.materials.append(self.m)
        scn.collection.objects.link(ob)
        return ob


# BUCHI NEL SUOLO (es. il fossato del castello, scavato sotto la strada): poligoni dove le facce orizzontali del
# suolo vicine a quota 0 si tolgono (le cose più in basso, come il fondo del fossato, restano)
BUCHI_SUOLO = []
SUOLO_BUCABILE = ("terreno", "strada", "piazza", "marciapiede", "parcheggio", "verde", "ciclabile", "giochi")


def _buca(bm):
    for poly in BUCHI_SUOLO:
        xs = [v[0] for v in poly]; ys = [v[1] for v in poly]
        def nel_riquadro(f):
            return any(min(xs) - 1 <= v.co.x <= max(xs) + 1 and min(ys) - 1 <= v.co.y <= max(ys) + 1 for v in f.verts)                 or any(min(v.co.x for v in f.verts) <= x <= max(v.co.x for v in f.verts) and
                       min(v.co.y for v in f.verts) <= y <= max(v.co.y for v in f.verts) for x, y in poly)
        F = [f for f in bm.faces if nel_riquadro(f)]
        if not F: continue
        for i in range(len(poly)):
            a, b = Vector(poly[i - 1]), Vector(poly[i]); d = b - a
            if d.length < 0.05: continue
            no = Vector((-d.y, d.x, 0)).normalized()
            F = [f for f in F if f.is_valid]
            geom = list({e for f in F for e in f.edges}) + list({v for f in F for v in f.verts}) + F
            r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(a.x, a.y, 0), plane_no=no, dist=1e-4)
            F += [g for g in r["geom"] if isinstance(g, bmesh.types.BMFace) and g not in F]
        bm.normal_update()
        via = [f for f in F if f.is_valid and abs(f.normal.z) > 0.5 and f.calc_center_median().z > -1.0
               and dentro(tuple(f.calc_center_median()[:2]), poly)]
        bmesh.ops.delete(bm, geom=via, context="FACES")


# un'Unione per ogni colore della zona + materiali speciali. Nuovo materiale: aggiungilo qui (o in COL della zona)
U = {k: Unione(k, c) for k, c in Z.COL.items()}
U["mare"].m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.12
U["luce"] = Unione("luce", Z.COL["luce"], emis=1.5)
U["vetro_auto"] = Unione("vetro_auto", Z.COL["vetro_auto"], rough=0.1)
U["finestra"] = Unione("finestra", Z.COL["finestra"], rough=0.15)
for i, c in enumerate(Z.FACCIATE): U[f"facciata{i}"] = Unione(f"facciata{i}", c)
# stesso colore, intonaco diverso: facciata<i>v<t> = colore i con la texture t di Z.FACCIATE_TEXTURE (t >= 1;
# la 0 è quella di TEXTURE["facciata*"]). palazzi.py sceglie t dalla posizione del palazzo.
for t in range(1, len(getattr(Z, "FACCIATE_TEXTURE", [None]))):
    for i, c in enumerate(Z.FACCIATE): U[f"facciata{i}v{t}"] = Unione(f"facciata{i}v{t}", c)
for i, c in enumerate(getattr(Z, "FACCIATE_BV", [])): U[f"facciata_bv{i}"] = Unione(f"facciata_bv{i}", c)   # Bari Vecchia
for i, r in enumerate(getattr(Z, "PALAZZI_RITOCCHI", [])):     # colori presi dalle foto (zona: PALAZZI_RITOCCHI)
    if r.get("colore"): U[f"facciata_r{i}"] = Unione(f"facciata_r{i}", r["colore"])
    if r.get("persiane"): U[f"persiana_r{i}"] = Unione(f"persiana_r{i}", r["persiane"])
for i, c in enumerate(Z.AUTO): U[f"auto{i}"] = Unione(f"auto{i}", c, rough=0.3)
U["mattoni_fondo"] = Unione("mattoni_fondo", (0.70, 0.58, 0.44))
# varianti con il BASOLATO (Bari Vecchia, Z.BASOLATO_ZONA): il nome comincia come quello normale (stesse collisioni)
U["piazza_basolato"] = Unione("piazza_basolato", Z.COL["piazza"])
U["strada_basolato"] = Unione("strada_basolato", Z.COL["piazza"])
U["infisso"] = Unione("infisso", (0.09, 0.07, 0.05), rough=0.4)      # persiane scure del palazzo moderno


# ---------------------------------------------------------------- texture vere (mappe/<zona>/texture/*.png)
TEXTURE_DIR = os.path.join(CART, "texture")


def con_texture(u, nome, misura, tinta=False):
    """Mette la texture <nome>.png sull'Unione u, ripetuta ogni 'misura' metri.
    tinta = moltiplica per il colore dell'Unione (così le facciate restano di colori diversi)."""
    f = os.path.join(TEXTURE_DIR, nome + ".png")
    if not os.path.exists(f): return
    nt = u.m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f, check_existing=True)   # una sola copia
    if tinta:
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        c = b.inputs["Base Color"].default_value
        mix.inputs[7].default_value = (min(1, c[0] * 1.25), min(1, c[1] * 1.25), min(1, c[2] * 1.25), 1)
        nt.links.new(t.outputs["Color"], mix.inputs[6]); nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    else:
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    u.tex = misura


for _k, (_png, _m, _tinta) in getattr(Z, "TEXTURE", {}).items():
    for _nome, _u in U.items():
        if _nome == _k or (_k.endswith("*") and _nome.startswith(_k[:-1])):
            con_texture(_u, _png, _m, _tinta)
for _t, (_png, _m) in enumerate(getattr(Z, "FACCIATE_TEXTURE", [])):     # varianti d'intonaco (dopo: vincono)
    if _t == 0: continue
    for _i in range(len(Z.FACCIATE)): con_texture(U[f"facciata{_i}v{_t}"], _png, _m, True)


# ---------------------------------------------------------------- utilità geometriche
def dentro(pt, poly):
    x, y = pt; ok = False
    for i in range(len(poly)):
        x1, y1 = poly[i - 1]; x2, y2 = poly[i]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            ok = not ok
    return ok


def dist_seg(p, a, b):
    p, a, b = Vector(p[:2]), Vector(a[:2]), Vector(b[:2])
    d = b - a
    t = 0.0 if d.length_squared < 1e-6 else max(0.0, min(1.0, (p - a).dot(d) / d.length_squared))
    return (a + d * t - p).length


def area(p):
    """Area con segno: > 0 se i punti girano in senso antiorario."""
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


STRADE = [l for l in D["linee"] if l["tipo"] == "strada"]
EDIFICI = [q for q in D["poligoni"] if q["tipo"] == "edificio"]


def _altezza_stimata(q):
    """Piani per zona (Z.ALTEZZE_ZONE) per i palazzi senza altezza vera; 3.4 m a piano + piano terra alto."""
    p = q["p"]; x, y = p[0][0], p[0][1]
    da, a = (1, 2) if abs(area(p)) < 50 else next(
        ((d, b) for z, d, b in getattr(Z, "ALTEZZE_ZONE", []) if dentro((x, y), z)),
        getattr(Z, "ALTEZZE_ALTROVE", (5, 5)))
    piani = da + (int(abs(x) * 7.1) * 13 + int(abs(y) * 5.3) * 7) % (a - da + 1)
    return 1.5 + piani * 3.4 + 0.6


for _q in EDIFICI:
    if _q.get("h_stimata"): _q["h"] = _altezza_stimata(_q)

# ALTEZZE VERE (gronda - piede) dalla Carta Tecnica della Regione Puglia: tools/mappa_altezze.py le scrive in
# mappe/<zona>/altezze_ctr.json. Vincono sulla stima e su OSM; i PALAZZI_RITOCCHI qui sotto vincono ancora su di loro.
_ALT = os.path.join(CART, "altezze_ctr.json")
if os.path.exists(_ALT):
    _n = 0
    for _q in EDIFICI: _q["h_osm"] = _q.get("h")
    for _a in json.load(open(_ALT, encoding="utf-8")):
        _pt = tuple(_a["punto"])
        # il palazzo PIÙ PICCOLO che contiene il punto: un corpo dentro un altro (Teatro Margherita: corpo basso con
        # i corpi alti dentro) prima prendeva tutte le altezze dei corpi alti e cresceva fino a 23 m
        _dentro = [_q for _q in EDIFICI if dentro(_pt, _q["p"])]
        if _dentro:
            _q = min(_dentro, key=lambda q: abs(area(q["p"])))
            _q["h"] = _a["h"]; _q["h_stimata"] = False; _q["h_ctr"] = True; _n += 1
    print("altezze vere dalla Carta Tecnica:", _n, "palazzi")


def ritocco(q):
    """(indice, voce) di Z.PALAZZI_RITOCCHI che vale per il palazzo q, o (None, None)."""
    for i, r in enumerate(getattr(Z, "PALAZZI_RITOCCHI", [])):
        if any(dentro(tuple(pt), q["p"]) for pt in r["punti"]): return i, r
    return None, None


for _q in EDIFICI:
    _i, _r = ritocco(_q)
    if _r and _r.get("h"): _q["h"] = _r["h"]


def su_strada(pt, margine=1.0):
    for l in STRADE:
        p = l["p"]
        for i in range(len(p) - 1):
            if dist_seg(pt, p[i], p[i + 1]) < l["larg"] / 2 + margine:
                return True
    return False


def in_edificio(pt):
    return any(dentro(pt, q["p"]) for q in EDIFICI)


# ---------------------------------------------------------------- costa (retta che segue il lungomare)
_lung = [pt for l in STRADE if (l.get("nome") or "").startswith(Z.LUNGOMARE["nome_strada"])
         for pt in l["p"] if dist_seg(pt, *Z.LUNGOMARE["tratto"]) < 40]
_cx = sum(p[0] for p in _lung) / len(_lung); _cy = sum(p[1] for p in _lung) / len(_lung)
_sxx = sum((p[0] - _cx) ** 2 for p in _lung); _sxy = sum((p[0] - _cx) * (p[1] - _cy) for p in _lung)
_syy = sum((p[1] - _cy) ** 2 for p in _lung)
ang = 0.5 * math.atan2(2 * _sxy, _sxx - _syy)                  # angolo della costa (radianti)
dirv = Vector((math.cos(ang), math.sin(ang)))                  # lungo la costa
mare_n = Vector((-dirv.y, dirv.x))                             # verso il mare
if mare_n.dot(Vector((-_cx, -_cy))) > 0: mare_n = -mare_n      # l'origine è a terra
asse = Vector((_cx, _cy))                                      # centro della strada del lungomare
riva = asse + mare_n * Z.LUNGOMARE["riva"]                     # muretto sul mare
R = 400                                                        # mezza misura di terreno e mare
# il lungomare dritto (passeggiata, ringhiera, ciclabile) va solo da T0 a T1 (Z.LUNGOMARE["tratto"])
T0, T1 = sorted((Vector(p) - riva).dot(dirv) for p in Z.LUNGOMARE["tratto"])


def lungo(t, off):
    """Punto sul lungomare: t = metri lungo la costa, off = metri dalla riva verso terra."""
    return riva + dirv * t - mare_n * off


def dal_mare(pt):
    """Metri dalla riva del lungomare dritto verso terra (negativo = in mare); 999 fuori dal tratto T0-T1."""
    if not T0 <= (Vector(pt[:2]) - riva).dot(dirv) <= T1: return 999.0
    return (riva - Vector(pt[:2])).dot(mare_n)


# ---------------------------------------------------------------- terraferma (linea di costa di OSM)
TERRA = D.get("terra") or [[(-R, -R), (R, -R), (R, R), (-R, R)]]


def _scava_rientranze():
    """Rientranze della banchina (Z.RIENTRANZE): taglia la costa con un rettangolo verso terra (scivoli a gradini)."""
    rr = getattr(Z, "RIENTRANZE", None)
    if not rr: return
    A, d, n = (Vector(v) for v in Z.MOLETTI_ASSE)
    fatte = 0
    for s0, s1 in rr:
        E0 = A + d * s0 + n * Z.RIENTRANZE_T; E1 = A + d * s1 + n * Z.RIENTRANZE_T
        for t in TERRA:
            for i in range(len(t)):
                if dist_seg(tuple(E0), t[i - 1], t[i]) < 0.7 and dist_seg(tuple(E1), t[i - 1], t[i]) < 0.7:
                    a, b = Vector(t[i - 1]), Vector(t[i]); e = (b - a).normalized()
                    pa = a + e * (E0 - a).dot(e); pb = a + e * (E1 - a).dot(e)
                    q = [pa, pa - n * Z.RIENTRANZE_PROF, pb - n * Z.RIENTRANZE_PROF, pb]
                    if (pa - a).dot(e) > (pb - a).dot(e): q = q[::-1]
                    t[i:i] = [tuple(v) for v in q]; fatte += 1
                    break
            else: continue
            break
    print("rientranze della banchina:", fatte, "su", len(rr))


_scava_rientranze()


def a_terra(pt, m=0.0):
    """Il punto è sulla terraferma (e ad almeno m metri dalla riva)."""
    for t in TERRA:
        if dentro(pt, t):
            return m <= 0 or all(dist_seg(pt, t[i - 1], t[i]) >= m for i in range(len(t)))
    return False


OSTACOLI = []        # (x, y, raggio): cose dove non far comparire nessuno (auto, alberi, panchine...)
SPECIALI_POLI = []   # piante dei palazzi rifatti dalle foto: lì palazzi.py non mette finestre/serrande


# ---------------------------------------------------------------- texture (insegne, serrande, graffiti)
# disegnate da tools/mappa_insegne.py in mappe/<zona>/insegne/<nome>.png
INSEGNE = os.path.join(CART, "insegne")
QUADRI = {}          # nome texture -> bmesh con tutti i quadri che la usano
QUADRI_TRASPARENTI = {"ringhiera_bacchette", "ringhiera_fianco", "balaustra", "fin_arco0", "fin_arco1", "timpano",
                     "auto_muso", "auto_coda", "auto_fianco", "auto_cerchio"}   # png col canale alfa: i buchi si vedono attraverso


def quadro(nome, c, d, fuori, larg, alt, z0, rip=(1.0, 1.0), sporg=0.03):
    """Rettangolo con texture appoggiato a un muro: c = centro in basso (x, y), d = direzione del muro,
    fuori = verso la strada, z0 = altezza da terra, rip = ripetizioni della texture (u, v)."""
    bm = QUADRI.setdefault(nome, bmesh.new())
    uv = bm.loops.layers.uv.verify()
    if Vector((d.y, -d.x)).dot(fuori) < 0: d = -d       # così la faccia guarda fuori
    base = c + fuori * sporg
    a, b = base - d * larg / 2, base + d * larg / 2
    f = bm.faces.new([bm.verts.new((a.x, a.y, z0)), bm.verts.new((b.x, b.y, z0)),
                      bm.verts.new((b.x, b.y, z0 + alt)), bm.verts.new((a.x, a.y, z0 + alt))])
    for l, (u, v) in zip(f.loops, ((0, 0), (rip[0], 0), (rip[0], rip[1]), (0, rip[1]))):
        l[uv].uv = (u, v)


def faccia(nome, p, specchio=False):
    """Texture <nome> su 4 punti (x, y, z) qualsiasi: in basso a sinistra e a destra, in alto a destra e a sinistra,
    visti da fuori. specchio = girata destra/sinistra."""
    bm = QUADRI.setdefault(nome, bmesh.new())
    uv = bm.loops.layers.uv.verify()
    f = bm.faces.new([bm.verts.new(v) for v in p])
    for l, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = (1 - u if specchio else u, v)


def fine_quadri():
    for nome, bm in QUADRI.items():
        m = bpy.data.materials.new("tex_" + nome); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(INSEGNE, nome + ".png"))
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.6
        if nome in QUADRI_TRASPARENTI:                  # alfa a taglio netto (glTF "MASK", in Godot alpha scissor)
            r = nt.nodes.new("ShaderNodeMath"); r.operation = "ROUND"
            nt.links.new(t.outputs["Alpha"], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Alpha"])
            m.use_backface_culling = False
        me = bpy.data.meshes.new("q_" + nome); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new("q_" + nome, me); me.materials.append(m)
        scn.collection.objects.link(ob)


# ---------------------------------------------------------------- area giocabile
BORDO = [tuple(v) for v in Z.BORDO]          # poligono (x, y) in metri, come la linea gialla dell'utente


def bordo():
    """(centro, angoli): centro del riquadro che contiene l'area giocabile e i suoi angoli (Vector)."""
    xs = [v[0] for v in BORDO]; ys = [v[1] for v in BORDO]
    return Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)), [Vector(v) for v in BORDO]


def _dist_bordo(pt):
    return min(dist_seg(pt, BORDO[i - 1], BORDO[i]) for i in range(len(BORDO)))


def nel_bordo(pt, m=3.0):
    """Dentro l'area giocabile, ad almeno m metri dai muri invisibili."""
    return dentro(tuple(pt[:2]), BORDO) and _dist_bordo(pt) >= m


def dettagli(pt):
    """Vicino all'area giocabile (dentro o a meno di Z.MARGINE_DETTAGLI): lì finestre, auto... (altrove non si vede)."""
    return dentro(tuple(pt[:2]), BORDO) or _dist_bordo(pt) < Z.MARGINE_DETTAGLI
