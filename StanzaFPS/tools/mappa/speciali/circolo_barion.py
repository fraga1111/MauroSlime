# PALAZZO SPECIALE: il CIRCOLO in punta al Molo San Nicola (P121, P127, P139 e vicini; viste di Google Earth 3D,
# "/dettagli P121 P127 P139"). Corpi BIANCHI bassi (uno o due piani, non i 19 m stimati da OSM) con le VETRATE a
# nastro al piano terra, la fascia bianca, le finestre a nastro al piano di sopra e i tetti grigi di lamiera col
# parapetto; il corpo più alto in punta. Intorno la terrazza coi GAZEBO e gli OMBRELLONI bianchi, la PISCINA con
# le palme e le bandiere. Lungo il molo il CAPANNONE lungo e basso delle barche con le serrande.
# Niente loghi né nomi. Numeri casuali: un suo generatore.
from mappa.base import *
from mappa import giardini as G

CENTRO = (-68.0, 350.0)
CORPI = [((-72.2, 337.2), 7.5), ((-75.0, 361.3), 7.0), ((-76.1, 369.3), 10.5), ((-49.6, 335.8), 6.0),
         ((-54.3, 348.6), 4.5)]                    # (punto dentro, altezza vera)
CAPANNONE = ((-109.3, 319.9), 4.2)
BIANCO = (0.93, 0.93, 0.91)
LAMIERA = (0.46, 0.48, 0.49)
RNG = random.Random(12127)
PUNTI = [c for c, _ in CORPI] + [CAPANNONE[0]]     # per PALAZZI_RITOCCHI (salta)


def _poligono(pt):
    q = next((q for q in EDIFICI if dentro(pt, q["p"])), None)
    if not q: return None
    p = [tuple(v) for v in q["p"]]
    return p if area(p) > 0 else p[::-1]


def pianta():
    return _poligono(CORPI[1][0])


def _muri(p):
    for i in range(len(p)):
        a, b = Vector(p[i]), Vector(p[(i + 1) % len(p)])
        d = b - a; L = d.length
        if L < 0.5: continue
        d.normalize()
        yield a, d, Vector((d.y, -d.x)), L


