# GIARDINI E FONTANE: le aiuole verdi della città (spartitraffico di Corso Cavour, giardinetti) diventano
# giardini veri come nelle viste di Google Earth (dettagli/4): cordolo di pietra, prato rialzato, aiuole fiorite
# a forma di goccia/ovale (rosse col bordo bianco, ogni tanto gialle o viola), palme e cespugli tondi.
# Vale per TUTTO il verde piccolo della mappa (non per i grandi giardini lastricati di suolo.py) vicino all'area
# giocabile. Più le fontane di Z.FONTANE (vasca ottagonale, acqua, coppe a due piani).
# Usa un suo generatore di numeri casuali (RNG): non sposta niente del resto della mappa.
from mappa.base import *

RNG = random.Random(4242)
FIORI = {"fiori_rossi": (0.55, 0.03, 0.04), "fiori_bianchi": (0.92, 0.92, 0.88),
         "fiori_gialli": (0.85, 0.62, 0.05), "fiori_viola": (0.32, 0.10, 0.40)}


def palma(x, y, h):
    """Palma con le foglie che ricadono (come quelle del lungomare)."""
    U["tronco_palma"].cubo((x, y, 0), (0.5, 0.5, h))
    U["tronco_palma"].cubo((x, y, h - 1.0), (0.8, 0.8, 1.0))
    for f in range(11):
        a = f / 11 * math.tau + RNG.uniform(-0.15, 0.15)
        giu = RNG.uniform(0.25, 0.6)
        dv = Vector((math.cos(a), math.sin(a)))
        c = Vector((x, y)) + dv * 1.6 * math.cos(giu)
        U["palma"].pezzo((c.x, c.y, h - 1.6 * math.sin(giu)), (0.75, 3.4, 0.08), a - math.pi / 2, -giu)
    for f in range(5):                                   # ciuffo centrale verso l'alto
        a = f / 5 * math.tau + 0.3
        dv = Vector((math.cos(a), math.sin(a)))
        c = Vector((x, y)) + dv * 0.7
        U["palma"].pezzo((c.x, c.y, h + 0.6), (0.5, 1.8, 0.08), a - math.pi / 2, 0.9)
    OSTACOLI.append((x, y, 0.8))


def _assi(p):
    """Centro, asse lungo (versore), lunghezza e larghezza del poligono (dal lato più lungo)."""
    c = Vector((sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p)))
    best = max(range(len(p)), key=lambda i: (Vector(p[i]) - Vector(p[i - 1])).length)
    ax = (Vector(p[best]) - Vector(p[best - 1])).normalized(); nx = Vector((-ax.y, ax.x))
    us = [(Vector(v) - c).dot(ax) for v in p]; vs = [(Vector(v) - c).dot(nx) for v in p]
    c = c + ax * (max(us) + min(us)) / 2 + nx * (max(vs) + min(vs)) / 2
    return c, ax, nx, max(us) - min(us), max(vs) - min(vs)


def _ovale(c, ax, nx, a, b, punta=0.0, n=18):
    """Ovale (a, b semiassi lungo ax e nx); punta > 0 = a goccia."""
    pts = []
    for i in range(n):
        t = i * math.tau / n
        k = 1 + punta * math.cos(t)
        pts.append(tuple(c + ax * (a * math.cos(t) * (1 + punta * 0.3)) + nx * (b * math.sin(t) * k)))
    return pts


