# PALAZZO SPECIALE: l'edificio NEOMORESCO di Via Abbrescia (P1; viste di Google Earth 3D, "/dettagli a scelta").
# Basso (due piani, non i 19 m stimati da OSM), ROSSO BORDEAUX con le lesene bianche, le BIFORE ad arco nei
# riquadri bianchi a tutti e due i piani, il fregio ad archetti sotto il cornicione e la MERLATURA bianca in cima;
# sul tetto piatto i LUCERNARI a punta di vetro. Niente numeri casuali.
from mappa.base import *

PUNTO = (9.0, -65.0)
H = 9.0
PASSO = 3.3
ROSSO = (0.46, 0.10, 0.09)
STUCCO = (0.95, 0.93, 0.88)


def pianta():
    q = next((q for q in EDIFICI if dentro(PUNTO, q["p"])), None)
    if not q: return None
    p = [tuple(v) for v in q["p"]]
    return p if area(p) > 0 else p[::-1]


def _muri(p):
    for i in range(len(p)):
        a, b = Vector(p[i]), Vector(p[(i + 1) % len(p)])
        d = b - a; L = d.length
        if L < 0.5: continue
        d.normalize()
        yield a, d, Vector((d.y, -d.x)), L


def _archetto(c0, d, fu, zc, r, u, prof=0.1, n=5):
    rot = math.atan2(d.y, d.x)
    for j in range(n):
        an = (j + 0.5) * math.pi / n
        q = c0 + d * (r * math.cos(an)) + fu * prof
        U[u].pezzo((q.x, q.y, zc + r * math.sin(an)), (r * 3.2 / n + 0.04, 0.12, 0.14), rot)


def _bifora(c0, d, fu, rot, z, alto):
    """Riquadro bianco con due luci ad arco e la colonnina in mezzo."""
    q = c0 + fu * 0.04
    U["cornice_moresco"].pezzo((q.x, q.y, z + alto / 2 + 0.2), (1.9, 0.06, alto + 0.9), rot)
    for s in (-1, 1):
        cl = c0 + d * (s * 0.42)
        q = cl + fu * 0.08
        U["finestra"].pezzo((q.x, q.y, z + alto / 2), (0.6, 0.05, alto), rot)
        U["finestra"].pezzo((q.x, q.y, z + alto + 0.12), (0.42, 0.05, 0.24), rot)
        _archetto(cl, d, fu, z + alto, 0.36, "cornice_moresco", 0.12)
    q = c0 + fu * 0.12
    U["cornice_moresco"].pezzo((q.x, q.y, z + alto / 2), (0.14, 0.14, alto), rot)          # colonnina
    U["cornice_moresco"].pezzo((q.x, q.y, z - 0.05), (1.8, 0.24, 0.12), rot)               # davanzale


def costruisci():
    p = pianta()
    if not p: return
    U["facciata_moresco"] = Unione("facciata_moresco", ROSSO)
    U["cornice_moresco"] = Unione("cornice_moresco", STUCCO)
    U["vetro_lucernario"] = U.get("vetro_lucernario") or Unione("vetro_lucernario", (0.55, 0.66, 0.70), rough=0.1)
    U["facciata_moresco"].prisma(p, 0.0, H, tetto=U["tetto"])
    for a, d, fu, L in _muri(p):
        mid = a + d * (L / 2)
        if in_edificio(tuple(mid + fu * 1.5)): continue
        rot = math.atan2(d.y, d.x)
        for z, hh, sp in ((0.0, 0.8, 0.18), (4.2, 0.3, 0.22), (H - 0.6, 0.3, 0.35)):        # zoccolo, fascia, cornice
            q = mid + fu * (sp / 2)
            U["cornice_moresco"].pezzo((q.x, q.y, z + hh / 2), (L + sp, sp, hh), rot)
        t = 0.45                                                       # fregio ad archetti e merlatura
        while t < L - 0.3:
            _archetto(a + d * t, d, fu, H - 1.25, 0.32, "cornice_moresco", 0.08, 4)
            q = a + d * t + fu * 0.05
            U["cornice_moresco"].pezzo((q.x, q.y, H + 0.45), (0.45, 0.35, 0.9), rot)
            t += 0.9
        q = mid + fu * 0.02
        U["cornice_moresco"].pezzo((q.x, q.y, H + 0.12), (L, 0.3, 0.24), rot)
        if L < 3.0: continue
        n = max(1, int(L // PASSO)); passo = L / n
        for k in range(n + 1):                                         # lesene bianche
            q = a + d * (passo * k) + fu * 0.06
            U["cornice_moresco"].pezzo((q.x, q.y, H / 2), (0.4, 0.1, H - 1.4), rot)
        for k in range(n):
            c0 = a + d * (passo * (k + 0.5))
            if k % 4 == 1:                                             # portone di legno ad arco
                q = c0 + fu * 0.05
                U["portone"].pezzo((q.x, q.y, 1.5), (1.6, 0.06, 3.0), rot)
                _archetto(c0, d, fu, 3.0, 0.85, "cornice_moresco", 0.12, 6)
            else:
                _bifora(c0, d, fu, rot, 1.2, 2.2)
            _bifora(c0, d, fu, rot, 5.2, 1.8)
    # lucernari a punta di vetro sul tetto, lungo l'asse lungo del palazzo
    from mappa.speciali.kursaal_santalucia import _piramide
    c = Vector((sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p)))
    ax = Vector((0.083, -0.997))
    for s in (-14, 0, 14):
        q = c + ax * s
        if dentro(tuple(q + ax * 5), p) and dentro(tuple(q - ax * 5), p):
            U["cornice_moresco"].cubo((q.x, q.y, H), (7.0, 11.0, 0.5), math.atan2(ax.x, -ax.y))
            _piramide("vetro_lucernario", q, ax, 10.4, 6.4, H + 0.5, 1.8)
