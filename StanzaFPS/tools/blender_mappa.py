# ANTEPRIMA 3D di una mappa reale (prima di metterla nel gioco).
# Legge mappe/<zona>/mappa.json (creato da tools/mappa_osm.py) e costruisce in Blender:
# terreno, mare, lungomare (pilastrini, ringhiera, lampioni classici), strade, piazze, aiuole con siepi,
# alberi, palme, auto parcheggiate, palazzi con finestre, serrande, balconi e cornicione.
# I dettagli che OSM non ha (alberi in più, siepi, palme, auto, balconi) sono presi dalle foto
# di Street View in mappe/<zona>/streetview/ (solo come riferimento).
# Salva mappe/<zona>/<zona>.blend, le viste anteprima_*.png e i confronti con le foto (render_NN.png).
#
#   "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup \
#       --python tools/blender_mappa.py -- --zona=largo_adua
#   poi:  python tools/mappa_confronti.py ../mappe/largo_adua   (foto e render affiancati)
#
# --solo_confronti  rende solo le viste uguali alle foto (più veloce)

import bpy, bmesh, json, math, os, sys, random
from mathutils import Vector, Matrix

args = dict(a.lstrip("-").split("=", 1) if "=" in a else (a.lstrip("-"), "1")
            for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []))
ZONA = args.get("zona", "largo_adua")
CART = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "mappe", ZONA))
D = json.load(open(os.path.join(CART, "mappa.json"), encoding="utf-8"))

# area giocabile proposta: rettangolo ruotato come il lungomare
BORDO = {"centro": (35, 30), "w": 150, "d": 125}
PIAZZA = Vector((10, 30))          # centro di Largo Adua: qui si aggiungono alberi, siepi, palme
RAGGIO_DETTAGLI = 170              # oltre questa distanza niente finestre/auto (non si vede)

# viste uguali agli screenshot di Street View: numero foto -> (x, y, direzione bussola in gradi)
# (posizioni delle foto Google convertite in metri locali, x = est, y = nord)
CONFRONTI = {
    "01": (-3.4, -1.3, 40), "04": (-3.4, -1.3, 310),
    "05": (-25.0, 34.1, 40), "06": (-25.0, 34.1, 130), "08": (-25.0, 34.1, 310),
    "09": (22.3, 39.9, 135), "10": (22.3, 39.9, 225), "11": (22.3, 39.9, 315),
    "12": (77.0, -36.6, 330), "13": (77.0, -36.6, 60),
    # foto mandate a mano (zoom diverso: 4° numero = campo visivo orizzontale in gradi)
    "18": (-38.0, 2.0, 168, 70), "19": (-16.0, -24.0, 285, 70), "20": (-15.0, 3.0, 226, 80),
}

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


# colori presi dalle foto (Liberty color crema/bianco, pietra chiara, ferro scuro)
COL = {
    "terreno": (0.55, 0.53, 0.50), "strada": (0.13, 0.13, 0.14), "ciclabile": (0.42, 0.16, 0.13),
    "marciapiede": (0.68, 0.66, 0.62), "pietra": (0.80, 0.77, 0.70), "piazza": (0.74, 0.72, 0.68),
    "verde": (0.20, 0.30, 0.12), "giochi": (0.75, 0.45, 0.25), "parcheggio": (0.20, 0.20, 0.21),
    "scogli": (0.45, 0.43, 0.40), "mare": (0.04, 0.20, 0.28),
    "tetto": (0.55, 0.53, 0.50), "finestra": (0.10, 0.09, 0.08), "persiana": (0.30, 0.20, 0.16),
    "serranda": (0.50, 0.50, 0.50), "portone": (0.33, 0.22, 0.13), "cornice": (0.80, 0.77, 0.70),
    "siepe": (0.10, 0.25, 0.07), "chioma": (0.16, 0.33, 0.10), "tronco": (0.30, 0.24, 0.18),
    "palma": (0.22, 0.36, 0.12), "tronco_palma": (0.42, 0.36, 0.28),
    "legno": (0.40, 0.26, 0.15), "ferro": (0.07, 0.08, 0.08), "palo": (0.55, 0.56, 0.57),
    "luce": (1.0, 0.95, 0.85), "bordo": (1.0, 0.05, 0.05), "gomma": (0.03, 0.03, 0.03),
    "vetro_auto": (0.08, 0.10, 0.12),
}
FACCIATE = [(0.92, 0.88, 0.78), (0.93, 0.92, 0.88), (0.88, 0.80, 0.64), (0.84, 0.83, 0.80), (0.90, 0.85, 0.72)]
AUTO = [(0.92, 0.92, 0.92), (0.92, 0.92, 0.92), (0.55, 0.56, 0.58), (0.08, 0.08, 0.09), (0.60, 0.08, 0.08),
        (0.12, 0.18, 0.40), (0.30, 0.30, 0.32)]


