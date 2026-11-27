# PEZZI COMUNI delle chiese romaniche e dei monumenti di Bari Vecchia (San Nicola, San Sabino, Castello...).
# Non è un palazzo speciale (non sta in SPECIALI): lo importano gli altri moduli.
#   capanna()   tetto a due falde coi timpani        falda()      tetto a una falda (navate laterali)
#   blocco()    parallelepipedo orientato              archetti()   fregio di archetti pensili sotto la gronda
#   rosone()    rosone con la raggiera                 portale()    portale ad arco coi stipiti a gradini
#   bifora()    finestra a due luci ad arco            arcate()     arcate cieche (lesene + archi) su un muro
#   torre()     torre quadrata a piani con bifore      cilindro()   tamburo a N lati
from mappa.base import *


def ax_nx(ax):
    ax = Vector(ax).normalized()
    return ax, Vector((-ax.y, ax.x))


def blocco(u, c, ax, L, W, z0, z1):
    """Parallelepipedo L (lungo ax) x W, da z0 a z1, centrato in c."""
    ax, nx = ax_nx(ax)
    c = Vector(c)
    p = [tuple(c + ax * s * L / 2 + nx * t * W / 2) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    U[u].prisma(p, z0, z1)


def capanna(u_tetto, u_muro, c, ax, L, W, z, alto, gronda=0.5):
    """Tetto a due falde col colmo lungo ax (L lungo, W largo) sopra z, e i due timpani di muro."""
    ax, nx = ax_nx(ax); c = Vector(c)
    P = lambda s, t, zz: tuple(c + ax * s + nx * t) + (zz,)
    Lg, Wg = L / 2 + gronda, W / 2 + gronda
    A, B, C, D = P(-Lg, -Wg, z - gronda * 0.4), P(Lg, -Wg, z - gronda * 0.4), P(Lg, Wg, z - gronda * 0.4), P(-Lg, Wg, z - gronda * 0.4)
    E1, E2 = P(-Lg, 0, z + alto), P(Lg, 0, z + alto)
    bm = U[u_tetto].bm
    for f in ([A, B, E2, E1], [C, D, E1, E2]):
        try: bm.faces.new([bm.verts.new(v) for v in f])
        except ValueError: pass
    bm = U[u_muro].bm                                   # timpani (triangoli di muro)
    for s in (-1, 1):
        f = [P(s * L / 2, -W / 2, z), P(s * L / 2, W / 2, z), P(s * L / 2, 0, z + alto - 0.2)]
        if s < 0: f = f[::-1]
        try: bm.faces.new([bm.verts.new(v) for v in f])
        except ValueError: pass


def falda(u_tetto, c, ax, L, W, z_basso, z_alto, gronda=0.4):
    """Tetto a una falda: sale lungo nx da z_basso (lato -W/2) a z_alto (lato +W/2)."""
    ax, nx = ax_nx(ax); c = Vector(c)
    P = lambda s, t, zz: tuple(c + ax * s + nx * t) + (zz,)
    f = [P(-L / 2 - gronda, -W / 2 - gronda, z_basso), P(L / 2 + gronda, -W / 2 - gronda, z_basso),
         P(L / 2 + gronda, W / 2, z_alto), P(-L / 2 - gronda, W / 2, z_alto)]
    bm = U[u_tetto].bm
    try: bm.faces.new([bm.verts.new(v) for v in f])
    except ValueError: pass


def archetti(u, a, d, fu, L, z, r=0.35, sporg=0.12):
    """Fregio di archetti pensili lungo il muro (da a, direzione d, fuori fu) all'altezza z."""
    rot = math.atan2(d.y, d.x)
    a = Vector(a); passo = 2 * r + 0.15
    q = a + d * (L / 2) + fu * sporg
    U[u].pezzo((q.x, q.y, z + r + 0.12), (L, 0.24, 0.24), rot)           # cornice sopra gli archetti
    t = r + 0.1
    while t < L - r:
        for j in range(4):
            an = (j + 0.5) * math.pi / 4
            q = a + d * (t + r * math.cos(an)) + fu * sporg
            U[u].pezzo((q.x, q.y, z + r * math.sin(an)), (r * 0.85, 0.16, 0.14), rot)
        t += passo


def rosone(u, u_vetro, c, d, fu, z, r):
    """Rosone: disco di vetro scuro, anello di pietra, raggi e occhio centrale."""
    rot = math.atan2(d.y, d.x); c = Vector(c)
    n = 24
    bm = U[u_vetro].bm                                  # disco di vetro (poligono verticale sul muro)
    cv = c + fu * 0.04
    f = [tuple(cv + d * (r * math.cos(k * math.tau / n))) + (z + r * math.sin(k * math.tau / n),) for k in range(n)]
    try: bm.faces.new([bm.verts.new(v) for v in f])
    except ValueError: pass
    for k in range(28):                                 # anello di conci
        an = k * math.tau / 28
        q = c + d * (r * math.cos(an)) + fu * 0.15
        U[u].pezzo((q.x, q.y, z + r * math.sin(an)), (r * 0.26, 0.3, r * 0.26), rot)
    for k in range(12):                                 # raggi (colonnine)
        an = k * math.tau / 12
        for j in (0.35, 0.6, 0.85):
            q = c + d * (r * j * math.cos(an)) + fu * 0.1
            U[u].pezzo((q.x, q.y, z + r * j * math.sin(an)), (0.14, 0.12, 0.14), rot)
    q = c + fu * 0.12
    U[u].pezzo((q.x, q.y, z), (r * 0.3, 0.14, r * 0.3), rot)


def _arco(u, c0, d, fu, rot, z, r, spess=0.3, prof=0.2, sporg=0.1, n=8):
    for j in range(n + 1):
        an = j * math.pi / n
        q = c0 + d * (r * math.cos(an)) + fu * sporg
        U[u].pezzo((q.x, q.y, z + r * math.sin(an)), (spess, prof, spess), rot, 0)


def portale(u, c0, d, fu, w, h, gradini=3, porta="portone"):
    """Portale romanico: porta di legno, stipiti a gradini e archivolti concentrici, lunetta."""
    rot = math.atan2(d.y, d.x); c0 = Vector(c0)
    q = c0 + fu * 0.05
    U[porta].pezzo((q.x, q.y, h / 2), (w, 0.08, h), rot)
    r = w / 2
    for g in range(gradini):
        rr = r + 0.35 + g * 0.35
        for s in (-1, 1):
            q = c0 + d * (s * rr) + fu * (0.25 - g * 0.06)
            U[u].pezzo((q.x, q.y, h / 2), (0.35, 0.5, h), rot)
        _arco(u, c0, d, fu, rot, h, rr, 0.38, 0.5, 0.25 - g * 0.06, 10)
    q = c0 + fu * 0.1                                   # lunetta
    U[u].pezzo((q.x, q.y, h + r * 0.45), (w, 0.1, r * 0.9), rot)


def bifora(u, u_vetro, c0, d, fu, z, alto, larg=1.6):
    """Bifora: due luci ad arco con la colonnina in mezzo e la cornice."""
    rot = math.atan2(d.y, d.x); c0 = Vector(c0)
    for s in (-1, 1):
        cl = c0 + d * (s * larg / 4)
        q = cl + fu * 0.03
        U[u_vetro].pezzo((q.x, q.y, z + alto / 2), (larg / 2 - 0.15, 0.06, alto), rot)
        _arco(u, cl, d, fu, rot, z + alto, larg / 4 - 0.05, 0.16, 0.2, 0.08, 5)
    q = c0 + fu * 0.1
    U[u].pezzo((q.x, q.y, z + alto / 2), (0.16, 0.16, alto), rot)
    U[u].pezzo((q.x, q.y, z - 0.08), (larg + 0.3, 0.3, 0.16), rot)
    _arco(u, c0, d, fu, rot, z + alto, larg / 2 + 0.1, 0.2, 0.22, 0.1, 8)


def arcate(u, a, d, fu, L, z0, z_imposta, passo=5.0, sporg=0.35):
    """Arcate cieche: lesene sporgenti e archi a tutto sesto su un muro (fianchi delle chiese)."""
    rot = math.atan2(d.y, d.x); a = Vector(a)
    n = max(1, int(L // passo)); pa = L / n
    for k in range(n + 1):
        q = a + d * (pa * k) + fu * (sporg / 2)
        U[u].pezzo((q.x, q.y, (z0 + z_imposta) / 2), (0.7, sporg, z_imposta - z0), rot)
    for k in range(n):
        c0 = a + d * (pa * (k + 0.5))
        _arco(u, c0, d, fu, rot, z_imposta, pa / 2 - 0.35, 0.5, sporg, sporg / 2, 10)


def torre(u, u_corn, u_vetro, c, ax, lato, z0, z1, piani_bifore=(), tetto=None, u_tetto=None):
    """Torre quadrata: cornici marcapiano, bifore ai piani indicati (quote), tetto a punta o piatto merlato."""
    ax, nx = ax_nx(ax); c = Vector(c)
    blocco(u, c, ax, lato, lato, z0, z1)
    for k in range(4):
        d = ax if k % 2 == 0 else nx
        d = d if k < 2 else -d
        fu = Vector((d.y, -d.x))
        q = c + fu * (lato / 2)
        for zb in piani_bifore:
            bifora(u_corn, u_vetro, q, d, fu, zb, 2.4, min(2.4, lato * 0.45))
        a = c + fu * (lato / 2) - d * (lato / 2)
        archetti(u_corn, a, d, fu, lato, z1 - 1.0, 0.3, 0.1)
    for zb in list(piani_bifore) + [z1]:
        blocco(u_corn, c, ax, lato + 0.35, lato + 0.35, zb - 0.6, zb - 0.35)
    if tetto == "punta" and u_tetto:
        from mappa.speciali.kursaal_santalucia import _piramide
        _piramide(u_tetto, c, ax, lato + 0.4, lato + 0.4, z1, lato * 0.7)
    elif tetto == "merli":
        for k in range(4):
            d = ax if k % 2 == 0 else nx
            d = d if k < 2 else -d
            fu = Vector((d.y, -d.x))
            t = -lato / 2 + 0.4
            while t < lato / 2:
                q = c + fu * (lato / 2 - 0.3) + d * t
                U[u].pezzo((q.x, q.y, z1 + 0.6), (0.7, 0.6, 1.2), math.atan2(d.y, d.x))
                t += 1.4


def cilindro(u, c, r, z0, z1, n=16):
    c = Vector(c)
    U[u].prisma([(c.x + r * math.cos(k * math.tau / n), c.y + r * math.sin(k * math.tau / n)) for k in range(n)], z0, z1)


def unione_pietra(nome, col, tex="intonaco"):
    """Unione di pietra con la texture (intonaco = pietra grigio-bianca di Bari Vecchia, tufo = beige).
    Il nome deve cominciare con 'facciata': solido nel gioco."""
    if nome not in U:
        U[nome] = Unione(nome, col)
        con_texture(U[nome], tex, 3.0, True)
    return nome


def pianta_nome(nome):
    q = next((q for q in EDIFICI if q.get("nome") == nome), None)
    if not q: return []
    p = [tuple(v) for v in q["p"]]
    return p if area(p) > 0 else p[::-1]


def muri(p):
    for i in range(len(p)):
        a, b = Vector(p[i]), Vector(p[(i + 1) % len(p)])
        d = b - a; L = d.length
        if L < 0.5: continue
        d.normalize()
        yield a, d, Vector((d.y, -d.x)), L