def giardino(q):
    p = [tuple(v) for v in q["p"]]
    if area(p) < 0: p = p[::-1]
    chiuso = p + [p[0]]
    U["pietra"].nastro(chiuso, 0.35, 0.0, 0.32)                    # cordolo
    U["verde"].poli(p, 0.30)                                         # prato rialzato
    c, ax, nx, L, W = _assi(p)
    if W < 3.0: return
    # aiuole fiorite: una ogni ~11 m lungo l'asse, con il bordo bianco; tra l'una e l'altra palme
    n = max(1, int(L // 11))
    passo = L / n
    for k in range(n):
        cc = c + ax * (-L / 2 + passo * (k + 0.5))
        a, b = min(4.2, passo * 0.36), min(2.4, W * 0.3)
        for _ in range(4):                                           # rimpicciolisce finché sta dentro
            if all(dentro(v, p) for v in _ovale(cc, ax, nx, a + 0.4, b + 0.4, 0.35)): break
            a *= 0.8; b *= 0.8
        else:
            continue
        col = "fiori_rossi" if RNG.random() < 0.85 else RNG.choice(["fiori_gialli", "fiori_viola"])
        U["fiori_bianchi"].poli(_ovale(cc, ax, nx, a + 0.4, b + 0.4, 0.35), 0.34)
        U[col].poli(_ovale(cc, ax, nx, a, b, 0.35), 0.38)
        if a > 2.5:                                                  # ricciolo interno di un altro colore
            U["fiori_bianchi"].poli(_ovale(cc + ax * a * 0.25, ax, nx, a * 0.35, b * 0.3), 0.40)
        if k < n - 1 and dettagli(cc):
            pp = cc + ax * passo / 2 + nx * RNG.uniform(-0.3, 0.3) * W * 0.3
            if dentro(tuple(pp), p): palma(pp.x, pp.y, RNG.uniform(7.0, 11.0))
    if n == 1 and L > 6:                                             # aiuola corta: una palma in punta
        pp = c + ax * (L / 2 - 1.8)
        if dentro(tuple(pp), p): palma(pp.x, pp.y, RNG.uniform(6.0, 9.0))
    # cespugli tondi lungo il bordo, verso l'interno
    for i in range(len(p)):
        a_, b_ = Vector(p[i - 1]), Vector(p[i])
        d = b_ - a_; Ld = d.length
        if Ld < 2: continue
        d.normalize(); dn = Vector((-d.y, d.x))
        s = 1.2
        while s < Ld - 1.2:
            pt = a_ + d * s + dn * 0.9
            if RNG.random() < 0.55 and dentro(tuple(pt), p):
                r = RNG.uniform(0.45, 0.75)
                U["siepe"].palla((pt.x, pt.y, 0.30 + r * 0.6), r, 0.8)
            s += RNG.uniform(1.6, 2.6)


def _mistilinea(x, y, lato, rot, r_ang=2.0, n=5):
    """Quadrato coi quattro angoli rientranti ad arco (la vasca della fontana di Corso Cavour, Earth 109)."""
    h = lato / 2; ex = Vector((math.cos(rot), math.sin(rot))); ey = Vector((-ex.y, ex.x)); c = Vector((x, y))
    pts = []
    ang = [Vector((sx * h, sy * h)) for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1))]   # spigoli, antiorario
    for k in range(4):
        C = ang[k]; e_in = (C - ang[k - 1]).normalized(); e_out = (ang[(k + 1) % 4] - C).normalized()
        for j in range(n + 1):                                     # quarto di cerchio centrato nello spigolo
            t = (math.pi / 2) * j / n
            q = C + (-e_in * math.cos(t) + e_out * math.sin(t)) * r_ang
            pts.append(tuple(c + ex * q.x + ey * q.y))
    return pts


