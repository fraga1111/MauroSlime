"""FACCIATE DI MURAT e dintorni (Teatro Piccinni, ex mercato del pesce, Rinascente, Palazzo Diana, Via Calefati 1-11,
Palazzo Atti e Marroccoli, Acquedotto Pugliese) dalle foto a licenza libera di map/murat/ (autori in FONTI.md).
Come facciate_chiurlia.py: 4 spigoli nella foto -> rettangolo, poi pezzi puliti della stessa foto sopra auto e alberi.

    python tools/facciate_murat.py [--grezze] [--solo=nome,nome]   -> gioco/facciate/*.webp + map/calibra/finita_*.png
"""
import sys

import numpy as np
from PIL import Image, ImageDraw

from facciate_chiurlia import salva
from facciate_foto9 import CALIBRA, griglia, luce, metti, misura, pezzo, raddrizza, ripeti

# nome: (foto, 4 spigoli alto-sx, alto-dx, basso-dx, basso-sx, larghezza e altezza in uscita)      48 pixel per metro
GREZZE = {
    "piccinni": ("piccinni", [(560, 77), (3730, 748), (3730, 1420), (560, 1500)], 3776, 1008),
    "pesce_s": ("pesce", [(232, 640), (1555, 187), (1555, 1979), (232, 1876)], 1008, 692),
    "pesce_e": ("pesce", [(1555, 187), (3635, 1052), (3635, 1752), (1555, 1979)], 2788, 692),
    "pesce_w": ("pesce_piazza", [(170, 804), (1755, 315), (1755, 1234), (170, 1159)], 2780, 692),
    "rinascente": ("rinascente", [(117, 1736), (1419, 394), (1419, 3680), (117, 3590)], 1500, 1270),
    "rina_spigolo": ("rinascente", [(1553, 432), (2120, 515), (2120, 3680), (1553, 3680)], 300, 1270),
    "calefati_e": ("calefati", [(127, 1736), (1446, 150), (1446, 3556), (127, 3506)], 2600, 1388),
    "calefati_n": ("calefati", [(1446, 150), (3049, 1169), (3049, 3560), (1446, 3556)], 900, 1388),
    "diana_s": ("diana", [(141, 653), (960, 90), (960, 1907), (141, 1843)], 1200, 1150),
    "diana_e": ("diana", [(960, 90), (3320, 550), (3320, 1830), (960, 1907)], 1784, 1150),
    "atti": ("atti", [(207, 150), (3406, 140), (3406, 3540), (207, 3540)], 1250, 1310),
    "atti_n": ("atti_angolo", [(985, 1126), (1882, 179), (1882, 2740), (850, 2563)], 1500, 1310),
    "marroccoli": ("marroccoli", [(180, 250), (3185, 751), (3185, 3523), (180, 3540)], 920, 1310),
    "acquedotto_s": ("acquedotto", [(134, 1997), (1650, 117), (1650, 3733), (134, 3623)], 1536, 1425),
    "acquedotto_e": ("acquedotto", [(1650, 117), (3499, 2371), (3499, 3573), (1650, 3733)], 2242, 1425),
    "argiro": ("argiro", [(120, 190), (1998, 190), (1960, 3765), (165, 3765)], 680, 1296),
    "stoppelli": ("stoppelli", [(769, 217), (3129, 128), (3360, 2800), (380, 2680)], 1080, 1250),
    "corso22": ("corso22", [(374, 181), (3161, 153), (3161, 3480), (374, 3480)], 1120, 1344),
}


def sopra(nome, su):
    """La stessa foto raddrizzata, ma solo la striscia alta `su` pixel SOPRA il rettangolo (timpano, scritta sul tetto)."""
    foto, sp, w, h = GREZZE[nome]
    m, r = [], []
    for (x, y), (u, v) in zip(((0, 0), (w, 0), (w, h), (0, h)), sp):
        m += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        r += [u, v]
    q = np.r_[np.linalg.solve(np.array(m, float), np.array(r, float)), 1].reshape(3, 3)
    p = [q @ (x, y, 1) for x, y in ((0, -su), (w, -su), (w, 0), (0, 0))]
    return raddrizza("murat/" + foto, [(a[0] / a[2], a[1] / a[2]) for a in p], w, su)


def sagoma(img, punti):
    """Fuori dal poligono (pixel) diventa trasparente."""
    m = Image.new("L", (img.shape[1], img.shape[0]), 0)
    ImageDraw.Draw(m).polygon(punti, fill=255)
    return np.dstack([np.clip(img, 0, 255), np.asarray(m).astype(float)])


