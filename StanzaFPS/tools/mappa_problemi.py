# PROBLEMI 3D DELLA MAPPA REALE: misura sul .blend già costruito (quello da cui si esporta il .glb, terreno compreso)
# i difetti che si vedono o si sentono giocando, e li scrive in mappe/<zona>/problemi/problemi.json.
#   affogato   il suolo fuori dal muro è PIÙ ALTO del piede del palazzo (porte e vetrine sotto la strada)
#   sospeso    il piede del palazzo è più alto del suolo (si vede la fessura sotto il muro)
#   gradino    salto tra due pezzi di suolo vicini (strada, marciapiede, piazza, verde) più alto di quanto si sale
#   buco       a terra, fuori dai palazzi, ma sotto non c'è niente (si cade nel vuoto)
#   pendenza   triangolo del terreno (quote_suolo.json) troppo ripido per Bari, che è piatta (quota sbagliata)
# Poi tools/mappa_problemi_disegna.py fa la mappa coi pallini e i punti peggiori numerati.
# Uso (da StanzaFPS/):
#   "$B" -b --factory-startup --python tools/mappa_problemi.py -- --zona=largo_adua
import os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mappa.base import *                         # prima di aprire il .blend: base azzera la scena
from mappa import terreno
import numpy as np
from mathutils.bvhtree import BVHTree

SOGLIA_AFFOGATO = 0.25     # m: suolo sopra il piede del muro
SOGLIA_SOSPESO = 0.10      # m: fessura sotto il muro
SALITA = 0.6               # m: il giocatore sale da solo gradini fino a 0,6 m (CLAUDE.md)
PASSO_GRIGLIA = 1.0        # m: griglia del suolo
PENDENZA_MAX = 0.03        # 3 %: le strade di Bari non sono più ripide
SUOLO = ("terreno", "strada", "ciclabile", "marciapiede", "piazza", "verde", "giochi", "parcheggio")
MURI = ("facciata", "mattoni_fondo")

bpy.ops.wm.open_mainfile(filepath=os.path.join(CART, f"{ZONA}.blend"))
OUT = os.path.join(CART, "problemi"); os.makedirs(OUT, exist_ok=True)


def albero(prefissi):
    vs, fs = [], []
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not ob.name.startswith(prefissi): continue
        mw = ob.matrix_world; n = len(vs)
        vs += [mw @ v.co for v in ob.data.vertices]
        fs += [[n + i for i in p.vertices] for p in ob.data.polygons]
    print("  ", prefissi[0], "...:", len(fs), "facce")
    return BVHTree.FromPolygons(vs, fs, epsilon=0.0)


print("alberi di ricerca...")
T_SUOLO = albero(SUOLO)
T_MURI = albero(MURI)
GIU = Vector((0, 0, -1))


def suolo(x, y):
    """Quota del suolo camminabile più alto in (x, y), solo facce orizzontali; None se sotto non c'è niente."""
    z0 = 300.0
    for _ in range(6):
        h = T_SUOLO.ray_cast(Vector((x, y, z0)), GIU, 600)
        if h[0] is None: return None
        if abs(h[1].z) > 0.6: return h[0].z        # anche facce girate in giù
        z0 = h[0].z - 0.01                                # muretto o faccia di lato: guarda più sotto
    return None


def c_muro(o, dentro_v, z):
    return T_MURI.ray_cast(Vector((o.x, o.y, z)), dentro_v, 1.3)[0] is not None


problemi = []


def segna(tipo, x, y, val, **kw):
    problemi.append(dict(tipo=tipo, x=round(x, 1), y=round(y, 1), val=round(val, 2), **kw))


# ---------------------------------------------------------------- 1. piede dei palazzi contro il suolo
xs = [v[0] for v in BORDO]; ys = [v[1] for v in BORDO]
print("piede dei palazzi...")
_fp = os.path.join(OUT, "piedi.json")
PIEDI = {int(k): v for k, v in json.load(open(_fp)).items()} if os.path.exists(_fp) else {}
n_camp = 0
for qi, q in enumerate(EDIFICI):
    p = q["p"]
    if not any(dettagli(v) for v in p): continue
    if area(p) < 0: p = p[::-1]                         # antiorario: il fuori di d è (d.y, -d.x)
    nome = q.get("nome") or ""
    for i in range(len(p)):
        a, b = Vector(p[i - 1]), Vector(p[i]); d = b - a; L = d.length
        if L < 1.5: continue
        d.normalize(); fu = Vector((d.y, -d.x))
        k = 1.0
        while k < L - 0.9:
            c = a + d * k; o = c + fu * 0.6; k += 2.0
            if in_edificio(tuple(o)) or not a_terra(tuple(o)): continue
            g = suolo(o.x, o.y)
            if g is None: continue
            dv = Vector((-fu.x, -fu.y, 0))
            if not c_muro(o, dv, g + 3.0): continue        # lì il muro non c'è (portico, varco, speciale)
            lo, hi = g - 8.0, g + 3.0
            if c_muro(o, dv, lo): piede = lo
            else:
                for _ in range(11):
                    m = (lo + hi) / 2
                    if c_muro(o, dv, m): hi = m
                    else: lo = m
                piede = hi
            n_camp += 1
            if qi in PIEDI:                                # piano terra noto (palazzi.piede_piatto): il muro sotto è fondazione
                if g - PIEDI[qi] > SOGLIA_AFFOGATO: segna("affogato", c.x, c.y, g - PIEDI[qi], palazzo=qi, nome=nome)
                elif piede - g > SOGLIA_SOSPESO: segna("sospeso", c.x, c.y, piede - g, palazzo=qi, nome=nome)
                continue
            dz = g - piede
            if dz > SOGLIA_AFFOGATO: segna("affogato", c.x, c.y, dz, palazzo=qi, nome=nome)
            elif dz < -SOGLIA_SOSPESO: segna("sospeso", c.x, c.y, -dz, palazzo=qi, nome=nome)
