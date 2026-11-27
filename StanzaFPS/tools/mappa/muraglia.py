# MURAGLIA di Bari Vecchia (linea "mura" di OSM), da Piazza del Ferrarese al Fortino e poi verso San Nicola
# (Google Earth 3D, viste 88 89 96 97; foto dell'utente del bastione della Croce Rossa).
# Le QUOTE: la città vecchia sta IN ALTO. Il lungomare, i prati e i campetti ai piedi delle mura sono alla quota del
# mare; sopra il muro c'è il PIANO DI VIA VENEZIA (lastricato) che arriva fino alle case. La quota sale da ~1 m al
# Ferrarese a ~2,5 m a P30, ~5 m prima del Fortino e ~7 m dopo (QUOTE, misurate col cursore su Google Earth: piazza
# Mercantile/Ferrarese ~6 m, cima delle mura 7 -> 13 m). Nel gioco le case di Bari Vecchia partono da terra:
# il piano di sopra arriva fino al primo muro di casa e, dove si apre un vicolo, scende in rampa. Dove dietro le mura
# non ci sono case (Piazza Mercantile e Ferrarese) NON c'è un terrazzo: la piazza sale piano piano fino alla cima
# delle mura (RAMPA_PIAZZA), come su Earth. z_suolo(pt) dà la quota del piano in un punto (per le cose appoggiate).
# Il muro: nucleo di pietra, SCARPA inclinata verso il mare, cordone, parapetto bianco in cima.
# Niente numeri casuali (gli ombrelloni dei ristoranti su Via Venezia hanno un loro generatore).
from mappa.base import *
from mappa.speciali.romanico import unione_pietra, pianta_nome

# (punto vicino alla linea delle mura, altezza del piano di sopra in m): in mezzo si interpola
QUOTE = [((-341.5, 393.0), 0.5), ((-341.0, 415.0), 1.0), ((-327.0, 452.0), 1.8), ((-321.0, 461.0), 2.3),
         ((-315.0, 472.0), 2.6), ((-305.0, 483.0), 3.2), ((-290.0, 490.0), 3.6), ((-274.0, 498.0), 4.3),
         ((-258.0, 507.0), 5.0), ((-236.4, 518.0), 6.0), ((-212.1, 523.6), 6.8), ((-236.9, 548.3), 7.2),
         ((-288.4, 564.9), 7.2), ((-330.8, 618.8), 7.0), ((-441.9, 745.1), 7.0)]
FINE_Y = 830.0                 # più a nord la Muraglia non si fa
SCARPA = 0.25                  # pendenza della scarpa (1 su 4)
LARGO_MAX = 9.0                # piano di sopra largo al massimo così, poi scende in rampa
RAMPA_PIAZZA = 6.5             # dove dietro le mura non c'è una casa vicina (piazze, vicoli): metri per ogni metro di quota
PIANO_PIAZZA = 2.0             # lì il piano in cima è largo così, poi scende piano piano verso la piazza
PASSO = 2.0


def linea():
    """La linea delle mura (dal Ferrarese verso nord), il mare a destra; tagliata a FINE_Y."""
    for l in D["linee"]:
        if l["tipo"] != "mura": continue
        out = []
        for v in l["p"]:
            if v[1] > FINE_Y: break
            out.append(Vector(v))
        return out
    return []


MURA = linea()
_S = [0.0]
for _a, _b in zip(MURA, MURA[1:]): _S.append(_S[-1] + (_b - _a).length)


def _s_di(pt):
    """Metri lungo le mura del punto della linea più vicino a pt (e la distanza)."""
    pt = Vector(pt[:2]); best = (1e9, 0.0)
    for i, (a, b) in enumerate(zip(MURA, MURA[1:])):
        d = b - a; L2 = d.length_squared or 1e-9
        t = max(0.0, min(1.0, (pt - a).dot(d) / L2))
        dist = (a + d * t - pt).length
        if dist < best[0]: best = (dist, _S[i] + t * d.length)
    return best[1], best[0]


_QS = sorted((_s_di(p)[0], h) for p, h in QUOTE)


def quota_s(s):
    if s <= _QS[0][0]: return _QS[0][1]
    for (s0, h0), (s1, h1) in zip(_QS, _QS[1:]):
        if s <= s1: return h0 + (h1 - h0) * (s - s0) / max(1e-6, s1 - s0)
    return _QS[-1][1]


def quota(pt):
    """Altezza del piano di sopra delle mura nel punto delle mura più vicino a pt, e distanza dalle mura."""
    s, dist = _s_di(pt)
    return quota_s(s), dist


