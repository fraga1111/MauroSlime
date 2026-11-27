# PALAZZO SPECIALE: EX PALAZZO DELLA MOTTA (P35, Corso Vittorio Emanuele / Corso Cavour / Via Melo; viste di
# Google Earth 3D, "/dettagli P35"). Il palazzone del dopoguerra alto 47 m: basamento di travertino con le VETRINE
# a tutta altezza e la PENSILINA sopra, ammezzato a nastro di vetro, BALCONE CONTINUO al primo piano, poi dieci
# piani grigi con le finestre dai telai chiari, i balconi a coppie con il parapetto scuro e l'ultimo piano con un
# altro balcone a nastro; cornicione sottile. Sopra, i piani arretrati chiari (ATTICO con la terrazza) e un volume
# più basso verso il cortile. Insegne: nessuna (niente loghi veri). Numeri casuali: un suo generatore.
from mappa.base import *

NOME = "ex Palazzo della Motta"
H = 40.6                                  # cornicione del corpo grigio
H2 = 47.0                                 # cima dell'attico (altezza OSM)
PT = 4.9                                  # piano terra (vetrine) fino alla pensilina
AMM = 7.8                                 # ammezzato fino al primo balcone continuo
PIANO = 3.25
PASSO = 3.3
GRIGIO = (0.44, 0.46, 0.47)               # facciata grigia (scurita: il render schiarisce)
CHIARO = (0.86, 0.83, 0.76)               # attico e telai
TRAV = (0.74, 0.71, 0.64)                 # travertino del basamento
RNG = random.Random(3535)


def pianta():
    return [tuple(v) for v in next(q for q in EDIFICI if q.get("nome") == NOME)["p"]]


def _muri(p):
    for i in range(len(p)):
        a, b = Vector(p[i]), Vector(p[(i + 1) % len(p)])
        d = b - a; L = d.length
        if L < 0.5: continue
        d.normalize()
        yield a, d, Vector((d.y, -d.x)), L


def _finestra(c0, d, fu, z, rot):
    """Finestra moderna: riquadro chiaro, vetro, davanzale e tapparella (a volte mezza abbassata)."""
    q = c0 + fu * 0.03
    U["cornice_motta"].pezzo((q.x, q.y, z + 1.65), (1.95, 0.06, 1.95), rot)
    q = c0 + fu * 0.07
    U["finestra"].pezzo((q.x, q.y, z + 1.6), (1.5, 0.04, 1.55), rot)
    q = c0 + fu * 0.12
    U["cornice_motta"].pezzo((q.x, q.y, z + 0.77), (2.05, 0.22, 0.1), rot)
    giu = RNG.choice((0.0, 0.0, 0.25, 0.5, 0.8))
    if giu:
        q = c0 + fu * 0.09
        U["tapparella_motta"].pezzo((q.x, q.y, z + 2.375 - giu * 0.775), (1.5, 0.03, giu * 1.55), rot)


def _balcone(c, d, fu, z, larg, rot, prof=1.0):
    """Soletta e parapetto scuro pieno (balconi degli anni '50)."""
    q = c + fu * (prof / 2)
    U["cornice_motta"].pezzo((q.x, q.y, z - 0.09), (larg, prof, 0.18), rot)
    q = c + fu * (prof - 0.03)
    U["ferro"].pezzo((q.x, q.y, z + 0.5), (larg, 0.05, 0.95), rot)
    U["ferro"].pezzo((q.x, q.y, z + 1.0), (larg + 0.04, 0.09, 0.06), rot)
    for s in (-1, 1):
        q = c + d * (s * (larg / 2 - 0.02)) + fu * (prof / 2)
        U["ferro"].pezzo((q.x, q.y, z + 0.5), (0.05, prof, 0.95), rot)