class Foglio:
    """Facciata con le coordinate lette da un'anteprima: k = pixel veri per pixel dell'anteprima, (x0, y0) il suo angolo."""

    def __init__(self, img, k, x0=0, y0=0):
        self.img, self.k, self.x0, self.y0 = img.copy(), k, x0, y0

    def px(self, x, y):
        return (x - self.x0) * self.k, (y - self.y0) * self.k

    def prendi(self, x0, y0, x1, y1, specchio=False):
        return pezzo(self.img, *self.px(x0, y0), *self.px(x1, y1), specchio)

    def copia(self, da, a, largo=None, specchio=False, sfuma=5, tono=False):
        r = self.prendi(*da, specchio)
        metti(self.img, misura(r, largo * self.k, r.shape[0]) if largo else r, *self.px(*a), sfuma, tono)

    def piede(self, y):
        """Sotto la riga y ci sono auto e gente: si ripete a specchio quello che c'e' subito sopra."""
        r = int((y - self.y0) * self.k)
        n = self.img.shape[0] - r
        self.img[r:] = self.img[r - n:r][::-1]


def piccinni(g):
    f = Foglio(g["piccinni"], 2.1406)
    f.copia((1172, 410, 1186, 470), (1110, 410), largo=26, sfuma=3)             # locandina
    f.copia((29, 0, 60, 285), (0, 0), specchio=True, sfuma=3)                   # palma
    f.copia((115, 140, 205, 284), (24, 140))                                    # striscione sul balcone
    f.copia((122, 50, 286, 284), (285, 50), largo=157)                          # lampione
    f.copia((190, 40, 212, 284), (617, 40), sfuma=3)
    for x in (24, 114, 204):                                                    # semafori: archi puliti dell'ala destra
        f.copia((1111, 288, 1202, 470), (x, 288), sfuma=8)
    f.copia((1111, 288, 1202, 470), (357, 288), sfuma=8)
    f.copia((190, 250, 204, 292), (207, 250), largo=26, sfuma=3)
    f.copia((190, 274, 204, 292), (364, 274), largo=24, sfuma=3)
    f.copia((522, 225, 546, 266), (609, 225), sfuma=3)
    f.copia((1262, 288, 1279, 470), (1448, 288), sfuma=4)
    f.copia((1195, 218, 1285, 290), (1442, 218))
    f.copia((1310, 218, 1366, 290), (1387, 218))
    f.piede(447)
    chiaro = luce(f.img, 1.3, (1, 0.98, 0.95))
    punti = [(118, 299), (300, 196), (470, 106), (513, 80), (529, 38), (558, 38), (574, 95), (780, 201), (905, 268), (962, 299)]
    su = sagoma(luce(sopra("piccinni", 300), 1.3, (1, 0.98, 0.95)), [(1340 + x, y) for x, y in punti])
    return {"piccinni": chiaro, "piccinni_lato": chiaro[:, 2383:], "piccinni_su": su[:, 1340:2404]}


def pesce(g):
    s = Foglio(g["pesce_s"], 1.592, 0, 1360)
    s.copia((14, 1360, 30, 1400), (0, 1360), sfuma=3)
    zoccolo = s.prendi(100, 1748, 196, 1790)
    s.img[int(388 * 1.592):] = ripeti(zoccolo, 1008, 100)[:692 - int(388 * 1.592)]
    w = Foglio(g["pesce_w"], 1.5805, 0, 918)
    arco = misura(w.prendi(1190, 918, 1380, 1356), 298, 692)
    fin = pezzo(s.img, 386, 0, 684, 692)                                        # finestra ad arco: un interasse
    arco = arco * np.median(fin[100:330].reshape(-1, 3), 0) / np.median(arco[100:330].reshape(-1, 3), 0)
    arco = np.where(arco > 200, 200 + (arco - 200) * 0.35, arco)                # bianchi bruciati dal sole
    lati = [pezzo(s.img, 0, 0, 88, 692), pezzo(s.img, 952, 0, 1008, 692)]
    giro = lambda n: misura(np.hstack([lati[0]] + [fin] * n + [arco] * (9 - 2 * n) + [fin] * n + [lati[1]]), 2780, 692)
    return {"pesce_corto": luce(s.img, 1.04), "pesce_mare": luce(giro(3), 1.04), "pesce_piazza": luce(giro(2), 1.04)}


