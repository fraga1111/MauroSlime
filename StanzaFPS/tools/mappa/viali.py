# VIALI DI PALME (Google Earth 3D, 26/11/2026): il viale in mezzo a Corso Vittorio Emanuele è una piazza lunga e
# lastricata con le PALME alte in file, le AIUOLE rettangolari di terra col bordo di pietra sul lato sud e, sul lato
# nord, la fila dei CHIOSCHI-BAR bianchi col tettuccio largo (di giorno chiusi, serrande abbassate).
# Z.VIALI = [{"centro": (x, y) della piazza OSM, "chioschi": True/False}, ...]: la piazza OSM più vicina al centro
# viene riempita. Vale per ogni viale di palme della zona. Un suo generatore (rd): il resto non si sposta.
from mappa.base import *
from mappa.giardini import palma

PASSO_PALME = 9.0          # metri tra una palma e l'altra lungo il viale
PASSO_FILE = 6.5           # metri tra due file di palme
PASSO_CHIOSCHI = 12.0


def _piazza(c):
    best = None
    for q in D["poligoni"]:
        if q["tipo"] != "piazza": continue
        p = q["p"]; m = Vector((sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p)))
        d = (m - Vector(c)).length
        if d < 4 and (best is None or d < best[0]): best = (d, [tuple(v) for v in p])
    return best[1] if best else None


def chiosco(c, u, n, rd):
    """Chiosco-bar bianco: box basso, tettuccio largo che sporge, serrande abbassate verso il viale."""
    rot = math.atan2(u.y, u.x)
    U["cornice_chiosco"].cubo((c.x, c.y, 0.0), (4.6, 3.0, 2.7), rot)
    U["tetto_chiosco_viale"].cubo((c.x, c.y, 2.7), (6.0, 4.4, 0.18), rot)
    U["cornice_chiosco"].cubo((c.x, c.y, 2.88), (6.1, 4.5, 0.12), rot)
    for s in (-1, 1):                                   # serrande sui due lati lunghi
        q = c + n * (s * 1.53)
        U["serranda"].pezzo((q.x, q.y, 1.25), (3.8, 0.05, 2.2), rot)
    q = c + u * 2.33                                    # porticina di servizio sul lato corto
    U["portone"].pezzo((q.x, q.y, 1.0), (0.05, 0.9, 2.0), rot)
    if rd.random() < 0.6:                               # tavolini e sedie impilati sotto la tettoia
        q = c - n * 2.6 + u * rd.uniform(-1.5, 1.5)
        U["ferro"].cubo((q.x, q.y, 0.0), (0.6, 0.6, 1.1), rot)
    OSTACOLI.append((c.x, c.y, 3.2))


def aiuola(c, u, n):
    rot = math.atan2(u.y, u.x)
    U["pietra"].cubo((c.x, c.y, 0.0), (5.2, 2.4, 0.32), rot)
    U["terra_aiuola"].cubo((c.x, c.y, 0.32), (4.8, 2.0, 0.02), rot)
    for s in (-1.6, 1.6):                               # due cespugli bassi
        q = c + u * s
        U["verde_viale"].palla((q.x, q.y, 0.55), 0.45, sq=0.7)


def viale(p, chioschi, rd):
    i = max(range(len(p)), key=lambda k: (Vector(p[k]) - Vector(p[k - 1])).length)
    u = (Vector(p[i]) - Vector(p[i - 1])).normalized()
    n = Vector((-u.y, u.x))
    if n.y < 0: n = -n                                  # n verso nord (lato dei chioschi)
    o = Vector(p[0])
    us = [(Vector(v) - o).dot(u) for v in p]; vs = [(Vector(v) - o).dot(n) for v in p]
    P = lambda a, b: o + u * a + n * b
    fatti_k = []
    if chioschi:                                        # fila dei chioschi lungo il lato nord
        a = min(us) + 6
        while a < max(us) - 4:
            b = max(vs) - 2.5
            while b > min(vs) + 8:                      # il lato nord è storto: si scende finché ci sta
                b -= 0.5
                c = P(a, b)
                if all(_ok(tuple(c + u * su + n * sv), p, 1.0) for su in (-3, 3) for sv in (-2.2, 2.2)):
                    chiosco(c, u, n, rd); fatti_k.append(c); break
            a += PASSO_CHIOSCHI
    np_ = 0; na = 0
    b = min(vs) + 2.5; fila = 0
    while b < max(vs) - 1.5:
        a = min(us) + 3 + (PASSO_PALME / 2 if fila % 2 else 0)        # file sfalsate
        while a < max(us) - 2:
            c = P(a, b); a += PASSO_PALME
            if not _ok(tuple(c), p, 1.8): continue
            if any((c - k).length < 5.0 for k in fatti_k): continue
            if fila < 2 and rd.random() < 0.55 and _ok(tuple(c + u * 2.8), p, 1.0) and _ok(tuple(c - u * 2.8), p, 1.0):
                aiuola(c, u, n); na += 1
                palma(c.x, c.y, rd.uniform(8.5, 12.0)); np_ += 1
            else:
                U["pietra"].cubo((c.x, c.y, 0.0), (1.2, 1.2, 0.06))     # tombino della palma nel lastricato
                palma(c.x, c.y, rd.uniform(8.5, 12.0)); np_ += 1
        b += PASSO_FILE; fila += 1
    return np_, na, len(fatti_k)


def _ok(pt, p, m):
    return dentro(pt, p) and all(dist_seg(pt, p[i - 1], p[i]) > m for i in range(len(p)))


def costruisci():
    lista = getattr(Z, "VIALI", [])
    if not lista: return
    for k, col in (("cornice_chiosco", (0.90, 0.89, 0.86)), ("tetto_chiosco_viale", (0.78, 0.78, 0.76)),
                   ("terra_aiuola", (0.30, 0.23, 0.16)), ("verde_viale", (0.16, 0.32, 0.12))):
        if k not in U: U[k] = Unione(k, col)
    rd = random.Random(5150)
    for v in lista:
        p = _piazza(v["centro"])
        if not p: print("viale: piazza non trovata vicino a", v["centro"]); continue
        print("viale", v["centro"], "- palme, aiuole, chioschi:", viale(p, v.get("chioschi", False), rd))
