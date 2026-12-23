"""FACCIATE DI LARGO CHIURLIA e dintorni (Strada Palazzo dell'Intendenza, Palazzo del Governo, Palazzo dell'Economia) e
BASOLATO nero della via, dalle foto a licenza libera di map/chiurlia/ (Wikimedia Commons, autori in FONTI.md).
Come facciate_foto9.py: 4 spigoli nella foto -> rettangolo, poi pezzi puliti della stessa foto sopra persone, cartelli, auto.

    python tools/facciate_chiurlia.py [--grezze]   -> gioco/facciate/chiurlia_*.webp + map/calibra/finita_*.png

--grezze: solo le foto raddrizzate con la griglia in pixel (map/calibra/grezza_*.png).
"""
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import find_objects, gaussian_filter, label

from facciate_foto9 import CALIBRA, QUI, USCITA, griglia, luce, metti, misura, pezzo, raddrizza, ripeti

M = 64          # pixel per metro delle facciate
# nome: (foto, 4 spigoli alto-sx, alto-dx, basso-dx, basso-sx, larghezza e altezza in uscita)
GREZZE = {
    "archi": ("archi", [(345, 725), (2752, 675), (3210, 3355), (-60, 3365)], 1056, 992),
    "archi2": ("san_giuseppe", [(845, 1385), (3800, 1315), (3915, 2790), (784, 2790)], 922, 384),
    "piastrelle": ("largo", [(232, -190), (815, 330), (815, 1430), (232, 1500)], 520, 760),
    "pietra": ("intendenza", [(2590, 212), (3500, -1122), (3500, 2280), (2590, 1804)], 620, 684),
    "portone": ("intendenza", [(620, -345), (1240, 595), (1240, 1675), (620, 2036)], 814, 594),
    "economia": ("san_domenico", [(1240, 1191), (2050, 483), (2050, 2280), (1240, 2201)], 1280, 1024),
    "governo": ("governo", [(1012, 1199), (3195, 115), (3195, 2371), (1012, 2272)], 1700, 960),
    "governo_lato": ("governo", [(3195, 115), (3590, 240), (3590, 2363), (3195, 2371)], 320, 960),
    "portale": ("governo_portale", [(920, 767), (1672, 603), (1672, 2945), (920, 2930)], 320, 960),
    "arancio": ("largo", [(95, 480), (150, 480), (150, 800), (95, 800)], 110, 640),
    "basole": ("san_domenico", [(1233, 2992), (2209, 2992), (2906, 3885), (954, 3885)], 700, 1040),
}


def mosaico(pezzi, w, h, seme):
    """Muro w x h coi pezzi puliti messi a caso (anche allo specchio), bordi sfumati: niente disegno che si ripete."""
    rng = np.random.default_rng(seme)
    tono = np.median(np.concatenate([p.reshape(-1, 3) for p in pezzi]), 0)
    pezzi = [p + (tono - np.median(p.reshape(-1, 3), 0)) * 0.85 for p in pezzi]
    m = ripeti(pezzi[0], w, h)
    y = 0
    while y < h:
        alto = min(p.shape[0] for p in pezzi)
        x = -int(rng.integers(0, 60))
        while x < w:
            p = pezzi[int(rng.integers(len(pezzi)))][:alto]
            p = p[:, ::-1] if rng.random() < 0.5 else p
            metti(m, p, x, y, 9) if x >= 0 else metti(m, p[:, -x:], 0, y, 9)
            x += p.shape[1] - 9
        y += alto - 9
    return m


