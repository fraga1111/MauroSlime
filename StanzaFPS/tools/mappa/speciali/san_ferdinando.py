# PALAZZO SPECIALE: CHIESA DI SAN FERDINANDO (Via Sparano; pianta OSM).
# Chiesa ottocentesca col fronte su Via Sparano (a est), tra i palazzi: facciata di tufo chiaro con quattro
# lesene giganti, trabeazione e TIMPANO triangolare, portale col timpanino, finestrone ad arco sopra, nicchie ai
# lati; tetto a capanna di coppi e campaniletto a vela. Il resto (fianchi e retro) è un blocco liscio come gli
# altri palazzi di Via Sparano. Niente numeri casuali.
from mappa.base import *
from mappa.speciali.romanico import unione_pietra, pianta_nome, capanna, blocco, _arco

NOME = "Chiesa di San Ferdinando"
TUFO = (0.86, 0.78, 0.62)
H = 16.0
FAC_C = Vector((-573.3, 103.5))          # centro della facciata a terra (muro verso Via Sparano)
AX = Vector((-0.998, -0.07))             # dalla facciata verso il fondo (ovest)
W = 18.0                                 # larghezza della facciata
L = 31.0


def pianta():
    return pianta_nome(NOME)


def costruisci():
    p = pianta()
    if not p: return
    u = unione_pietra("facciata_san_ferdinando", TUFO, "tufo")
    U["cornice_san_ferdinando"] = Unione("cornice_san_ferdinando", (0.92, 0.88, 0.78))
    if "tetto_coppi" not in U: U["tetto_coppi"] = Unione("tetto_coppi", (0.50, 0.19, 0.09))
    cor = "cornice_san_ferdinando"
    U[u].prisma(p, 0.0, H, tetto=U["tetto"])
    ax = AX.normalized(); nx = Vector((-ax.y, ax.x))
    fu = -ax; d = Vector((-fu.y, fu.x))                # fuori = est (Via Sparano), d = lungo la facciata (nord)
    rot = math.atan2(d.y, d.x)
    c = FAC_C
    # tetto a capanna sulla navata e timpano in facciata
    capanna("tetto_coppi", u, c + ax * (L / 2), ax, L, W - 2, H, 4.0, 0.4)
    for s in (-1, 1):                                    # cornici inclinate del timpano
        for j in range(10):
            t = (j + 0.5) / 10
            q = c + d * (s * (W / 2) * (1 - t)) + fu * 0.35
            U[cor].pezzo((q.x, q.y, H + 0.3 + 4.0 * t), (W / 20 + 0.15, 0.5, 0.45), rot)
    q = c + fu * 0.3
    U[cor].pezzo((q.x, q.y, H - 0.5), (W + 0.6, 0.7, 1.0), rot)            # trabeazione
    U[cor].pezzo((q.x, q.y, 0.4), (W + 0.4, 0.6, 0.8), rot)                # zoccolo
    for s in (-1.5, -0.5, 0.5, 1.5):                                        # lesene giganti coi capitelli
        q = c + d * (s * W / 4.4) + fu * 0.3
        U[cor].pezzo((q.x, q.y, (H - 1.0) / 2 + 0.4), (1.0, 0.5, H - 1.8), rot)
        U[cor].pezzo((q.x, q.y, H - 1.4), (1.4, 0.7, 0.5), rot)
    # portale: porta di legno, stipiti, timpanino
    q = c + fu * 0.06
    U["portone"].pezzo((q.x, q.y, 2.4), (2.6, 0.08, 4.8), rot)
    for s in (-1, 1):
        qs = c + d * (s * 1.55) + fu * 0.2
        U[cor].pezzo((qs.x, qs.y, 2.5), (0.5, 0.3, 5.0), rot)
    q = c + fu * 0.3
    U[cor].pezzo((q.x, q.y, 5.2), (3.8, 0.5, 0.4), rot)
    for s in (-1, 1):
        for j in range(5):
            t = (j + 0.5) / 5
            qs = c + d * (s * 1.9 * (1 - t)) + fu * 0.3
            U[cor].pezzo((qs.x, qs.y, 5.5 + 1.0 * t), (0.45, 0.4, 0.3), rot)
    # finestrone ad arco sopra il portale e nicchie ai lati
    q = c + fu * 0.04
    U["vetro_chiesa" if "vetro_chiesa" in U else "finestra"].pezzo((q.x, q.y, 9.5), (2.2, 0.06, 3.4), rot)
    _arco(cor, c, d, fu, rot, 11.2, 1.25, 0.35, 0.3, 0.15, 8)
    for s in (-1, 1):
        cn = c + d * (s * W / 2.9)
        q = cn + fu * 0.04
        U["finestra"].pezzo((q.x, q.y, 3.6), (1.2, 0.06, 2.6), rot)
        _arco(cor, cn, d, fu, rot, 4.9, 0.7, 0.25, 0.25, 0.12, 6)
        U["finestra"].pezzo((q.x, q.y, 10.0), (1.0, 0.06, 1.8), rot)
    # campaniletto a vela sul fondo del tetto
    cv = c + ax * (L - 3)
    blocco(u, cv, nx, 4.0, 0.9, H, H + 6.5)
    _arco(cor, cv, nx, ax, math.atan2(nx.y, nx.x), H + 4.2, 1.0, 0.3, 1.0, 0.0, 6)
    print("San Ferdinando: facciata su Via Sparano")
