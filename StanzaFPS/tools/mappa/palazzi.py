# PALAZZI "normali" (Liberty) per tutti gli edifici di OSM: prisma + tetto, cornicione, fascia sopra
# il piano terra, serrande o portoni al piano terra, finestre con persiane aperte e balconi ai piani alti.
# I palazzi rifatti dalle foto sono in speciali/ (qui si salta la loro pianta: SPECIALI_POLI).
# DETTAGLI (con un generatore casuale per palazzo, rd: non sposta le estrazioni di prima): zoccolo di pietra,
# grondaie, davanzali e architravi, ringhiere di ferro, condizionatori, vetrine, tende da sole e insegne dei
# negozi; sul tetto parapetto, torrino delle scale, antenne, pannelli/cisterne dell'acqua calda.
from mappa.base import *
from mappa.base import _dist_bordo

PIANO = 3.4          # altezza di un piano


def palazzo(q, col, pers="persiana", vetro=None, stile=None):
    """vetro = (z0, z1): fascia di vetrate tutto intorno (es. primo piano del palazzo del McDonald's).
    stile (voce di PALAZZI_RITOCCHI): "moderno" = palazzo del dopoguerra (finestre larghe senza persiane, con le
    tapparelle, balconi col parapetto pieno scuro); "coppi" = tetto a padiglione di coppi rossi."""
    p = q["p"]; h = q["h"]; stile = stile or {}
    U[col].prisma([tuple(v) for v in p], 0.0, h, tetto=U["tetto"])
    if h >= 6 and not stile.get("coppi"): pavimento_tetto(p, h, col)
    if h < 6: return
    lontano = not any(dettagli(v) for v in p)          # fuori dall'area giocabile: solo lungo i corridoi
    # Via Sparano e corridoi (giro di Mauro Cars): solo i muri che guardano la via (il dietro resta liscio); un suo
    # generatore, così i numeri casuali del resto della mappa non si spostano
    solo = solo_facciata(q) or lontano
    corr = muri_corridoio(p) if solo else {}           # {muro: metri dalla pista}
    if solo:
        viste = (set() if lontano else muri_visti(p)) | set(corr)
        if not viste: return
    rg = random.Random(int(p[0][0] * 97) * 3 + int(p[0][1] * 89)) if solo else random
    piani = int((h - 1.5) // PIANO)
    balconi = rg.random() < 0.7
    rd = random.Random(int(p[0][0] * 131) * 7 + int(p[0][1] * 71))
    # tutti i dettagli: vicino ai centri, in Via Sparano, a meno di CORRIDOI_FACCIATA_LARGO metri dalla pista di
    # Mauro Cars (più lontano, in fondo alle vie, solo finestre e balconi)
    ricco = ricchezza(p) or (solo and not lontano) or any(
        v < getattr(Z, "CORRIDOI_FACCIATA_LARGO", 45) for v in corr.values())
    sti = stile_di(q, stile)                           # catalogo stili (Z.STILI_PESI)
    rw = random.Random(int(p[0][0] * 61) * 5 + int(p[0][1] * 43))   # scelte delle finestre (suo generatore)
    telaio = "fin_legno" if rw.random() < 0.4 else "fin_chiara"     # stesso telaio in tutto il palazzo
    # tetto di coppi: dove lo dicono le foto, e su un palazzo basso su cinque vicino a dove si gioca (un suo
    # generatore: il resto non si sposta)
    coppi = stile.get("coppi") or (h <= 13.5 and ricco and
                                   random.Random(int(p[0][0] * 17) * 5 + int(p[0][1] * 13)).random() < 0.2)
    tetto(p, h, col, rd, ricco and not solo, coppi and not solo)
    n_pt = len(p)
    for i in range(n_pt):
        a, b = Vector(p[i]), Vector(p[(i + 1) % n_pt])
        d = b - a; L = d.length
        if L < 4: continue
        d.normalize()
        fuori = Vector((d.y, -d.x))                    # poligoni in senso antiorario: fuori a destra
        mid = (a + b) / 2 + fuori * 1.5
        if in_edificio(mid): continue                  # muro attaccato a un altro palazzo
        if solo and i not in viste: continue           # Via Sparano: muro che non si vede dalla via
        rot = math.atan2(d.y, d.x)
        # zoccolo di pietra scura e grondaia sullo spigolo
        c = (a + b) / 2 + fuori * 0.05
        U["zoccolo"].pezzo((c.x, c.y, 0.45), (L, 0.12, 0.9), rot)
        g = a + d * 0.2 + fuori * 0.1
        U["grondaia"].cubo((g.x, g.y, 0.0), (0.12, 0.12, h - 0.5), rot)
        if vetro:                                      # fascia di vetrate (con montanti) davanti al muro
            c = (a + b) / 2 + fuori * 0.12
            U["finestra"].pezzo((c.x, c.y, (vetro[0] + vetro[1]) / 2), (L, 0.06, vetro[1] - vetro[0]), rot)
            for t in range(0, int(L), 2):
                cm = a + d * t + fuori * 0.16
                U["cornice"].pezzo((cm.x, cm.y, (vetro[0] + vetro[1]) / 2), (0.08, 0.06, vetro[1] - vetro[0]), rot)
        # cornicione in cima (sottile nei palazzi moderni) e fascia sopra il piano terra
        for z, hh, sporg in ((h - 0.3, 0.3, 0.12) if sti in ("moderno", "anni70") else (h - 0.5, 0.5, 0.35),
                             (4.2, 0.35, 0.15)):
            c = (a + b) / 2 + fuori * (sporg / 2)
            U["cornice"].pezzo((c.x, c.y, z + hh / 2), (L, sporg + 0.02, hh), rot)
        cols = int(L // 3.6)
        if cols < 1: continue
        marg = (L - cols * 3.6) / 2
        if not any(dentro(tuple((a + b) / 2 - fuori * 1.0), sp) for sp in SPECIALI_POLI):
            facciata_stile(a, b, d, fuori, rot, L, h, piani, sti, ricco, balconi)
        for k in range(cols):
            c0 = a + d * (marg + 1.8 + k * 3.6)
            if any(dentro(tuple(c0 - fuori * 1.0), sp) for sp in SPECIALI_POLI): continue
            # piano terra: serrande dei negozi o portoni di legno (foto 02, 03, 07, 08)
            c = c0 + fuori * 0.04
            if rg.random() < 0.2:
                U["portone"].pezzo((c.x, c.y, 1.6), (1.8, 0.06, 3.2), rot)
                ca = c0 + fuori * 0.1                  # cornice di pietra del portone
                U["cornice"].pezzo((ca.x, ca.y, 3.35), (2.3, 0.15, 0.3), rot)
                for s_ in (-1.0, 1.0):
                    cs = ca + d * s_
                    U["cornice"].pezzo((cs.x, cs.y, 1.6), (0.25, 0.15, 3.2), rot)
            elif ricco:
                negozio(c0, d, fuori, rot, rd)
            else:
                U["serranda"].pezzo((c.x, c.y, 1.5), (2.6, 0.06, 3.0), rot)
            for f in range(1, piani):
                z = 4.6 + (f - 1) * PIANO
                if z + 2.4 > h - 0.6: break
                ha_balcone = balconi and (f % 2 == 1 or k % 2 == 0)
                if sti == "moderno":
                    finestra_moderna(c0, d, fuori, rot, z, ha_balcone and k % 3 != 2, rd, rw)
                    continue
                if sti == "anni70":                    # balconi continui disegnati in facciata_stile()
                    finestra_moderna(c0, d, fuori, rot, z, False, rd, rw, porta=balconi and f % 2 == 1)
                    continue
                ultimo = f == piani - 1 or z + PIANO + 2.4 > h - 0.6
                continuo = sti == "ottocento" and balconi and f == 1     # balcone lungo del piano nobile
                c = c0 + fuori * 0.04
                if rw.random() < 0.22:                 # persiane chiuse
                    U[pers].pezzo((c.x, c.y, z + 1.15), (1.3, 0.05, 2.3), rot)
                else:
                    arco = sti == "liberty" and ultimo and ricco
                    if arco: nome = "fin_arco"
                    elif rw.random() < 0.25: nome = "fin_tenda"
                    else: nome = telaio
                    quadro(f"{nome}{rw.randrange(2)}", c0, d, fuori, 1.25, 2.5 if arco else 2.3, z, sporg=0.05)
                    c = c0 + fuori * 0.06
                    for s in (-0.95, 0.95):            # persiane aperte ai lati
                        cs = c + d * s
                        U[pers].pezzo((cs.x, cs.y, z + 1.15), (0.6, 0.05, 2.3), rot)
                if ha_balcone and not continuo:
                    cb = c0 + fuori * 0.45
                    U["cornice"].pezzo((cb.x, cb.y, z - 0.05), (1.9, 0.9, 0.15), rot)
                if not ricco:                          # lontano da Largo Adua: balaustra piena, niente altro
                    if ha_balcone and not continuo:
                        cr = c0 + fuori * 0.88
                        U["cornice"].pezzo((cr.x, cr.y, z + 0.5), (1.9, 0.08, 0.95), rot)
                    continue
                if sti == "ottocento" and f == 1:      # frontone triangolare sul piano nobile
                    quadro("timpano", c0, d, fuori, 1.9, 0.55, z + 2.4, sporg=0.12)
                    ca = c0 + fuori * 0.1
                    U["cornice"].pezzo((ca.x, ca.y, z + 2.38), (1.7, 0.16, 0.1), rot)
                elif not (sti == "liberty" and ultimo):
                    ca = c0 + fuori * 0.1              # architrave sopra la finestra
                    U["cornice"].pezzo((ca.x, ca.y, z + 2.45), (1.6, 0.14, 0.28), rot)
                if ha_balcone and not continuo:
                    ringhiera(c0, d, fuori, rot, z)
                elif not continuo:
                    cv = c0 + fuori * 0.12             # davanzale
                    U["cornice"].pezzo((cv.x, cv.y, z - 0.04), (1.55, 0.24, 0.1), rot)
                if rd.random() < 0.1:                  # condizionatore accanto alla finestra
                    cc = c0 + d * 1.55 * rd.choice((-1, 1)) + fuori * 0.2
                    U["clima"].pezzo((cc.x, cc.y, z + 0.4), (0.8, 0.3, 0.55), rot)


# ---------------------------------------------------------------- CATALOGO STILI (27/11/2026)
# Ogni palazzo normale ha uno stile; cambia facciata, piano terra, finestre, balconi e cornicione:
#   ottocento = Murattiano: piano terra a bugnato, lesene agli spigoli, marcapiani, balcone lungo e frontoni
#               triangolari al piano nobile (1° piano), fascia con le mensole sotto il cornicione
#   liberty   = primo Novecento: bugnato, fascia decorata a fiori, balconcini, finestre ad arco all'ultimo piano
#   moderno   = dopoguerra: piano terra in lastre di travertino, finestre larghe con tapparelle, cornice sottile
#   anni70    = palazzina: fasce di mattoncini tra i piani, balconi lunghi a piani alterni, cornice sottile
# Come si sceglie: "stile" (o "moderno") nel ritocco del palazzo; sennò a caso dalla posizione, coi pesi di
# Z.STILI_PESI ("basso" = sotto 22 m, "alto" = da 22 m). Finestre e fasce sono disegnate in mappa_insegne.py.
STILI = ("ottocento", "liberty", "moderno", "anni70")


def stile_di(q, stile):
    if stile.get("stile") in STILI: return stile["stile"]
    if stile.get("moderno"): return "moderno"
    if stile: return "ottocento"                       # palazzi ritoccati dalle foto: come prima
    p = q["p"]
    pesi = getattr(Z, "STILI_PESI", {}).get("alto" if q["h"] >= 22 else "basso", {"ottocento": 1})
    r = random.Random(int(p[0][0] * 53) * 11 + int(p[0][1] * 47)).random() * sum(pesi.values())
    for k, w in pesi.items():
        r -= w
        if r < 0: return k
    return "ottocento"


def piani_di(h, piani):
    """Quote dei piani con le finestre (come il giro delle campate in palazzo())."""
    out = []
    for f in range(1, piani):
        z = 4.6 + (f - 1) * PIANO
        if z + 2.4 > h - 0.6: break
        out.append((f, z))
    return out


def facciata_stile(a, b, d, fuori, rot, L, h, piani, sti, ricco, balconi):
    """Le cose dello stile che vanno su TUTTO il muro (non per campata): bugnato o travertino al piano terra,
    lesene, marcapiani, fregio sotto il cornicione, balconi lunghi. Quasi tutto rettangoli con texture."""
    c = (a + b) / 2
    zs = piani_di(h, piani)
    if sti == "ottocento" and balconi and zs:          # balcone lungo del piano nobile (anche lontano)
        z = zs[0][1]; Lb = L - 1.2
        cb = c + fuori * 0.5
        U["cornice"].pezzo((cb.x, cb.y, z - 0.06), (Lb, 1.0, 0.16), rot)
        cr = c + fuori * 0.96
        if ricco:
            U["ferro"].pezzo((cr.x, cr.y, z + 0.97), (Lb, 0.07, 0.06), rot)
            quadro("ringhiera_bacchette", cr, d, fuori, Lb, 0.82, z + 0.13, rip=(Lb / 1.9, 1.0), sporg=0.0)
        else:
            U["cornice"].pezzo((cr.x, cr.y, z + 0.5), (Lb, 0.08, 0.95), rot)
    if sti == "anni70" and zs:                         # balconi lunghi ai piani dispari, mattoncini ai pari
        for f, z in zs:
            if balconi and f % 2 == 1:
                cb = c + fuori * 0.6; Lb = L - 0.8
                U["cornice"].pezzo((cb.x, cb.y, z - 0.08), (Lb, 1.2, 0.18), rot)
                cr = c + fuori * 1.18
                U["ferro"].pezzo((cr.x, cr.y, z + 0.5), (Lb, 0.05, 0.95), rot)
            elif ricco:
                quadro("clinker", c, d, fuori, L, 0.55, z - 0.75, rip=(L / 2.0, 1.0), sporg=0.02)
    if not ricco: return
    if sti in ("ottocento", "liberty"):
        quadro("bugnato_liberty", c, d, fuori, L, 3.3, 0.9, rip=(L / 3.2, 3.3 / 3.2), sporg=0.015)
        alto = 0.6 if sti == "liberty" else 0.4
        quadro("fregio_liberty" if sti == "liberty" else "fregio_mensole", c, d, fuori, L, alto,
               h - 0.5 - alto, rip=(L / 1.6, 1.0), sporg=0.02)
        hl = h - 0.5 - alto - 4.55
        if hl > 1:
            for t in (0.3, L - 0.3):                   # lesene agli spigoli
                quadro("cantonale_liberty", a + d * t, d, fuori, 0.6, hl, 4.55, rip=(1.0, hl / 3.2), sporg=0.03)
        if sti == "ottocento":                         # marcapiano sotto ogni piano
            for f, z in zs[1:]:
                cm = c + fuori * 0.06
                U["cornice"].pezzo((cm.x, cm.y, z - 0.35), (L, 0.12, 0.14), rot)
    elif sti == "moderno":
        quadro("rivestimento_marmo", c, d, fuori, L, 3.3, 0.9, rip=(L / 2.0, 3.3 / 2.0), sporg=0.015)


def finestra_moderna(c0, d, fuori, rot, z, balcone, rd, rw=None, porta=False):
    """Palazzo del dopoguerra (P35, P37 su Corso Cavour): riquadro chiaro, vetro largo, tapparella a volte
    abbassata, davanzale; balcone con la soletta e il parapetto pieno scuro. porta = portafinestra su un
    balcone lungo (anni70). Il vetro è disegnato (fin_moderna*), rw = generatore delle finestre."""
    c = c0 + fuori * 0.03
    U["cornice"].pezzo((c.x, c.y, z + 1.45), (2.0, 0.06, 1.95), rot)
    alta = balcone or porta
    quadro(f"fin_moderna{rw.randrange(2) if rw else 0}", c0, d, fuori, 1.6, 2.3 if alta else 1.6,
           z + 0.0 if alta else z + 0.6, sporg=0.07)
    giu = rd.choice((0.0, 0.0, 0.3, 0.6))
    if giu:
        c = c0 + fuori * 0.09
        U["tapparella"].pezzo((c.x, c.y, z + 2.2 - giu * 0.8), (1.6, 0.03, giu * 1.6), rot)
    if balcone:
        c = c0 + fuori * 0.5
        U["cornice"].pezzo((c.x, c.y, z - 0.08), (2.6, 1.0, 0.16), rot)
        c = c0 + fuori * 0.97
        U["ferro"].pezzo((c.x, c.y, z + 0.5), (2.6, 0.05, 0.95), rot)
        for s in (-1.28, 1.28):
            cs = c0 + d * s + fuori * 0.5
            U["ferro"].pezzo((cs.x, cs.y, z + 0.5), (0.05, 1.0, 0.95), rot)
    elif not porta:
        c = c0 + fuori * 0.12
        U["cornice"].pezzo((c.x, c.y, z + 0.57), (2.05, 0.22, 0.1), rot)


def tetto_coppi(p, h):
    """Tetto a padiglione di coppi rossi sul rettangolo del palazzo (solo se la pianta è quasi un rettangolo)."""
    c = Vector((sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p)))
    i = max(range(len(p)), key=lambda k: (Vector(p[k]) - Vector(p[k - 1])).length)
    ax = (Vector(p[i]) - Vector(p[i - 1])).normalized(); nx = Vector((-ax.y, ax.x))
    us = [(Vector(v) - c).dot(ax) for v in p]; vs = [(Vector(v) - c).dot(nx) for v in p]
    L, W = max(us) - min(us), max(vs) - min(vs)
    if L * W < 1 or abs(area(p)) / (L * W) < 0.82: return False
    c = c + ax * (max(us) + min(us)) / 2 + nx * (max(vs) + min(vs)) / 2
    if W > L: ax, nx, L, W = nx, -ax, W, L
    L += 0.7; W += 0.7                                         # gronda
    alto = min(W / 2 * 0.45, 3.5)
    P = lambda u, v, z: tuple(c + ax * u + nx * v) + (z,)
    A, B, C, D = P(-L / 2, -W / 2, h), P(L / 2, -W / 2, h), P(L / 2, W / 2, h), P(-L / 2, W / 2, h)
    a, b = P(-L / 2 + W / 2, 0, h + alto), P(L / 2 - W / 2, 0, h + alto)
    bm = U["tetto_coppi"].bm
    for f in ([A, B, b, a], [C, D, a, b], [D, A, a], [B, C, b]):
        try: bm.faces.new([bm.verts.new(v) for v in f])
        except ValueError: pass
    for q0, q1 in ((a, b), (A, a), (B, b), (C, b), (D, a)):     # colmi e displuvi più chiari
        m = [(q0[k] + q1[k]) / 2 for k in range(3)]
        dx, dy, dz = q1[0] - q0[0], q1[1] - q0[1], q1[2] - q0[2]
        Lh = math.hypot(dx, dy)
        U["colmo_coppi"].pezzo(m, (0.28, math.hypot(Lh, dz), 0.14), math.atan2(dy, dx) - math.pi / 2, math.atan2(dz, Lh))
    U["cornice"].nastro([A[:2], B[:2], C[:2], D[:2], A[:2]], 0.3, h - 0.25, h + 0.02)
    return True


def ringhiera(c0, d, fuori, rot, z):
    """Ringhiera di ferro del balcone (foto 09, 20, dettagli/1 foto 3). LEGGERA (27/11/2026): in 3D solo il
    corrimano (solido nel gioco); bacchette, traversi e fianchi sono rettangoli con la texture trasparente
    (mappa_insegne.py: ringhiera_bacchette / ringhiera_fianco): 18 triangoli invece di 108, e 13 bacchette invece di 5."""
    cr = c0 + fuori * 0.86
    U["ferro"].pezzo((cr.x, cr.y, z + 0.97), (1.9, 0.07, 0.06), rot)
    quadro("ringhiera_bacchette", cr, d, fuori, 1.9, 0.82, z + 0.13, sporg=0.0)
    for t in (-0.92, 0.92):                            # fianchi
        cf = c0 + d * t + fuori * 0.45
        quadro("ringhiera_fianco", cf, fuori, d * (1 if t > 0 else -1), 0.85, 0.82, z + 0.13, sporg=0.0)


TENDE = ["tenda_verde", "tenda_rossa", "tenda_blu", "tenda_crema", "tenda_righe"]
INSEGNE = ["insegna_rossa", "insegna_blu", "insegna_verde", "insegna_bianca", "insegna_nera"]


def negozio(c0, d, fuori, rot, rd):
    """Piano terra di una campata: serranda oppure vetrina; a volte insegna e tenda da sole."""
    c = c0 + fuori * 0.04
    if rd.random() < 0.3:                              # vetrina col telaio scuro
        U["finestra"].pezzo((c.x, c.y, 1.55), (2.5, 0.06, 2.9), rot)
        ci = c0 + fuori * 0.08
        for z, hh in ((0.05, 0.1), (3.0, 0.1), (2.35, 0.06)):
            U["infisso"].pezzo((ci.x, ci.y, z + hh / 2), (2.6, 0.06, hh), rot)
        for t in (-1.27, 0.0, 1.27):
            cm = ci + d * t
            U["infisso"].pezzo((cm.x, cm.y, 1.55), (0.07, 0.06, 3.0), rot)
    else:
        U["serranda"].pezzo((c.x, c.y, 1.5), (2.6, 0.06, 3.0), rot)
    if rd.random() < 0.35:                             # insegna sopra
        ci = c0 + fuori * 0.12
        U[rd.choice(INSEGNE)].pezzo((ci.x, ci.y, 3.55), (2.4, 0.15, 0.55), rot)
        cl = c0 + fuori * 0.21
        U["luce"].pezzo((cl.x, cl.y, 3.4), (1.8, 0.03, 0.05), rot)
    elif rd.random() < 0.3:                            # tenda da sole inclinata
        ct = c0 + fuori * 0.7
        U[rd.choice(TENDE)].pezzo((ct.x, ct.y, 3.25), (2.7, 1.45, 0.05), rot, 0.45)
        cb = c0 + fuori * 1.33
        U[rd.choice(TENDE)].pezzo((cb.x, cb.y, 2.82), (2.7, 0.04, 0.3), rot)


_VIE_SF = None


def solo_facciata(q):
    """Palazzo della zona "solo facciata" (Via Sparano, Z.SOLO_FACCIATA_ZONA): centro dentro il poligono."""
    z = getattr(Z, "SOLO_FACCIATA_ZONA", None)
    if not z: return False
    c = (sum(v[0] for v in q["p"]) / len(q["p"]), sum(v[1] for v in q["p"]) / len(q["p"]))
    return dentro(c, z)


def muri_visti(p):
    """Indici dei muri di p che si vedono da Via Sparano: davanti c'è l'area giocabile, oppure una strada
    (traversa) a meno di Z.SOLO_FACCIATA_TRAVERSE metri dall'area giocabile. I muri sui cortili no."""
    global _VIE_SF
    if _VIE_SF is None:
        z = Z.SOLO_FACCIATA_ZONA
        _VIE_SF = [l for l in D["linee"] if l["tipo"] in ("strada", "marciapiede")
                   and any(dentro(tuple(v), z) for v in l["p"])]
    m = getattr(Z, "SOLO_FACCIATA_TRAVERSE", 30)
    out = set()
    for i in range(len(p)):
        a, b = Vector(p[i]), Vector(p[(i + 1) % len(p)])
        d = b - a; L = d.length
        if L < 2: continue
        d.normalize(); fuori = Vector((d.y, -d.x))
        t = min(1.5, L / 2)
        while t < L:
            pt = tuple(a + d * t + fuori * 4.0)
            if dentro(pt, BORDO) or (_dist_bordo(pt) < m and not in_edificio(pt) and any(
                    dist_seg(pt, l["p"][k], l["p"][k + 1]) < l["larg"] / 2 + 3.0
                    for l in _VIE_SF for k in range(len(l["p"]) - 1))):
                out.add(i); break
            t += 3.0
    return out


_CORR = None


def muri_corridoio(p):
    """Muri di p che si vedono dalla pista di Mauro Cars (Z.CORRIDOI_FACCIATA): {indice del muro: distanza}.
    Il punto 4 m fuori dal muro è a meno di Z.CORRIDOI_FACCIATA_VISTA metri dalla linea e fino al punto più vicino
    della linea non c'è un palazzo di mezzo (controllo ogni 4 m, su una griglia di caselle da 10 m)."""
    global _CORR
    linee = getattr(Z, "CORRIDOI_FACCIATA", None)
    if not linee: return {}
    mv = getattr(Z, "CORRIDOI_FACCIATA_VISTA", getattr(Z, "CORRIDOI_FACCIATA_LARGO", 45))
    if _CORR is None:
        segs = [(Vector(l[k]), Vector(l[k + 1])) for l in linee for k in range(len(l) - 1)]
        tutti = [v for l in linee for v in l]
        box = (min(v[0] for v in tutti) - mv - 60, max(v[0] for v in tutti) + mv + 60,
               min(v[1] for v in tutti) - mv - 60, max(v[1] for v in tutti) + mv + 60)
        griglia = {}
        for q in EDIFICI:
            xs = [v[0] for v in q["p"]]; ys = [v[1] for v in q["p"]]
            x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
            if x1 < box[0] or x0 > box[1] or y1 < box[2] or y0 > box[3]: continue
            for ix in range(int(x0 // 10), int(x1 // 10) + 1):
                for iy in range(int(y0 // 10), int(y1 // 10) + 1):
                    griglia.setdefault((ix, iy), []).append((x0, x1, y0, y1, q["p"]))
        _CORR = (segs, box, griglia)
    segs, box, griglia = _CORR
    xs = [v[0] for v in p]; ys = [v[1] for v in p]
    if max(xs) < box[0] or min(xs) > box[1] or max(ys) < box[2] or min(ys) > box[3]: return {}

    def coperto(pt):
        return any(x0 <= pt.x <= x1 and y0 <= pt.y <= y1 and dentro((pt.x, pt.y), pp)
                   for x0, x1, y0, y1, pp in griglia.get((int(pt.x // 10), int(pt.y // 10)), ()))

    out = {}
    for i in range(len(p)):
        a, b = Vector(p[i]), Vector(p[(i + 1) % len(p)])
        d = b - a; L = d.length
        if L < 4: continue
        d.normalize(); fuori = Vector((d.y, -d.x))
        t = min(1.5, L / 2)
        while t < L:
            pt = a + d * t + fuori * 4.0
            t += 3.0
            vic = None
            for s0, s1 in segs:                        # punto più vicino della pista
                ds = s1 - s0; ll = ds.length_squared
                u = 0.0 if ll == 0 else max(0.0, min(1.0, (pt - s0).dot(ds) / ll))
                v = s0 + ds * u
                if vic is None or (v - pt).length < (vic - pt).length: vic = v
            dd = (vic - pt).length
            if dd > mv or (i in out and out[i] <= dd): continue
            n = max(1, int(dd // 4))
            if not any(coperto(pt + (vic - pt) * (k / n)) for k in range(n)):
                out[i] = dd
    return out


def _dentro_lontano(pt, p, m):
    return dentro(pt, p) and all(dist_seg(pt, p[i - 1], p[i]) > m for i in range(len(p)))


def ricchezza(p):
    """Dettagli completi (ringhiere a bacchette, vetrine, tende, insegne, antenne...) solo entro Z.RAGGIO_RICCO
    da uno dei Z.CENTRI_RICCHI (partenza, Petruzzelli): lì si gioca e si guarda da vicino. Fuori la versione leggera (GT 710, build veloce)."""
    centri = [Vector(c) for c in getattr(Z, "CENTRI_RICCHI", [getattr(Z, "SPAWN_VICINO_A", (0, 0))])]
    r = getattr(Z, "RAGGIO_RICCO", 130)
    return any((Vector(v) - c).length < r for v in p for c in centri)


def pavimento_tetto(p, h, col):
    """Lastrico solare dei palazzi di tutta la città (Earth 111-114): visti dall'alto i tetti non sono tutti grigio
    chiaro, molti sono di COTTO rosso o di GUAINA grigia; e dove non arrivano i dettagli completi c'è spesso la
    STANZETTA sul tetto (sopraelevazione) col colore del palazzo. Un generatore suo: il resto non si sposta."""
    rt = random.Random(int(p[0][0] * 53) * 11 + int(p[0][1] * 29) + 777)
    r = rt.random()
    if r < 0.20: U["tetto_cotto"].poli([tuple(v) for v in p], h + 0.03)
    elif r < 0.45: U["tetto_guaina"].poli([tuple(v) for v in p], h + 0.03)
    if ricchezza(p) or abs(area(p)) < 150 or rt.random() > 0.45: return
    xs = [v[0] for v in p]; ys = [v[1] for v in p]
    for _ in range(10):
        t = (rt.uniform(min(xs), max(xs)), rt.uniform(min(ys), max(ys)))
        if _dentro_lontano(t, p, 3.0): break
    else: return
    i = max(range(len(p)), key=lambda k: (Vector(p[k]) - Vector(p[k - 1])).length)
    ang = math.atan2(p[i][1] - p[i - 1][1], p[i][0] - p[i - 1][0])
    lx, ly = rt.uniform(4.0, 8.0), rt.uniform(3.0, 4.5)
    U[col].cubo((t[0], t[1], h), (lx, ly, 2.8), ang)
    U["cornice"].cubo((t[0], t[1], h + 2.8), (lx + 0.3, ly + 0.3, 0.2), ang)


def tetto(p, h, col, rd, ricco=True, coppi=False):
    """Parapetto, torrino delle scale, antenne, cisterne / pannelli solari (tetti di Bari); oppure i coppi."""
    if coppi and tetto_coppi(p, h): return
    for i in range(len(p)):
        a, b = p[i - 1], p[i]
        if (Vector(a) - Vector(b)).length > 0.5:
            U["cornice"].nastro([tuple(a), tuple(b)], 0.22, h, h + 0.85)
    if not ricco: return
    xs = [v[0] for v in p]; ys = [v[1] for v in p]
    def punto(m):
        for _ in range(12):
            pt = (rd.uniform(min(xs), max(xs)), rd.uniform(min(ys), max(ys)))
            if _dentro_lontano(pt, p, m): return pt
        return None
    t = punto(2.5)
    if t and rd.random() < 0.75:                       # torrino della scala con porticina
        ang = rd.uniform(0, math.pi)
        U[col].cubo((t[0], t[1], h), (3.0, 2.4, 2.6), ang)
        U["cornice"].cubo((t[0], t[1], h + 2.6), (3.3, 2.7, 0.18), ang)
        dv = Vector((math.cos(ang + math.pi / 2), math.sin(ang + math.pi / 2)))
        cp = Vector(t) + dv * 1.22
        U["portone"].pezzo((cp.x, cp.y, h + 1.05), (0.9, 0.06, 2.1), ang)
    for _ in range(rd.randint(1, 3)):                  # antenne
        a = punto(1.0)
        if not a: continue
        alto = rd.uniform(2.0, 4.0)
        U["ferro"].cubo((a[0], a[1], h), (0.05, 0.05, alto))
        ang = rd.uniform(0, math.pi)
        for z in (alto - 0.2, alto - 0.6):
            U["ferro"].pezzo((a[0], a[1], h + z), (1.2, 0.04, 0.04), ang)
    for _ in range(rd.randint(0, 3)):                  # pannello solare + serbatoio
        a = punto(1.5)
        if not a: continue
        ang = rd.uniform(0, math.pi)
        U["pannello"].pezzo((a[0], a[1], h + 0.6), (2.0, 1.0, 0.06), ang, 0.6)
        dv = Vector((math.cos(ang + math.pi / 2), math.sin(ang + math.pi / 2)))
        cs = Vector(a) + dv * 0.5
        U["cisterna"].pezzo((cs.x, cs.y, h + 1.1), (2.0, 0.55, 0.55), ang)
    if rd.random() < 0.5:                              # condizionatori sul tetto
        a = punto(1.0)
        if a: U["clima"].cubo((a[0], a[1], h), (0.9, 0.4, 0.65), rd.uniform(0, math.pi))
    # lucernario di vetro sul cortile dei palazzi grandi (viste di Google Earth 3D): un suo generatore,
    # così le altre cose del tetto non cambiano
    if abs(area(p)) > 600:
        rl = random.Random(int(p[0][0] * 7) * 13 + int(p[0][1] * 11))
        c = Vector((sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p)))
        if rl.random() < 0.6 and _dentro_lontano(tuple(c), p, 6.0):
            i = max(range(len(p)), key=lambda k: (Vector(p[k]) - Vector(p[k - 1])).length)
            ax = (Vector(p[i]) - Vector(p[i - 1])).normalized(); nx = Vector((-ax.y, ax.x))
            lx, ly = rl.uniform(4.0, 7.0), rl.uniform(2.5, 4.0); al = rl.uniform(0.8, 1.4)
            P = lambda u, v, z: tuple(c + ax * u + nx * v) + (z,)
            a1, b1 = P(-lx / 2 + ly / 2, 0, h + al), P(lx / 2 - ly / 2, 0, h + al)
            A, B, C, D = P(-lx / 2, -ly / 2, h), P(lx / 2, -ly / 2, h), P(lx / 2, ly / 2, h), P(-lx / 2, ly / 2, h)
            if "vetro_lucernario" not in U: U["vetro_lucernario"] = Unione("vetro_lucernario", (0.50, 0.60, 0.64), rough=0.1)
            bm = U["vetro_lucernario"].bm
            for f in ([A, B, b1, a1], [C, D, a1, b1], [D, A, a1], [B, C, b1]):
                try: bm.faces.new([bm.verts.new(v) for v in f])
                except ValueError: pass
            U["cornice"].nastro([tuple(c - ax * lx / 2), tuple(c + ax * lx / 2)], ly + 0.4, h + 0.02)


# ---------------------------------------------------------------- BARI VECCHIA (Google Earth 3D, /dettagli Bari Vecchia)
PERSIANE_BV = ["persiana_bv_verde", "persiana_bv_marrone", "persiana_bv_azzurra", "persiana_bv_verde"]
PANNI = ["panno_bianco", "panno_rosso", "panno_azzurro", "panno_giallo", "panno_bianco"]


def in_bari_vecchia(q):
    z = getattr(Z, "BARI_VECCHIA", None)
    if not z: return False
    c = (sum(v[0] for v in q["p"]) / len(q["p"]), sum(v[1] for v in q["p"]) / len(q["p"]))
    return dentro(c, z)


def casa_vecchia(q, col):
    """Casa di Bari Vecchia: calce bianca o pietra, zoccolo di pietra, al piano terra porte di legno con l'arco
    di pietra, finestrelle con l'inferriata e i "bassi"; ai piani finestre con le persiane verdi o marroni,
    balconcini su mensole con la ringhiera e i vasi; edicole votive sugli spigoli, panni stesi, qualche scaletta
    esterna; sul tetto la terrazza col parapetto, la stanzetta e i fili dei panni. Un suo generatore (rd)."""
    p = q["p"]; h = q["h"]
    U[col].prisma([tuple(v) for v in p], 0.0, h, tetto=U["tetto"])
    if not any(dettagli(v) for v in p): return
    rd = random.Random(int(p[0][0] * 113) * 11 + int(p[0][1] * 59) + 7)
    ricco = ricchezza(p)
    pers = rd.choice(PERSIANE_BV)
    piani = max(1, int((h - 0.6) // 3.4))
    # una casa su quattro col tetto di coppi (Earth 3D: tetti rossi sparsi tra le terrazze bianche)
    if random.Random(int(p[0][0] * 19) * 3 + int(p[0][1] * 23)).random() < 0.25 and tetto_coppi(p, h):
        p_terrazza = False
    else:
        p_terrazza = True
    # terrazza: parapetto, a volte la stanzetta bianca e i fili dei panni
    for i in (range(len(p)) if p_terrazza else ()):
        a, b = p[i - 1], p[i]
        if (Vector(a) - Vector(b)).length > 0.5:
            U[col].nastro([tuple(a), tuple(b)], 0.25, h, h + 1.0)
            U["cornice"].nastro([tuple(a), tuple(b)], 0.32, h + 1.0, h + 1.12)
    xs = [v[0] for v in p]; ys = [v[1] for v in p]
    def punto(m):
        for _ in range(10):
            pt = (rd.uniform(min(xs), max(xs)), rd.uniform(min(ys), max(ys)))
            if _dentro_lontano(pt, p, m): return pt
        return None
    if p_terrazza:
        tetti_bv(p, h, col, pers)
    if ricco and p_terrazza:
        t = punto(2.2)
        if t and rd.random() < 0.55:
            ang = rd.uniform(0, math.pi)
            U[col].cubo((t[0], t[1], h), (2.8, 2.4, 2.5), ang)
            U["cornice"].cubo((t[0], t[1], h + 2.5), (3.0, 2.6, 0.15), ang)
            dv = Vector((math.cos(ang + math.pi / 2), math.sin(ang + math.pi / 2)))
            cp = Vector(t) + dv * 1.22
            U[pers].pezzo((cp.x, cp.y, h + 1.0), (0.85, 0.06, 2.0), ang)
        t = punto(1.5)
        if t and rd.random() < 0.5:                      # filo dei panni sulla terrazza
            ang = rd.uniform(0, math.pi); dv = Vector((math.cos(ang), math.sin(ang)))
            for s in (-1.6, 1.6):
                cq = Vector(t) + dv * s
                U["ferro"].cubo((cq.x, cq.y, h), (0.05, 0.05, 1.8))
            U["ferro"].pezzo((t[0], t[1], h + 1.75), (3.2, 0.02, 0.02), ang)
            for k in range(4):
                cq = Vector(t) + dv * (-1.2 + k * 0.8)
                U[rd.choice(PANNI)].pezzo((cq.x, cq.y, h + 1.4), (0.55, 0.02, 0.65), ang)
    n_pt = len(p); edicola_fatta = False
    for i in range(n_pt):
        a, b = Vector(p[i]), Vector(p[(i + 1) % n_pt])
        d = b - a; L = d.length
        if L < 2.6: continue
        d.normalize(); fuori = Vector((d.y, -d.x))
        if in_edificio((a + b) / 2 + fuori * 1.2): continue
        rot = math.atan2(d.y, d.x)
        c = (a + b) / 2 + fuori * 0.06
        U["zoccolo"].pezzo((c.x, c.y, 0.35), (L, 0.14, 0.7), rot)
        U["cornice"].pezzo((c.x, c.y, h - 0.15), (L, 0.2, 0.3), rot)          # cornicetta sotto la terrazza
        cols = int(L // 3.2)
        if cols < 1: continue
        marg = (L - cols * 3.2) / 2
        scala = cols >= 2 and piani >= 2 and rd.random() < 0.08
        for k in range(cols):
            c0 = a + d * (marg + 1.6 + k * 3.2)
            r_ = rd.random()
            cpt = c0 + fuori * 0.04
            if scala and k == 0:
                pass
            elif r_ < 0.38:                              # porta di legno con l'arco di pietra
                U["portone"].pezzo((cpt.x, cpt.y, 1.25), (1.25, 0.06, 2.5), rot)
                for j in range(7):
                    an = j * math.pi / 6
                    ca = c0 + d * (0.78 * math.cos(an)) + fuori * 0.08
                    U["pietra"].pezzo((ca.x, ca.y, 2.5 + 0.55 * math.sin(an)), (0.42, 0.14, 0.32), rot + an - math.pi / 2)
                for s_ in (-0.78, 0.78):
                    cs = c0 + d * s_ + fuori * 0.08
                    U["pietra"].pezzo((cs.x, cs.y, 1.25), (0.3, 0.14, 2.5), rot)
                if ricco and rd.random() < 0.4:          # vasi di gerani accanto alla porta
                    cv = c0 + d * (1.15 * rd.choice((-1, 1))) + fuori * 0.35
                    U["vaso_bv"].cubo((cv.x, cv.y, 0.0), (0.4, 0.4, 0.45), rot)
                    U["fiori_bv"].palla((cv.x, cv.y, 0.6), 0.28, sq=0.8)
            elif r_ < 0.62:                              # finestrella con l'inferriata
                U["finestra"].pezzo((cpt.x, cpt.y, 1.9), (0.8, 0.06, 0.9), rot)
                for t_ in (-0.25, 0.0, 0.25):
                    cs = c0 + d * t_ + fuori * 0.1
                    U["ferro"].pezzo((cs.x, cs.y, 1.9), (0.03, 0.03, 0.95), rot)
                cv = c0 + fuori * 0.1
                U["pietra"].pezzo((cv.x, cv.y, 1.38), (1.0, 0.18, 0.1), rot)
            elif r_ < 0.82:                              # "basso": porta-finestra a vetri con la tendina
                U["finestra"].pezzo((cpt.x, cpt.y, 1.2), (1.2, 0.06, 2.4), rot)
                ct = c0 + fuori * 0.07
                U["panno_bianco"].pezzo((ct.x, ct.y, 1.6), (1.0, 0.02, 1.0), rot)
                U[pers].pezzo((ct.x, ct.y, 0.5), (1.2, 0.04, 1.0), rot)
            for f in range(1, piani):
                z = f * 3.4 + 0.4
                if z + 1.9 > h - 0.3: break
                balc = rd.random() < (0.35 if f == 1 else 0.25)
                hf = 2.1 if balc else 1.5
                zf = z if balc else z + 0.5
                cw = c0 + fuori * 0.04
                U["finestra"].pezzo((cw.x, cw.y, zf + hf / 2), (0.95, 0.06, hf), rot)
                cw = c0 + fuori * 0.07
                if rd.random() < 0.3:                    # persiane chiuse
                    U[pers].pezzo((cw.x, cw.y, zf + hf / 2), (1.0, 0.04, hf), rot)
                else:
                    for s_ in (-0.75, 0.75):
                        cs = cw + d * s_
                        U[pers].pezzo((cs.x, cs.y, zf + hf / 2), (0.5, 0.04, hf), rot)
                cc = c0 + fuori * 0.09                   # cornice di pietra
                U["cornice"].pezzo((cc.x, cc.y, zf + hf + 0.1), (1.25, 0.12, 0.2), rot)
                if balc:
                    cb = c0 + fuori * 0.4
                    U["pietra"].pezzo((cb.x, cb.y, z - 0.07), (1.6, 0.8, 0.14), rot)
                    for s_ in (-0.55, 0.55):
                        cm = c0 + d * s_ + fuori * 0.3
                        U["pietra"].pezzo((cm.x, cm.y, z - 0.3), (0.16, 0.55, 0.3), rot)
                    if ricco:
                        ringhiera_bv(c0, d, fuori, rot, z)
                        if rd.random() < 0.35:
                            cv = c0 + d * 0.5 + fuori * 0.45
                            U["vaso_bv"].cubo((cv.x, cv.y, z), (0.3, 0.3, 0.3), rot)
                            U["fiori_bv"].palla((cv.x, cv.y, z + 0.42), 0.22, sq=0.8)
                    else:
                        cr = c0 + fuori * 0.78
                        U["ferro"].pezzo((cr.x, cr.y, z + 0.5), (1.6, 0.04, 0.9), rot)
                elif rd.random() < 0.5:
                    cv = c0 + fuori * 0.1
                    U["pietra"].pezzo((cv.x, cv.y, zf - 0.05), (1.15, 0.22, 0.1), rot)
            # panni stesi tra due finestre del primo piano
            if ricco and piani >= 2 and k < cols - 1 and rd.random() < 0.12:
                z = 3.4 + 0.4 + 1.9
                cm = c0 + d * 1.6 + fuori * 0.5
                U["ferro"].pezzo((cm.x, cm.y, z), (3.0, 0.02, 0.02), rot)
                for j in range(5):
                    cq = c0 + d * (0.4 + j * 0.6) + fuori * 0.5
                    U[rd.choice(PANNI)].pezzo((cq.x, cq.y, z - 0.35), (0.42, 0.02, 0.6 + 0.2 * (j % 2)), rot)
        if scala:                                        # scaletta esterna fino al primo piano
            n = 11
            for j in range(n):
                cs = a + d * (marg + 0.4 + j * 0.3) + fuori * 0.55
                U["pietra"].pezzo((cs.x, cs.y, (j + 1) * 3.4 / n / 2), (0.3, 1.0, (j + 1) * 3.4 / n), rot)
            cs = a + d * (marg + 3.7) + fuori * 0.55
            U["pietra"].pezzo((cs.x, cs.y, 1.7), (1.2, 1.0, 3.4), rot)
            cr = a + d * (marg + 2.0) + fuori * 1.03
            U["ferro"].pezzo((cr.x, cr.y, 2.6), (3.8, 0.04, 0.04), rot, math.atan2(3.4, 3.3) * 0)
            cp = a + d * (marg + 3.7) + fuori * 0.04
            U["portone"].pezzo((cp.x, cp.y, 3.4 + 1.1), (1.0, 0.06, 2.2), rot)
            OSTACOLI.append((cs.x, cs.y, 2.0))
        if ricco and not edicola_fatta and L > 5 and h > 6 and rd.random() < 0.22:
            edicola_fatta = True                         # edicola votiva vicino allo spigolo
            ce = a + d * 0.9 + fuori * 0.1
            U["cornice"].pezzo((ce.x, ce.y, 2.9), (0.9, 0.2, 1.3), rot)
            ci = a + d * 0.9 + fuori * 0.16
            U["edicola_bv"].pezzo((ci.x, ci.y, 2.9), (0.6, 0.06, 0.9), rot)
            ct = a + d * 0.9 + fuori * 0.3
            U["cornice"].pezzo((ct.x, ct.y, 3.62), (1.1, 0.5, 0.12), rot)
            cf = a + d * 0.9 + fuori * 0.32
            U["luce"].pezzo((cf.x, cf.y, 3.5), (0.12, 0.12, 0.08), rot)
            U["fiori_bv"].pezzo((cf.x, cf.y, 2.3), (0.6, 0.3, 0.2), rot)


def tetti_bv(p, h, col, pers):
    """Terrazze di Bari Vecchia viste dall'alto (Google Earth 3D, dalle mura e dal Castello): pavimento di cotto
    rosso o di guaina grigia, un piano in più arretrato su una parte del tetto (le case crescono a gradoni), la
    torretta della scala con la porta, cisterne, condizionatori, antenne e vasi. Un generatore suo (rt): le
    estrazioni di rd (finestre, balconi) restano quelle di prima."""
    rt = random.Random(int(p[0][0] * 71) * 5 + int(p[0][1] * 37) + 4242)
    xs = [v[0] for v in p]; ys = [v[1] for v in p]
    A = abs(area(p))
    i = max(range(len(p)), key=lambda k: (Vector(p[k]) - Vector(p[k - 1])).length)
    ax = (Vector(p[i]) - Vector(p[i - 1])).normalized()
    ang = math.atan2(ax.y, ax.x)                       # tutto allineato al muro più lungo, come le case vere
    nx = Vector((-ax.y, ax.x))
    def punto(m):
        for _ in range(12):
            pt = (rt.uniform(min(xs), max(xs)), rt.uniform(min(ys), max(ys)))
            if _dentro_lontano(pt, p, m): return pt
        return None
    def sta(c, su, sv, m=0.3):                         # il rettangolo (su lungo ax, sv lungo nx) sta nel tetto
        c = Vector(c)
        return all(_dentro_lontano(tuple(c + ax * (a * su / 2) + nx * (b * sv / 2)), p, m)
                   for a in (-1, 1) for b in (-1, 1))
    # pavimento della terrazza
    r_ = rt.random()
    if r_ < 0.15 and A < 200: U["cotto_bv"].poli([tuple(v) for v in p], h + 0.03)     # cotto: solo terrazzini
    elif r_ < 0.6: U["guaina_bv"].poli([tuple(v) for v in p], h + 0.03)
    occupati = []
    # un piano in più arretrato (gradoni)
    if A > 45 and rt.random() < 0.55:
        for _ in range(6):
            su = rt.uniform(3.5, 9.0); sv = rt.uniform(3.0, 7.0)
            c = punto(1.5)
            if c and sta(c, su, sv):
                hp = rt.choice((2.9, 3.2, 3.4))
                U[col].cubo((c[0], c[1], h), (su, sv, hp), ang)
                # parapetto in cima (4 lati)
                q = [tuple(Vector(c) + ax * (a * su / 2) + nx * (b * sv / 2)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                U[col].nastro(q + [q[0]], 0.22, h + hp, h + hp + 0.8)
                U["cornice"].nastro(q + [q[0]], 0.28, h + hp + 0.8, h + hp + 0.9)
                U["cotto_bv" if rt.random() < 0.2 else "guaina_bv"].poli(q, h + hp + 0.02)
                for s in (-1, 1):                      # una finestra con le persiane sui due lati lunghi
                    cw = Vector(c) + nx * (s * (sv / 2 + 0.04)) + ax * rt.uniform(-su / 4, su / 4)
                    U["finestra"].pezzo((cw.x, cw.y, h + 1.6), (0.9, 0.06, 1.3), ang)
                    for t in (-0.7, 0.7):
                        cq = cw + nx * (s * 0.03) + ax * t
                        U[pers].pezzo((cq.x, cq.y, h + 1.6), (0.48, 0.04, 1.35), ang)
                occupati.append((Vector(c), max(su, sv) / 2 + 1.0))
                break
    def libero(c, r):
        return all((Vector(c) - o).length > r + ro for o, ro in occupati)
    # torretta della scala con la porta
    if A > 25 and rt.random() < 0.6:
        c = punto(1.4)
        if c and libero(c, 1.6) and sta(c, 2.4, 2.0):
            U[col].cubo((c[0], c[1], h), (2.4, 2.0, 2.4), ang)
            U["cornice"].cubo((c[0], c[1], h + 2.4), (2.6, 2.2, 0.12), ang)
            cp = Vector(c) + nx * 1.03
            U["portone"].pezzo((cp.x, cp.y, h + 1.0), (0.85, 0.06, 2.0), ang)
            occupati.append((Vector(c), 1.6))
    # cisterne dell'acqua, condizionatori, antenne, vasi
    for _ in range(rt.randint(1, 3) if A > 20 else 1):
        c = punto(0.9)
        if not c or not libero(c, 0.8): continue
        r_ = rt.random()
        if r_ < 0.35:
            U["cisterna"].cubo((c[0], c[1], h), (1.1, 0.8, 0.95), ang)
            U["cisterna"].cubo((c[0], c[1], h + 0.95), (0.3, 0.3, 0.1), ang)
        elif r_ < 0.6:
            U["clima"].cubo((c[0], c[1], h), (0.85, 0.32, 0.6), ang)
        elif r_ < 0.8:
            U["ferro"].cubo((c[0], c[1], h), (0.05, 0.05, 3.0))
            for k, l in ((2.4, 1.4), (2.75, 1.0), (2.95, 0.6)):
                U["ferro"].pezzo((c[0], c[1], h + k), (l, 0.03, 0.03), ang + 0.6)
        else:
            for k in range(rt.randint(2, 4)):
                cv = Vector(c) + ax * (k * 0.6)
                U["vaso_bv"].cubo((cv.x, cv.y, h), (0.4, 0.4, 0.4), ang)
                U["verde_bv"].palla((cv.x, cv.y, h + 0.6), 0.3, sq=0.9)
        occupati.append((Vector(c), 0.8))


def ringhiera_bv(c0, d, fuori, rot, z):
    """Ringhiera del balconcino di Bari Vecchia: corrimano e bacchette fitte."""
    cr = c0 + fuori * 0.76
    U["ferro"].pezzo((cr.x, cr.y, z + 0.95), (1.6, 0.05, 0.05), rot)
    for t in range(-2, 3):
        cb = cr + d * (t * 0.35)
        U["ferro"].pezzo((cb.x, cb.y, z + 0.5), (0.03, 0.03, 0.9), rot)
    for t in (-0.78, 0.78):
        cf = c0 + d * t + fuori * 0.4
        U["ferro"].pezzo((cf.x, cf.y, z + 0.95), (0.04, 0.75, 0.04), rot)


def materiali():
    """Le Unioni dei dettagli dei palazzi (zoccolo, tende, insegne...): le usa anche mappa_campionario.py."""
    for k, c in (("zoccolo", (0.52, 0.50, 0.47)), ("grondaia", (0.50, 0.46, 0.42)), ("clima", (0.88, 0.88, 0.86)),
                 ("tenda_verde", (0.10, 0.36, 0.20)), ("tenda_rossa", (0.58, 0.10, 0.10)),
                 ("tenda_blu", (0.10, 0.20, 0.48)), ("tenda_crema", (0.90, 0.84, 0.68)),
                 ("tenda_righe", (0.80, 0.55, 0.25)), ("insegna_rossa", (0.75, 0.12, 0.10)),
                 ("insegna_blu", (0.10, 0.25, 0.65)), ("insegna_verde", (0.10, 0.50, 0.25)),
                 ("insegna_bianca", (0.92, 0.92, 0.90)), ("insegna_nera", (0.08, 0.08, 0.08)),
                 ("pannello", (0.08, 0.12, 0.22)), ("cisterna", (0.80, 0.80, 0.80)),
                 ("tetto_coppi", (0.50, 0.19, 0.09)), ("colmo_coppi", (0.62, 0.30, 0.18)),
                 ("tapparella", (0.55, 0.56, 0.52)),
                 ("persiana_bv_verde", (0.12, 0.28, 0.18)), ("persiana_bv_marrone", (0.30, 0.19, 0.12)),
                 ("persiana_bv_azzurra", (0.22, 0.34, 0.42)), ("panno_bianco", (0.92, 0.92, 0.90)),
                 ("panno_rosso", (0.70, 0.12, 0.12)), ("panno_azzurro", (0.25, 0.45, 0.75)),
                 ("panno_giallo", (0.90, 0.75, 0.25)), ("vaso_bv", (0.55, 0.28, 0.16)),
                 ("fiori_bv", (0.75, 0.12, 0.20)), ("edicola_bv", (0.30, 0.45, 0.80)),
                 ("cotto_bv", (0.46, 0.22, 0.13)), ("guaina_bv", (0.24, 0.24, 0.23)),
                 ("verde_bv", (0.16, 0.34, 0.12)), ("tetto_cotto", (0.44, 0.17, 0.10)),
                 ("tetto_guaina", (0.42, 0.42, 0.41))):
        U[k] = Unione(k, c, rough=0.35 if k == "pannello" else 0.8)
        if k in getattr(Z, "TEXTURE", {}): con_texture(U[k], *Z.TEXTURE[k])     # es. zoccolo di pietra a blocchi


def costruisci():
    materiali()
    for q in EDIFICI:
        prima = {k: len(u.bm.verts) for k, u in U.items()}
        costruisci_uno(q)
        piede_piatto(q, prima)
    salva_piedi()


# ---------------------------------------------------------------- PIEDE PIATTO (palazzi sul terreno vero)
# terreno.alza_tutto alza ogni vertice della quota del suolo sotto di lui: un palazzo su un suolo in pendenza
# veniva storto e, contro il piano rialzato di Via Venezia (Muraglia), AFFOGATO fino a 7 m. Ora ogni palazzo
# poggia piatto sul punto PIÙ ALTO del suolo intorno (piede) e il muro scende fino al punto più basso (zoccolo
# più alto dal lato in discesa, come nelle case vere in pendenza). Qui si prepara lo spostamento: dopo
# alza_tutto il vertice sta a z + piede (sopra) o a fondo - 0,3 (i vertici a terra).
PIEDI = {}          # indice in EDIFICI -> quota del piano terra (la legge tools/mappa_problemi.py)


def salva_piedi():
    import json
    os.makedirs(os.path.join(CART, "problemi"), exist_ok=True)
    json.dump(PIEDI, open(os.path.join(CART, "problemi", "piedi.json"), "w"))


def suolo_vero(xs, ys):
    """Quota del suolo dove si cammina: terreno + piano delle mura di Via Venezia (muraglia.z_suolo)."""
    from mappa import terreno, muraglia
    z = terreno.quota_np(xs, ys)
    for k, (x, y) in enumerate(zip(xs, ys)):
        if muraglia.MURA and muraglia._s_di((x, y))[1] < 25: z[k] += muraglia.z_suolo((x, y))
    return z


def piede_piatto(q, prima):
    from mappa import terreno
    import numpy as np
    if not terreno.ATTIVO: return
    p = q["p"]; pa = p if area(p) > 0 else p[::-1]
    xs, ys = [], []
    for i in range(len(pa)):
        a, b = Vector(pa[i - 1]), Vector(pa[i]); d = b - a; L = d.length
        if L < 0.01: continue
        dn = d / L; fu = Vector((dn.y, -dn.x))
        for t in np.arange(0.0, L, 1.5):
            c = a + dn * t + fu * 0.8; xs.append(c.x); ys.append(c.y)
    if not xs: return
    g = suolo_vero(xs, ys)
    piede, fondo = float(g.max()), float(g.min()) - 0.3
    PIEDI[EDIFICI.index(q)] = round(piede, 3)
    for k, u in U.items():
        n0 = prima.get(k, 0); vs = u.bm.verts
        if len(vs) <= n0: continue
        vs.ensure_lookup_table()
        nuovi = [vs[i] for i in range(n0, len(vs))]
        zq = terreno.quota_np([v.co.x for v in nuovi], [v.co.y for v in nuovi])
        for v, z in zip(nuovi, zq):
            v.co.z += (fondo - z) if v.co.z <= 0.02 else (piede - z)


def costruisci_uno(q):
    random.randrange(5)   # come prima: tiene ferme le estrazioni successive (finestre, auto, alberi)
    # tinta dalla posizione del palazzo: sempre la stessa, anche se la tavolozza cambia lunghezza
    x, y = q["p"][0][0], q["p"][0][1]
    col = f"facciata{(int(x * 7.3) * 31 + int(y * 3.1) * 17) % len(Z.FACCIATE)}"
    vt = (int(x * 3.7) * 13 + int(y * 5.3) * 29) % len(getattr(Z, "FACCIATE_TEXTURE", [None]))   # tipo d'intonaco
    if vt: col += f"v{vt}"
    i, r = ritocco(q)                              # ritocchi dalle foto (zona: PALAZZI_RITOCCHI)
    if r:
        if r.get("salta"): return
        if r.get("colore"): col = f"facciata_r{i}"
        if r.get("mat"): col = r["mat"]
    if not r and in_bari_vecchia(q) and getattr(Z, "FACCIATE_BV", None):   # casa di Bari Vecchia
        casa_vecchia(q, f"facciata_bv{(int(x * 5.1) * 23 + int(y * 2.7) * 19) % len(Z.FACCIATE_BV)}")
        return
    palazzo(q, col, f"persiana_r{i}" if r and r.get("persiane") else "persiana", r.get("vetro") if r else None, r)
