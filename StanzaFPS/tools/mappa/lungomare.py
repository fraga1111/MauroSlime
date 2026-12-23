# LUNGOMARE: terreno, mare, passeggiata in pietra, cordolo, ciclabile, strisce, pilastrini con ringhiera,
# lampioni classici di Bari, palme davanti alla piazza. Numeri in Z.LUNGOMARE e Z.PALME (file della zona).
from mappa.base import *


def costruisci():
    L = Z.LUNGOMARE
    for t in TERRA:                                  # terraferma: segue la costa vera (porto, moli, rotonda)
        U["terreno"].prisma([tuple(v) for v in t], -1.6, 0.0)
    U["mare"].poli([(-R * 3, -R * 3), (R * 3, -R * 3), (R * 3, R * 3), (-R * 3, R * 3)], -1.2)

    # lungomare dritto (Araldo di Crollalanza): solo nel tratto T0-T1

    # passeggiata in pietra (foto 09-11): 9 m tra il cordolo e il muretto sul mare; mattoncini chiari a spina
    # di pesce (dettagli/5 foto 4)
    if "pietra_spina" not in U:
        U["pietra_spina"] = Unione("pietra_spina", (0.86, 0.82, 0.74))
        con_texture(U["pietra_spina"], "spina_pesce", 2.0)
    U["pietra_spina"].nastro([tuple(lungo(T0, 4.6)), tuple(lungo(T1, 4.6))], 9.2, 0.12)
    U["marciapiede"].nastro([tuple(lungo(T0, 9.3)), tuple(lungo(T1, 9.3))], 0.3, 0.0, 0.14)   # cordolo
    # corsia ciclabile rossa sul bordo lato terra della strada (foto 11)
    U["ciclabile"].nastro([tuple(lungo(T0, L["ciclabile"])), tuple(lungo(T1, L["ciclabile"]))], 2.2, 0.045)
    # altre corsie rosse fuori dal lungomare dritto (Z.CICLABILI: linee di punti, larghe 2 m)
    for linea in getattr(Z, "CICLABILI", []):
        U["ciclabile"].nastro([tuple(q) for q in linea], 2.0, 0.045)
    # segnaletica: linee bianche ai bordi e tratteggio in mezzo (foto 09, 11)
    for off in (10.2, 22.0):
        U["luce"].nastro([tuple(lungo(T0, off)), tuple(lungo(T1, off))], 0.15, 0.05)
    for t in range(int(T0), int(T1) - 4, 9):
        U["luce"].nastro([tuple(lungo(t, 17.0)), tuple(lungo(t + 4.5, 17.0))], 0.15, 0.05)

    # pilastri di pietra chiara con ringhiera di ferro (corrimano, traverso e montanti ogni 2,5 m); sui pilastri
    # alterni il LAMPIONE CLASSICO di Bari: candelabro di ghisa con tre lanterne bianche (dettagli/5 foto 4)
    passo = L["passo_pilastri"]
    for k, t in enumerate(range(int(T0), int(T1) - passo + 1, passo)):
        p = lungo(t, 0.4)
        lamp = k % L["lampione_ogni"] == 0
        U["pietra"].cubo((p.x, p.y, 0), (1.5, 0.75, 0.95), ang)
        U["pietra"].cubo((p.x, p.y, 0.95), (1.62, 0.87, 0.1), ang)                    # cappello
        q = lungo(t + passo, 0.4)
        for z, sp in ((0.98, 0.07), (0.5, 0.05)):
            U["ferro"].nastro([(p.x, p.y), (q.x, q.y)], sp, z, z + sp)
        for j in range(1, int(passo / 2.5)):                                           # montanti
            m = lungo(t + j * passo / int(passo / 2.5), 0.4)
            U["ferro"].cubo((m.x, m.y, 0.12), (0.05, 0.05, 0.88))
        if lamp: lampione_bari(p, ang)

    # palme sul bordo del giardino verso il lungomare (foto 01, 10)
    P = Z.PALME
    t0 = (PIAZZA - riva).dot(dirv)
    for t in range(int(t0) - P["raggio"], int(t0) + P["raggio"] + 1, P["passo"]):
        p = lungo(t + random.uniform(-2, 2), P["distanza_riva"])
        OSTACOLI.append((p.x, p.y, 1.0))
        if su_strada(p, 0.3) or in_edificio(p): continue
        palma(p.x, p.y)


def lampione_bari(p, rot):
    """Lampione classico del lungomare di Bari sopra un pilastro (dettagli/5 foto 4): base a vaso, fusto, due
    bracci a voluta con due lanterne e la terza più alta in cima. Lanterne = vetro bianco opaco (luce)."""
    d = Vector((math.cos(rot), math.sin(rot)))
    z0 = 1.05
    U["ferro"].cubo((p.x, p.y, z0), (0.62, 0.62, 0.18), rot)                         # piede
    U["ferro"].cubo((p.x, p.y, z0 + 0.18), (0.42, 0.42, 0.5), rot)                   # vaso
    U["ferro"].cubo((p.x, p.y, z0 + 0.68), (0.3, 0.3, 0.12), rot)
    U["ferro"].cubo((p.x, p.y, z0 + 0.8), (0.17, 0.17, 2.3), rot)                    # fusto
    U["ferro"].cubo((p.x, p.y, z0 + 1.5), (0.26, 0.26, 0.14), rot)                   # anello
    zb = z0 + 2.75
    for s_ in (-1, 1):                                                              # bracci a voluta
        a = Vector((p.x, p.y)) + d * (s_ * 0.3)
        U["ferro"].pezzo((a.x, a.y, zb - 0.12), (0.62, 0.08, 0.08), rot)
        b = Vector((p.x, p.y)) + d * (s_ * 0.62)
        U["ferro"].pezzo((b.x, b.y, zb + 0.05), (0.1, 0.08, 0.3), rot)
    for s_, zl in ((-0.62, zb + 0.2), (0.62, zb + 0.2), (0.0, zb + 0.55)):
        c = Vector((p.x, p.y)) + d * s_
        U["ferro"].cubo((c.x, c.y, zl), (0.2, 0.2, 0.08), rot)                       # portalanterna
        U["luce"].cubo((c.x, c.y, zl + 0.08), (0.32, 0.32, 0.46), rot)              # vetro
        U["ferro"].cubo((c.x, c.y, zl + 0.54), (0.42, 0.42, 0.07), rot)              # cappello
        U["ferro"].cubo((c.x, c.y, zl + 0.61), (0.2, 0.2, 0.1), rot)
        U["ferro"].cubo((c.x, c.y, zl + 0.71), (0.05, 0.05, 0.18), rot)              # pinnacolo
    U["ferro"].cubo((p.x, p.y, z0 + 3.1), (0.12, 0.12, 0.3), rot)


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