def _facciata(a, d, fu, L):
    rot = math.atan2(d.y, d.x); mid = a + d * (L / 2)
    attaccato = in_edificio(tuple(mid + fu * 1.5))
    z_min = 14.0 if attaccato else 0.0                      # muro sopra un palazzo basso: solo i piani alti
    if not attaccato:
        # basamento: travertino, vetrine a tutta altezza tra i pilastri, pensilina, ammezzato a nastro
        q = mid + fu * 0.04
        U["pietra_motta"].pezzo((q.x, q.y, AMM / 2), (L, 0.08, AMM), rot)
        q = mid + fu * 0.1
        U["vetrina_motta"].pezzo((q.x, q.y, 0.25 + (PT - 0.6) / 2), (L - 0.8, 0.05, PT - 0.6), rot)
        n = max(1, int(L // 4.2))
        for k in range(n + 1):
            q = a + d * (min(max(L * k / n, 0.3), L - 0.3)) + fu * 0.2
            U["pietra_motta"].pezzo((q.x, q.y, PT / 2), (0.55, 0.3, PT), rot)
        q = mid + fu * 0.75
        U["cornice_motta"].pezzo((q.x, q.y, PT + 0.13), (L + 0.6, 1.5, 0.26), rot)     # pensilina
        q = mid + fu * 1.48
        U["cornice_motta"].pezzo((q.x, q.y, PT - 0.05), (L + 0.6, 0.06, 0.4), rot)
        q = mid + fu * 0.1
        U["vetrina_motta"].pezzo((q.x, q.y, 6.4), (L - 0.6, 0.05, 1.6), rot)
        for k in range(int(L // 2.0) + 1):
            q = a + d * min(max(2.0 * k, 0.2), L - 0.2) + fu * 0.13
            U["cornice_motta"].pezzo((q.x, q.y, 6.4), (0.1, 0.05, 1.7), rot)
        _balcone(mid, d, fu, AMM, L, rot, 1.15)                    # primo balcone continuo
    if L < 3.0: return
    n = max(1, int(L // PASSO)); passo = L / n
    piani = int((H - AMM) // PIANO)
    for f in range(piani):
        z = AMM + f * PIANO
        if z < z_min: continue
        ultimo = f == piani - 1
        if ultimo and not attaccato:
            _balcone(mid, d, fu, z, L, rot, 0.9)                    # balcone a nastro dell'ultimo piano
        for k in range(n):
            c0 = a + d * (passo * (k + 0.5))
            _finestra(c0, d, fu, z, rot)
            if not ultimo and not attaccato and f > 0 and k % 3 != 2:
                _balcone(c0, d, fu, z, 2.4, rot)
    # fasce chiare marcapiano ogni due piani e cornicione sottile
    for f in range(2, piani, 2):
        z = AMM + f * PIANO
        if z < z_min: continue
        q = mid + fu * 0.05
        U["cornice_motta"].pezzo((q.x, q.y, z - 0.18), (L + 0.1, 0.1, 0.2), rot)
    q = mid + fu * 0.35
    U["cornice_motta"].pezzo((q.x, q.y, H - 0.2), (L + 0.8, 0.8, 0.4), rot)


def _attico(p):
    """Piani arretrati chiari sopra il corpo grigio, nel sistema del muro più lungo (Corso Vittorio Emanuele)."""
    a, d, fu, L = max(_muri(p), key=lambda m: m[3])
    O = a + d * (L / 2); e_in = -fu
    W = lambda s, t: tuple(O + e_in * s + d * t)
    rot = math.atan2(d.y, d.x)
    blocchi = ((2.6, 12.5, -L / 2 + 3.0, L / 2 - 3.0, H2), (12.5, 19.0, -6.0, 14.0, H + PIANO))
    for s0, s1, t0, t1, zt in blocchi:
        r = [W(s0, t0), W(s1, t0), W(s1, t1), W(s0, t1)]
        if area(r) < 0: r = r[::-1]
        if not all(dentro(v, p) for v in r): continue
        U["facciata_motta_alta"].prisma(r, H, zt, tetto=U["tetto"])
        U["cornice_motta"].nastro(r + [r[0]], 0.3, zt, zt + 0.5)               # coronamento
        for i in range(4):                                                    # finestre a nastro dell'attico
            A, B = Vector(r[i]), Vector(r[(i + 1) % 4])
            dd = B - A; LL = dd.length; dd.normalize(); ff = Vector((dd.y, -dd.x)); m = (A + B) / 2
            rr = math.atan2(dd.y, dd.x)
            z = H
            while z + 2.4 < zt:
                q = m + ff * 0.05
                U["finestra"].pezzo((q.x, q.y, z + 1.6), (LL - 1.4, 0.04, 1.5), rr)
                for t in range(1, int(LL // 2.2)):
                    q = A + dd * (2.2 * t) + ff * 0.08
                    U["cornice_motta"].pezzo((q.x, q.y, z + 1.6), (0.12, 0.05, 1.55), rr)
                z += PIANO
    # terrazza: parapetto di ferro sul bordo del corpo grigio, torrini e antenne
    for i in range(len(p)):
        A, B = p[i - 1], p[i]
        if (Vector(A) - Vector(B)).length > 0.5:
            U["ferro"].nastro([tuple(A), tuple(B)], 0.06, H, H + 1.0)
    for s, t in ((7.0, -L / 2 + 6), (7.0, L / 2 - 8)):
        c = W(s, t)
        U["facciata_motta_alta"].cubo((c[0], c[1], H2), (3.5, 3.0, 2.8), rot)
        U["ferro"].cubo((c[0] + 1.0, c[1], H2 + 2.8), (0.08, 0.08, 4.5))
        U["clima"].cubo((c[0] - 2.5, c[1] + 1.0, H2), (1.0, 0.5, 0.7), rot)


def costruisci():
    p = pianta()
    if area(p) < 0: p = p[::-1]
    U["facciata_motta"] = Unione("facciata_motta", GRIGIO)
    U["facciata_motta_alta"] = Unione("facciata_motta_alta", CHIARO)
    U["cornice_motta"] = Unione("cornice_motta", (0.88, 0.86, 0.81))
    U["pietra_motta"] = Unione("pietra_motta", TRAV)
    U["vetrina_motta"] = Unione("vetrina_motta", (0.08, 0.10, 0.11), rough=0.15)
    U["tapparella_motta"] = Unione("tapparella_motta", (0.55, 0.56, 0.52))
    scarto = Unione("scarto_motta_base", (0, 0, 0))
    U["pietra_motta"].prisma(p, 0.0, AMM, tetto=scarto)
    U["facciata_motta"].prisma(p, AMM, H, tetto=U["tetto"])
    for a, d, fu, L in _muri(p):
        _facciata(a, d, fu, L)
    _attico(p)
