# BANCHINE: dentro l'area giocabile, dove la terra (o un molo) finisce sul mare:
#   - ringhiera di ferro tra pilastrini di pietra (come quella del lungomare, che ha già i suoi pilastrini e qui non si ripete)
#   - "muro_invisibile": muro alto che non si vede (il gioco lo rende solido e lo nasconde, mappa_reale.gd),
#     così né il giocatore (anche col super salto) né i nemici finiscono in acqua.
# Non usa numeri casuali: si può costruire in qualsiasi punto dell'ordine.
from mappa.base import *

PASSO = 2.0          # metri di ogni pezzo controllato
PROVA = 0.8          # quanto lontano guardare ai due lati del bordo per dire "terra" o "mare"
MURO_Z = (-3.0, 40.0)

MOLI_POLI = [[tuple(v) for v in q["p"]] for q in D["poligoni"] if q["tipo"] in ("molo", "scogli")]


def _moletti():
    """Rettangoli dei moletti della banchina dei pescatori (Z.MOLETTI), come poligoni in senso antiorario."""
    if not getattr(Z, "MOLETTI", None): return []
    A, d, n = (Vector(v) for v in Z.MOLETTI_ASSE)
    out = []
    for s, w, t0, t1 in Z.MOLETTI:
        q = [A + d * (s + a * w / 2) + n * t for a, t in ((-1, t0), (1, t0), (1, t1), (-1, t1))]
        if area([tuple(v) for v in q]) < 0: q = q[::-1]
        out.append([tuple(v) for v in q])
    return out


MOLETTI = _moletti()
MOLI_POLI += MOLETTI                                   # si cammina sopra, ai bordi muro invisibile e cordolo
MOLI_LINEE = [l for l in D["linee"] if l["tipo"] in ("molo", "scogli")]


def suolo(pt):
    """Si può stare in piedi lì: terraferma, molo o scogliera."""
    if a_terra(pt): return True
    if any(dentro(pt, p) for p in MOLI_POLI): return True
    for l in MOLI_LINEE:
        p = l["p"]
        if any(dist_seg(pt, p[i], p[i + 1]) <= l["larg"] / 2 for i in range(len(p) - 1)): return True
    return False


def _lati():
    """Tutti i bordi di terra, moli e scogliere: (a, b) in metri."""
    for t in TERRA:
        for i in range(len(t)): yield t[i - 1], t[i]
    for p in MOLI_POLI:
        for i in range(len(p)): yield p[i - 1], p[i]
    for l in MOLI_LINEE:
        p = [Vector(v) for v in l["p"]]; w = l["larg"] / 2
        for i in range(len(p) - 1):
            d = p[i + 1] - p[i]
            if d.length < 0.01: continue
            n = Vector((-d.y, d.x)).normalized() * w
            yield tuple(p[i] + n), tuple(p[i + 1] + n)
            yield tuple(p[i] - n), tuple(p[i + 1] - n)
        for k, j in ((0, 1), (-1, -2)):                       # testate del molo
            d = p[k] - p[j]
            if d.length < 0.01: continue
            n = Vector((-d.y, d.x)).normalized() * w
            yield tuple(p[k] + n), tuple(p[k] - n)


def porto(pt):
    """Nel porticciolo (Z.PORTO_ZONA): lì barche ormeggiate e lampioni a tre lanterne."""
    return dentro(tuple(pt[:2]), getattr(Z, "PORTO_ZONA", []) or [(0, 0)] * 3)


def _lampione(p, u):
    """Lampione classico a tre lanterne sul pilastrino (foto dettagli/1: 2)."""
    U["ferro"].cubo((p.x, p.y, 1.17), (0.32, 0.32, 0.5))
    U["ferro"].cubo((p.x, p.y, 1.67), (0.16, 0.16, 2.6))
    U["ferro"].pezzo((p.x, p.y, 4.3), (1.5, 0.1, 0.1), math.atan2(u.y, u.x))
    for s in (-0.7, 0.0, 0.7):
        g = Vector((p.x, p.y)) + u * s
        z = 4.75 if s == 0 else 4.45
        U["ferro"].cubo((g.x, g.y, z - 0.35), (0.1, 0.1, 0.35))
        U["luce"].pezzo((g.x, g.y, z + 0.15), (0.34, 0.34, 0.45))
        U["ferro"].pezzo((g.x, g.y, z + 0.42), (0.42, 0.42, 0.08))


COLORI_BARCHE = ["barca_blu", "barca_bianca", "barca_azzurra", "barca_bianca", "barca_blu"]