def _faccia(u, vs):
    bm = U[u].bm
    try: bm.faces.new([bm.verts.new(v) for v in vs])
    except ValueError: pass


_PEZZI = None


def _casa_fn():
    vicini = [q["p"] for q in EDIFICI
              if min(dist_seg(q["p"][0], a, b) for a, b in zip(MURA, MURA[1:])) < 45]
    return lambda pt: any(dentro(pt, p) for p in vicini)


def pezzi():
    """I pezzi di mura da 2 m (calcolati una volta): centro, direzione, verso il mare, quota, larghezza del piano in
    cima (fino alla casa) e lunghezza della rampa che scende verso la città."""
    global _PEZZI
    if _PEZZI is not None: return _PEZZI
    _PEZZI = []
    if len(MURA) < 2: return _PEZZI
    fortino = pianta_nome("Fortino Sant'Antonio")
    casa = _casa_fn()
    for i, (a, b) in enumerate(zip(MURA, MURA[1:])):
        dv = b - a; L = dv.length
        if L < 0.5: continue
        d = dv.normalized(); fu = Vector((d.y, -d.x))                              # fu = verso il mare
        t = 0.0
        while t < L:
            t1 = min(L, t + PASSO)
            c = a + d * ((t + t1) / 2); lt = t1 - t
            t = t1
            if fortino and dentro(tuple(c), fortino): continue
            if su_strada(tuple(c), 0.5): continue                                     # varco di una strada
            h = quota_s(_S[i] + (c - a).length)
            r = 0.0; contro_casa = False
            while r < LARGO_MAX:
                if casa(tuple(c - fu * (1.3 + r + 0.25))): contro_casa = True; break
                r += 0.5
            if contro_casa: rampa = 0.0                                               # Via Venezia: piano fino alla casa
            else:
                r = min(r, PIANO_PIAZZA)                                              # piazza: sale piano piano
                lr = h * RAMPA_PIAZZA; k = 0.0
                while k < lr and not casa(tuple(c - fu * (1.3 + r + k + 0.5))): k += 0.5
                rampa = k if h >= 0.3 else 0.0
            _PEZZI.append({"c": c, "d": d, "fu": fu, "lt": lt, "h": h, "piano": r, "rampa": rampa})
    return _PEZZI


def z_suolo(pt):
    """Quota del piano delle mura (o della sua rampa) nel punto pt; 0 fuori."""
    pt = Vector(pt[:2]); best = 0.0
    for q in pezzi():
        v = pt - q["c"]
        if abs(v.dot(q["d"])) > q["lt"] / 2 + 0.05: continue
        b = -v.dot(q["fu"]) - 1.3
        if b < -1.6: continue
        h = q["h"]
        if b <= q["piano"]: z = h
        elif b <= q["piano"] + q["rampa"]: z = h * (1 - (b - q["piano"]) / (h * RAMPA_PIAZZA))
        else: continue
        best = max(best, z)
    return best


