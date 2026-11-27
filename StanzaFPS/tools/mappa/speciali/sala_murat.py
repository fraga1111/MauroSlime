# PALAZZO SPECIALE: SALA MURAT (ex Mercato del Pesce, Piazza del Ferrarese; mappe/dettagli/2 foto 2).
# Due piani, muri color mattone rosso con lesene, cornici e contorni di pietra chiara; al piano terra portali
# ad arco, al primo piano finestre col timpano; cornicione in cima. Stesse finestre del Teatro Margherita.
# Sul tetto il lungo LUCERNARIO di vetro a due falde col lanternino in mezzo e il cornicione su mensole
# (Google Earth 3D, /dettagli P119). Pianta da OSM; PALAZZI_RITOCCHI la toglie a palazzi.py. Niente numeri casuali.
from mappa.base import *
from mappa.speciali.teatro_margherita import _finestre

NOME = "ex Mercato del Pesce"
ALTO = 14.0
MATTONE = (0.42, 0.12, 0.07)          # rosso mattone (la luce del render schiarisce molto)
PIETRA = (0.90, 0.85, 0.74)


def _pianta_osm():
    return [tuple(v) for v in next(q for q in EDIFICI if q.get("nome") == NOME)["p"]]


def pianta():
    return _pianta_osm()


def costruisci():
    U["facciata_murat"] = Unione("facciata_murat", MATTONE)
    U["cornice_murat"] = Unione("cornice_murat", PIETRA)
    p = _pianta_osm()
    U["facciata_murat"].prisma(p, 0.0, ALTO, tetto=U["tetto"])
    _finestre(p, ALTO, 0, cor="cornice_murat", piano_terra=6.2, passo_min=5.0)
    # bugnato chiaro sugli spigoli: conci alternati lunghi e corti (foto dettagli/2: 2)
    for i in range(len(p)):
        v = Vector(p[i]); a = Vector(p[i - 1]); b = Vector(p[(i + 1) % len(p)])
        if (v - a).length < 3 or (b - v).length < 3: continue
        da = (a - v).normalized(); db = (b - v).normalized()
        z = 0.6; k = 0
        while z < ALTO - 0.8:
            lung = 1.1 if k % 2 == 0 else 0.6
            for dd in (da, db):
                c = v + dd * (lung / 2)
                U["cornice_murat"].pezzo((c.x, c.y, z + 0.27), (lung, 0.12 + 0.25, 0.5), math.atan2(dd.y, dd.x))
            z += 0.6; k += 1
    # portoni di legno scuro negli archi del piano terra
    for i in range(len(p)):
        a, b = Vector(p[i]), Vector(p[(i + 1) % len(p)])
        d = b - a; L = d.length
        if L < 5: continue
        d.normalize(); fu = Vector((d.y, -d.x))
        n = int(L // 5.0); passo = L / n
        for j in range(n):
            if j % 2: continue
            c = a + d * (passo * (j + 0.5)) + fu * 0.08
            U["portone"].pezzo((c.x, c.y, 0.9 + 1.4), (1.6, 0.06, 2.8), math.atan2(d.y, d.x))

    # cornicione su mensole e zoccolo di pietra (Google Earth 3D)
    for i in range(len(p)):
        a, b = Vector(p[i]), Vector(p[(i + 1) % len(p)])
        d = b - a; L = d.length
        if L < 2: continue
        d.normalize(); fu = Vector((d.y, -d.x)); rot = math.atan2(d.y, d.x)
        t = 0.4
        while t < L - 0.3:
            c = a + d * t + fu * 0.3
            U["cornice_murat"].pezzo((c.x, c.y, ALTO - 1.0), (0.22, 0.45, 0.4), rot)
            t += 0.8
        c = a + d * (L / 2) + fu * 0.12
        U["cornice_murat"].pezzo((c.x, c.y, ALTO + 0.35), (L, 0.3, 0.7), rot)          # parapetto in cima
    # lucernario di vetro lungo l'asse del palazzo, con le costole di ferro e il lanternino in mezzo
    U["vetro_lucernario"] = U.get("vetro_lucernario") or Unione("vetro_lucernario", (0.55, 0.66, 0.70), rough=0.1)
    c = Vector((sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p)))
    ax = Vector((-0.085, 0.996))
    _falde(c, ax, 40.0, 7.0, ALTO + 0.3, 2.2)
    nx = Vector((-ax.y, ax.x)); ra = math.atan2(ax.y, ax.x)
    for t_, zz in ((0.0, ALTO + 2.5), (3.5, ALTO + 0.35), (-3.5, ALTO + 0.35)):   # colmo e gronde di ferro
        q = c + nx * t_
        U["ferro"].pezzo((q.x, q.y, zz), (40.2, 0.12, 0.12), ra)
    U["cornice_murat"].cubo((c.x, c.y, ALTO + 0.3), (6.0, 9.0, 2.6), math.atan2(ax.x, -ax.y))
    _falde(c, ax, 9.6, 6.6, ALTO + 2.9, 1.6)


def _falde(c, ax, L, W, z, alto):
    """Tetto di vetro a due falde (colmo lungo ax) su un rettangolo L x W centrato in c."""
    nx = Vector((-ax.y, ax.x))
    P = lambda s, t, zz: tuple(c + ax * s + nx * t) + (zz,)
    A, B, C, D = P(-L / 2, -W / 2, z), P(L / 2, -W / 2, z), P(L / 2, W / 2, z), P(-L / 2, W / 2, z)
    E1, E2 = P(-L / 2, 0, z + alto), P(L / 2, 0, z + alto)
    bm = U["vetro_lucernario"].bm
    for f in ([A, B, E2, E1], [C, D, E1, E2], [B, C, E2], [D, A, E1]):
        try: bm.faces.new([bm.verts.new(v) for v in f])
        except ValueError: pass