def barca(c, fuori, seme):
    """Gozzo ormeggiato di poppa alla banchina (prua verso il largo), 4,5-6 m (foto dettagli/1: 1, 2)."""
    if suolo(tuple(c)) or suolo(tuple(c + fuori * 3.2)) or suolo(tuple(c - fuori * 3.2)): return
    L = 4.5 + (seme % 4) * 0.5; W = 1.7 + (seme % 3) * 0.15
    lat = Vector((-fuori.y, fuori.x))
    loc = [(-L / 2, -W * 0.40), (L * 0.25, -W / 2), (L / 2, 0), (L * 0.25, W / 2), (-L / 2, W * 0.40)]
    def g(x, y, k=1.0): v = c + fuori * x * k + lat * y * k; return (v.x, v.y)
    col = COLORI_BARCHE[seme % len(COLORI_BARCHE)]
    U[col].prisma([g(x, y) for x, y in loc], -0.35, 0.45)
    U["barca_interno"].poli([g(x, y, 0.85) for x, y in loc], 0.28)
    U["barca_bianca"].nastro([g(-L / 2, -W * 0.42), g(L * 0.25, -W * 0.52), g(L / 2, 0), g(L * 0.25, W * 0.52),
                              g(-L / 2, W * 0.42)], 0.12, 0.45, 0.52)                  # bordo chiaro
    if seme % 3 == 0:                                  # consolle col parabrezza
        v = c + fuori * 0.3
        U["barca_bianca"].cubo((v.x, v.y, 0.28), (0.6, 0.8, 0.7), math.atan2(fuori.y, fuori.x))
    elif seme % 3 == 1:                                # telo arancione
        v = c - fuori * 0.8
        U["barca_telo"].cubo((v.x, v.y, 0.3), (1.2, W * 0.6, 0.35), math.atan2(fuori.y, fuori.x))


def gozzo_a_secco(c, fuori, seme):
    """Gozzo tirato in secco sullo scivolo, di traverso al bordo, prua verso terra (dettagli/1 foto 1, Earth 92)."""
    L = 4.6 + (seme % 3) * 0.5; W = 1.75
    lat = Vector((-fuori.y, fuori.x)); ax = -fuori
    loc = [(-L / 2, -W * 0.40), (L * 0.25, -W / 2), (L / 2, 0), (L * 0.25, W / 2), (-L / 2, W * 0.40)]
    def g(x, y, k=1.0): v = c + ax * x * k + lat * y * k; return (v.x, v.y)
    col = COLORI_BARCHE[seme % len(COLORI_BARCHE)]
    U[col].prisma([g(x, y) for x, y in loc], 0.05, 0.72)
    U["barca_interno"].poli([g(x, y, 0.85) for x, y in loc], 0.55)
    U["barca_bianca"].nastro([g(-L / 2, -W * 0.42), g(L * 0.25, -W * 0.52), g(L / 2, 0), g(L * 0.25, W * 0.52),
                              g(-L / 2, W * 0.42)], 0.12, 0.72, 0.8)
    if seme % 2:                                       # telo arancione sopra
        v = c - ax * 0.6
        U["barca_telo"].cubo((v.x, v.y, 0.55), (1.3, W * 0.6, 0.3), math.atan2(ax.y, ax.x))
    OSTACOLI.append((c.x, c.y, 2.8))


def scivolo(m, u, verso_mare):
    """Scivolo a gradini che scende in acqua dal bordo della banchina (largo 3,6 m, 4 gradini)."""
    ru = math.atan2(u.y, u.x)
    if "gradino_scuro" not in U: U["gradino_scuro"] = Unione("gradino_scuro", (0.50, 0.49, 0.46))
    for k in range(5):                                # gradini a righe chiare e scure (Earth 105)
        q = m + verso_mare * (0.35 + 0.62 * k)
        top = -0.06 - 0.2 * k
        U["pietra" if k % 2 == 0 else "gradino_scuro"].pezzo((q.x, q.y, top - 0.4), (3.6, 0.64, 0.8), ru)
    for s in (-1, 1):                                 # spallette ai due lati dello scivolo
        q = m + u * (s * 1.9) + verso_mare * 1.6
        U["pietra"].pezzo((q.x, q.y, -0.4), (0.25, 3.2, 0.8), ru)


def gradini_rientranze():
    """Gradini dentro le rientranze della banchina (Z.RIENTRANZE): dal fondo della rientranza giù fino all'acqua,
    righe chiare e scure; ogni tanto un gozzo tirato su sui gradini."""
    rr = getattr(Z, "RIENTRANZE", None)
    if not rr: return
    if "gradino_scuro" not in U: U["gradino_scuro"] = Unione("gradino_scuro", (0.50, 0.49, 0.46))
    A, d, n = (Vector(v) for v in Z.MOLETTI_ASSE)
    ru = math.atan2(d.y, d.x); prof = Z.RIENTRANZE_PROF
    for j, (s0, s1) in enumerate(rr):
        w = s1 - s0; sm = (s0 + s1) / 2
        for k in range(6):
            t = Z.RIENTRANZE_T - prof + 0.33 + 0.66 * k
            c = A + d * sm + n * t; top = -0.18 - 0.19 * k
            U["pietra" if k % 2 == 0 else "gradino_scuro"].pezzo((c.x, c.y, (top - 1.6) / 2), (w, 0.66, top + 1.6), ru)
        if j % 3 == 1:                                    # gozzo tirato su sui gradini
            c = A + d * sm + n * (Z.RIENTRANZE_T - prof / 2)
            gozzo_a_secco(c, n, j * 7 + 3)