def fontana(x, y, r, gradi=0.0):
    """Fontana di Corso Cavour (Google Earth 3D, vista 109): vasca quadrata con gli angoli rientranti ad arco,
    bordo esterno di pietra chiara e bordo interno di cotto, acqua verde-azzurra, in mezzo la fontana a due coppe;
    tutto su un piano lastricato."""
    rot = math.radians(gradi); L = 2 * (r + 1.6)
    if "cotto_fontana" not in U: U["cotto_fontana"] = Unione("cotto_fontana", (0.48, 0.28, 0.18))
    U["pietra"].prisma(_mistilinea(x, y, L + 3.4, rot, 2.6), 0.0, 0.08)        # lastricato intorno
    est = _mistilinea(x, y, L, rot, 2.0)
    U["pietra_fontana"].nastro(est + [est[0]], 0.7, 0.0, 0.62)                 # bordo di pietra chiara
    mid = _mistilinea(x, y, L - 1.2, rot, 1.6)
    U["cotto_fontana"].nastro(mid + [mid[0]], 0.5, 0.0, 0.5)                   # bordo di cotto
    U["acqua_fontana"].poli(_mistilinea(x, y, L - 1.5, rot, 1.45), 0.36)
    otto = lambda rr, n=8, rot=math.pi / 8: [(x + rr * math.cos(i * math.tau / n + rot), y + rr * math.sin(i * math.tau / n + rot)) for i in range(n)]
    U["pietra_fontana"].prisma(otto(1.3, 12), 0.0, 0.7)                        # base tonda della fontana
    U["pietra_fontana"].prisma(otto(0.6, 8), 0.7, 1.6)                         # fusto
    U["pietra_fontana"].palla((x, y, 1.6), 1.8, sq=0.24, sub=2)                # coppa grande
    U["acqua_fontana"].poli(otto(1.5, 12), 1.86)
    U["pietra_fontana"].prisma(otto(0.3, 8), 1.7, 2.6)
    U["pietra_fontana"].palla((x, y, 2.6), 0.9, sq=0.3, sub=2)                 # coppa piccola
    U["pietra_fontana"].palla((x, y, 3.0), 0.25)
    U["acqua_fontana"].cubo((x, y, 3.0), (0.12, 0.12, 0.8))                    # zampillo
    OSTACOLI.append((x, y, r + 1.5))


# ---------------------------------------------------------------- giardini "con lo stile" (Z.GIARDINI_STILE)
def _bordo_e_prato(p):
    U["pietra"].nastro(p + [p[0]], 0.35, 0.0, 0.32)                            # cordolo
    U["verde"].poli(p, 0.30)                                                   # prato rialzato


def _mezzaluna(c, verso, r, n=10):
    """Mezzo cerchio col lato dritto sul bordo e la pancia verso l'interno (verso)."""
    lat = Vector((verso.y, -verso.x)); a0 = math.atan2(lat.y, lat.x)          # da lat a -lat passando per verso
    return [tuple(c + Vector((math.cos(a0 + math.pi * k / n), math.sin(a0 + math.pi * k / n))) * r) for k in range(n + 1)]


def giardino_mezzelune(p, rg):
    """Giardino all'italiana di Largo Candida e Ave Maria Stella (Earth 110): prato, sui lati lunghi aiuole rosse a
    mezzaluna col bordo bianco, cespugli tondi sparsi, una palma in punta verso nord."""
    _bordo_e_prato(p)
    c, ax, nx, L, W = _assi(p)
    if ax.y < 0: ax = -ax; nx = -nx                                         # ax verso nord
    r = min(3.2, W * 0.3)
    for t in (-L / 4, L / 4):
        for s in (-1, 1):
            m = c + ax * t + nx * s * (W / 2 - 0.9)
            verso = nx * -s
            fuori = _mezzaluna(m, verso, r + 0.4)
            if not dentro(tuple(m + verso * r * 0.6), p): continue
            U["fiori_bianchi"].poli(fuori, 0.34)
            U["fiori_rossi"].poli(_mezzaluna(m + verso * 0.05, verso, r), 0.38)
            U["fiori_bianchi"].poli(_mezzaluna(m + verso * 0.05, verso, r * 0.4), 0.40)
    U["fiori_rossi"].poli(_ovale(c, ax, nx, 1.4, 1.4), 0.36)                  # aiuola tonda in mezzo
    for k in range(int(L * W / 9)):                                         # cespugli tondi sparsi
        q = c + ax * rg.uniform(-L / 2 + 1, L / 2 - 1) + nx * rg.uniform(-W / 2 + 1, W / 2 - 1)
        if dentro(tuple(q), p) and (q - c).length > 2.2:
            rr = rg.uniform(0.4, 0.8)
            U["siepe"].palla((q.x, q.y, 0.30 + rr * 0.6), rr, 0.8)
    q = c + ax * (L / 2 - 2.0)
    if dentro(tuple(q), p): palma(q.x, q.y, rg.uniform(7.0, 9.0))


