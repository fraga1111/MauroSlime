# BARI VECCHIA (Google Earth 3D): le cose dei VICOLI, dopo i palazzi (un generatore suo: il resto non si sposta).
#   archi: dove un vicolo è stretto (2,5-7 m tra le case) a volte un arco di pietra lo scavalca, con sopra
#          un pezzo di casa ("supportico");
#   orecchiette: tavolini con la tovaglia e i setacci di orecchiette davanti alle porte (Z.ORECCHIETTE_STRADA).
# Le case vere e proprie sono in palazzi.py (casa_vecchia).
from mappa.base import *


def _muro(pt, n, maxd=5.0):
    """Distanza dal punto al primo palazzo andando lungo n (None se non c'è entro maxd)."""
    t = 0.25
    while t <= maxd:
        if in_edificio(tuple(pt + n * t)): return t
        t += 0.25
    return None


def _arco(pt, d, n, l1, l2, col, rd):
    A = pt - n * l1; B = pt + n * l2
    g = l1 + l2; c = (A + B) / 2
    rot = math.atan2(n.y, n.x)                         # il lato lungo del pezzo va da una casa all'altra
    imp = 3.2; r = g / 2; top = imp + r + 0.5
    alto = top + rd.choice((0.6, 2.8, 3.2))           # solo l'arco o l'arco con una stanza sopra
    prof = rd.uniform(2.0, 3.5)
    U[col].pezzo((c.x, c.y, (top + alto) / 2), (g + 0.6, prof, alto - top), rot)
    U["cornice"].pezzo((c.x, c.y, alto + 0.08), (g + 0.8, prof + 0.2, 0.16), rot)
    nfet = 8
    for j in range(nfet):                              # i pennacchi sopra la curva dell'arco
        x0 = -r + g * j / nfet; x1 = x0 + g / nfet; xm = (x0 + x1) / 2
        za = imp + math.sqrt(max(0.0, r * r - xm * xm))
        q = c + n * xm
        U[col].pezzo((q.x, q.y, (za + top) / 2), (g / nfet + 0.02, prof, top - za), rot)
        for s in (-1, 1):                              # ghiera di conci di pietra sulle due facce
            qq = q + d * (s * (prof / 2 + 0.05))
            U["pietra"].pezzo((qq.x, qq.y, za + 0.15), (g / nfet + 0.05, 0.12, 0.35), rot)
    if alto - top > 2:                                 # finestrella della stanza sopra l'arco
        for s in (-1, 1):
            qq = c + d * (s * (prof / 2 + 0.03))
            U["finestra"].pezzo((qq.x, qq.y, top + 1.4), (0.8, 0.05, 1.2), rot)
            if rd.random() < 0.4:                      # persiane chiuse
                U["persiana_bv_verde"].pezzo((qq.x + d.x * s * 0.02, qq.y + d.y * s * 0.02, top + 1.4), (0.9, 0.03, 1.25), rot)


def archi():
    zona = getattr(Z, "BARI_VECCHIA", None)
    if not zona: return
    rd = random.Random(4417)
    passo = getattr(Z, "ARCHI_PASSO", 16); prob = getattr(Z, "ARCHI_PROB", 0.3)
    fatti = []
    nbv = len(getattr(Z, "FACCIATE_BV", [])) or 1
    for l in D["linee"]:
        if l["tipo"] not in ("strada", "marciapiede"): continue
        p = l["p"]
        for i in range(len(p) - 1):
            a, b = Vector(p[i]), Vector(p[i + 1])
            dv = b - a; L = dv.length
            if L < 4: continue
            d = dv.normalized(); n = Vector((-d.y, d.x))
            t = passo / 2
            while t < L - 2:
                pt = a + d * t; t += passo
                if not dentro(tuple(pt), zona) or not dettagli(tuple(pt)): continue
                if rd.random() > prob: continue
                if any((pt - f).length < 22 for f in fatti): continue
                if in_edificio(tuple(pt)): continue
                l1, l2 = _muro(pt, -n), _muro(pt, n)
                if l1 is None or l2 is None or not 2.5 <= l1 + l2 <= 7.0: continue
                # le case devono esserci anche un po' avanti e indietro (non un incrocio)
                if _muro(pt + d * 1.5, n) is None or _muro(pt - d * 1.5, -n) is None: continue
                _arco(pt, d, n, l1 - 0.1, l2 - 0.1, f"facciata_bv{rd.randrange(nbv)}", rd)
                fatti.append(pt)
    print("archi nei vicoli:", len(fatti))


def orecchiette():
    nome = getattr(Z, "ORECCHIETTE_STRADA", None)
    if not nome: return
    U["pasta"] = Unione("pasta", (0.93, 0.84, 0.58))
    rd = random.Random(911)
    messi = 0
    for l in D["linee"]:
        if (l.get("nome") or "") != nome: continue
        p = l["p"]
        for i in range(len(p) - 1):
            a, b = Vector(p[i]), Vector(p[i + 1])
            dv = b - a; L = dv.length
            if L < 2: continue
            d = dv.normalized(); n = Vector((-d.y, d.x))
            t = 1.5
            while t < L - 1:
                pt = a + d * t; t += rd.uniform(3.5, 5.0)
                for s in (1, -1):                      # dal lato dove c'è il muro
                    w = _muro(pt, n * s, 4.0)
                    if w is None or w < 1.2: continue
                    c = pt + n * s * (w - 0.6)
                    rot = math.atan2(d.y, d.x)
                    U["legno"].cubo((c.x, c.y, 0.0), (1.2, 0.7, 0.78), rot)            # tavolino
                    U["panno_bianco"].pezzo((c.x, c.y, 0.8), (1.3, 0.8, 0.04), rot)     # tovaglia
                    for k in (-0.3, 0.3):                                              # setacci di orecchiette
                        q = c + d * k
                        U["legno"].pezzo((q.x, q.y, 0.85), (0.5, 0.5, 0.05), rot)
                        U["pasta"].pezzo((q.x, q.y, 0.885), (0.44, 0.44, 0.03), rot)
                    q = c - n * s * 0.75                                              # sedia
                    U["legno"].cubo((q.x, q.y, 0.0), (0.45, 0.45, 0.45), rot)
                    U["legno"].pezzo((q.x - n.x * s * 0.2, q.y - n.y * s * 0.2, 0.75), (0.45, 0.05, 0.6), rot)
                    OSTACOLI.append((c.x, c.y, 1.2))
                    messi += 1
                    break
    print("tavolini delle orecchiette:", messi)


def costruisci():
    archi()
    orecchiette()