def costruisci():
    pescatori = getattr(Z, "BANCHINA_PESCATORI", None)
    n_scivoli = 0
    for k, col in (("barca_blu", (0.08, 0.25, 0.60)), ("barca_bianca", (0.92, 0.92, 0.90)),
                   ("barca_azzurra", (0.35, 0.60, 0.80)), ("barca_interno", (0.55, 0.45, 0.32)),
                   ("barca_telo", (0.90, 0.40, 0.12))):
        U[k] = Unione(k, col)
    U["muro_invisibile"] = Unione("muro_invisibile", (1.0, 0.0, 1.0))
    U["cornice_banchina"] = Unione("cornice_banchina", (0.90, 0.88, 0.82))        # cordolo bianco dei pescatori
    for q in MOLETTI:                                     # piano dei moletti (pietra come la banchina)
        U["pietra"].prisma(q, -1.6, 0.0)
    gradini_rientranze()
    pezzi = 0
    for a, b in _lati():
        a, b = Vector(a), Vector(b); d = b - a; L = d.length
        if L < 0.05: continue
        u = d / L; n = Vector((-u.y, u.x))
        k = 0.0; n_pezzo = 0
        while k < L:
            p0 = a + u * k; p1 = a + u * min(k + PASSO, L); m = (p0 + p1) / 2
            k += PASSO
            if not dentro(tuple(m), BORDO): continue
            s1, s2 = suolo(tuple(m + n * PROVA)), suolo(tuple(m - n * PROVA))
            if s1 == s2: continue                             # tutto terra o tutto mare: niente bordo qui
            verso_mare = -n if s1 else n
            pezzi += 1
            # muro invisibile appena dentro il mare
            w0, w1 = p0 + verso_mare * 0.25, p1 + verso_mare * 0.25
            U["muro_invisibile"].nastro([tuple(w0), tuple(w1)], 0.3, *MURO_Z)
            if dal_mare(m) < 999: continue                    # lungomare: ringhiera già fatta in lungomare.py
            if pescatori and dentro(tuple(m), pescatori):     # banchina dei pescatori: niente ringhiera
                if L < 2.5: continue                          # spigoli dei pontiletti
                ru = math.atan2(u.y, u.x)
                r0 = m - verso_mare * 0.25
                U["cornice_banchina"].pezzo((r0.x, r0.y, 0.08), (min(PASSO, L) + 0.02, 0.5, 0.16), ru)   # cordolo
                n_pezzo += 1
                if n_pezzo % 3 == 0:                          # bitta
                    b = m - verso_mare * 0.8
                    U["ferro"].cubo((b.x, b.y, 0.0), (0.32, 0.32, 0.45))
                    U["ferro"].cubo((b.x, b.y, 0.45), (0.44, 0.44, 0.1))
                # tra un moletto e l'altro il bordo è una fila di scivoli a gradini (Earth 105): uno ogni 4 m,
                # non sugli spigoli dei moletti
                vicino_moletto = any(dist_seg(tuple(m), q[i - 1], q[i]) < 2.5 for q in MOLETTI for i in range(4))
                if not getattr(Z, "RIENTRANZE", None) and n_pezzo % 2 == 0 and L > 6 and not vicino_moletto:
                    scivolo(m, u, verso_mare)
                    n_scivoli += 1
                    if n_scivoli % 4 == 1: gozzo_a_secco(m - verso_mare * 0.9, verso_mare, n_scivoli + int(abs(m.x)))
                continue
            r0, r1 = p0 - verso_mare * 0.15, p1 - verso_mare * 0.15
            for z in (0.45, 0.95):
                U["ferro"].nastro([tuple(r0), tuple(r1)], 0.05, z, z + 0.05)
            n_pezzo += 1
            ru = math.atan2(u.y, u.x)
            if n_pezzo % 3 == 1:                              # pilastrino di pietra ogni 6 m (foto dettagli/1: 1, 2)
                U["pietra"].cubo((r0.x, r0.y, 0.0), (0.95, 0.95, 0.95), ru)
                U["pietra"].cubo((r0.x, r0.y, 0.95), (1.12, 1.12, 0.16), ru)
                U["pietra"].cubo((r0.x, r0.y, 1.11), (0.8, 0.8, 0.06), ru)
                OSTACOLI.append((r0.x, r0.y, 0.8))
                if n_pezzo % 12 == 1 and porto(m): _lampione(r0, u)
            else:
                U["ferro"].cubo((r0.x, r0.y, 0.0), (0.07, 0.07, 1.0))
            if n_pezzo % 2 == 0 and porto(m): barca(m + verso_mare * 3.4, verso_mare, n_pezzo + int(abs(m.x * 3 + m.y)))
    print("banchine: pezzi di bordo sul mare:", pezzi, "- scivoli dei pescatori:", n_scivoli)