class Unione:
    """Raccoglie tutti i pezzi dello stesso materiale in un'unica mesh (veloce)."""
    def __init__(self, nome, col, **kw):
        self.bm = bmesh.new(); self.nome = nome; self.m = mat(nome, col, **kw)

    def poli(self, p, z):
        vs = [self.bm.verts.new((x, y, z)) for x, y in p]
        try: self.bm.faces.new(vs)
        except ValueError: pass

    def prisma(self, p, z0, z1, tetto=None):
        bot = [self.bm.verts.new((x, y, z0)) for x, y in p]
        top = [self.bm.verts.new((x, y, z1)) for x, y in p]
        n = len(p)
        for i in range(n):
            j = (i + 1) % n
            try: self.bm.faces.new((bot[i], bot[j], top[j], top[i]))
            except ValueError: pass
        if tetto is None:
            try: self.bm.faces.new(top)
            except ValueError: pass
        else:
            tetto.poli(p, z1)

    def pezzo(self, c, s, rz=0.0, rx=0.0):
        """Scatola centrata in c (x, y, z del CENTRO), misure s, ruotata (rx poi rz)."""
        M = Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(rx, 4, "X") \
            @ Matrix.Diagonal((*s, 1))
        bmesh.ops.create_cube(self.bm, size=1.0, matrix=M)

    def cubo(self, c, s, rot=0.0):
        """Scatola appoggiata: c = centro della BASE."""
        self.pezzo((c[0], c[1], c[2] + s[2] / 2), s, rot)

    def palla(self, c, r, sq=1.0, sub=1):
        ret = bmesh.ops.create_icosphere(self.bm, subdivisions=sub, radius=r)
        bmesh.ops.scale(self.bm, vec=(1, 1, sq), verts=ret["verts"])
        bmesh.ops.translate(self.bm, verts=ret["verts"], vec=c)

    def nastro(self, p, larg, z0, z1=None):
        """Striscia larga 'larg' lungo una linea (strade, marciapiedi, siepi, ringhiere)."""
        h = larg / 2
        for i in range(len(p) - 1):
            a, b = Vector(p[i][:2]), Vector(p[i + 1][:2])
            d = b - a
            if d.length < 0.01: continue
            nrm = Vector((-d.y, d.x)).normalized() * h
            e = d.normalized() * (h * 0.9 if z1 is None else 0)
            q = [a - e + nrm, b + e + nrm, b + e - nrm, a - e - nrm]
            if z1 is None: self.poli(q, z0)
            else: self.prisma(q, z0, z1)

    def fine(self):
        me = bpy.data.meshes.new(self.nome)
        bmesh.ops.triangulate(self.bm, faces=[f for f in self.bm.faces if len(f.verts) > 4])
        self.bm.to_mesh(me); self.bm.free()
        ob = bpy.data.objects.new(self.nome, me)
        me.materials.append(self.m)
        scn.collection.objects.link(ob)
        return ob


U = {k: Unione(k, c) for k, c in COL.items()}
U["mare"].m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.12
U["luce"] = Unione("luce", COL["luce"], emis=1.5)
U["vetro_auto"] = Unione("vetro_auto", COL["vetro_auto"], rough=0.1)
U["finestra"] = Unione("finestra", COL["finestra"], rough=0.15)
for i, c in enumerate(FACCIATE): U[f"facciata{i}"] = Unione(f"facciata{i}", c)
for i, c in enumerate(AUTO): U[f"auto{i}"] = Unione(f"auto{i}", c, rough=0.3)
U["mattoni_fondo"] = Unione("mattoni_fondo", (0.70, 0.58, 0.44))
U["infisso"] = Unione("infisso", (0.09, 0.07, 0.05), rough=0.4)      # persiane scure del palazzo moderno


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


STRADE = [l for l in D["linee"] if l["tipo"] == "strada"]
EDIFICI = [q for q in D["poligoni"] if q["tipo"] == "edificio"]


def su_strada(pt, margine=1.0):
    for l in STRADE:
        p = l["p"]
        for i in range(len(p) - 1):
            if dist_seg(pt, p[i], p[i + 1]) < l["larg"] / 2 + margine:
                return True
    return False


def in_edificio(pt):
    return any(dentro(pt, q["p"]) for q in EDIFICI)


# ---------------------------------------------------------------- costa e lungomare
lung = [pt for l in STRADE if (l.get("nome") or "").startswith("Lungomare")
        for pt in l["p"] if abs(pt[0]) < 250 and abs(pt[1]) < 250]
cx = sum(p[0] for p in lung) / len(lung); cy = sum(p[1] for p in lung) / len(lung)
sxx = sum((p[0] - cx) ** 2 for p in lung); sxy = sum((p[0] - cx) * (p[1] - cy) for p in lung)
syy = sum((p[1] - cy) ** 2 for p in lung)
ang = 0.5 * math.atan2(2 * sxy, sxx - syy)
dirv = Vector((math.cos(ang), math.sin(ang)))
mare_n = Vector((-dirv.y, dirv.x))
if mare_n.dot(Vector((-cx, -cy))) > 0: mare_n = -mare_n       # l'origine è a terra
asse = Vector((cx, cy))                                        # centro della strada del lungomare
riva = asse + mare_n * 17.0                                    # mezza strada + passeggiata
R = 400
terra = [riva - dirv * R, riva + dirv * R, riva + dirv * R - mare_n * R, riva - dirv * R - mare_n * R]
U["terreno"].prisma([tuple(v) for v in terra], -1.6, 0.0)
U["mare"].poli([(-R * 1.5, -R * 1.5), (R * 1.5, -R * 1.5), (R * 1.5, R * 1.5), (-R * 1.5, R * 1.5)], -1.2)


OSTACOLI = []        # (x, y, raggio): cose dove non far comparire nessuno (auto, alberi, panchine...)


def lungo(t, off):
    """Punto sul lungomare: t = metri lungo la costa, off = metri dalla riva verso terra."""
    return riva + dirv * t - mare_n * off