def _corpo(p, h):
    U["facciata_barion"].prisma(p, 0.0, h, tetto=U["tetto_barion"])
    U["cornice"].nastro([*p, p[0]], 0.25, h, h + 0.7)                                  # parapetto
    for a, d, fu, L in _muri(p):
        if L < 1.5: continue
        mid = a + d * (L / 2); rot = math.atan2(d.y, d.x)
        q = mid + fu * 0.05
        U["vetrina_barion"].pezzo((q.x, q.y, 1.65), (L - 0.3, 0.05, 2.5), rot)      # vetrata del piano terra
        for k in range(int(L // 1.6) + 1):
            qm = a + d * min(max(1.6 * k, 0.1), L - 0.1) + fu * 0.08
            U["infisso_barion"].pezzo((qm.x, qm.y, 1.65), (0.08, 0.05, 2.5), rot)
        q = mid + fu * 0.2
        U["cornice"].pezzo((q.x, q.y, 3.15), (L + 0.4, 0.4, 0.3), rot)               # fascia / pensilina
        if h > 6.0:
            for z0 in [4.1 + 3.2 * j for j in range(int((h - 4.1) // 3.2))]:
                q = mid + fu * 0.05
                U["vetrina_barion"].pezzo((q.x, q.y, z0 + 1.0), (L - 0.8, 0.05, 1.5), rot)
                for k in range(int(L // 2.0) + 1):
                    qm = a + d * min(max(2.0 * k, 0.4), L - 0.4) + fu * 0.08
                    U["infisso_barion"].pezzo((qm.x, qm.y, z0 + 1.0), (0.08, 0.05, 1.5), rot)
    c = (sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p))
    if dentro(c, p) and RNG.random() < 0.7:
        U["clima"].cubo((c[0], c[1], h), (1.1, 0.6, 0.8), RNG.uniform(0, math.pi))


def _capannone(p, h):
    U["facciata_capanno"].prisma(p, 0.0, h, tetto=Unione("scarto_capanno", (0, 0, 0)))
    U["tetto_barion"].poli(p, h + 0.35)
    U["tetto_barion"].nastro([*p, p[0]], 0.6, h, h + 0.35)                           # gronda
    for a, d, fu, L in _muri(p):
        if L < 3.0: continue
        rot = math.atan2(d.y, d.x); n = int(L // 3.6)
        for k in range(n):
            c0 = a + d * (L / n * (k + 0.5)) + fu * 0.05
            U["serranda"].pezzo((c0.x, c0.y, 1.4), (2.8, 0.06, 2.8), rot)
            q = a + d * (L / n * k) + fu * 0.1
            U["facciata_capanno"].pezzo((q.x, q.y, h / 2), (0.3, 0.2, h), rot)


def _libero(pt, m=2.5):
    if not a_terra(pt, 1.2) or su_strada(pt, 1.5): return False
    if any(in_edificio((pt[0] + dx, pt[1] + dy)) for dx, dy in ((0, 0), (m, 0), (-m, 0), (0, m), (0, -m))): return False
    return all((Vector(pt) - Vector(o[:2])).length > o[2] + 1.0 for o in OSTACOLI)


def _piscina():
    """Piscina 9 x 4 con il bordo di pietra, sul lato verso il mare aperto, e le palme intorno."""
    ax = Vector((0.74, 0.67)).normalized(); nx = Vector((-ax.y, ax.x))
    for cx, cy in sorted(((CENTRO[0] + dx, CENTRO[1] + dy) for dx in range(-40, 41, 3) for dy in range(-40, 41, 3)),
                         key=lambda c: (Vector(c) - Vector((-42.0, 362.0))).length)[:200]:
        c = Vector((cx, cy))
        ang = [tuple(c + ax * (s * 6.0) + nx * (t * 3.5)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if not all(_libero(v, 1.0) for v in ang + [tuple(c)]): continue
        acqua = [tuple(c + ax * (s * 4.5) + nx * (t * 2.0)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        U["pietra"].prisma(ang, 0.0, 0.12, tetto=U["pietra"])
        U["acqua_piscina"].poli(acqua, 0.14)
        U["pietra"].nastro(acqua + [acqua[0]], 0.4, 0.12, 0.3)
        stato = G.RNG.getstate()
        for s in (-1, 1):
            for t in (-1, 1):
                q = c + ax * (s * 5.6) + nx * (t * 3.1)
                G.palma(q.x, q.y, 6.5 + 1.5 * (s + 1) / 2)
        G.RNG.setstate(stato)
        OSTACOLI.append((c.x, c.y, 6.0))
        return


def costruisci():
    U["facciata_barion"] = Unione("facciata_barion", BIANCO)
    U["facciata_capanno"] = Unione("facciata_capanno", (0.84, 0.83, 0.79))
    U["tetto_barion"] = Unione("tetto_barion", LAMIERA, rough=0.5)
    U["vetrina_barion"] = Unione("vetrina_barion", (0.16, 0.22, 0.26), rough=0.12)
    U["infisso_barion"] = Unione("infisso_barion", (0.85, 0.86, 0.86))
    U["acqua_piscina"] = Unione("acqua_piscina", (0.10, 0.55, 0.62), rough=0.05)
    for pt, h in CORPI:
        p = _poligono(pt)
        if p: _corpo(p, h)
    p = _poligono(CAPANNONE[0])
    if p: _capannone(p, CAPANNONE[1])
    _piscina()
    # terrazza: gazebo e ombrelloni bianchi dove c'è posto (non sulla strada del molo, non nei corpi)
    n = 0
    for dx in range(-44, 45, 5):
        for dy in range(-44, 45, 5):
            pt = (CENTRO[0] + dx + RNG.uniform(-1, 1), CENTRO[1] + dy + RNG.uniform(-1, 1))
            if (Vector(pt) - Vector(CENTRO)).length > 45 or not _libero(pt): continue
            if RNG.random() < 0.45 and n < 34:
                if RNG.random() < 0.4: G.gazebo(pt[0], pt[1], 3.6, 0.74)
                else:
                    G.ombrellone(pt[0], pt[1]); OSTACOLI.append((pt[0], pt[1], 1.5))
                n += 1
    # bandiere sui pennoni verso il molo
    for k in range(3):
        x, y = -84.0 + k * 1.6, 331.0 - k * 1.5
        if not a_terra((x, y)): continue
        U["palo"].cubo((x, y, 0), (0.1, 0.1, 9.0))
        U[("tenda_blu", "insegna_bianca", "tenda_rossa")[k]].pezzo((x + 0.75, y, 8.3), (1.4, 0.03, 0.9), 0.0)
