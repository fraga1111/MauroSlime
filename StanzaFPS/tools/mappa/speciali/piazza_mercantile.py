# PALAZZO SPECIALE: PIAZZA MERCANTILE (Bari Vecchia; Google Earth 3D, /dettagli Bari Vecchia).
# Il PALAZZO DEL SEDILE: due piani color ocra chiaro, portoni ad arco al piano terra, finestre col timpano e
# balconcini al primo piano, cornicione; in mezzo alla testata verso la piazza la TORRE DELL'OROLOGIO coi quadranti
# sui quattro lati, la cella delle campane ad archi e la cupoletta. Davanti la COLONNA INFAME (colonna di marmo
# sui gradini col leone). Pianta da OSM. I DEHORS dei ristoranti (tende beige) hanno un loro generatore.
# Nella parte ovest la FONTANA (vasca tonda di pietra bianca con la coppa in mezzo, cerchio di chianche intorno e
# panchina di pietra ad arco verso nord-est: Google Earth 3D, viste 132 e 136).
from mappa.base import *
from mappa.speciali.romanico import blocco, archetti, unione_pietra, pianta_nome, ax_nx, muri, cilindro

NOME = "Palazzo del Sedile"
OCRA = (0.80, 0.68, 0.48)
H = 11.0
COLONNA = (-341.0, 516.0)
FONTANA = (-392.0, 519.0)    # anche in OSTACOLI_EXTRA di mauro cars/tools/pista_percorso.py


def pianta():
    return pianta_nome(NOME)