# passeggiata in pietra (foto 09-11): 9 m tra il cordolo e il muretto sul mare
U["pietra"].nastro([tuple(lungo(-R, 4.6)), tuple(lungo(R, 4.6))], 9.2, 0.12)
U["marciapiede"].nastro([tuple(lungo(-R, 9.3)), tuple(lungo(R, 9.3))], 0.3, 0.0, 0.14)   # cordolo
# corsia ciclabile rossa sul bordo lato terra della strada (foto 11)
U["ciclabile"].nastro([tuple(lungo(-R, 23.2)), tuple(lungo(R, 23.2))], 2.2, 0.045)
# segnaletica: linee bianche ai bordi e tratteggio in mezzo (foto 09, 11)
for off in (10.2, 22.0):
    U["luce"].nastro([tuple(lungo(-R, off)), tuple(lungo(R, off))], 0.15, 0.05)
for t in range(-R, R, 9):
    U["luce"].nastro([tuple(lungo(t, 17.0)), tuple(lungo(t + 4.5, 17.0))], 0.15, 0.05)
# pilastrini di pietra ogni 10 m con ringhiera di ferro a due tubi, lampione classico ogni 2 pilastri
PASSO = 10
for k, t in enumerate(range(-240, 241, PASSO)):
    p = lungo(t, 0.4)
    if abs(p.x) > 260 or abs(p.y) > 260: continue
    U["pietra"].cubo((p.x, p.y, 0), (0.75, 0.75, 1.05), ang)
    U["pietra"].cubo((p.x, p.y, 1.05), (0.85, 0.85, 0.08), ang)
    q = lungo(t + PASSO, 0.4)
    for z in (0.45, 0.85):
        U["ferro"].nastro([(p.x, p.y), (q.x, q.y)], 0.06, z, z + 0.06)
    if k % 2 == 0:                                  # lampione classico di Bari sul pilastrino (foto 09, 11)
        U["ferro"].cubo((p.x, p.y, 1.13), (0.3, 0.3, 4.2))
        U["ferro"].pezzo((p.x, p.y, 5.3), (1.6, 0.12, 0.12), ang)
        for s in (-0.8, 0, 0.8):
            g = Vector((p.x, p.y)) + dirv * s
            U["ferro"].cubo((g.x, g.y, 5.2), (0.12, 0.12, 0.35))
            U["luce"].palla((g.x, g.y, 5.85 if s == 0 else 5.7), 0.3)

# palme sul bordo del giardino verso il lungomare (foto 01, 10)
t0 = (PIAZZA - riva).dot(dirv)
for t in range(int(t0) - 45, int(t0) + 46, 12):
    p = lungo(t + random.uniform(-2, 2), 27.5)
    OSTACOLI.append((p.x, p.y, 1.0))
    if su_strada(p, 0.3) or in_edificio(p): continue
    h = random.uniform(9, 12)
    U["tronco_palma"].cubo((p.x, p.y, 0), (0.45, 0.45, h))
    for f in range(9):
        a = f / 9 * math.tau + random.uniform(-0.2, 0.2)
        dv = Vector((math.cos(a), math.sin(a)))
        c = Vector((p.x, p.y)) + dv * 1.6
        U["palma"].pezzo((c.x, c.y, h - 0.5), (3.4, 0.7, 0.08), a, 0)
    U["palma"].palla((p.x, p.y, h), 0.7)

# ---------------------------------------------------------------- strade, piazze, verde
def area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


# i giardini grandi in realtà sono PIAZZE lastricate con aiuole e alberi (foto 05, 06): non prato pieno
GIARDINI = [q for q in D["poligoni"] if q["tipo"] == "verde" and abs(area(q["p"])) > 1000]
for q in D["poligoni"]:
    p = [tuple(v) for v in q["p"]]
    t = q["tipo"]
    if t in ("edificio",): continue
    if q in GIARDINI:
        U["pietra"].poli(p, 0.09); continue
    if t == "scogli":
        U["scogli"].prisma(p, -1.5, 0.8)
    else:
        z = {"verde": 0.10, "giochi": 0.05, "parcheggio": 0.025, "piazza": 0.012}.get(t, 0.02)
        U[t].poli(p, z)

for l in D["linee"]:
    t = l["tipo"]; p = l["p"]
    if t == "strada": U["strada"].nastro(p, l["larg"], 0.035)
    elif t == "marciapiede": U["piazza"].nastro(p, l["larg"], 0.018)
    elif t == "siepe": U["siepe"].nastro(p, l["larg"], 0.0, 1.1)
    elif t == "scogli": U["scogli"].nastro(p, l["larg"], -1.5, 0.6)

# aiuole di Largo Adua: bordo di pietra + siepe bassa tutto intorno (foto 01, 04, 05, 06)
verdi = [q for q in D["poligoni"] if q["tipo"] == "verde" and q not in GIARDINI
         and (Vector(q["p"][0]) - PIAZZA).length < 120]
for q in verdi:
    p = q["p"] + [q["p"][0]]
    U["pietra"].nastro(p, 0.35, 0.0, 0.3)
    U["siepe"].nastro(p, 0.9, 0.0, 1.0)