def costruisci():
    if len(MURA) < 2: return
    u = unione_pietra("facciata_mura", (0.78, 0.75, 0.68))
    if "cornice_mura" not in U: U["cornice_mura"] = Unione("cornice_mura", (0.84, 0.80, 0.70))
    if "piazza_mura" not in U:
        U["piazza_mura"] = Unione("piazza_mura", (0.80, 0.77, 0.70))          # lastricato di Via Venezia
        con_texture(U["piazza_mura"], "chianche", 2.5, True)
    fortino = pianta_nome("Fortino Sant'Antonio")
    casa = _casa_fn()
    an = math.atan(SCARPA)
    n = 0; n_rampe = 0
    for q in pezzi():
        c, d, fu, lt, h, r = q["c"], q["d"], q["fu"], q["lt"], q["h"], q["piano"]
        if not dettagli(tuple(c)): continue
        rot = math.atan2(d.y, d.x)
        # muro: nucleo, scarpa verso il mare, cordone, cimasa, parapetto bianco
        U[u].pezzo((c.x, c.y, h / 2), (lt + 0.05, 2.6, h), rot)
        cs = c + fu * (1.3 + 0.45 + h / 2 * SCARPA)
        rx = an if fu.dot(Vector((-d.y, d.x))) > 0 else -an
        U[u].pezzo((cs.x, cs.y, h * 0.42), (lt + 0.05, 0.9, h * 0.84 / math.cos(an)), rot, rx)
        cc = c + fu * 1.35
        U["cornice_mura"].pezzo((cc.x, cc.y, h * 0.84), (lt + 0.05, 0.45, 0.35), rot)
        U["cornice_mura"].pezzo((c.x, c.y, h + 0.08), (lt + 0.05, 2.9, 0.16), rot)
        qp = c + fu * 1.12
        U["cornice_mura"].pezzo((qp.x, qp.y, h + 0.16 + 0.5), (lt + 0.05, 0.32, 1.0), rot)
        n += 1
        e0, e1 = c - d * (lt / 2 + 0.03), c + d * (lt / 2 + 0.03)
        if r > 0.2:                                                                    # piano in cima
            quad = [tuple(e0 - fu * 1.25), tuple(e1 - fu * 1.25), tuple(e1 - fu * (1.3 + r)), tuple(e0 - fu * (1.3 + r))]
            if area(quad) < 0: quad = quad[::-1]
            U[u].prisma(quad, 0.0, h, tetto=U["piazza_mura"])
        if q["rampa"] > 0.4:
            # la piazza che sale dolcemente fino in cima alle mura
            k = q["rampa"]; z1 = max(0.0, h * (1 - k / (h * RAMPA_PIAZZA)))
            r0, r1 = 1.3 + r, 1.3 + r + k
            A0, A1 = e0 - fu * r0, e1 - fu * r0
            B0, B1 = e0 - fu * r1, e1 - fu * r1
            top = [(A0.x, A0.y, h), (A1.x, A1.y, h), (B1.x, B1.y, z1), (B0.x, B0.y, z1)]
            if Vector((A1 - A0)).cross(Vector((B0 - A0))) < 0: top = top[::-1]
            _faccia("piazza_mura", top)
            for P0, P1 in ((A0, B0), (A1, B1)):                                         # fianchi
                _faccia(u, [(P0.x, P0.y, 0), (P1.x, P1.y, 0), (P1.x, P1.y, z1), (P0.x, P0.y, h)])
            if z1 > 0.05: _faccia(u, [(B0.x, B0.y, 0), (B1.x, B1.y, 0), (B1.x, B1.y, z1), (B0.x, B0.y, z1)])
            n_rampe += 1
    # ombrelloni dei ristoranti sul piano di Via Venezia (dove è largo), un suo generatore
    from mappa.giardini import ombrellone
    rd = random.Random(8080); n_omb = 0
    for i, (a, b) in enumerate(zip(MURA, MURA[1:])):
        dv = b - a; L = dv.length
        if L < 6: continue
        d = dv.normalized(); fu = Vector((d.y, -d.x))
        t = 3.0
        while t < L - 3:
            c = a + d * t; t += rd.uniform(6.0, 11.0)
            if not dettagli(tuple(c)) or rd.random() < 0.45: continue
            q = c - fu * 4.0
            if fortino and dentro(tuple(q), fortino): continue
            if any(casa(tuple(q + v)) for v in (fu * 2, -fu * 2, d * 1.6, -d * 1.6, -fu * 3)): continue
            h = quota_s(_S[i] + t)
            if z_suolo(q) < h - 0.05: continue                                  # solo sul piano, non sulla rampa
            ombrellone_alto(q, h, rd)
            n_omb += 1
    print("Muraglia: pezzi", n, "- rampe verso piazze e vicoli", n_rampe, "- ombrelloni su Via Venezia", n_omb)


def ombrellone_alto(q, h, rd):
    """Ombrellone bianco quadrato coi tavolini, appoggiato sul piano a quota h."""
    gaz = U.get("telo_gazebo") or Unione("telo_gazebo", (0.93, 0.92, 0.88))
    U["telo_gazebo"] = gaz
    r = 1.5
    U["palo"].cubo((q.x, q.y, h), (0.06, 0.06, 2.4))
    top = (q.x, q.y, h + 2.75)
    ang = [(q.x + r * math.cos(k * math.pi / 2 + math.pi / 4), q.y + r * math.sin(k * math.pi / 2 + math.pi / 4)) for k in range(4)]
    for k in range(4):
        p0, p1 = ang[k], ang[(k + 1) % 4]
        _faccia("telo_gazebo", [(p0[0], p0[1], h + 2.3), (p1[0], p1[1], h + 2.3), top])
    for s in (-0.8, 0.8):
        U["legno_tavoli" if "legno_tavoli" in U else "pietra"].pezzo((q.x + s, q.y, h + 0.75), (0.7, 0.7, 0.05), rd.uniform(0, 1))
        U["ferro"].cubo((q.x + s, q.y, h), (0.07, 0.07, 0.72))
    OSTACOLI.append((q.x, q.y, 2.0))
