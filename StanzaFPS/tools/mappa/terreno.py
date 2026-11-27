# TERRENO VERO: la mappa si costruisce piatta (z = 0 = Piazza Mercantile) e alla fine ogni vertice si alza della quota
# del terreno in quel punto. Le quote sono poche, a campione, su una griglia ogni ~150 m (mappe/<zona>/quote_suolo.json,
# scritto da tools/mappa_quote.py coi punti della Carta Tecnica della Puglia); in mezzo il terreno è TRIANGOLATO:
# ogni quadrato della griglia è diviso in due triangoli dalla diagonale e dentro ogni triangolo la quota è un piano.
#   quota(x, y)   quota del terreno in un punto (con la correzione della Muraglia) -> per punti del gioco e telecamere
#   taglia(bm)    taglia le facce grandi e piatte sulle linee della griglia e sulle diagonali: così strade, piazze e
#                 prato seguono gli stessi triangoli e non si bucano tra loro (la chiama Unione.fine in base.py)
#   alza_tutto()  alza tutti i vertici di tutti gli oggetti (tranne il mare): muri dritti restano dritti, perché
#                 la quota dipende solo da x e y
# MURAGLIA: il muro e il piano di Via Venezia hanno le loro quote (mappa/muraglia.py), misurate dal piede verso il
# mare; sopra le mura il terreno prende la quota del PIEDE delle mura, e sulle rampe passa piano piano a quella vera.
# Bari è piatta: da -0,6 (vicino al mare: non va più giù, sennò finisce sotto il livello del mare) a ~+4 m.
import json, os
import numpy as np
import bpy, bmesh
from mathutils import Vector
from mappa.base import CART, scn

MINIMO = -0.6            # il mare è a -1,2: la terra non scende sotto questa quota
_F = os.path.join(CART, "quote_suolo.json")
ATTIVO = os.path.exists(_F)
if ATTIVO:
    _J = json.load(open(_F, encoding="utf-8"))
    P = _J["passo"]; X0 = _J["x0"]; Y0 = _J["y0"]; NX = _J["nx"]; NY = _J["ny"]
    ZG = np.maximum(np.array(_J["z"], float), MINIMO)
    # campioni SOSPETTI: un punto della Carta Tecnica preso su un gradino o un muretto fa una gobba larga 300 m
    # (es. 4,0 m tra vicini da ~2 m, a x -600 y 450). Se si stacca di più di SALTO_MAX dalla media dei 4 vicini,
    # prende la mediana dei vicini (mappa_problemi.py li segna come "quota_sospetta").
    SALTO_MAX = 1.5
    _Z0 = ZG.copy()
    for _j in range(NY):
        for _i in range(NX):
            _v = [_Z0[jj, ii] for jj, ii in ((_j - 1, _i), (_j + 1, _i), (_j, _i - 1), (_j, _i + 1)) if 0 <= jj < NY and 0 <= ii < NX]
            if abs(_Z0[_j, _i] - sum(_v) / len(_v)) > SALTO_MAX:
                ZG[_j, _i] = float(np.median(_v)); print(f"quota sospetta corretta: ({X0 + _i * P}, {Y0 + _j * P}) "
                                                          f"{_Z0[_j, _i]:.1f} -> {ZG[_j, _i]:.1f}")


def base_np(X, Y):
    """Quota triangolata (senza Muraglia) per array di punti."""
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    if not ATTIVO: return np.zeros_like(X)
    fx = (X - X0) / P; fy = (Y - Y0) / P
    i = np.clip(np.floor(fx).astype(int), 0, NX - 2); j = np.clip(np.floor(fy).astype(int), 0, NY - 2)
    u = np.clip(fx - i, 0, 1); v = np.clip(fy - j, 0, 1)
    z00 = ZG[j, i]; z10 = ZG[j, i + 1]; z01 = ZG[j + 1, i]; z11 = ZG[j + 1, i + 1]
    sotto = u >= v                                                     # triangolo sotto la diagonale (0,0)-(1,1)
    return np.where(sotto, z00 + u * (z10 - z00) + v * (z11 - z10), z00 + v * (z01 - z00) + u * (z11 - z01))


# ---------------------------------------------------------------- correzione della Muraglia (griglia fine da 2 m)
_COR = None
CELLA = 2.0