aiuole = []          # centri delle aiuole inventate nei giardini lastricati
alberi_bordo = []    # buche con albero lungo il bordo dei giardini
for q in GIARDINI:
    if (Vector(q["p"][0]) - PIAZZA).length > 200: continue
    xs = [v[0] for v in q["p"]]; ys = [v[1] for v in q["p"]]
    for gx in range(int(min(xs)), int(max(xs)) + 1, 15):
        for gy in range(int(min(ys)), int(max(ys)) + 1, 15):
            c = Vector((gx, gy)) + Vector((random.uniform(-2, 2), random.uniform(-2, 2)))
            lx, ly = random.uniform(7, 10), random.uniform(4.5, 6)
            ang_c = [c + dirv * sx * lx / 2 + mare_n * sy * ly / 2 for sx in (-1, 1) for sy in (-1, 1)]
            if not all(dentro(tuple(v), q["p"]) for v in ang_c + [c]): continue
            rett = [c - dirv * lx / 2 - mare_n * ly / 2, c + dirv * lx / 2 - mare_n * ly / 2,
                    c + dirv * lx / 2 + mare_n * ly / 2, c - dirv * lx / 2 + mare_n * ly / 2]
            U["verde"].poli([tuple(v) for v in rett], 0.35)
            chiuso = [tuple(v) for v in rett + [rett[0]]]
            U["pietra"].nastro(chiuso, 0.35, 0.0, 0.35)
            U["siepe"].nastro(chiuso, 0.9, 0.0, 1.0)
            aiuole.append(c)
            OSTACOLI.append((c.x, c.y, 5.5))
    # alberi nelle buche lungo il bordo del giardino, verso l'interno (foto 05, 06)
    p = q["p"]
    for i in range(len(p)):
        a, b = Vector(p[i - 1]), Vector(p[i])
        d = b - a; L = d.length
        if L < 6: continue
        d.normalize(); dentro_n = Vector((-d.y, d.x))
        s = 4.0
        while s < L - 3:
            pt = a + d * s + dentro_n * 2.5
            if dentro(tuple(pt), q["p"]):
                U["terreno"].poli([tuple(pt + d * u + dentro_n * v) for u, v in
                                   ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0.1)
                alberi_bordo.append(pt)
            s += random.uniform(10, 14)


# ---------------------------------------------------------------- alberi
def albero(x, y, grande=True):
    h = random.uniform(9, 13) if grande else random.uniform(5, 7)
    U["tronco"].cubo((x, y, 0), (0.5, 0.5, h * 0.55))
    r = h * 0.28
    for _ in range(3):
        U["chioma"].palla((x + random.uniform(-1.5, 1.5), y + random.uniform(-1.5, 1.5),
                           h * 0.7 + random.uniform(-0.8, 1.2)), r * random.uniform(0.8, 1.1), 0.8)


alberi = [o["p"] for o in D["punti"] if o["tipo"] == "albero"]
# OSM ha pochi alberi: nelle foto Largo Adua ne ha di grandi dentro le aiuole e nelle buche lungo i bordi
for pt in [a + dirv * random.uniform(-2, 2) for a in aiuole] + alberi_bordo:
    if all((pt - Vector(b)).length > 5 for b in alberi):
        alberi.append((pt.x, pt.y))
for x, y in alberi:
    OSTACOLI.append((x, y, 1.0))
    if (Vector((x, y)) - PIAZZA).length < 250:
        albero(x, y)

# ---------------------------------------------------------------- panchine e lampioni OSM
for o in D["punti"]:
    x, y = o["p"]; t = o["tipo"]
    dal_mare = (riva - Vector((x, y))).dot(mare_n)          # metri dalla riva verso terra
    if t in ("panchina", "fermata", "monumento"):
        OSTACOLI.append((x, y, 1.6))
    if t == "panchina":
        if dal_mare < 9:                                       # panchine di legno della passeggiata
            U["legno"].cubo((x, y, 0.42), (1.8, 0.55, 0.06), ang)
            U["legno"].pezzo(Vector((x, y, 0.75)) + Vector((*(mare_n * -0.25), 0)), (1.8, 0.06, 0.5), ang)
            U["ferro"].cubo((x, y, 0.0), (1.6, 0.45, 0.42), ang)
        else:                                                  # panchine di pietra della piazza
            U["pietra"].cubo((x, y, 0.0), (1.9, 0.55, 0.45), ang + random.choice((0, math.pi / 2)))
    elif t == "lampione":
        if dal_mare < 9: continue                              # sulla passeggiata ci sono già quelli classici
        if (Vector((x, y)) - PIAZZA).length < 70:              # piazza: lanterna nera (foto 05)
            U["ferro"].cubo((x, y, 0.0), (0.16, 0.16, 3.8))
            U["ferro"].cubo((x, y, 3.8), (0.45, 0.45, 0.7))
            U["luce"].cubo((x, y, 3.9), (0.35, 0.35, 0.45))
        else:                                                  # strada: palo grigio col braccio
            U["palo"].cubo((x, y, 0.0), (0.2, 0.2, 8.0))
            U["palo"].pezzo((x + 0.9, y, 8.0), (1.8, 0.15, 0.12))
            U["luce"].pezzo((x + 1.7, y, 7.9), (0.6, 0.3, 0.1))
    elif t == "fermata":
        U["ferro"].cubo((x, y, 0), (3.0, 1.2, 2.5))
    elif t == "monumento":
        U["pietra"].cubo((x, y, 0), (1.2, 1.2, 2.8))

# ---------------------------------------------------------------- auto parcheggiate
def auto(c, rot):
    OSTACOLI.append((c.x, c.y, 2.6))
    k = random.randrange(len(AUTO))
    U[f"auto{k}"].pezzo((c.x, c.y, 0.65), (4.1, 1.75, 0.75), rot)
    U["vetro_auto"].pezzo(Vector((c.x, c.y, 1.3)), (2.2, 1.6, 0.6), rot)
    d = Vector((math.cos(rot), math.sin(rot))); n = Vector((-d.y, d.x))
    for s in (-1.35, 1.35):
        for w in (-0.85, 0.85):
            r = c + d * s + n * w
            U["gomma"].pezzo((r.x, r.y, 0.33), (0.66, 0.25, 0.66), rot)


for l in STRADE:
    if (l.get("nome") or "").startswith("Lungomare"): continue
    p = l["p"]
    for i in range(len(p) - 1):
        a, b = Vector(p[i]), Vector(p[i + 1])
        d = b - a; L = d.length
        if L < 14 or (a - PIAZZA).length > RAGGIO_DETTAGLI: continue
        d.normalize(); n = Vector((-d.y, d.x)); rot = math.atan2(d.y, d.x)
        for lato in (-1, 1):
            off = n * lato * (l["larg"] / 2 - 1.1)
            s = 7.0
            while s < L - 7:
                c = a + d * s + off
                if random.random() < 0.8 and not in_edificio(c):
                    auto(c, rot)
                s += 5.0 + random.uniform(0, 1.2)

# ---------------------------------------------------------------- texture (insegne, serrande, graffiti)
# disegnate da tools/mappa_insegne.py in <zona>/insegne/
INSEGNE = os.path.join(CART, "insegne")
QUADRI = {}          # nome texture -> bmesh con tutti i quadri che la usano


def quadro(nome, c, d, fuori, larg, alt, z0, rip=(1.0, 1.0), sporg=0.03):
    """Rettangolo con texture appoggiato a un muro: c = centro in basso, d = direzione del muro."""
    bm = QUADRI.setdefault(nome, bmesh.new())
    uv = bm.loops.layers.uv.verify()
    if Vector((d.y, -d.x)).dot(fuori) < 0: d = -d       # così la faccia guarda fuori
    base = c + fuori * sporg
    a, b = base - d * larg / 2, base + d * larg / 2
    f = bm.faces.new([bm.verts.new((a.x, a.y, z0)), bm.verts.new((b.x, b.y, z0)),
                      bm.verts.new((b.x, b.y, z0 + alt)), bm.verts.new((a.x, a.y, z0 + alt))])
    for l, (u, v) in zip(f.loops, ((0, 0), (rip[0], 0), (rip[0], rip[1]), (0, rip[1]))):
        l[uv].uv = (u, v)


def fine_quadri():
    for nome, bm in QUADRI.items():
        m = bpy.data.materials.new("tex_" + nome); m.use_nodes = True
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(INSEGNE, nome + ".png"))
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.6
        me = bpy.data.meshes.new("q_" + nome); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new("q_" + nome, me); me.materials.append(m)
        scn.collection.objects.link(ob)


