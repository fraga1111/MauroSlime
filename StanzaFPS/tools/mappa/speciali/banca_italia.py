# PALAZZO SPECIALE: PALAZZO DELLA BANCA D'ITALIA (Corso Cavour, P19; viste di Google Earth 3D, /dettagli P19).
# Quadrato a cortile: basamento alto di pietra bianca a bugne (piano terra + ammezzato), sopra due piani rosso
# bruno con finestre a timpano alterno (triangolo / curvo) al piano nobile; cantonali di pietra; avancorpo
# centrale sul fronte (da OSM) col PORTALE a colonne, scritta sulla trabeazione, balcone e STEMMA ovale sopra
# la portafinestra; cornicione bianco. Nel cortile la sala coperta da una VOLTA grigia con strisce di vetro,
# due volumi tecnici sul tetto. Usa speciali/cortile.py. Niente numeri casuali.
from mappa.base import *
from mappa.speciali.cortile import Palazzo

NOME = "Palazzo della Banca d'Italia"
CFG = {
    "prefisso": "banca", "H": 20.5, "base": 9.0,
    "muro": (0.36, 0.16, 0.12),          # rosso bruno (scurito: il render schiarisce)
    "pietra": (0.82, 0.80, 0.75), "cornici": (0.90, 0.88, 0.83),
    "cortile": (14.0, 44.0, -10.0, 12.0), "cortile_fondo": 6.0, "sala": "volta",
    "cortile_muro": (0.82, 0.77, 0.64),
    "piani": [(1.3, 2.6, 1.3, "rett"), (5.6, 1.4, 1.1, "rett"), (10.2, 2.6, 1.3, "alterna"), (15.4, 2.0, 1.2, "rett")],
    "fasce": [14.7], "passo": 3.9, "scritta": "scritta_banca_italia",
}
P = None


def pianta():
    return [tuple(v) for v in next(q for q in EDIFICI if q.get("nome") == NOME)["p"]]


def costruisci():
    global P
    P = Palazzo(NOME, CFG); P.costruisci()
    a, d, fu, L = P.fronte
    mid = a + d * (L / 2); rot = math.atan2(d.y, d.x); B = P.B
    # stemma ovale sopra la portafinestra del piano nobile, con la cornice e il nastro
    q = mid + fu * 0.35
    U[B].palla((q.x, q.y, CFG["base"] + 6.0), 0.95, sq=1.3, sub=2)
    q2 = mid + fu * 0.25
    U[B].pezzo((q2.x, q2.y, CFG["base"] + 4.8), (2.6, 0.3, 0.35), rot)
    # attico sopra l'avancorpo del fronte
    q3 = mid - fu * 0.2
    U[P.F + "_top"].pezzo((q3.x, q3.y, CFG["H"] + 1.3), (L - 2.0, 0.6, 1.0), rot)
    # volumi tecnici sul tetto (ai bordi del cortile)
    for u0, v0 in ((15.0, 14.0), (38.0, -16.0)):
        U[P.F + "_cortile"].prisma(P.rett(u0, u0 + 6.0, v0, v0 + 4.0), CFG["H"], CFG["H"] + 2.6, tetto=U["tetto"])