def rinascente(g):
    k = 2.111
    f = Foglio(g["rinascente"], k)
    p = Foglio(g["rina_spigolo"], k, 714)
    f.copia((245, 455, 415, 503), (413, 455), largo=178)                        # totem della pubblicita'
    terra = p.prendi(716, 500, 855, 601)
    terra = ripeti(terra, 1500, terra.shape[0])[:, :1500]
    f.img[int(500 * k):] = misura(terra, 1500, f.img.shape[0] - int(500 * k))
    mod, baia = f.prendi(330, 11, 626, 602), f.prendi(330, 11, 420, 602)
    nord = np.hstack([mod, mod, baia])
    lungo = np.hstack([mod, mod])
    contorno = [(1, 105), (1, 60), (46, 56), (52, 40), (61, 34), (69, 40), (78, 56), (133, 60), (133, 105)]
    return {"rinascente_nord": misura(nord, 1306, 1270), "rinascente_sparano": misura(lungo, 1096, 1270),
            "rinascente_spigolo": misura(p.img, 236, 1270), "rinascente_su": sagoma(sopra("rina_spigolo", 230), [(x * 2.239, y * 2.239 - 5) for x, y in contorno])}


def calefati(g):
    k = 2.415
    e = Foglio(g["calefati_e"], k, 0, 625)
    for x0, x1, x in ((1030, 1076, 1030), (846, 878, 1000)):                    # rami davanti all'ultima campata
        e.copia((x0, 975, x1, 1036) if x == 1030 else (x0, 1036, x1, 1100), (x, 1036))
    y = int((1136 - 625) * k)
    e.img[y:] = misura(e.prendi(0, 1122, 1076.6, 1136), e.img.shape[1], 1388 - y)   # tende, gente e cartelli davanti ai negozi
    e.img[int((1085 - 625) * k):] *= (1.08, 1.0, 0.88)
    n = Foglio(g["calefati_n"], k, 1080, 625)
    n.copia((1108, 832, 1180, 884), (1368, 832))                                # lampione
    basso = e.prendi(442, 884, 1076, 1201)
    metti(n.img, misura(basso, 900, n.img.shape[0] - 259 * k + 8) * 1.12, 0, 259 * k - 8, 8)
    a = Foglio(g["atti"], 2.111, 860)                                           # negozi: quelli di Palazzo Atti
    a.piede(602)
    neg = np.hstack([a.prendi(*x) for x in ((874, 486, 1000, 621), (1212, 486, 1316, 621), (1002, 486, 1104, 621), (1318, 486, 1444, 621))])
    y = int((1083 - 625) * k)
    metti(n.img, misura(neg, 900, 1388 - y) * (0.86, 0.86, 0.8), 0, y, 3)
    riga = np.interp(np.arange(1388), (0, 480, 560, 1388), (1.0, 1.0, 1.3, 1.45))[:, None, None]
    e.img = np.clip(e.img * riga, 0, 255)                                       # meta' bassa in ombra
    modulo = e.prendi(628, 625, 878, 1201)
    tutto = np.hstack([modulo, modulo, e.prendi(368, 625, 1076, 1201)])
    cielo = e.prendi(640, 625, 870, 640)
    tutto[:cielo.shape[0]] = ripeti(cielo, tutto.shape[1], cielo.shape[0])
    return {"calefati_cavour": misura(tutto, 2784, 1388), "calefati_nord": luce(misura(n.img, 1532, 1388), 1.12)}


def diana(g):
    f = Foglio(g["diana_e"], 1.592, 638, 1360)
    f.copia((1446, 1975, 1468, 2047), (1466, 1975), largo=54)                   # autobus
    f.piede(2042)
    muro = f.prendi(1480, 1885, 1514, 1968)
    muro = np.vstack([muro, muro[::-1]])
    for x, largo in ((1456, 64), (1312, 34)):                                   # autobus, lampioni a palla
        metti(f.img, misura(muro, largo * 1.592, muro.shape[0])[:int(117 * 1.592)], *f.px(x, 1965), 4)
    dentro = f.prendi(1364, 2010, 1436, 2026)
    metti(f.img, misura(dentro, dentro.shape[1], 72 * 1.592), *f.px(1364, 2010), 3)
    baia, centro = f.prendi(1318, 1360, 1518, 2082), f.prendi(1050, 1360, 1318, 2082)
    fronte = np.hstack([baia, baia[:, ::-1], centro, baia, baia[:, ::-1]])
    lato = np.hstack([baia, baia[:, ::-1]] * 2 + [baia])
    return {"diana_fronte": misura(fronte, 1784, 1152), "diana_lato": misura(lato, 1600, 1152)}