# ---------------------------------------------------------------- palazzi SPECIALI (rifatti dalle foto)
# Angolo Via Cognetti / Via Abbrescia (foto 18, 19, 20): palazzo anni '60-'70, paramano color sabbia,
# piano terra in lastre di pietra, balconi continui con ringhiera nera che girano l'angolo.
# PICCOLO BAR su Via Cognetti, JOSA su Via Abbrescia, serrande piene di graffiti.
ANGOLO_CA = {
    "angolo": Vector((-28.9, -10.5)),                  # spigolo del blocco nei dati OSM
    "lato_a": (Vector((-60.9, -5.6)).normalized(), 22.0),   # lungo Via Cognetti (verso ovest)
    "lato_b": (Vector((3.3, -40.4)).normalized(), 20.0),    # lungo Via Abbrescia (verso sud)
    "h": 24.2,
    # negozi: (da metri, a metri, texture serranda, insegna sopra o None)
    "negozi_a": [(0.6, 4.0, "graffiti0", None), (5.0, 8.4, "serranda_scura", "insegna_piccolo_bar"),
                 (9.2, 11.4, "serranda", None), (11.9, 13.4, "vetrina", None),
                 (14.0, 17.0, "graffiti1", None), (17.6, 21.2, "serranda", None)],
    "negozi_b": [(0.6, 3.6, "graffiti2", None), (4.0, 7.2, "graffiti3", None), (7.8, 9.6, "vetrina", None),
                 (10.2, 12.8, "serranda", "insegna_josa"), (13.4, 18.6, "serranda", "insegna_josa")],
}


def poli_speciale(sp, gonfia=0.4):
    """Pianta del palazzo speciale, spinta un po' fuori dal blocco OSM (così lo copre)."""
    C = sp["angolo"]; da, la = sp["lato_a"]; db, lb = sp["lato_b"]
    na, nb = -db, -da                                  # fuori dal lato A = verso nord, dal lato B = verso est
    C2 = C + na * gonfia + nb * gonfia
    p = [C2, C2 + da * (la + gonfia), C2 + da * (la + gonfia) + db * (lb + gonfia), C2 + db * (lb + gonfia)]
    return [tuple(v) for v in (p if area([tuple(v) for v in p]) > 0 else p[::-1])]


SPECIALI_POLI = [poli_speciale(ANGOLO_CA)]