def _correzione():
    """Sopra le mura e sulle rampe: (quota al piede delle mura - quota vera) * quanto si è in alto sulla rampa."""
    global _COR
    if _COR is not None: return _COR
    _COR = False
    from mappa import muraglia
    pz = muraglia.pezzi()
    if not pz or not ATTIVO: return _COR
    cs = np.array([[q["c"].x, q["c"].y] for q in pz])
    x0, y0 = cs.min(0) - 70; x1, y1 = cs.max(0) + 70
    gx = np.arange(x0, x1 + CELLA, CELLA); gy = np.arange(y0, y1 + CELLA, CELLA)
    XX, YY = np.meshgrid(gx, gy)
    best = np.zeros(XX.shape); cor = np.zeros(XX.shape)
    for q in pz:
        c, d, fu, h = q["c"], q["d"], q["fu"], q["h"]
        if h <= 0: continue
        r = 1.3 + q["piano"] + q["rampa"] + 2.0 + q["lt"]
        ia = slice(max(0, int((c.x - r - x0) / CELLA)), int((c.x + r - x0) / CELLA) + 2)
        ja = slice(max(0, int((c.y - r - y0) / CELLA)), int((c.y + r - y0) / CELLA) + 2)
        vx = XX[ja, ia] - c.x; vy = YY[ja, ia] - c.y
        lungo = vx * d.x + vy * d.y; b = -(vx * fu.x + vy * fu.y) - 1.3
        ok = (np.abs(lungo) <= q["lt"] / 2 + 0.05) & (b >= -1.6) & (b <= q["piano"] + q["rampa"])
        if q["rampa"] > 0:
            z = np.where(b <= q["piano"], h, h * (1 - (b - q["piano"]) / (h * muraglia.RAMPA_PIAZZA)))
        else:
            z = np.full(b.shape, h)
        ok &= z > best[ja, ia]
        piede = float(base_np(c.x + fu.x * 4, c.y + fu.y * 4))       # 4 m verso il mare dal centro del muro
        vero = base_np(XX[ja, ia], YY[ja, ia])
        w = np.clip(z / h, 0, 1)
        best[ja, ia] = np.where(ok, z, best[ja, ia])
        cor[ja, ia] = np.where(ok, (piede - vero) * w, cor[ja, ia])
    _COR = (x0, y0, cor)
    return _COR


def quota_np(X, Y):
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    z = base_np(X, Y)
    c = _correzione()
    if c:
        x0, y0, cor = c
        fx = (X - x0) / CELLA; fy = (Y - y0) / CELLA
        dentro = (fx >= 0) & (fy >= 0) & (fx < cor.shape[1] - 1) & (fy < cor.shape[0] - 1)
        i = np.clip(np.floor(fx).astype(int), 0, cor.shape[1] - 2); j = np.clip(np.floor(fy).astype(int), 0, cor.shape[0] - 2)
        u = np.clip(fx - i, 0, 1); v = np.clip(fy - j, 0, 1)
        k = (cor[j, i] * (1 - u) * (1 - v) + cor[j, i + 1] * u * (1 - v) + cor[j + 1, i] * (1 - u) * v
             + cor[j + 1, i + 1] * u * v)
        z = z + np.where(dentro, k, 0.0)
    return z


def quota(x, y):
    return float(quota_np([x], [y])[0])


# ---------------------------------------------------------------- tagli e alzata
GRANDE = 12.0           # facce piatte con un lato più lungo di così vanno tagliate sulla griglia


def taglia(bm):
    if not ATTIVO: return
    bm.normal_update()          # le facce fatte con faces.new non hanno ancora la normale (era 0: niente tagli)
    F = [f for f in bm.faces if f.normal.z > 0.5 and max(e.calc_length() for e in f.edges) > GRANDE]
    if not F: return
    xs = [v.co.x for f in F for v in f.verts]; ys = [v.co.y for f in F for v in f.verts]
    piani = []
    for i in range(int((min(xs) - X0) // P), int((max(xs) - X0) // P) + 2):
        piani.append(((X0 + i * P, 0, 0), (1, 0, 0)))
    for j in range(int((min(ys) - Y0) // P), int((max(ys) - Y0) // P) + 2):
        piani.append(((0, Y0 + j * P, 0), (0, 1, 0)))
    dmin = min(xs) - max(ys); dmax = max(xs) - min(ys); k0 = X0 - Y0       # diagonali: x - y = X0 - Y0 + k P
    for k in range(int((dmin - k0) // P), int((dmax - k0) // P) + 2):
        piani.append(((k0 + k * P, 0, 0), (1 / 2 ** 0.5, -1 / 2 ** 0.5, 0)))
    for co, no in piani:
        co = Vector(co); no = Vector(no)
        F = [f for f in F if f.is_valid]
        tagliate = []
        for f in F:
            s = [(v.co - co).dot(no) for v in f.verts]
            if min(s) < -1e-4 and max(s) > 1e-4: tagliate.append(f)
        if not tagliate: continue
        geom = list({e for f in tagliate for e in f.edges}) + list({v for f in tagliate for v in f.verts}) + tagliate
        r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no, dist=1e-4)
        F += [g for g in r["geom"] if isinstance(g, bmesh.types.BMFace) and g not in F]


def alza_tutto():
    if not ATTIVO: return 0
    n = 0
    for ob in scn.objects:
        if ob.type != "MESH" or ob.name == "mare": continue
        me = ob.data; nv = len(me.vertices)
        if not nv: continue
        co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        mw = np.array(ob.matrix_world)
        wx = co[:, 0] * mw[0, 0] + co[:, 1] * mw[0, 1] + co[:, 2] * mw[0, 2] + mw[0, 3]
        wy = co[:, 0] * mw[1, 0] + co[:, 1] * mw[1, 1] + co[:, 2] * mw[1, 2] + mw[1, 3]
        co[:, 2] += quota_np(wx, wy).astype(np.float32)
        me.vertices.foreach_set("co", co.ravel()); me.update(); n += nv
    return n