def costruisci():
    p = pianta()
    if not p: return
    u = unione_pietra("facciata_sedile", OCRA, "tufo")
    U["cornice_sedile"] = Unione("cornice_sedile", (0.92, 0.88, 0.78))
    U["marmo"] = Unione("pietra_marmo", (0.90, 0.89, 0.86), rough=0.4)   # "pietra": solida nel gioco
    U["quadrante"] = Unione("quadrante", (0.95, 0.94, 0.90), emis=0.15)
    cor = "cornice_sedile"
    U[u].prisma(p, 0.0, H, tetto=U["tetto"])
    for a, d, fu, L in muri(p):
        rot = math.atan2(d.y, d.x); mid = a + d * (L / 2)
        for z, hh, sp in ((H - 0.7, 0.7, 0.45), (4.6, 0.35, 0.2), (0.0, 0.7, 0.15)):
            q = mid + fu * (sp / 2)
            U[cor].pezzo((q.x, q.y, z + hh / 2), (L + sp, sp, hh), rot)
        q = mid - fu * 0.1
        U[cor].pezzo((q.x, q.y, H + 0.5), (L, 0.3, 1.0), rot)                     # balaustra in cima
        if L < 3.0: continue
        n = max(1, int(L // 3.3)); pa = L / n
        for k in range(n + 1):                                                   # lesene
            q = a + d * (pa * k) + fu * 0.1
            U[cor].pezzo((q.x, q.y, H / 2), (0.45, 0.2, H - 0.6), rot)
        for k in range(n):
            c0 = a + d * (pa * (k + 0.5))
            q = c0 + fu * 0.05                                                   # portone ad arco
            U["portone"].pezzo((q.x, q.y, 1.6), (1.5, 0.06, 3.2), rot)
            for j in range(7):
                an = j * math.pi / 6
                qq = c0 + d * (0.85 * math.cos(an)) + fu * 0.1
                U[cor].pezzo((qq.x, qq.y, 3.2 + 0.75 * math.sin(an)), (0.35, 0.2, 0.3), rot)
            q = c0 + fu * 0.05                                                   # finestra del primo piano
            U["finestra"].pezzo((q.x, q.y, 7.2), (1.2, 0.06, 2.3), rot)
            q = c0 + fu * 0.12
            U[cor].pezzo((q.x, q.y, 8.55), (1.8, 0.25, 0.3), rot)               # timpano
            U[cor].pezzo((q.x, q.y, 8.8), (1.1, 0.22, 0.25), rot)
            q = c0 + fu * 0.4
            U[cor].pezzo((q.x, q.y, 5.95), (1.9, 0.8, 0.15), rot)               # balconcino
            q = c0 + fu * 0.78
            U["ferro"].pezzo((q.x, q.y, 6.45), (1.9, 0.05, 0.9), rot)
    # torre dell'orologio sulla testata verso la piazza (nord-nord-est)
    i = max(range(len(p)), key=lambda k: (Vector(p[k]) - Vector(p[k - 1])).length)
    ax = (Vector(p[i]) - Vector(p[i - 1])).normalized()
    if ax.y < 0: ax = -ax
    ax, nx = ax_nx(ax)
    c = Vector((sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p)))
    us = [(Vector(v) - c).dot(ax) for v in p]
    tc = c + ax * (max(us) - 3.0)
    lt = 4.6
    blocco(u, tc, ax, lt, lt, H, H + 9.0)
    blocco(cor, tc, ax, lt + 0.4, lt + 0.4, H + 9.0, H + 9.4)
    blocco(cor, tc, ax, lt + 0.3, lt + 0.3, H + 4.0, H + 4.3)
    for k in range(4):
        dd = [ax, nx, -ax, -nx][k]; fu = Vector((dd.y, -dd.x))
        q = tc + fu * (lt / 2 + 0.05)
        cv = Vector(q)
        bm = U["quadrante"].bm                                                   # quadrante (disco)
        f = [tuple(cv + dd * (1.1 * math.cos(j * math.tau / 20))) + (H + 6.6 + 1.1 * math.sin(j * math.tau / 20),)
             for j in range(20)]
        try: bm.faces.new([bm.verts.new(v) for v in f])
        except ValueError: pass
        q2 = q + fu * 0.05
        U["ferro"].pezzo((q2.x, q2.y, H + 6.9), (0.08, 0.04, 0.6), math.atan2(dd.y, dd.x))       # lancette
        U["ferro"].pezzo((q2.x + dd.x * 0.2, q2.y + dd.y * 0.2, H + 6.6), (0.45, 0.04, 0.07), math.atan2(dd.y, dd.x))
        for j in range(13):
            an = j * math.tau / 12
            q3 = q + dd * (1.22 * math.cos(an)) + fu * 0.05
            U[cor].pezzo((q3.x, q3.y, H + 6.6 + 1.22 * math.sin(an)), (0.25, 0.1, 0.25), math.atan2(dd.y, dd.x))
    # cella delle campane: quattro pilastri, archi, cupoletta
    for su in (-1, 1):
        for sv in (-1, 1):
            q = tc + ax * (su * (lt / 2 - 0.4)) + nx * (sv * (lt / 2 - 0.4))
            U[u].cubo((q.x, q.y, H + 9.4), (0.8, 0.8, 2.6))
    blocco(cor, tc, ax, lt + 0.4, lt + 0.4, H + 12.0, H + 12.5)
    U["cupola_teatro" if "cupola_teatro" in U else "tetto"].palla((tc.x, tc.y, H + 12.5), lt * 0.4, sq=1.2, sub=2)
    U["ferro"].cubo((tc.x, tc.y, H + 12.5 + lt * 0.4 * 1.2), (0.08, 0.08, 1.4))
    U["ferro"].palla((tc.x, tc.y, H + 10.6), 0.6, sq=1.1)                       # campana
    # colonna infame: gradini, colonna di marmo, capitello, leone sulla base
    x, y = COLONNA
    for j, (lato, z0) in enumerate(((3.0, 0.0), (2.3, 0.3), (1.6, 0.6))):
        U["marmo"].cubo((x, y, z0), (lato, lato, 0.3))
    cilindro("marmo", (x, y), 0.32, 0.9, 4.6, 12)
    U["marmo"].cubo((x, y, 4.6), (0.9, 0.9, 0.35))
    U["marmo"].palla((x, y, 5.15), 0.3, sq=1.2)
    U["marmo"].cubo((x + 0.5, y, 0.9), (0.9, 0.45, 0.5))                       # leone accucciato
    U["marmo"].palla((x + 0.95, y, 1.55), 0.24, sq=1.0)
    OSTACOLI.append((x, y, 1.8))
    _dehors()
    _fontana()


def _dehors():
    """Dehors dei ristoranti (Google Earth 3D, vista 98): tende beige quadrate sui pali lungo i lati della piazza,
    fioriere di legno ai lati, tavolini con le sedie. Un suo generatore (rd)."""
    q = next((q for q in D["poligoni"] if q.get("nome") == "Piazza Mercantile"), None)
    if not q: return
    from mappa.muraglia import z_suolo                                 # dove la piazza sale verso le mura: niente dehors
    rd = random.Random(3131)
    p = [tuple(v) for v in q["p"]]
    if area(p) < 0: p = p[::-1]
    if "telo_dehors" not in U: U["telo_dehors"] = Unione("telo_dehors", (0.80, 0.72, 0.56), rough=0.9)
    if "telo_dehors_grigio" not in U: U["telo_dehors_grigio"] = Unione("telo_dehors_grigio", (0.30, 0.29, 0.27), rough=0.9)
    if "vetro_dehors" not in U: U["vetro_dehors"] = Unione("vetro_dehors", (0.30, 0.34, 0.34), rough=0.15)
    if "legno_fioriere" not in U: U["legno_fioriere"] = Unione("legno_fioriere", (0.36, 0.25, 0.16))
    fatti = []; n = 0
    for i in range(len(p)):
        a, b = Vector(p[i - 1]), Vector(p[i])
        dv = b - a; L = dv.length
        if L < 5: continue
        d = dv.normalized(); dentro_n = Vector((-d.y, d.x))          # antiorario: l'interno è a sinistra
        s = 2.5
        while s < L - 2.5:
            c = a + d * s + dentro_n * 2.9; s += rd.uniform(5.0, 7.0)
            if c.y < 495 or c.x < -405 or rd.random() < 0.2: continue
            if (c - Vector(COLONNA)).length < 7 or any((c - f).length < 5.0 for f in fatti): continue
            if (c - Vector(FONTANA)).length < 10: continue
            ang4 = [c + d * sx * 2.1 + dentro_n * sy * 1.9 for sx in (-1, 1) for sy in (-1, 1)]
            if not all(dentro(tuple(v), p) and not in_edificio(tuple(v)) for v in ang4 + [c]): continue
            if any(z_suolo(tuple(v)) > 0.05 for v in ang4): continue
            fatti.append(c); n += 1
            rot = math.atan2(d.y, d.x)
            telo = "telo_dehors" if rd.random() < 0.6 else "telo_dehors_grigio"
            for v in ang4:                                                     # pali
                U["ferro"].cubo((v.x, v.y, 0), (0.1, 0.1, 2.7))
            # tetto a due falde (Earth 98, 116: tende grandi, beige o grigio scuro)
            for sy in (-1, 1):
                v = c + dentro_n * sy * 1.0
                U[telo].pezzo((v.x, v.y, 3.0), (4.4, 2.3, 0.08), rot, sy * 0.30)
            for sy in (-1, 1):                                                 # mantovane
                v = c + dentro_n * sy * 2.05
                U[telo].pezzo((v.x, v.y, 2.62), (4.4, 0.04, 0.34), rot)
            # chiusure laterali trasparenti (d'inverno i dehors sono chiusi) sui lati corti e verso il centro
            for sx in (-1, 1):
                v = c + d * sx * 1.95
                U["vetro_dehors"].pezzo((v.x, v.y, 1.55), (0.04, 3.2, 1.75), rot)
                U["legno_fioriere"].pezzo((v.x, v.y, 0.35), (0.42, 3.2, 0.7), rot)          # fioriera alla base
                U["siepe"].nastro([tuple(v - dentro_n * 1.4), tuple(v + dentro_n * 1.4)], 0.45, 0.7, 1.0)
            v = c + dentro_n * 1.62
            U["vetro_dehors"].pezzo((v.x, v.y, 1.3), (3.9, 0.04, 2.5), rot)
            for sx in (-0.9, 0.9):                                             # tavolini e sedie
                t = c + d * sx
                U["ferro"].cubo((t.x, t.y, 0), (0.07, 0.07, 0.72))
                U["legno_fioriere"].pezzo((t.x, t.y, 0.75), (0.75, 0.75, 0.05), rot)
                for sy in (-1, 1):
                    sc = t + dentro_n * sy * 0.62
                    U["ferro"].pezzo((sc.x, sc.y, 0.45), (0.42, 0.42, 0.05), rot)
                    sb = t + dentro_n * sy * 0.84
                    U["ferro"].pezzo((sb.x, sb.y, 0.72), (0.42, 0.05, 0.5), rot)
            OSTACOLI.append((c.x, c.y, 2.6))
    print("Piazza Mercantile: dehors", n)


def _fontana():
    """Fontana di Piazza Mercantile (Earth 132, 136): gradino tondo, vasca bassa col bordo di pietra bianca, acqua,
    in mezzo il piedistallo con la coppa e la cuspide; intorno un cerchio di chianche più scure e, verso nord-est,
    una panchina di pietra ad arco."""
    from mappa.muraglia import z_suolo
    if "pietra_fontana" not in U: U["pietra_fontana"] = Unione("pietra_fontana", (0.82, 0.80, 0.74))
    if "acqua_fontana" not in U: U["acqua_fontana"] = Unione("acqua_fontana", (0.10, 0.28, 0.24), rough=0.05)
    if "chianche_scure" not in U: U["chianche_scure"] = Unione("chianche_scure", (0.55, 0.52, 0.47), rough=0.8)
    x, y = FONTANA
    z = max(0.0, z_suolo((x, y)))
    giro = lambda r, n=24, a0=0.0, a1=math.tau: [(x + r * math.cos(a0 + (a1 - a0) * k / n),
                                                   y + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
    U["chianche_scure"].nastro(giro(7.4, 40), 0.35, z, z + 0.03)               # cerchio nel lastricato
    U["chianche_scure"].nastro(giro(3.4, 28), 0.25, z, z + 0.03)
    U["pietra_fontana"].prisma(giro(2.7)[:-1], z, z + 0.12)                     # gradino
    U["pietra_fontana"].nastro(giro(2.25), 0.4, z + 0.12, z + 0.62)            # bordo della vasca
    U["acqua_fontana"].poli(giro(2.06)[:-1], z + 0.45)
    U["pietra_fontana"].prisma(giro(0.5, 8)[:-1], z + 0.12, z + 1.25)          # piedistallo
    U["pietra_fontana"].prisma(giro(0.62, 8)[:-1], z + 1.25, z + 1.38)
    U["pietra_fontana"].palla((x, y, z + 1.38), 1.0, sq=0.28, sub=2)          # coppa
    U["acqua_fontana"].poli(giro(0.85, 16)[:-1], z + 1.62)
    U["pietra_fontana"].prisma(giro(0.16, 8)[:-1], z + 1.5, z + 2.2)          # cuspide
    U["pietra_fontana"].palla((x, y, z + 2.28), 0.2)
    U["acqua_fontana"].cubo((x, y, z + 2.3), (0.1, 0.1, 0.5))                  # zampillo
    # panchina ad arco (da nord a est: angoli matematici 80 -> 0 gradi)
    arco = giro(6.8, 12, math.radians(80), math.radians(2))
    U["marmo"].nastro(arco, 0.55, z, z + 0.45)
    OSTACOLI.append((x, y, 2.8))
    print("Piazza Mercantile: fontana")
