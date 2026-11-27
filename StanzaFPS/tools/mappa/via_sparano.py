# VIA SPARANO (Bari, Murattiano; Google Earth 3D): la via pedonale dello shopping, da Corso Vittorio Emanuele a
# Piazza Umberto. Si gioca solo nella via (corridoio di BORDO); dei palazzi si fanno solo le facciate sulla via
# (palazzi.muri_visti). Qui: il pavimento di lastre grigie da una facciata all'altra con le fasce di pietra
# bianca (trasversali ogni 12 m e due lungo la via), i lampioni in mezzo, panchine di pietra e fioriere.
# Un suo generatore (rd): il resto della mappa non si sposta.
from mappa.base import *

PASSO_FASCE = 12.0
PASSO_LAMPIONI = 30.0


def costruisci():
    asse = getattr(Z, "SPARANO_ASSE", None)
    if not asse: return
    a, b = Vector(asse[0]), Vector(asse[1])
    d = (b - a); L = d.length; d.normalize()
    nx = Vector((-d.y, d.x))
    larg = Z.SPARANO_LARGA + 1.5                          # un po' sotto le facciate: non resta una fessura
    rot = math.atan2(d.y, d.x)
    U["piazza_sparano"] = Unione("piazza_sparano", (0.66, 0.66, 0.64))
    con_texture(U["piazza_sparano"], "chianche", 2.5, True)
    U["piazza_sparano_fasce"] = Unione("piazza_sparano_fasce", (0.90, 0.89, 0.85))
    # pavimento (sopra strade e marciapiedi delle traverse: 0.05)
    U["piazza_sparano"].nastro([tuple(a), tuple(b)], larg, 0.05)
    # fasce bianche: due lungo la via e una trasversale ogni PASSO_FASCE
    for s in (-1, 1):
        o = nx * (s * 3.2)
        U["piazza_sparano_fasce"].nastro([tuple(a + o), tuple(b + o)], 0.5, 0.056)
    t = 4.0
    while t < L:
        c = a + d * t
        U["piazza_sparano_fasce"].nastro([tuple(c - nx * (larg / 2 - 0.3)), tuple(c + nx * (larg / 2 - 0.3))], 0.5, 0.056)
        t += PASSO_FASCE
    # arredo in mezzo alla via: lampioni (palo nero con la lanterna), panchine di pietra, fioriere tonde
    rd = random.Random(4711)
    if "fioriera" not in U:
        U["fioriera"] = Unione("pietra_fioriera", (0.78, 0.76, 0.70))           # "pietra": solida
    if "fiori_fioriera" not in U:
        U["fiori_fioriera"] = Unione("verde_fioriera", (0.20, 0.42, 0.16))
    t = 10.0; n = 0
    while t < L - 6:
        c = a + d * t
        U["ferro"].cubo((c.x, c.y, 0.05), (0.5, 0.5, 0.6), rot)               # base
        U["ferro"].cubo((c.x, c.y, 0.6), (0.18, 0.18, 4.2), rot)              # palo
        U["ferro"].cubo((c.x, c.y, 4.8), (0.5, 0.5, 0.12), rot)
        U["luce"].cubo((c.x, c.y, 4.92), (0.38, 0.38, 0.55), rot)            # lanterna
        U["ferro"].cubo((c.x, c.y, 5.47), (0.55, 0.55, 0.14), rot)
        OSTACOLI.append((c.x, c.y, 1.0))
        for k in (-1, 1):                                                     # tra un lampione e l'altro
            cm = a + d * (t + k * PASSO_LAMPIONI / 4)
            if not 4 < (cm - a).length < L - 4: continue
            r = rd.random()
            if r < 0.45:                                                       # panchina di pietra
                U["pietra"].cubo((cm.x, cm.y, 0.05), (2.0, 0.6, 0.45), rot)
                OSTACOLI.append((cm.x, cm.y, 1.5))
            elif r < 0.75:                                                     # fioriera tonda col verde
                U["fioriera"].prisma([(cm.x + 0.8 * math.cos(j * math.tau / 10), cm.y + 0.8 * math.sin(j * math.tau / 10))
                                      for j in range(10)], 0.05, 0.75)
                U["fiori_fioriera"].palla((cm.x, cm.y, 0.95), 0.75, sq=0.55)
                OSTACOLI.append((cm.x, cm.y, 1.3))
        t += PASSO_LAMPIONI; n += 1
    print("via sparano: lampioni", n)