print("   campioni sul piede:", n_camp)

# ---------------------------------------------------------------- 2. suolo: gradini e buchi
print("suolo a griglia...")
gx = np.arange(min(xs), max(xs) + PASSO_GRIGLIA, PASSO_GRIGLIA)
gy = np.arange(min(ys), max(ys) + PASSO_GRIGLIA, PASSO_GRIGLIA)
H = np.full((len(gy), len(gx)), np.nan); OK = np.zeros(H.shape, bool)
def maschera(poly):
    """Punti della griglia dentro il poligono (pari-dispari, numpy, solo nel riquadro del poligono)."""
    m = np.zeros(H.shape, bool)
    px = np.array([v[0] for v in poly]); py = np.array([v[1] for v in poly])
    i0 = max(0, int((px.min() - gx[0]) // PASSO_GRIGLIA)); i1 = min(len(gx), int((px.max() - gx[0]) // PASSO_GRIGLIA) + 2)
    j0 = max(0, int((py.min() - gy[0]) // PASSO_GRIGLIA)); j1 = min(len(gy), int((py.max() - gy[0]) // PASSO_GRIGLIA) + 2)
    if i1 <= i0 or j1 <= j0: return m
    X, Y = np.meshgrid(gx[i0:i1], gy[j0:j1]); ins = np.zeros(X.shape, bool)
    for k in range(len(poly)):
        x1, y1 = poly[k - 1]; x2, y2 = poly[k]
        if y1 == y2: continue
        ins ^= ((y1 > Y) != (y2 > Y)) & (X < (x2 - x1) * (Y - y1) / (y2 - y1) + x1)
    m[j0:j1, i0:i1] = ins
    return m


m_t = np.zeros(H.shape, bool); m_e = np.zeros(H.shape, bool)
for t in TERRA: m_t ^= maschera(t)
for q in EDIFICI: m_e |= maschera(q["p"])
for sp in SPECIALI_POLI: m_e |= maschera(sp)
OK = maschera(BORDO) & m_t & ~m_e
print("   punti da controllare:", int(OK.sum()))
for j, y in enumerate(gy):
    for i, x in enumerate(gx):
        if OK[j, i]:
            g = suolo(float(x), float(y)); H[j, i] = np.nan if g is None else g
for j, i in zip(*np.nonzero(OK & np.isnan(H))):
    segna("buco", float(gx[i]), float(gy[j]), 1.0)
for dj, di in ((0, 1), (1, 0)):
    a = H[:H.shape[0] - dj, :H.shape[1] - di]; b = H[dj:, di:]
    ok = OK[:H.shape[0] - dj, :H.shape[1] - di] & OK[dj:, di:]
    salto = np.abs(a - b)
    for j, i in zip(*np.nonzero(ok & (salto > SALITA))):
        segna("gradino", float(gx[i] + di * PASSO_GRIGLIA / 2), float(gy[j] + dj * PASSO_GRIGLIA / 2), float(salto[j, i]))
np.save(os.path.join(OUT, "suolo.npy"), np.nan_to_num(H, nan=-99.0))
json.dump({"x0": float(gx[0]), "y0": float(gy[0]), "passo": PASSO_GRIGLIA}, open(os.path.join(OUT, "suolo.json"), "w"))

# ---------------------------------------------------------------- 3. pendenze del terreno (quote a campione)
if terreno.ATTIVO:
    Zg = terreno.ZG; P_ = terreno.P
    for j in range(terreno.NY - 1):
        for i in range(terreno.NX - 1):
            z00, z10, z01, z11 = Zg[j, i], Zg[j, i + 1], Zg[j + 1, i], Zg[j + 1, i + 1]
            for tri, cx, cy in (((z00, z10, z11), 0.67, 0.33), ((z00, z01, z11), 0.33, 0.67)):
                if tri == (z00, z10, z11): gxv = (z10 - z00) / P_; gyv = (z11 - z10) / P_
                else: gxv = (z11 - z01) / P_; gyv = (z01 - z00) / P_
                s = math.hypot(gxv, gyv)
                if s > PENDENZA_MAX:
                    segna("pendenza", terreno.X0 + (i + cx) * P_, terreno.Y0 + (j + cy) * P_, s * 100)
    # campioni che sembrano sbagliati: molto diversi dalla media dei 4 vicini
    for j in range(terreno.NY):
        for i in range(terreno.NX):
            v = [Zg[jj, ii] for jj, ii in ((j - 1, i), (j + 1, i), (j, i - 1), (j, i + 1))
                 if 0 <= jj < terreno.NY and 0 <= ii < terreno.NX]
            dz = Zg[j, i] - sum(v) / len(v)
            if abs(dz) > 1.5: segna("quota_sospetta", terreno.X0 + i * P_, terreno.Y0 + j * P_, dz, i=i, j=j)

conta = {}
for q in problemi: conta[q["tipo"]] = conta.get(q["tipo"], 0) + 1
print("PROBLEMI:", conta)
json.dump(problemi, open(os.path.join(OUT, "problemi.json"), "w", encoding="utf-8"), indent=0)
print("scritto:", os.path.join(OUT, "problemi.json"))
