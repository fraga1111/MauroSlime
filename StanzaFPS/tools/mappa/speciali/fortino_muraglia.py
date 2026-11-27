# PALAZZO SPECIALE: FORTINO SANT'ANTONIO + MURAGLIA (Bari Vecchia sul mare; Google Earth 3D, /dettagli Bari Vecchia).
# Il Fortino: bastione basso di pietra con la scarpa, il cordone, i merli e la cappellina sopra (pianta OSM).
# La Muraglia (le mura lungo il lungomare) è in mappa/muraglia.py, con le quote della città vecchia.
# Niente numeri casuali.
from mappa.base import *
from mappa.speciali.romanico import blocco, unione_pietra, pianta_nome, ax_nx, muri, capanna

NOME = "Fortino Sant'Antonio"
PIETRA = (0.78, 0.75, 0.68)
H_FORTINO = 8.5


def pianta():
    return pianta_nome(NOME)


def costruisci():
    p = pianta()
    u = unione_pietra("facciata_mura", PIETRA)
    U["cornice_mura"] = Unione("cornice_mura", (0.84, 0.80, 0.70))
    cor = "cornice_mura"
    if p:                                              # Fortino
        U[u].prisma(p, 0.0, H_FORTINO, tetto=U["pietra"])
        for a, d, fu, L in muri(p):
            rot = math.atan2(d.y, d.x); mid = a + d * (L / 2)
            q = mid + fu * 0.6
            U[u].pezzo((q.x, q.y, 1.8), (L + 1.2, 1.2, 3.6), rot)              # scarpa
            q = mid + fu * 0.2
            U[cor].pezzo((q.x, q.y, 4.2), (L + 0.4, 0.45, 0.4), rot)           # cordone
            t = 0.5
            while t < L - 0.3:                                                  # merli
                q = a + d * t - fu * 0.3
                U[u].pezzo((q.x, q.y, H_FORTINO + 0.65), (0.9, 0.6, 1.3), rot)
                t += 1.8
        c = Vector((sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p)))
        blocco(u, c, (1, 0.47), 7.0, 5.5, H_FORTINO, H_FORTINO + 4.5)          # cappellina sopra
        if "tetto_coppi" in U:
            capanna("tetto_coppi", u, c, (1, 0.47), 7.0, 5.5, H_FORTINO + 4.5, 1.6, 0.3)
    # la Muraglia (muro, scarpa, piano di Via Venezia, rampe) ora è mappa/muraglia.py