def largo(g):
    """Palazzo bianco ad archi in fondo a Largo Chiurlia; lato e fronte sud COMPOSTI con gli stessi pezzi (64 px/m)."""
    a = g["archi"].copy()
    metti(a, pezzo(a, 210, 24, 330, 90), 0, 22, 4)                              # sole in alto a sinistra
    metti(a, pezzo(a, 210, 90, 300, 175), 0, 88, 4)
    metti(a, pezzo(a, 283, 868, 326, 992, True), 0, 868, 0)                     # furgone: stipite dell'altro lato
    metti(a, pezzo(a, 386, 874, 428, 992, True), 594, 874, 4)                   # persona sotto l'arco
    metti(a, pezzo(a, 975, 812, 1012, 836), 972, 778, 3)                        # nastro sulla grata
    metti(a, pezzo(a, 655, 900, 700, 940), 296, 900, 5)                         # segno rosso
    finestra, grata, arco = pezzo(a, 438, 172, 570, 612), pezzo(a, 916, 766, 1026, 920), pezzo(a, 0, 722, 336, 992)
    lampione = pezzo(a, 268, 576, 322, 696)
    liscio = pezzo(a, 575, 24, 705, 550)
    pietra = pezzo(a, 655, 640, 758, 992)
    pietra2 = pezzo(a, 846, 640, 912, 992)
    metti(a, finestra, 901, 172, 4)
    bordo, ciglio = pezzo(a, 330, 5, 700, 24), pezzo(a, 330, 606, 440, 642)

    def bianco(w, finestre, grate=(), archi=(), lampioni=()):
        m = np.zeros((992, w, 3))
        m[:] = ripeti(liscio, w, 992)
        pulita = pietra.copy()
        metti(pulita, pietra[100:232], 0, 222, 8)                               # senza le macchie scure in basso
        muro = np.hstack([pulita, pietra2, pulita[:, ::-1], pietra, pulita[::1, ::-1], pietra2[:, ::-1]])
        metti(m, np.hstack([muro] * (w // muro.shape[1] + 1))[:, :w], 0, 640, 0)
        metti(m, ripeti(ciglio, w, ciglio.shape[0]), 0, 606, 0)
        metti(m, ripeti(bordo, w, 19), 0, 0, 0)
        for x in archi:
            metti(m, arco, x, 722, 4)
        for x in finestre:
            metti(m, finestra, x - 66, 172, 4)
        for x in grate:
            metti(m, grata, x - 55, 766, 4)
        for x in lampioni:
            metti(m, lampione, x - 27, 576, 3)
        return m
    fondo = bianco(1656, (1300, 1530), (1300, 1530))
    sfuma = np.clip((1010 - np.arange(1032)) / 130, 0, 1)[None, :, None]         # la foto finisce sfumando
    fondo[19:, :1032] = a[19:, :1032] * sfuma[:] + fondo[19:, :1032] * (1 - sfuma)
    metti(fondo, finestra, 901, 172, 4)
    metti(fondo, grata, 916, 766, 3)
    lato = bianco(1318, (130, 400, 670, 940, 1190), (130, 400, 670), (960,), (265, 805))
    sud = bianco(1746, (150, 480, 810, 1140, 1470, 1640), (150, 480, 810, 1140, 1470), (), (315, 975))
    caldo = (1.03, 0.98, 0.88)                                                  # la foto e' all'ombra: tira al blu
    return {"chiurlia_archi": luce(fondo, 1, caldo), "chiurlia_lato": luce(lato, 1, caldo), "chiurlia_sud": luce(sud, 1, caldo)}


def governo(g):
    """Palazzo del Governo su Piazza della Liberta': meta' destra e portale dalle foto, la sinistra ripete la destra."""
    p, o = g["governo"], g["portale"]
    zoccolo = np.vstack([p[900:960], p[898:960][::-1]])[:, 1137:1407]           # il piede e' dietro alle auto: allo specchio
    p = np.vstack([p, p[888:][::-1]])
    for c in (200, 470, 742, 1010, 1270, 1525):
        metti(p, zoccolo, c - 135, 910, 3)
    metti(p, zoccolo[:, :52], 1648, 910, 3)
    metti(p, zoccolo[:, :70], 0, 910, 3)
    o = np.vstack([o[:845], misura(o[790:845], o.shape[1], 187)])               # portone e stipiti fino a terra
    metti(o, pezzo(p, 1100, 0, 1420, 66), 0, 0, 0)                              # cielo sopra il cornicione
    pilastro, campate = p[:, 1652:1700], p[:, :1652]
    metti(campate, pezzo(p, 540, 340, 600, 366), 492, 346, 5)                   # intonaco caduto
    fronte = np.hstack([pilastro, campate, o, campate, pilastro])
    angolo = np.hstack([pilastro, p[:, 1420:1652], pilastro])
    return {"governo_fronte": fronte, "governo_angolo": angolo}


def economia(g):
    p = g["economia"].copy()
    p[:, :60] = p[:, 60:120]                                            # casa accanto
    metti(p, pezzo(p, 0, 40, 1280, 262), 0, 280, 3)                             # secondo piano senza i fili
    for x in range(662, 1280, 123):
        metti(p, pezzo(p, 416, 512, 539, 662), x, 512, 2)
    metti(p, pezzo(p, 480, 690, 520, 735), 412, 692, 5)
    metti(p, pezzo(p, 60, 497, 430, 513), 640, 497, 2)
    metti(p, pezzo(p, 60, 497, 330, 513), 1010, 497, 2)
    terra = pezzo(p, 957, 792, 1080, 966)
    metti(terra, pezzo(terra, 70, 42, 118, 86), 70, 84, 3)                      # riflessi sul marmo
    metti(terra, pezzo(terra, 70, 42, 118, 86), 70, 126, 3)
    for x in range(957 - 123 * 8, 1280, 123):
        metti(p, terra if x >= 0 else terra[:, -x:], max(x, 0), 792, 0)
    metti(p, ripeti(pezzo(p, 0, 905, 1280, 962), 1280, 62), 0, 962, 2)
    p = np.hstack([p[:, :1208], p[:, 470:1208], p[:, 470:574]])
    c = gaussian_filter(p.mean(0), (70, 0), mode="nearest")                     # stesso tono da un capo all'altro
    p *= (p.reshape(-1, 3).mean(0) / c)[None]
    return {"economia_fronte": p}


def via(g):
    """Le due case all'imbocco di Strada Palazzo dell'Intendenza: piano terra dalla foto, piani alti COMPOSTI."""
    s = g["pietra"]                                                             # 120 px/m
    muro = [pezzo(s, 185, 92, 328, 262), pezzo(s, 6, 70, 134, 240), pezzo(s, 190, 380, 288, 505, w=143, h=170)]
    w, h = 1416, 1392
    m = mosaico(muro, w, h, 5)
    metti(m, ripeti(pezzo(s, 186, 574, 300, 684), w, 110), 0, h - 110, 0)
    porta = pezzo(s, 292, 358, 402, 684)
    porta = np.hstack([porta, porta[:, ::-1]])
    imposta = pezzo(s, 336, 140, 472, 208)
    imposta = np.vstack([imposta if i % 2 == 0 else imposta[::-1] for i in range(4)] + [pezzo(s, 336, 208, 472, 250)])
    for x in (150, 620, 1090):
        metti(m, porta, x, h - 326, 0)
    metti(m, pezzo(s, 218, 505, 292, 575), 430, h - 180, 3)
    for z in (4.0, 7.6):
        for x in (190, 660, 1130):
            metti(m, imposta, x, h - int(z * 120) - imposta.shape[0], 3)
    pietra = misura(m, w * 0.75, h * 0.75)

    t = g["portone"].copy()                                                     # 110 px/m
    metti(t, pezzo(t, 420, 440, 498, 545), 270, 536, 3)                         # paletti verdi
    metti(t, pezzo(t, 505, 470, 565, 542), 565, 538, 4)
    metti(t, pezzo(t, 640, 470, 680, 545), 625, 538, 4)
    fughe, base = pezzo(t, 62, 105, 222, 335), pezzo(t, 5, 448, 240, 594)
    h = 2202

    def palazzo(w, alte, basse, portone):
        m = ripeti(np.vstack([fughe[:, ::1]]), w, h)
        for y in range(h - 146, -230, -230):                                        # le fughe orizzontali vanno in fila
            metti(m, np.hstack([fughe, fughe[:, ::-1]] * 8)[:, :w], 0, y - 230, 0)
        liscio = np.median(fughe.reshape(-1, 3), 0)
        alto = h - 640
        grana = gaussian_filter(np.random.default_rng(2).normal(0, 1, (alto, w)), 14) * 60
        m[:alto] = liscio + grana[..., None]
        metti(m, ripeti(luce(base, 1.0), w, 146), 0, h - 146, 0)
        if portone:
            metti(m, t[0:594, 262:642], 600, h - 594, 5)
        for x in basse:
            metti(m, luce(imposta, 1.0)[:250], x, h - 146 - 320, 3)
        cornice = np.full((330, 176, 3), 206.0)
        for k in range(4):
            y = h - int((6.4 + 3.3 * k) * 110)
            metti(m, np.clip(liscio * 1.12, 0, 255) * np.ones((22, w, 1)), 0, y + 4, 3)
            for x in alte:
                metti(m, cornice, x, y - 330, 2)
                metti(m, imposta, x + 20, y - imposta.shape[0], 2)
        m[:44] = np.clip(liscio * 1.15, 0, 255)
        m[44:52] = liscio * 0.7
        return luce(misura(m, w * 0.6, h * 0.6), 1.12, (1.0, 0.99, 0.97))
    return {"intendenza_pietra": pietra, "intendenza_portone": palazzo(1573, (150, 700, 1250), (120, 1150), True),
            "intendenza_lato": palazzo(2280, (150, 610, 1070, 1530, 1990), (150, 610, 1070, 1530, 1990), False)}


def case(g):
    """Casa a piastrelle beige e casa arancione a sinistra di Largo Chiurlia: muro e persiane veri, resto COMPOSTO (84 px/m)."""
    p = g["piastrelle"]
    muro = [pezzo(p, 158, 44, 328, 158), pezzo(p, 414, 84, 516, 160, w=170, h=114)]
    s = pezzo(p, 84, 113, 134, 158)
    avvolgibile = np.vstack([s if i % 2 == 0 else s[::-1] for i in range(5)])[:210]
    finestra = np.ones((226, 76, 3)) * (216.0, 208, 190)
    finestra[12:222, 13:63] = avvolgibile
    serranda = misura(np.hstack([avvolgibile, avvolgibile[:, ::-1]]), 230, 235) * 0.8
    out = {}
    for nome, w, xs in (("chiurlia_piastrelle", 1000, (130, 390, 650, 900)), ("chiurlia_arancio", 388, (115, 285))):
        h = 975
        if nome.endswith("arancio"):
            c = np.median(g["arancio"].reshape(-1, 3), 0) * (0.97, 0.84, 0.68)
            m = c + (gaussian_filter(np.random.default_rng(4).normal(0, 1, (h, w)), 12) * 55)[..., None]
        else:
            m = mosaico(muro, w, h, 8)
        m[:26] = np.array((205.0, 196, 178))
        m[-34:] = np.array((150.0, 143, 132))
        for z in (3.7, 7.1):
            y = h - int(z * 84)
            m[y:y + 12] = np.array((214.0, 206, 188))
            for x in xs:
                metti(m, finestra, x - 38, y - 226, 2)
        for x in xs[::2] if len(xs) > 2 else (194,):
            metti(m, np.ones((250, 250, 3)) * (206.0, 198, 180), x - 60, h - 268, 2)
            metti(m, serranda, x - 50, h - 253, 2)
        out[nome] = m
    return out


def basolato():
    """Le basole di pietra lavica della via (foto san_domenico): si raddrizzano, si ritagliano da sole una per una (i pezzi
    chiari tra le fughe scure) e si rimettono in file in un quadrato di 8 m che si ripete ("pavimenti" in facciate.json)."""
    b = raddrizza("chiurlia/san_domenico", *GREZZE["basole"][1:])
    b = Image.fromarray(np.uint8(b)).resize((700, 2100), Image.LANCZOS).rotate(-54, expand=True, resample=Image.BICUBIC)
    b = np.asarray(b).astype(float)
    grigio = gaussian_filter(b.mean(2), 2.5)
    chiari, _ = label(grigio > 92)
    lastre = []
    for i, (sy, sx) in enumerate(find_objects(chiari), 1):
        h, w = sy.stop - sy.start, sx.stop - sx.start
        if not (80 < h < 330 and 110 < w < 420):
            continue
        y0, y1, x0, x1 = sy.start, sy.stop, sx.start, sx.stop
        while y1 - y0 > 70 and x1 - x0 > 90:                                    # stringe finche' e' tutta pietra
            lati = {k: (chiari[q] != i).mean() for k, q in {
                "su": np.s_[y0:y0 + 3, x0:x1], "giu": np.s_[y1 - 3:y1, x0:x1], "sx": np.s_[y0:y1, x0:x0 + 3], "dx": np.s_[y0:y1, x1 - 3:x1]}.items()}
            k = max(lati, key=lati.get)
            if lati[k] < 0.03:
                break
            y0, y1, x0, x1 = y0 + 3 * (k == "su"), y1 - 3 * (k == "giu"), x0 + 3 * (k == "sx"), x1 - 3 * (k == "dx")
        else:
            continue
        p = b[y0 + 4:y1 - 4, x0 + 4:x1 - 4]
        if p.mean(2).std() < 34:                                                # non quelle bagnate che luccicano
            lastre.append(p)
    print("lastre trovate:", len(lastre))
    n, file_, rng = 2048, 16, np.random.default_rng(11)                         # 256 px/m, file da 50 cm
    medio = np.mean([np.median(p.reshape(-1, 3), 0) for p in lastre], 0)
    out = np.ones((n, n, 3)) * medio * 0.28
    alta, prima = n // file_, -1
    for r in range(file_):
        larghe = rng.uniform(120, 240, 11)
        larghe *= n / larghe.sum()
        x = rng.uniform(0, n)
        for w in larghe:
            voti = [abs(np.log(p.shape[1] / p.shape[0] / (w / alta))) + rng.uniform(0, 0.7) + 9 * (i == prima) for i, p in enumerate(lastre)]
            prima = int(np.argmin(voti))
            p = lastre[prima][::int(rng.choice((-1, 1))), ::int(rng.choice((-1, 1)))]
            pw, ph = int(w) - 5, alta - 5
            p = misura(p, pw, ph)
            t = np.median(p.reshape(-1, 3), 0)
            p = medio * rng.uniform(0.86, 1.12) + np.clip(p - t, -60, 45) * 0.9
            yy, xx = np.mgrid[0:ph, 0:pw]
            orlo = np.minimum(np.minimum(xx, pw - 1 - xx), np.minimum(yy, ph - 1 - yy))
            p *= (0.7 + 0.3 * np.clip(orlo / 7, 0, 1))[..., None]
            out[np.ix_((r * alta + np.arange(ph)) % n, (int(x) + np.arange(pw)) % n)] = p
            x += w
    return {"pavimento_basole": out * np.array((1.03, 1.0, 0.95))}


def salva(n, i):
    o = Image.fromarray(np.uint8(np.clip(i, 0, 255)))
    o = o.resize((round(o.width / 4) * 4, round(o.height / 4) * 4), Image.LANCZOS)         # multipli di 4: compressione video
    o.save(USCITA / (n + ".webp"), quality=90)
    o.save(CALIBRA / ("finita_%s.png" % n))
    print("%-24s %4d x %4d" % (n, *o.size))


def main():
    CALIBRA.mkdir(exist_ok=True)
    g = {n: raddrizza("chiurlia/" + v[0], *v[1:]) for n, v in GREZZE.items()}
    if "--grezze" in sys.argv:
        for n, i in g.items():
            griglia(i).save(CALIBRA / ("grezza_ch_%s.png" % n))
        return
    for n, i in {**largo(g), **governo(g), **economia(g), **via(g), **case(g), **basolato()}.items():
        salva(n, i)


if __name__ == "__main__":
    main()