def albero_fitto(x, y, rg, h=None, palle=4):
    """Leccio / ficus dei giardini e dei marciapiedi: tronco corto e chioma larga, tonda e scura."""
    h = h or rg.uniform(8.0, 11.0)
    U["tronco"].cubo((x, y, 0), (0.5, 0.5, h * 0.45))
    r = h * 0.33 * (1.15 if palle < 4 else 1.0)
    for _ in range(palle):
        U["chioma_fitta"].palla((x + rg.uniform(-1.4, 1.4), y + rg.uniform(-1.4, 1.4),
                                 h * 0.66 + rg.uniform(-0.7, 0.9)), r * rg.uniform(0.75, 1.0), 0.75)
    OSTACOLI.append((x, y, 1.0))


def giardino_alberato(p, rg):
    """Largo Madre Teresa Gimma e Giardino San Filippo Smaldone (Earth 108): prato quasi coperto da lecci e ficus
    fitti, una fila di palme alte sul lato est, siepi basse lungo il bordo."""
    _bordo_e_prato(p)
    c, ax, nx, L, W = _assi(p)
    est = nx if nx.x > 0 else -nx
    palme = []
    t = -L / 2 + 3.0
    while t < L / 2 - 2:                                                       # palme sul lato est
        q = c + ax * t + est * (W / 2 - 1.8)
        if dentro(tuple(q), p): palma(q.x, q.y, rg.uniform(9.0, 13.0)); palme.append(q)
        t += 7.5
    t = -L / 2 + 2.8
    while t < L / 2 - 2:                                                       # alberi fitti nel resto
        v = -W / 2 + 2.6
        while v < W / 2 - 4.0:
            q = c + ax * (t + rg.uniform(-0.8, 0.8)) + est * (v + rg.uniform(-0.6, 0.6))
            if dentro(tuple(q), p) and all((q - pp).length > 3.5 for pp in palme):
                albero_fitto(q.x, q.y, rg)
            v += 5.5
        t += 5.5
    for i in range(len(p)):                                                    # siepe bassa lungo il bordo
        a_, b_ = Vector(p[i - 1]), Vector(p[i]); d = b_ - a_; Ld = d.length
        if Ld < 2: continue
        d.normalize(); dn = Vector((-d.y, d.x))
        q0, q1 = a_ + dn * 0.7, b_ + dn * 0.7
        if dentro(tuple((q0 + q1) / 2), p): U["siepe"].nastro([tuple(q0), tuple(q1)], 0.7, 0.30, 1.0)


def filare(f, rg):
    """Fila di alberi fitti lungo un marciapiede (Z.FILARI): linea, distanza dall'asse, lato (+1 sinistra), passo."""
    linea = [Vector(v) for v in f["linea"]]; n_ = 0
    for i in range(len(linea) - 1):
        a, b = linea[i], linea[i + 1]; dv = b - a; L = dv.length; d = dv / L
        lat = Vector((-d.y, d.x)) * f.get("lato", 1)
        t = f["passo"] / 2
        while t < L:
            q = a + d * t + lat * f["dist"]; t += f["passo"]
            if in_edificio(tuple(q)): continue
            altra = any(l.get("nome") != f.get("strada") and any(dist_seg(tuple(q), l["p"][k], l["p"][k + 1]) < l["larg"] / 2 + 1.5
                        for k in range(len(l["p"]) - 1)) for l in STRADE)
            if altra: continue                                                 # incrocio: niente albero
            albero_fitto(q.x, q.y, rg, rg.uniform(9.0, 11.5)); n_ += 1
    return n_


# ---------------------------------------------------------------- PARCO (giardini grandi: Piazza Umberto I, Earth 113)
def pino(x, y, rg, h=None):
    """Pino domestico: tronco alto un po' storto e chioma a ombrello, larga e piatta."""
    h = h or rg.uniform(10.0, 14.0)
    U["tronco"].pezzo((x, y, h * 0.4), (0.45, 0.45, h * 0.8), rg.uniform(0, math.pi), rg.uniform(-0.08, 0.08))
    U["chioma_fitta"].palla((x, y, h), rg.uniform(3.6, 4.8), 0.32)
    OSTACOLI.append((x, y, 0.8))