def palazzo_angolo(sp):
    C = sp["angolo"]; H = sp["h"]
    da, la = sp["lato_a"]; db, lb = sp["lato_b"]
    pianta = poli_speciale(sp)
    U["mattoni_fondo"].prisma(pianta, 0.0, H, tetto=U["tetto"])
    C = C + (-db) * 0.4 + (-da) * 0.4
    for dl, L, fuori, chiave in ((da, la, -db, "negozi_a"), (db, lb, -da, "negozi_b")):
        L = L + 0.4
        mid = C + dl * (L / 2)
        # piano terra in pietra, piani alti in mattoni
        quadro("pietra", mid, dl, fuori, L, 4.4, 0.0, (L / 3.0, 4.4 / 2.4))
        quadro("mattoni", mid, dl, fuori, L, H - 4.4, 4.4, (L / 2.0, (H - 4.4) / 2.4))
        for s0, s1, tex, ins in sp[chiave]:
            c = C + dl * ((s0 + s1) / 2 + 0.4)
            w = s1 - s0
            if tex == "vetrina":
                U["finestra"].pezzo((c + fuori * 0.05).to_3d() + Vector((0, 0, 1.4)), (w, 0.06, 2.8),
                                    math.atan2(dl.y, dl.x))
                vaso = c + fuori * 0.6 + dl * (w / 2 + 0.3)
                U["siepe"].cubo((vaso.x, vaso.y, 0), (0.5, 0.5, 1.1))
            else:
                quadro(tex, c, dl, fuori, w, 3.0, 0.05, (max(1, round(w / 3)), 1), sporg=0.06)
            if ins:
                quadro(ins, c, dl, fuori, w + 0.2, 0.62 if "piccolo" in ins else 0.75, 3.15, sporg=0.12)
        # piani alti: portefinestre con persiane scure, lesene chiare, balconi continui con ringhiera
        rot = math.atan2(dl.y, dl.x)
        n = int(L // 3.4)
        marg = (L - n * 3.4) / 2
        for f in range(6):
            z = 4.5 + f * 3.1
            for k in range(n):
                c = C + dl * (marg + 1.7 + k * 3.4) + fuori * 0.05
                U["infisso"].pezzo((c.x, c.y, z + 0.25 + 1.2), (1.5, 0.06, 2.4), rot)
                if f == 0:
                    cl = C + dl * (marg + k * 3.4) + fuori * 0.04
                    U["cornice"].pezzo((cl.x, cl.y, 4.4 + (H - 4.4) / 2), (0.35, 0.06, H - 4.4), rot)
            # soletta del balcone: sul lato A sporge oltre l'angolo così i balconi girano lo spigolo
            ext = 1.4 if chiave == "negozi_a" else 0.0
            cs = C + dl * (L / 2 - ext / 2) + fuori * 0.65
            U["cornice"].pezzo((cs.x, cs.y, z + 0.11), (L + ext, 1.3, 0.22), rot)
            # ringhiera: corrimano, traverso basso e bacchette verticali ogni 14 cm
            cr = C + dl * (L / 2 - ext / 2) + fuori * 1.27
            for zz in (z + 0.3, z + 1.18):
                U["ferro"].pezzo((cr.x, cr.y, zz), (L + ext, 0.05, 0.05), rot)
            s = -ext
            while s < L:
                cb = C + dl * s + fuori * 1.27
                U["ferro"].pezzo((cb.x, cb.y, z + 0.74), (0.025, 0.025, 0.9), rot)
                s += 0.14
        # cornicione bianco in cima
        cc = C + dl * (L / 2) + fuori * 0.2
        U["cornice"].pezzo((cc.x, cc.y, H - 0.3), (L + 0.4, 0.4, 0.6), rot)
    # dettagli di strada visti nelle foto: condizionatore, cartello P, cassonetto BAR, paletti
    fa, fb = -db, -da
    ac = C + da * 5.0 + fa * 0.25
    U["palo"].pezzo((ac.x, ac.y, 2.2), (0.9, 0.35, 0.65), math.atan2(da.y, da.x))
    pp = C + da * 4.6 + fa * 2.6
    U["palo"].cubo((pp.x, pp.y, 0), (0.07, 0.07, 3.0))
    quadro("segnale_p", pp, da, fa, 0.6, 0.6, 2.4, sporg=0.05)
    quadro("segnale_p", pp, -da, -fa, 0.6, 0.6, 2.4, sporg=0.05)
    cb = C + da * 8.9 + fa * 0.45
    U["ferro"].pezzo((cb.x, cb.y, 3.4), (0.06, 0.7, 0.7), math.atan2(da.y, da.x))
    quadro("cassonetto_bar", cb, fa, da, 0.6, 0.6, 3.1, sporg=0.04)
    quadro("cassonetto_bar", cb, -fa, -da, 0.6, 0.6, 3.1, sporg=0.04)
    for s in (-3.0, -1.5, 1.5, 3.0):                      # paletti sul marciapiede dell'angolo
        q = C + (fa + fb).normalized() * 3.2 + (da - db).normalized() * s * 0.7
        U["ferro"].cubo((q.x, q.y, 0), (0.12, 0.12, 0.9))


# ---------------------------------------------------------------- palazzi Liberty
PIANO = 3.4


def palazzo(q, col):
    p = q["p"]; h = q["h"]
    U[col].prisma([tuple(v) for v in p], 0.0, h, tetto=U["tetto"])
    if (Vector(p[0]) - PIAZZA).length > RAGGIO_DETTAGLI or h < 6: return
    piani = int((h - 1.5) // PIANO)
    balconi = random.random() < 0.7
    n_pt = len(p)
    for i in range(n_pt):
        a, b = Vector(p[i]), Vector(p[(i + 1) % n_pt])
        d = b - a; L = d.length
        if L < 4: continue
        d.normalize()
        fuori = Vector((d.y, -d.x))                    # poligoni in senso antiorario: fuori a destra
        mid = (a + b) / 2 + fuori * 1.5
        if in_edificio(mid): continue                  # muro attaccato a un altro palazzo
        rot = math.atan2(d.y, d.x)
        # cornicione in cima e fascia sopra il piano terra
        for z, hh, sporg in ((h - 0.5, 0.5, 0.35), (4.2, 0.35, 0.15)):
            c = (a + b) / 2 + fuori * (sporg / 2)
            U["cornice"].pezzo((c.x, c.y, z + hh / 2), (L, sporg + 0.02, hh), rot)
        cols = int(L // 3.6)
        if cols < 1: continue
        marg = (L - cols * 3.6) / 2
        for k in range(cols):
            c0 = a + d * (marg + 1.8 + k * 3.6)
            if any(dentro(tuple(c0 - fuori * 1.0), sp) for sp in SPECIALI_POLI): continue
            # piano terra: serrande dei negozi o portoni di legno (foto 02, 03, 07, 08)
            c = c0 + fuori * 0.04
            if random.random() < 0.2:
                U["portone"].pezzo((c.x, c.y, 1.6), (1.8, 0.06, 3.2), rot)
            else:
                U["serranda"].pezzo((c.x, c.y, 1.5), (2.6, 0.06, 3.0), rot)
            for f in range(1, piani):
                z = 4.6 + (f - 1) * PIANO
                if z + 2.4 > h - 0.6: break
                c = c0 + fuori * 0.04
                U["finestra"].pezzo((c.x, c.y, z + 1.15), (1.25, 0.06, 2.3), rot)
                c = c0 + fuori * 0.06
                for s in (-0.95, 0.95):                # persiane aperte ai lati
                    cs = c + d * s
                    U["persiana"].pezzo((cs.x, cs.y, z + 1.15), (0.6, 0.05, 2.3), rot)
                if balconi and (f % 2 == 1 or k % 2 == 0):
                    cb = c0 + fuori * 0.45
                    U["cornice"].pezzo((cb.x, cb.y, z - 0.05), (1.9, 0.9, 0.15), rot)
                    cr = c0 + fuori * 0.88
                    U["cornice"].pezzo((cr.x, cr.y, z + 0.5), (1.9, 0.08, 0.95), rot)   # balaustra


for q in EDIFICI:
    palazzo(q, f"facciata{random.randrange(len(FACCIATE))}")
palazzo_angolo(ANGOLO_CA)
fine_quadri()

# ---------------------------------------------------------------- riquadro area giocabile
w, dd = BORDO["w"] / 2, BORDO["d"] / 2
p0 = Vector(BORDO["centro"])
sul_lung = asse + dirv * (p0 - asse).dot(dirv)
c = sul_lung + mare_n * 17.0 - mare_n * dd
ax = dirv if abs(ang) <= math.pi / 2 else -dirv
ay = Vector((-ax.y, ax.x))
ang_kw = [c + ax * w + ay * dd, c - ax * w + ay * dd, c - ax * w - ay * dd, c + ax * w - ay * dd]
for i in range(4):
    a, b = ang_kw[i], ang_kw[(i + 1) % 4]
    U["bordo"].nastro([tuple(a), tuple(b)], 1.2, 0.0, 0.3)

oggetti = {k: u.fine() for k, u in U.items()}

# ---------------------------------------------------------------- luce, cielo, render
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

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scn.collection.objects.link(cam); scn.camera = cam
cam.data.clip_end = 3000; cam.data.sensor_fit = "HORIZONTAL"; cam.data.sensor_width = 36


def scatta(nome, res=(1600, 1000)):
    scn.render.resolution_x, scn.render.resolution_y = res
    scn.render.filepath = os.path.join(CART, nome + ".png")
    bpy.ops.render.render(write_still=True)
    print("immagine:", scn.render.filepath)


def guarda(da, a, lente=28, orto=None, nome="vista"):
    cam.location = Vector(da)
    if orto:
        cam.rotation_euler = (0, 0, 0)          # dall'alto: nord in su, come Google Maps
        cam.data.type = "ORTHO"; cam.data.ortho_scale = orto
    else:
        cam.rotation_euler = (Vector(a) - Vector(da)).to_track_quat("-Z", "Y").to_euler()
        cam.data.type = "PERSP"; cam.data.lens = lente
    scatta(f"anteprima_{nome}")


bpy.ops.wm.save_as_mainfile(filepath=os.path.join(CART, f"{ZONA}.blend"))

# viste uguali alle foto: stessa posizione, stessa direzione, campo visivo 90° e telecamera a 2,5 m
oggetti["bordo"].hide_render = True              # il riquadro rosso a terra disturba il confronto
for num, v in CONFRONTI.items():
    x, y, h = v[:3]; fov = v[3] if len(v) > 3 else 90
    cam.location = Vector((x, y, 2.5))
    dv = Vector((math.sin(math.radians(h)), math.cos(math.radians(h)), math.tan(math.radians(5))))
    cam.rotation_euler = dv.to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "PERSP"; cam.data.lens = 18.0 / math.tan(math.radians(fov / 2))   # sensore da 36 mm
    res = (800, 838)                                   # misura degli screenshot del pannello
    import glob
    foto = [f for f in glob.glob(os.path.join(CART, "streetview", num + "_*")) if f.endswith((".jpg", ".webp"))]
    if foto:
        fw, fh = bpy.data.images.load(foto[0]).size
        res = (800, int(800 * fh / fw))
    scatta(f"streetview/render_{num}", res)

oggetti["bordo"].hide_render = False
if not args.get("solo_confronti"):
    cen = (c.x, c.y, 0)
    guarda((c.x, c.y, 400), cen, orto=280, nome="dall_alto")
    back = -mare_n * 150
    guarda((c.x + back.x - dirv.x * 50, c.y + back.y - dirv.y * 50, 150), cen, lente=24, nome="volo_uccello")
    front = mare_n * 140
    guarda((c.x + front.x + dirv.x * 40, c.y + front.y + dirv.y * 40, 40), cen, lente=24, nome="dal_mare")

# ---------------------------------------------------------------- ESPORTAZIONE PER IL GIOCO (--esporta)
# Scrive in StanzaFPS/mappe/<zona>/:
#   <zona>.glb        tutta la grafica (i nomi degli oggetti dicono al gioco cosa è solido)
#   punti_gioco.json  comparsa del giocatore, nemici, graffette, macchinina, aeroplanino, bordo
# Coordinate nel json già in metri di GIOCO con gli assi di Godot: x = est, y = su, z = SUD (= -nord).
if args.get("esporta"):
    def g(v, h=0.3):
        return [round(v[0], 2), h, round(-v[1], 2)]

    def nel_bordo(pt, m=3.0):
        d = Vector(pt) - c
        return abs(d.dot(ax)) < w - m and abs(d.dot(ay)) < dd - m

    def libero(pt, extra=1.0):
        if in_edificio(pt) or any(dentro(tuple(pt), sp) for sp in SPECIALI_POLI): return False
        if any((Vector(pt) - Vector((ox, oy))).length < r + extra for ox, oy, r in OSTACOLI): return False
        return (riva - Vector(pt)).dot(mare_n) > 1.8          # non sui pilastrini del lungomare

    cand = []            # (punto, direzione, tipo)
    for l in STRADE:
        p = l["p"]
        for i in range(len(p) - 1):
            a, b = Vector(p[i]), Vector(p[i + 1]); d = b - a
            if d.length < 1: continue
            for k in range(int(d.length // 5) + 1):
                cand.append((a + d.normalized() * k * 5, d.normalized(), "strada"))
    for t in range(-200, 201, 6):
        cand.append((lungo(t, 4.6), dirv, "passeggiata"))
    cand = [q for q in cand if nel_bordo(q[0]) and libero(q[0])]

    def sparsi(lista, n, lontano_da, minimo):
        scelti = []
        for _ in range(n):
            best, bd = None, -1.0
            for q in lista:
                dmin = min([(q[0] - v).length for v in lontano_da + [s[0] for s in scelti]] or [1e9])
                if dmin > bd and dmin >= minimo: best, bd = q, dmin
            if best is None: break
            scelti.append(best)
        return scelti

    giocatore = min(cand, key=lambda q: (q[0] - Vector((20, 0))).length)
    nemici = sparsi(cand, 8, [giocatore[0]], 25.0)
    graffette = sparsi(cand, 8, [giocatore[0]] + [q[0] for q in nemici], 10.0)
    strade_ok = [q for q in cand if q[2] == "strada" and libero(q[0], 3.0) and (q[0] - giocatore[0]).length > 8]
    auto_q = min(strade_ok, key=lambda q: (q[0] - giocatore[0]).length)
    aereo_q = min([q for q in cand if q[2] == "passeggiata"], key=lambda q: (q[0] - giocatore[0]).length)

    def yaw(d):
        return round(math.degrees(math.atan2(-d.x, d.y)), 1)

    OUT = os.path.join(os.path.dirname(__file__), "..", "mappe", ZONA)
    os.makedirs(OUT, exist_ok=True)
    punti = {
        "zona": ZONA,
        "giocatore": g(giocatore[0]),
        "nemici": [g(q[0]) for q in nemici],
        "graffette": [g(q[0], 0.15) for q in graffette],
        "macchinina": g(auto_q[0], 0.05), "macchinina_yaw": yaw(auto_q[1]),
        "aeroplanino": g(aereo_q[0], 0.15), "aeroplanino_yaw": yaw(aereo_q[1]),
        "bordo": [g(v, 0.0) for v in ang_kw],
        "nord_gradi": 0.0,
    }
    json.dump(punti, open(os.path.join(OUT, "punti_gioco.json"), "w", encoding="utf-8"), indent=1)
    print("candidati liberi:", len(cand), "nemici:", len(nemici), "graffette:", len(graffette))

    bpy.ops.object.select_all(action="DESELECT")
    for nome, ob in oggetti.items():
        ob.select_set(nome != "bordo")
    for ob in scn.objects:
        if ob.name.startswith("q_"): ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, f"{ZONA}.glb"), export_format="GLB",
                              use_selection=True, export_apply=True, export_yup=True)
    print("esportato:", os.path.join(OUT, f"{ZONA}.glb"))
