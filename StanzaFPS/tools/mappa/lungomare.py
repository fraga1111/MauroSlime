# LUNGOMARE: terreno, mare, passeggiata in pietra, cordolo, ciclabile, strisce, pilastrini con ringhiera,
# lampioni classici di Bari, palme davanti alla piazza. Numeri in Z.LUNGOMARE e Z.PALME (file della zona).
from mappa.base import *


def costruisci():
    L = Z.LUNGOMARE
    for t in TERRA:                                  # terraferma: segue la costa vera (porto, moli, rotonda)
        U["terreno"].prisma([tuple(v) for v in t], -1.6, 0.0)
    U["mare"].poli([(-R * 3, -R * 3), (R * 3, -R * 3), (R * 3, R * 3), (-R * 3, R * 3)], -1.2)

    # lungomare dritto (Araldo di Crollalanza): solo nel tratto T0-T1

    # passeggiata in pietra (foto 09-11): 9 m tra il cordolo e il muretto sul mare
    U["pietra"].nastro([tuple(lungo(T0, 4.6)), tuple(lungo(T1, 4.6))], 9.2, 0.12)
    U["marciapiede"].nastro([tuple(lungo(T0, 9.3)), tuple(lungo(T1, 9.3))], 0.3, 0.0, 0.14)   # cordolo
    # corsia ciclabile rossa sul bordo lato terra della strada (foto 11)
    U["ciclabile"].nastro([tuple(lungo(T0, L["ciclabile"])), tuple(lungo(T1, L["ciclabile"]))], 2.2, 0.045)
    # segnaletica: linee bianche ai bordi e tratteggio in mezzo (foto 09, 11)
    for off in (10.2, 22.0):
        U["luce"].nastro([tuple(lungo(T0, off)), tuple(lungo(T1, off))], 0.15, 0.05)
    for t in range(int(T0), int(T1) - 4, 9):
        U["luce"].nastro([tuple(lungo(t, 17.0)), tuple(lungo(t + 4.5, 17.0))], 0.15, 0.05)

    # pilastrini di pietra con ringhiera di ferro a due tubi, lampione classico ogni N pilastri
    passo = L["passo_pilastri"]
    for k, t in enumerate(range(int(T0), int(T1) - passo + 1, passo)):
        p = lungo(t, 0.4)
        U["pietra"].cubo((p.x, p.y, 0), (0.75, 0.75, 1.05), ang)
        U["pietra"].cubo((p.x, p.y, 1.05), (0.85, 0.85, 0.08), ang)
        q = lungo(t + passo, 0.4)
        for z in (0.45, 0.85):
            U["ferro"].nastro([(p.x, p.y), (q.x, q.y)], 0.06, z, z + 0.06)
        if k % L["lampione_ogni"] == 0:             # lampione classico sul pilastrino (foto 09, 11)
            U["ferro"].cubo((p.x, p.y, 1.13), (0.3, 0.3, 4.2))
            U["ferro"].pezzo((p.x, p.y, 5.3), (1.6, 0.12, 0.12), ang)
            for s in (-0.8, 0, 0.8):
                g = Vector((p.x, p.y)) + dirv * s
                U["ferro"].cubo((g.x, g.y, 5.2), (0.12, 0.12, 0.35))
                U["luce"].palla((g.x, g.y, 5.85 if s == 0 else 5.7), 0.3)

    # palme sul bordo del giardino verso il lungomare (foto 01, 10)
    P = Z.PALME
    t0 = (PIAZZA - riva).dot(dirv)
    for t in range(int(t0) - P["raggio"], int(t0) + P["raggio"] + 1, P["passo"]):
        p = lungo(t + random.uniform(-2, 2), P["distanza_riva"])
        OSTACOLI.append((p.x, p.y, 1.0))
        if su_strada(p, 0.3) or in_edificio(p): continue
        palma(p.x, p.y)


def palma(x, y):
    h = random.uniform(9, 12)
    U["tronco_palma"].cubo((x, y, 0), (0.45, 0.45, h))
    for f in range(9):
        a = f / 9 * math.tau + random.uniform(-0.2, 0.2)
        dv = Vector((math.cos(a), math.sin(a)))
        giu = 0.3 + 0.15 * (f % 3)                          # foglie che ricadono (alcune più, altre meno)
        c = Vector((x, y)) + dv * 1.6 * math.cos(giu)
        U["palma"].pezzo((c.x, c.y, h - 0.3 - 1.6 * math.sin(giu)), (0.7, 3.4, 0.08), a - math.pi / 2, -giu)
    U["palma"].palla((x, y, h), 0.7)