def _dentro_lontano(pt, p, m):
    return dentro(pt, p) and all(dist_seg(pt, p[i - 1], p[i]) > m for i in range(len(p)))


def _pezzi_dentro(pts, p):
    """Spezza una linea nei tratti che stanno dentro il poligono."""
    run = []
    for v in pts:
        if dentro(tuple(v), p): run.append(tuple(v))
        else:
            if len(run) > 1: yield run
            run = []
    if len(run) > 1: yield run


def _cerchio(c, r, n=24):
    return [c + Vector((math.cos(k * math.tau / n), math.sin(k * math.tau / n))) * r for k in range(n + 1)]


def giardino_parco(p, rg):
    """Giardino grande con i viali: prato, vialetti chiari (uno lungo, uno di traverso e gli anelli), fontana
    tonda da una parte e monumento dall'altra, alberi fitti (lecci, palme, pini) dappertutto, siepe sul bordo.
    Niente alberi sulle strade e sui marciapiedi di OSM che lo attraversano (Via Sparano in Piazza Umberto)."""
    U["pietra"].nastro(p + [p[0]], 0.35, 0.0, 0.32)                            # cordolo
    U["verde_parco"].poli(p, 0.30)                                             # prato all'ombra, più scuro
    c, ax, nx, L, W = _assi(p)
    est = nx if nx.x > 0 else -nx
    xs = [v[0] for v in p]; ys = [v[1] for v in p]
    linee = [l for l in D["linee"] if l["tipo"] in ("strada", "marciapiede") and any(
        min(xs) - 10 < v[0] < max(xs) + 10 and min(ys) - 10 < v[1] < max(ys) + 10 for v in l["p"])]
    def su_linea(q, m):
        return any(dist_seg(tuple(q), l["p"][k], l["p"][k + 1]) < l["larg"] / 2 + m
                   for l in linee for k in range(len(l["p"]) - 1))
    giochi = [g["p"] for g in D["poligoni"] if g["tipo"] == "giochi"]
    fo = c - est * (W / 4) if W > 40 and L > 60 else None
    mo = c + est * (W / 4) if abs(area(p)) > 1500 else None
    if fo and (su_linea(fo, 9) or not _dentro_lontano(tuple(fo), p, 9)): fo = None
    if mo and (su_linea(mo, 5) or not _dentro_lontano(tuple(mo), p, 5)): mo = None
    # viale centrale largo con le siepi alte ai lati (Piazza Umberto: il proseguimento di Via Sparano)
    viali = []
    if W > 60 and L > 60:
        asse = [c + ax * t for t in range(-int(L), int(L) + 1, 2)]
        for run in _pezzi_dentro(asse, p):
            U["piazza"].nastro(run, 9.0, 0.31)
            for sgn in (-1, 1):
                U["siepe"].nastro([tuple(Vector(v) + est * sgn * 5.6) for v in run], 1.4, 0.30, 2.6)
        viali.append([v + est * 0.0 for v in asse])
        viali.append([v + est * 3.5 for v in asse]); viali.append([v - est * 3.5 for v in asse])
    # vialetti
    for o in [q for q in (fo, mo) if q] or [c]:
        viali.append([o + ax * t for t in range(-int(L), int(L) + 1, 2)])
    viali.append([c + est * t for t in range(-int(W), int(W) + 1, 2)])
    for o, r in ((fo, 10.5), (mo, 6.5)):
        if o: viali.append(_cerchio(o, r))
    for v in viali:
        for run in _pezzi_dentro(v, p):
            U["piazza"].nastro(run, 3.0, 0.31)
    def sul_viale(q, m):
        return any(dist_seg(tuple(q), tuple(v[k]), tuple(v[k + 1])) < 1.5 + m for v in viali for k in range(len(v) - 1))
    # fontana tonda
    if fo:
        U["pietra_fontana"].nastro([tuple(v) for v in _cerchio(fo, 7.0, 32)], 0.6, 0.30, 0.75)
        U["acqua_fontana"].poli([tuple(v) for v in _cerchio(fo, 6.7, 32)[:-1]], 0.55)
        U["pietra_fontana"].cubo((fo.x, fo.y, 0.3), (1.2, 1.2, 1.3))
        U["pietra_fontana"].palla((fo.x, fo.y, 1.9), 0.9, 0.35)
        OSTACOLI.append((fo.x, fo.y, 7.5))
    # monumento: basamento a gradini e statua di bronzo
    if mo:
        U["pietra_fontana"].cubo((mo.x, mo.y, 0.3), (4.4, 4.4, 0.5))
        U["pietra_fontana"].cubo((mo.x, mo.y, 0.8), (2.6, 2.6, 3.2))
        U["pietra_fontana"].cubo((mo.x, mo.y, 4.0), (3.0, 3.0, 0.3))
        U["bronzo"].cubo((mo.x, mo.y, 4.3), (0.9, 0.7, 1.9))
        U["bronzo"].palla((mo.x, mo.y, 6.45), 0.32, 1.1)
        OSTACOLI.append((mo.x, mo.y, 3.0))
    # alberi
    n = [0, 0, 0]
    passo = 6.0
    for i in range(int(-L / 2 / passo) - 1, int(L / 2 / passo) + 2):
        for j in range(int(-W / 2 / passo) - 1, int(W / 2 / passo) + 2):
            q = c + ax * (i * passo + rg.uniform(-2, 2)) + est * (j * passo + rg.uniform(-2, 2))
            if not _dentro_lontano(tuple(q), p, 2.0) or sul_viale(q, 1.2) or su_linea(q, 2.5): continue
            if in_edificio(tuple(q)) or any(dentro(tuple(q), g) for g in giochi): continue
            if fo and (q - fo).length < 13: continue
            if mo and (q - mo).length < 8: continue
            r = rg.random()
            if r < 0.30: palma(q.x, q.y, rg.uniform(7.0, 12.0)); n[0] += 1
            elif r < 0.42: pino(q.x, q.y, rg); n[1] += 1
            else: albero_fitto(q.x, q.y, rg, rg.uniform(7.0, 10.0), palle=2); n[2] += 1
    # siepe lungo il bordo (con i varchi dove entrano i vialetti e le strade)
    for i in range(len(p)):
        a_, b_ = Vector(p[i - 1]), Vector(p[i]); d = b_ - a_; Ld = d.length
        if Ld < 2: continue
        d.normalize(); dn = Vector((-d.y, d.x))
        run = []
        for k in range(int(Ld // 1.5) + 1):
            q = a_ + d * min(k * 1.5, Ld) + dn * 0.8
            if dentro(tuple(q), p) and not sul_viale(q, 0.5) and not su_linea(q, 0.5): run.append(tuple(q))
            else:
                if len(run) > 1: U["siepe"].nastro(run, 0.8, 0.30, 1.2)
                run = []
        if len(run) > 1: U["siepe"].nastro(run, 0.8, 0.30, 1.2)
    print("parco: palme, pini, lecci", n, "fontana" if fo else "", "monumento" if mo else "")


def gazebo(x, y, lato=4.0, rot=0.0, alto=2.5):
    """Gazebo bianco dei dehors (bar del Petruzzelli, Teatro Margherita, Circolo Barion): quattro pali, tetto a
    piramide di tela, due tavolini. Niente numeri casuali."""
    if "telo_gazebo" not in U: U["telo_gazebo"] = Unione("telo_gazebo", (0.93, 0.92, 0.88))
    c = Vector((x, y)); ex = Vector((math.cos(rot), math.sin(rot))); ey = Vector((-ex.y, ex.x)); r = lato / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = c + ex * (sx * (r - 0.25)) + ey * (sy * (r - 0.25))
            U["palo"].cubo((q.x, q.y, 0), (0.09, 0.09, alto), rot)
    ang = [c + ex * (sx * r) + ey * (sy * r) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm = U["telo_gazebo"].bm; top = (x, y, alto + lato * 0.28)
    for i in range(4):
        a, b = ang[i], ang[(i + 1) % 4]
        try: bm.faces.new([bm.verts.new((a.x, a.y, alto)), bm.verts.new((b.x, b.y, alto)), bm.verts.new(top)])
        except ValueError: pass
    for i in range(4):                                   # balza di tela tutto intorno
        a, b = ang[i], ang[(i + 1) % 4]; m = (a + b) / 2; d = b - a
        U["telo_gazebo"].pezzo((m.x, m.y, alto - 0.12), (lato, 0.03, 0.24), math.atan2(d.y, d.x))
    for t in (-1, 1):                                    # tavolini
        q = c + ex * (t * r * 0.42)
        U["ferro"].cubo((q.x, q.y, 0), (0.07, 0.07, 0.72))
        U["telo_gazebo"].cubo((q.x, q.y, 0.72), (0.7, 0.7, 0.04), rot)
    OSTACOLI.append((x, y, r * 0.8))


def ombrellone(x, y, r=1.4):
    """Ombrellone bianco quadrato da bar (palo + tela bassa a piramide)."""
    gazebo_ = U.get("telo_gazebo") or Unione("telo_gazebo", (0.93, 0.92, 0.88))
    U["telo_gazebo"] = gazebo_
    U["palo"].cubo((x, y, 0), (0.06, 0.06, 2.4))
    bm = gazebo_.bm; top = (x, y, 2.75)
    ang = [(x + r * math.cos(k * math.pi / 2 + math.pi / 4), y + r * math.sin(k * math.pi / 2 + math.pi / 4)) for k in range(4)]
    for i in range(4):
        a, b = ang[i], ang[(i + 1) % 4]
        try: bm.faces.new([bm.verts.new((a[0], a[1], 2.3)), bm.verts.new((b[0], b[1], 2.3)), bm.verts.new(top)])
        except ValueError: pass


def costruisci():
    for k, col in FIORI.items():
        if k not in U: U[k] = Unione(k, col)
    if "pietra_fontana" not in U: U["pietra_fontana"] = Unione("pietra_fontana", (0.82, 0.80, 0.74))
    if "acqua_fontana" not in U: U["acqua_fontana"] = Unione("acqua_fontana", (0.10, 0.28, 0.24), rough=0.05)
    if "chioma_fitta" not in U: U["chioma_fitta"] = Unione("chioma_fitta", (0.07, 0.17, 0.06))
    if "verde_parco" not in U: U["verde_parco"] = Unione("verde_parco", (0.17, 0.27, 0.10))
    if "bronzo" not in U: U["bronzo"] = Unione("bronzo", (0.16, 0.20, 0.16), rough=0.4)
    stili = getattr(Z, "GIARDINI_STILE", {})
    rg = random.Random(7373)                                         # giardini con lo stile: un generatore loro
    for q in D["poligoni"]:
        if q["tipo"] != "verde": continue
        a = abs(area(q["p"]))
        stile = next((v for k, v in stili.items() if k in (q.get("nome") or "")), None)
        if stile == "parco":                                         # giardino grande (in suolo.py niente lastricato)
            if (Vector(q["p"][0]) - PIAZZA).length > 200 and any(dettagli(v) for v in q["p"]):
                p = [tuple(v) for v in q["p"]]
                giardino_parco(p if area(p) > 0 else p[::-1], rg)
            continue
        if a < 40 or a > Z.GIARDINO_MIN_AREA: continue
        c = Vector((sum(v[0] for v in q["p"]) / len(q["p"]), sum(v[1] for v in q["p"]) / len(q["p"])))
        if (c - PIAZZA).length < 120: continue                       # aiuole di Largo Adua: già con la siepe
        if not dettagli(c): continue
        if stile:
            p = [tuple(v) for v in q["p"]]
            if area(p) < 0: p = p[::-1]
            {"mezzelune": giardino_mezzelune, "alberato": giardino_alberato}[stile](p, rg)
        else:
            giardino(q)
    for fo in getattr(Z, "FONTANE", []):
        fontana(*fo)
    n = sum(filare(f, rg) for f in getattr(Z, "FILARI", []))
    if n: print("alberi dei filari:", n)
