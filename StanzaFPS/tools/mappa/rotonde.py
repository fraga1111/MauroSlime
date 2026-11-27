# ROTONDE SUL MARE (Google Earth 3D, 26/11/2026, confronti 111-112): le piazze che sporgono sul mare dal
# lungomare (Largo Giannella a Piazza Diaz) hanno il lastricato chiaro con le FASCE BIANCHE A ZIG-ZAG che vanno
# dalla strada verso il mare, un GRADONE di pietra più in basso lungo il bordo e la SCOGLIERA di massi davanti.
# Z.SCOGLIERE = [(x0, y0, x1, y1), ...]: massi lungo tutta la costa dentro quei riquadri (Earth 112).
# Z.ROTONDE = ["nome OSM della piazza", ...]. Vale per ogni piazza dell'elenco. Un suo generatore (rd).
from mappa.base import *

PASSO_FASCE = 6.5          # metri tra una fascia bianca e l'altra
DENTE = 1.8                # quanto va di lato ogni dente dello zig-zag
LUNGO_DENTE = 4.0          # quanto è lungo ogni dente


def rotonda(p, rd):
    if area(p) < 0: p = p[::-1]
    i = max(range(len(p)), key=lambda k: (Vector(p[k]) - Vector(p[k - 1])).length)
    ax = (Vector(p[i]) - Vector(p[i - 1])).normalized()
    nx = Vector((-ax.y, ax.x))                                   # poligono antiorario: verso l'interno
    o = Vector(p[i - 1])
    us = [(Vector(v) - o).dot(ax) for v in p]; vs = [(Vector(v) - o).dot(nx) for v in p]
    P = lambda a, b: o + ax * a + nx * b
    # fasce bianche a zig-zag, dalla strada verso il mare
    nf = 0
    a = min(us) + PASSO_FASCE / 2
    while a < max(us):
        pts = []; b = min(vs) + 1.0; k = 0
        while b < max(vs):
            pts.append(P(a + (DENTE if k % 2 else 0.0), b)); b += LUNGO_DENTE; k += 1
        run = []
        for q in pts:
            if dentro(tuple(q), p) and all(dist_seg(tuple(q), p[j - 1], p[j]) > 1.2 for j in range(len(p))):
                run.append(tuple(q))
            else:
                if len(run) > 1: U["strisce"].nastro(run, 0.95, 0.035); nf += 1
                run = []
        if len(run) > 1: U["strisce"].nastro(run, 0.95, 0.035); nf += 1
        a += PASSO_FASCE
    xs = [v[0] for v in p]; ys = [v[1] for v in p]
    vicino = lambda m: dentro(tuple(m), p) or min(dist_seg(tuple(m), p[k - 1], p[k]) for k in range(len(p))) < 8
    nm = scogliera((min(xs) - 8, min(ys) - 8, max(xs) + 8, max(ys) + 8), rd, vicino, gradone=True)
    return nf, nm


def scogliera(box, rd, filtro=None, gradone=False):
    """Massi davanti a ogni lato di TERRA dentro il riquadro box = (x0, y0, x1, y1) (e che passa il filtro);
    con gradone=True anche un gradone di pietra più in basso lungo il bordo."""
    nm = 0
    for t_ in TERRA:
        for j in range(len(t_)):
            A, B = Vector(t_[j - 1]), Vector(t_[j]); d = B - A; L = d.length
            if L < 0.3: continue
            m = (A + B) / 2
            if not (box[0] < m.x < box[2] and box[1] < m.y < box[3]): continue
            if filtro and not filtro(m): continue
            d.normalize(); fu = Vector((d.y, -d.x))
            if a_terra(tuple(m + fu * 1.5)): fu = -fu
            if a_terra(tuple(m + fu * 1.5)): continue                        # terra da tutte e due le parti
            if gradone: U["pietra"].nastro([tuple(A + fu * 1.0), tuple(B + fu * 1.0)], 2.0, -0.55, -0.25)
            t = rd.uniform(0, 1.0)
            while t < L:
                q = A + d * t + fu * rd.uniform(1.6 if not gradone else 2.6, 4.8)
                s_ = rd.uniform(1.2, 2.4)
                U["scogli"].pezzo((q.x, q.y, -1.3 + s_ * 0.3), (s_, s_ * rd.uniform(0.6, 0.9), s_ * rd.uniform(0.5, 0.8)),
                                  rd.uniform(0, math.pi), rd.uniform(-0.35, 0.35))
                nm += 1
                t += rd.uniform(1.0, 1.6)
    return nm


def costruisci():
    nomi = getattr(Z, "ROTONDE", [])
    if "strisce" not in U: U["strisce"] = Unione("strisce", (0.90, 0.90, 0.87))
    rd = random.Random(6262)
    for q in D["poligoni"]:
        if q["tipo"] == "piazza" and (q.get("nome") or "") in nomi:
            print("rotonda", q["nome"], "- fasce, massi:", rotonda([tuple(v) for v in q["p"]], rd))
    for box in getattr(Z, "SCOGLIERE", []):                     # massi lungo la costa (Lungomare Nazario Sauro)
        print("scogliera", box, "- massi:", scogliera(box, rd))
