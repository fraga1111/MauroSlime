# PRATI AI PIEDI DELLA MURAGLIA (Google Earth 3D, viste 88 89 96 97; foto dell'utente del bastione):
#   - Giardino "Vito Carofiglio" (tra P131 e P30), Giardino "Croce Rossa Italiana" (ai piedi del Fortino),
#     Giardino "Marcello Catinella" (verso P171 e San Nicola).
# Il prato sale dal cordolo del marciapiede fino al piede delle mura (la SCARPATA): più le mura sono alte, più
# sale e più è ripido (mappa/muraglia.py, quota()). Sopra: lampioncini bassi vicino al cordolo, alberi, palme e
# le statue bianche sui piedistalli (Croce Rossa). OSM li darebbe "piazza lastricata" (suolo.py: verde grande =
# pietra): il prato qui sta sopra. Un suo generatore (rd): il resto della mappa non si sposta.
from mappa.base import *
from mappa import muraglia

GIARDINI = {   # nome OSM: (alberi, palme, statue)
    'Giardino "Vito Carofiglio"': (2, 0, 0),
    'Giardino "Croce Rossa Italiana"': (2, 4, 6),
    'Giardino "Marcello Catinella"': (12, 3, 0),
}
PRATO_BASSO = 0.35             # al cordolo
SALITA = 0.32                  # al piede delle mura il prato sale di SALITA x (altezza delle mura)
LARGO = 14.0                   # metri dalle mura in cui il prato sale


def z_prato(pt):
    h, dist = muraglia.quota(pt)
    return PRATO_BASSO + SALITA * h * max(0.0, 1 - dist / LARGO) ** 1.3


def _albero(pt, rd, grande=True):
    z = z_prato(pt); h = rd.uniform(7.5, 10.0) if grande else rd.uniform(4.5, 6.0)
    U["tronco"].cubo((pt[0], pt[1], z - 0.2), (0.45, 0.45, h * 0.55))
    for _ in range(3):
        U["chioma"].palla((pt[0] + rd.uniform(-1.2, 1.2), pt[1] + rd.uniform(-1.2, 1.2),
                           z + h * 0.72 + rd.uniform(-0.6, 0.8)), h * 0.28 * rd.uniform(0.85, 1.1), 0.8)
    OSTACOLI.append((pt[0], pt[1], 2.0))


def _statua(pt, rd):
    """Statua bianca su un piedistallo (prato della Croce Rossa, foto dell'utente)."""
    z = z_prato(pt)
    if "pietra_statue" not in U: U["pietra_statue"] = Unione("pietra_statue", (0.93, 0.92, 0.89), rough=0.5)
    u = "pietra_statue"; r = rd.uniform(0, math.tau)
    U[u].cubo((pt[0], pt[1], z - 0.2), (0.7, 0.7, 1.1), r)                        # piedistallo
    U[u].cubo((pt[0], pt[1], z + 0.9), (0.8, 0.8, 0.12), r)
    U[u].cubo((pt[0], pt[1], z + 1.02), (0.32, 0.26, 1.0), r)                      # figura
    U[u].palla((pt[0], pt[1], z + 2.18), 0.17, 1.1)
    OSTACOLI.append((pt[0], pt[1], 0.8))


def _prato(q, rd, alberi, palme, statue):
    p = [tuple(v) for v in q["p"]]
    if area(p) < 0: p = p[::-1]
    vs = [U["verde_prato"].bm.verts.new((x, y, z_prato((x, y)))) for x, y in p]
    U["verde_prato"].poli(p, 0, vs)
    vicino_mura = lambda pt: muraglia.quota(pt)[1] < 2.5
    # cordolo di pietra sui lati verso la strada (non sul lato delle mura)
    nl = 0
    for i in range(len(p)):
        a, b = Vector(p[i - 1]), Vector(p[i])
        if vicino_mura((a + b) / 2): continue
        U["pietra"].nastro([tuple(a), tuple(b)], 0.35, 0.0, PRATO_BASSO + 0.1)
        dv = b - a; L = dv.length
        if L < 4: continue
        d = dv.normalized(); dn = Vector((-d.y, d.x))
        s = 3.0
        while s < L - 2:                                              # lampioncini bassi a 1,5 m dal cordolo
            pt = a + d * s + dn * 1.5
            if dentro(tuple(pt), p):
                z = z_prato(pt)
                U["ferro"].cubo((pt.x, pt.y, z - 0.1), (0.18, 0.18, 0.65))
                U["luce"].cubo((pt.x, pt.y, z + 0.55), (0.24, 0.24, 0.22))
                nl += 1
            s += 9.0
    # alberi, palme e statue sparsi dove il prato è largo (non attaccati alle mura né al cordolo)
    xs = [v[0] for v in p]; ys = [v[1] for v in p]
    def punto_libero(margine):
        for _ in range(60):
            pt = (rd.uniform(min(xs), max(xs)), rd.uniform(min(ys), max(ys)))
            if not dentro(pt, p) or muraglia.quota(pt)[1] < 3.0: continue
            if min(dist_seg(pt, p[i - 1], p[i]) for i in range(len(p))) < margine: continue
            if any((Vector(pt) - Vector(o[:2])).length < o[2] + 1.0 for o in OSTACOLI[-40:]): continue
            return pt
        return None
    from mappa.giardini import palma
    for _ in range(alberi):
        pt = punto_libero(2.5)
        if pt: _albero(pt, rd, rd.random() < 0.7)
    for _ in range(palme):
        pt = punto_libero(2.0)
        if pt: palma(pt[0], pt[1], rd.uniform(7.0, 10.0)); OSTACOLI.append((pt[0], pt[1], 1.2))
    for _ in range(statue):
        pt = punto_libero(1.5)
        if pt: _statua(pt, rd)
    return nl


def costruisci():
    rd = random.Random(5150)
    if "verde_prato" not in U: U["verde_prato"] = Unione("verde_prato", (0.07, 0.20, 0.04))   # erba scura (Earth)
    n = 0; nl = 0
    for q in D["poligoni"]:
        if q["tipo"] != "verde" or q.get("nome") not in GIARDINI: continue
        c = Vector((sum(v[0] for v in q["p"]) / len(q["p"]), sum(v[1] for v in q["p"]) / len(q["p"])))
        if not dettagli(tuple(c)): continue
        nl += _prato(q, rd, *GIARDINI[q["nome"]]); n += 1
    print("prati della Muraglia:", n, "- lampioncini", nl)
