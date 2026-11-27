# PALAZZO SPECIALE: SPAZIO MURAT (P71, Piazza del Ferrarese accanto alla Sala Murat; Google Earth 3D, viste 85 86).
# Non è un palazzo alto: è un edificio BASSO di pietra chiara (un piano, ~5 m) con le arcate verso la piazza e verso
# il Corso, e sopra il GIARDINO PENSILE rialzato: terra col prato, vialetto lungo il mezzo, alberelli e cespugli,
# tutto chiuso da un MURETTO (parapetto) con la cimasa di pietra. Pianta da OSM; PALAZZI_RITOCCHI la toglie a
# palazzi.py. Numeri casuali: un suo generatore (rd).
from mappa.base import *
from mappa.speciali.romanico import unione_pietra, pianta_nome, muri, _arco

NOME = "Spazio Murat"
PIETRA = (0.90, 0.87, 0.80)
H = 5.2                                   # tetto = piano del giardino
MURETTO = 1.0                             # parapetto sopra il tetto
TERRA = 0.35                              # prato rialzato dentro il muretto
AX = Vector((-0.084, 0.996))              # lungo il palazzo (verso nord)


def pianta():
    return pianta_nome(NOME)


def costruisci():
    p = pianta()
    if not p: return
    rd = random.Random(7171)
    u = unione_pietra("facciata_spazio_murat", PIETRA)
    U["cornice_spazio_murat"] = Unione("cornice_spazio_murat", (0.95, 0.93, 0.88))
    cor = "cornice_spazio_murat"
    U[u].prisma(p, 0.0, H, tetto=U["tetto"])
    c0 = Vector((sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p)))
    n_archi = 0
    for a, d, fu, L in muri(p):
        rot = math.atan2(d.y, d.x); mid = a + d * (L / 2)
        # muretto del giardino pensile sul bordo del tetto, con la cimasa
        q = mid - fu * 0.18
        U[u].pezzo((q.x, q.y, H + MURETTO / 2), (L + 0.36, 0.36, MURETTO), rot)
        U[cor].pezzo((q.x, q.y, H + MURETTO + 0.06), (L + 0.5, 0.5, 0.12), rot)
        # fascia sotto il muretto e zoccolo
        q = mid + fu * 0.1
        U[cor].pezzo((q.x, q.y, H - 0.25), (L + 0.2, 0.2, 0.5), rot)
        U[cor].pezzo((q.x, q.y, 0.3), (L + 0.2, 0.2, 0.6), rot)
        # arcate al piano terra: sulla piazza (est), sul Corso (sud) e a nord; il retro (ovest) è attaccato
        if L < 6 or fu.dot(Vector((-1, 0))) > 0.7: continue
        n = max(1, int(L // 4.6)); passo = L / n
        for k in range(n + 1):                          # pilastri tra gli archi
            qp = a + d * (passo * k) + fu * 0.2
            U[cor].pezzo((qp.x, qp.y, 2.35), (0.7, 0.4, 4.7), rot)
        for k in range(n):
            ca = a + d * (passo * (k + 0.5))
            r = min(passo / 2 - 0.45, 1.9); zi = 2.5          # raggio e imposta dell'arco
            qv = ca + fu * 0.03
            U["finestra"].pezzo((qv.x, qv.y, 0.6 + (zi - 0.6) / 2), (2 * r, 0.06, zi - 0.6), rot)
            for j in range(5):                               # vano ad arco: strisce sempre più strette
                z0 = zi + r * j / 5; z1 = zi + r * (j + 1) / 5
                w = 2 * r * math.sqrt(max(0.0, 1 - ((j + 0.5) / 5) ** 2))
                U["finestra"].pezzo((qv.x, qv.y, (z0 + z1) / 2), (w, 0.06, z1 - z0), rot)
            _arco(cor, ca, d, fu, rot, zi, r + 0.15, 0.3, 0.3, 0.15, 10)
            n_archi += 1
    # giardino pensile: prato rialzato dentro il muretto, vialetto lungo il mezzo, alberelli e cespugli
    ax = AX.normalized(); nx = Vector((-ax.y, ax.x))
    dentro_ = [tuple(Vector(v) + (c0 - Vector(v)).normalized() * 0.6) for v in p]
    U["verde"].prisma(dentro_, H, H + TERRA)
    lung = max((Vector(v) - c0).dot(ax) for v in p) - 2.0
    U["pietra"].nastro([tuple(c0 - ax * lung), tuple(c0 + ax * lung)], 1.6, H + TERRA + 0.02)
    t = -lung + 3.0; n_alb = 0
    while t < lung - 2:
        for s in (-1, 1):
            pt = c0 + ax * (t + rd.uniform(-1, 1)) + nx * (s * rd.uniform(2.8, 4.2))
            if not dentro(pt, p): continue
            if rd.random() < 0.55:                       # alberello
                h = rd.uniform(3.0, 4.5)
                U["tronco"].cubo((pt.x, pt.y, H + TERRA), (0.25, 0.25, h * 0.6))
                for _ in range(2):
                    U["chioma"].palla((pt.x + rd.uniform(-0.5, 0.5), pt.y + rd.uniform(-0.5, 0.5),
                                       H + TERRA + h * 0.72), h * 0.3 * rd.uniform(0.85, 1.1), 0.8)
                n_alb += 1
            else:                                         # cespuglio
                U["siepe"].palla((pt.x, pt.y, H + TERRA + 0.4), rd.uniform(0.7, 1.1), 0.7)
        t += rd.uniform(4.0, 6.0)
    print("Spazio Murat: archi", n_archi, "- alberelli sul giardino pensile", n_alb)