def atti(g):
    k = 1.673
    m = Foglio(g["marroccoli"], k, 901, 1204)
    m.piede(1975)
    a = Foglio(g["atti"], 2.111, 860)
    a.piede(602)
    a.img = a.img[14:]
    fronte = a.img
    b1, b2, b4, b5 = (a.prendi(*x) for x in ((874, 0, 1000, 614), (1002, 0, 1104, 614), (1212, 0, 1316, 614), (1318, 0, 1444, 614)))
    bianco = np.hstack([b5, b2, b4, b5, b2, b4, b1])                            # verso Corso Cavour (a destra)
    rosa = np.hstack([b2, b5, b4, b2, b5, b4]) * (0.98, 0.87, 0.75)             # il vicino color pesca della foto
    return {"atti": luce(fronte, 1.08), "marroccoli": luce(m.img, 1.15), "atti_cognetti": luce(misura(bianco, 1536, 1312), 1.08),
            "atti_pesca": luce(misura(rosa, 1520, 1312), 1.08)}


def acquedotto(g):
    k = 2.606
    s = Foglio(g["acquedotto_s"], k, 0, 1992)
    s.copia((14, 1992, 28, 2541), (0, 1992), sfuma=3)
    for da, a, largo in ((134, 88, 48), (330, 305, 24), (386, 402, 22)):        # cartelli stradali
        s.copia((da, 2440, da + 17, 2541), (a, 2440), largo=largo, sfuma=4)
    s.piede(2503)
    e = Foglio(g["acquedotto_e"], k, 592.5, 1992)
    e.copia((1230, 2160, 1318, 2310), (1368, 2160), tono=True)
    e.copia((711, 2440, 728, 2541), (687, 2440), largo=23, sfuma=4)
    e.copia((1290, 2440, 1306, 2541), (1306, 2440), largo=38, sfuma=4)
    e.piede(2503)
    ombra = np.interp(np.arange(1425), (0, 700, 950, 1425), (1, 1, 1.25, 1.35))[:, None, None]
    s.img, e.img = np.clip(s.img * ombra, 0, 255), np.clip(e.img * ombra, 0, 255)
    return {"acquedotto_sud": s.img, "acquedotto_est": luce(e.img, 1.1)}


def altri(g):
    """Palazzi veri di Bari usati anche dove non c'e' una foto (Via Sparano, Via Calefati)."""
    a = g["argiro"].copy()
    metti(a, pezzo(a, 436, 985, 494, 1085), 374, 985, 5)                        # bandiera
    a = a[:, 10:-10]
    c = Foglio(g["corso22"], 1120 / 693, 1797, 41)
    c.copia((1950, 490, 2075, 745), (2208, 490))                                # lampioni
    c.copia((1825, 490, 1950, 745), (2335, 490))
    c.copia((1935, 640, 1960, 745), (2063, 640), sfuma=3)
    y = int((745 - 41) * c.k)
    c.img[y:] = misura(c.prendi(1797, 745, 2490, 771), 1120, 1344 - y)          # cantiere e auto davanti ai negozi
    s = g["stoppelli"].copy()
    s[:, 855:] = s[:, :225][:, ::-1]                                            # lampione: ultima campata = la prima allo specchio
    s[1165:] = s[1165 - 85:1165][::-1]
    s[1035:1100, 895:1015] = s[1035:1100, 65:185]                               # insegna: di nuovo per il verso giusto
    s, c = luce(s, 1.15)[10:], c.img[:, 12:]
    togli = lambda i, y0, y1: np.vstack([i[:y0], i[y1:]])                       # piani in meno, per le case basse
    return {"argiro": a, "corso22": c, "stoppelli": s, "argiro_basso": togli(a, 500, 717), "corso22_basso": togli(c, 264, 683),
            "stoppelli_basso": togli(s, 275, 789)}


FAI = {"piccinni": piccinni, "pesce": pesce, "rinascente": rinascente, "calefati": calefati, "diana": diana, "atti": atti,
       "acquedotto": acquedotto, "altri": altri}


def main():
    CALIBRA.mkdir(exist_ok=True)
    solo = next((a.split("=")[1].split(",") for a in sys.argv if a.startswith("--solo=")), None)
    if "--grezze" in sys.argv:
        for n, v in GREZZE.items():
            if not solo or n in solo:
                griglia(raddrizza("murat/" + v[0], *v[1:])).save(CALIBRA / ("grezza_mu_%s.png" % n))
        return
    g = {n: raddrizza("murat/" + v[0], *v[1:]) for n, v in GREZZE.items()}
    for n, f in FAI.items():
        if not solo or n in solo:
            for nome, img in f(g).items():
                salva(nome, img)


if __name__ == "__main__":
    main()
