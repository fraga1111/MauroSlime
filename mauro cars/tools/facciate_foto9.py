"""FACCIATE DALLE FOTO 9.x dell'utente (map/9.0, 9.1, 9.3, 9.4.png): Piazza Mercantile intorno alla Colonna Infame, portico
della Vallisa, palazzo in travertino di Strada Vallisa. Come facciate_foto.py, ma senza OpenCV (numpy, scipy, Pillow).

    python tools/facciate_foto9.py [--grezze]   -> gioco/facciate/<nome>.webp + map/calibra/facciate9.png

--grezze: solo le foto raddrizzate con la griglia in pixel (map/calibra/grezza_<nome>.png), per scegliere i pezzi.
Ogni facciata: 4 spigoli nella foto (alto-sx, alto-dx, basso-dx, basso-sx) -> rettangolo; poi piante, persone, moto e
segnaposto coperti con pezzi puliti della stessa foto. I muri su cui vanno sono in gioco/facciate/facciate.json.
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

QUI = Path(__file__).resolve().parents[1]
USCITA = QUI / "gioco" / "facciate"
CALIBRA = QUI / "map" / "calibra"

# nome: (foto, 4 spigoli in pixel, larghezza e altezza in uscita)
GREZZE = {
    "principale": ("9.0", [(483, 305), (816, 262), (910.5, 607), (488, 634.5)], 1080, 1190),
    "sinistra": ("9.0", [(346.5, 326), (483, 318.5), (488, 634.5), (322, 643)], 458, 1190),
    "pietra": ("9.1", [(1320, 122), (810, 230), (838, 668), (1690, 694)], 1016, 960),
    "giallo": ("9.1", [(133, 303), (613, 187), (530, 668), (-90, 650)], 1800, 1060),
    "portico": ("9.3", [(218, 22), (668, 345), (666, 643), (184, 835)], 1270, 560),
    "marmo": ("9.4", [(276, 455), (1036, 455), (1368, 870), (91, 870)], 1030, 520),
    "scritta": ("9.4", [(45, 455), (276, 455), (225, 570), (-24, 570)], 240, 205),
    "alto": ("9.4", [(430, 80), (661, 80), (1085, 440), (392, 440)], 640, 900),
}


def raddrizza(foto, spigoli, w, h):
    f = QUI / "map" / (foto + ".png")
    img = np.asarray(Image.open(f if f.exists() else f.with_suffix(".jpg")).convert("RGB")).astype(float)
    m, r = [], []
    for (x, y), (u, v) in zip(((0, 0), (w, 0), (w, h), (0, h)), spigoli):
        m += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        r += [u, v]
    q = np.r_[np.linalg.solve(np.array(m, float), np.array(r, float)), 1].reshape(3, 3)
    x, y = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    p = q @ np.stack([x.ravel(), y.ravel(), np.ones(w * h)])
    u, v = p[0] / p[2] - 0.5, p[1] / p[2] - 0.5
    return np.stack([map_coordinates(img[..., k], [v, u], order=1, mode="nearest").reshape(h, w) for k in range(3)], -1)


def griglia(img):
    g = Image.fromarray(np.uint8(np.clip(img, 0, 255)))
    d = ImageDraw.Draw(g, "RGBA")
    for x in range(0, g.width, 50):
        d.line([(x, 0), (x, g.height)], fill=(255, 0, 0, 150 if x % 100 == 0 else 50))
        if x % 100 == 0:
            d.text((x + 3, 2), str(x), fill=(255, 0, 0))
    for y in range(0, g.height, 50):
        d.line([(0, y), (g.width, y)], fill=(0, 0, 255, 150 if y % 100 == 0 else 50))
        if y % 100 == 0:
            d.text((3, y + 2), str(y), fill=(0, 0, 255))
    return g


def pezzo(img, x0, y0, x1, y1, specchio=False, w=None, h=None):
    """Ritaglio (pixel), se serve specchiato e portato a w x h."""
    r = img[int(y0):int(y1), int(x0):int(x1)].copy()
    if specchio:
        r = r[:, ::-1]
    if w or h:
        r = misura(r, w or r.shape[1], h or r.shape[0])
    return r


def misura(r, w, h):
    return np.asarray(Image.fromarray(np.uint8(np.clip(r, 0, 255))).resize((int(w), int(h)), Image.LANCZOS)).astype(float)


def metti(img, r, x, y, sfuma=6, tono=False):
    """Incolla r con l'angolo in alto a sinistra in (x, y), bordi sfumati (non quelli sul bordo dell'immagine);
    tono = prende il colore medio di quello che copre lungo il bordo."""
    x, y = int(x), int(y)
    r = r[max(0, -y):, max(0, -x):]
    x, y = max(0, x), max(0, y)
    r = r[:img.shape[0] - y, :img.shape[1] - x]
    h, w = r.shape[:2]
    q = img[y:y + h, x:x + w]
    if tono:
        b = np.ones((h, w), bool)
        b[8:-8, 8:-8] = False
        r = r + np.median(q[b], 0) - np.median(r[b], 0)
    m = np.ones((h, w))
    if sfuma > 0:
        i, j = np.arange(w) + 0.5, np.arange(h) + 0.5
        kx = np.minimum(np.where(x == 0, 1, i / sfuma), np.where(x + w >= img.shape[1], 1, (w - i) / sfuma))
        ky = np.minimum(np.where(y == 0, 1, j / sfuma), np.where(y + h >= img.shape[0], 1, (h - j) / sfuma))
        m = np.clip(np.minimum(kx[None], ky[:, None]), 0, 1)
    q[:] = r * m[..., None] + q * (1 - m[..., None])


def ripeti(r, w, h):
    """Muro w x h col pezzo pulito r ripetuto a specchio (cosi' le file di pietre continuano)."""
    nx, ny = w // r.shape[1] + 1, h // r.shape[0] + 1
    fila = np.hstack([r if i % 2 == 0 else r[:, ::-1] for i in range(nx)])
    return np.vstack([fila if i % 2 == 0 else fila[::-1] for i in range(ny)])[:h, :w]


def luce(img, k, tinta=(1, 1, 1)):
    return np.clip(img * k * np.array(tinta), 0, 255)


def colonna(g):
    """map/9.0: palazzo dietro la Colonna Infame (70 px/m). Restituisce fronte, tratto a sinistra del pluviale, lato lungo."""
    p = g["principale"].copy()
    metti(p, pezzo(p, 0, 16, 1080, 34)[::-1], 0, 0, 0)                          # cielo e tettoia sopra il cornicione
    muro = pezzo(p, 905, 905, 1056, 1055)                                       # pietra pulita del piano terra
    metti(p, pezzo(p, 1035, 0, 1058, 1190, True), 1057, 0, 3)                   # striscia di cielo a destra
    metti(p, pezzo(p, 553, 422, 645, 632), 793, 422, 3)                         # scritta di Google sulla porta e sul muro
    metti(p, pezzo(p, 905, 425, 1064, 487), 890, 486, 5)
    metti(p, pezzo(p, 925, 420, 1000, 632), 1012, 420, 5)                       # vasi sul balcone
    metti(p, pezzo(p, 190, 538, 244, 631), 242, 538, 3)
    metti(p, misura(muro, 184, 160), 896, 1032, 8)                              # graffiti e piante a destra
    metti(p, muro[:, :130], 656, 1040, 6)
    metti(p, muro[:, :44], 660, 890, 5)
    metti(p, muro[:, :100], 420, 1045, 6)
    metti(p, pezzo(p, 470, 940, 490, 1045), 470, 1040, 3)                       # il pluviale fino a terra
    metti(p, pezzo(p, 470, 940, 490, 1045), 470, 1100, 3)
    metti(p, pezzo(p, 842, 938, 918, 1190, True), 766, 938, 2)                  # serranda: meta' pulita, specchiata
    metti(p, muro[:60, :70], 604, 850, 5)                                       # colonna davanti al muro
    metti(p, muro[:60, :70], 604, 890, 5)
    metti(p, pezzo(p, 764, 938, 920, 1190), 526, 938, 4)
    metti(p, muro[:, 40:], 198, 925, 5)                                         # ulivo
    metti(p, muro[:, 40:], 198, 1050, 5)
    metti(p, pezzo(p, 129, 935, 212, 1190, True), 46, 935, 2)                   # portone: meta' destra specchiata
    metti(p, pezzo(p, 152, 985, 194, 1130), 108, 985, 2)
    metti(p, muro[:, :50], 0, 955, 5)
    metti(p, muro[:, :50], 0, 1050, 5)
    s = g["sinistra"].copy()
    metti(s, pezzo(p, 500, 0, 958, 84), 0, 0, 6)                                # stesso cornicione del fronte
    metti(s, pezzo(s, 14, 640, 40, 835, True), 0, 640, 5)
    metti(s, ripeti(muro, 458, 365), 0, 830, 10)
    metti(s, pezzo(p, 762, 936, 922, 1190), 26, 936, 5)
    metti(s, pezzo(p, 762, 936, 922, 1190), 272, 936, 5)
    for q in (p, s):                                                            # in alto la foto tira al verde
        k = np.clip(1 - np.arange(q.shape[0]) / 330, 0, 1)[:, None]
        q[..., 1] *= 1 - 0.09 * k
        q[..., 0] *= 1 + 0.05 * k
    p, s = luce(p, 1.2, (1.04, 1.0, 0.95)), luce(s, 1.2, (1.04, 1.0, 0.95))
    return {"mercantile_colonna": p, "mercantile_colonna_sx": s, "mercantile_colonna_ovest": np.hstack([s, p])[:, ::-1]}


def strada(g):
    """map/9.1: palazzo in pietra e palazzo giallo ai lati della strada con l'arco (70 px/m)."""
    p = g["pietra"].copy()                                                      # qui e' allo specchio: si gira alla fine
    metti(p, pezzo(p, 0, 14, 1016, 28)[::-1], 0, 0, 0)
    metti(p, pezzo(p, 412, 62, 474, 332), 0, 62, 6)                             # palazzo accanto che spunta a sinistra
    metti(p, pezzo(p, 60, 0, 120, 66), 0, 0, 4)
    metti(p, pezzo(p, 306, 330, 372, 655), 0, 330, 6)
    metti(p, pezzo(p, 640, 745, 740, 960), 0, 745, 8, True)
    metti(p, pezzo(p, 440, 798, 582, 960), 776, 798, 2)                         # porta di legno dietro la siepe
    metti(p, pezzo(p, 628, 770, 742, 960), 919, 770, 5)
    metti(p, pezzo(p, 628, 770, 648, 960), 756, 770, 4)
    fianco = np.hstack([p[:, 590:][:, ::-1][:, :426], p])
    y = g["giallo"].copy()
    porta = pezzo(y, 1465, 772, 1733, 1060)                                     # arco con la serranda, muro bianco intorno
    metti(porta, pezzo(y, 1400, 772, 1492, 872), 172, 0, 6)                     # via il lampione
    metti(porta, pezzo(y, 1550, 922, 1604, 948), 85, 122, 2)                    # via il cartello giallo
    metti(porta, pezzo(y, 1665, 900, 1733, 990), 200, 198, 5)                   # via i vasi
    metti(y, pezzo(y, 1735, 890, 1800, 975), 1735, 975, 5)
    intero = np.hstack([y[:, 340:1733], y[:, 340:1800]])                        # 25 m di foto, poi si ripete: 40,8 m
    terra = np.hstack([porta if i % 2 == 0 else porta[:, ::-1] for i in range(11)])[:, -2786:]
    metti(intero, terra, 0, 772, 4)
    metti(intero, pezzo(y, 1628, 772, 1733, 872), 1628 + 1053, 772, 5)          # un lampione solo, vicino allo spigolo
    metti(intero, pezzo(y, 1728, 0, 1796, 1060, True), 0, 0, 2)
    return {"mercantile_pietra": p[:, ::-1], "mercantile_pietra_strada": fianco, "mercantile_giallo": intero,
            "mercantile_giallo_strada": intero[:, ::-1][:, :2555]}


def vallisa(g):
    """map/9.3: portico a tre archi della chiesa della Vallisa (100 px/m); sopra, muro della stessa pietra."""
    p = g["portico"].copy()
    blocchi = pezzo(p, 12, 110, 98, 325)                                        # pietra pulita a sinistra dell'arco
    metti(p, blocchi[:110], 0, 0, 8)
    metti(p, blocchi, 5, 345, 8)
    sbarre = pezzo(p, 122, 328, 188, 428)                                       # cancello pulito del primo arco
    def cancello(x0, x1):
        q = np.hstack([sbarre if i % 2 == 0 else sbarre[:, ::-1] for i in range(7)])[:, :x1 - x0]
        q = np.vstack([q, q[14:], q[14:]])[:226]
        metti(p, q, x0, 326, 4)
    cancello(120, 442)
    cancello(512, 790)
    cancello(888, 1216)
    chiaro = np.median(p[330:400, 455:500].reshape(-1, 3), 0)
    for x0, x1 in ((440, 514), (788, 890), (1214, 1270)):                       # pilastri
        q = misura(ripeti(blocchi, x1 - x0, 252), x1 - x0, 252)
        metti(p, q + (chiaro - np.median(q.reshape(-1, 3), 0)) * 0.6, x0, 308, 2)
    gradino = ripeti(blocchi[60:78], 1270, 18)
    metti(p, gradino * 1.06, 0, 542, 1)
    p = misura(p, 1270, 600)
    pietra = pezzo(g["pietra"], 612, 165, 798, 312, h=206, w=260)                # filari puliti di map/9.1, colore di map/9.3
    sopra = np.vstack([np.roll(ripeti(pietra, 1300, 206), 97 * i, 1) for i in range(4)])[:642, :1270]
    tinta = np.median(p[8:60, 200:1200].reshape(-1, 3), 0)
    sopra = tinta + (sopra - np.median(sopra.reshape(-1, 3), 0)) * 0.55
    m = np.vstack([sopra, p])
    m[634:642] *= 0.72                                                          # ombra sotto la cornice del portico
    return {"vallisa_portico": luce(m, 1.0, (1.06, 0.99, 0.95))}


def travertino(g):
    """map/9.4: palazzo col travertino, il cancello e il CAF all'angolo di Strada Vallisa (10 m, 100 px/m)."""
    t = g["marmo"].copy()
    lastre = pezzo(t, 376, 262, 492, 420, w=130, h=170)
    metti(t, pezzo(t, 82, 120, 285, 205), 82, 0, 4)                             # ombra viola sotto il balcone
    metti(t, pezzo(t, 82, 120, 285, 205), 82, 60, 4)
    metti(t, misura(lastre, 66, 200), 438, 50, 3)                               # bandiera
    metti(t, lastre, 364, 432, 2)                                               # manifesto
    for y in (478, 505):                                                        # tasti e scritte di Maps
        metti(t, pezzo(t, 290, 440, 366, 478), 290, y, 2)
    metti(t, pezzo(t, 0, 345, 34, 385), 0, 434, 2)
    metti(t, pezzo(t, 690, 425, 765, 520, w=440), 504, 425, 4)
    sin = np.vstack([g["scritta"], pezzo(t, 0, 205, 240, 520)])
    metti(t, t[:, 2:14], 0, 0, 0)
    t = np.hstack([sin, t])
    t = np.vstack([t, t[411:][::-1]])                                           # la foto si ferma a 75 cm da terra
    w, h, k = 1300, 2122, 0.9                                                   # 130 px/m
    t = misura(t, t.shape[1] * k, t.shape[0] * k)
    a = g["alto"]
    ruvido = pezzo(a, 58, 640, 196, 775, w=180, h=176)
    m = ripeti(ruvido, w, h)
    intonaco = np.array((186.0, 168.0, 143.0))
    m = intonaco + (m - np.median(m.reshape(-1, 3), 0)).mean(2, keepdims=True) * 0.7
    finestra = luce(pezzo(a, 199, 638, 512, 792, w=275, h=215), 1.15)
    finestra[finestra.mean(2) > 175] = intonaco                                 # macchie di sole sul muro
    porta = pezzo(g["pietra"], 483, 470, 582, 655, w=150, h=300)
    for z in (4.75, 8.05, 11.35):
        y = h - (z + 0.03) * 130
        metti(m, np.full((324, 174, 3), 205.0), 150, y - 324, 2)
        metti(m, porta, 162, y - 310, 2)
        for x in (520, 900):
            metti(m, finestra, x, y - 330, 5)
    metti(m, ripeti(misura(lastre, 117, 153), w, t.shape[0]), 0, h - t.shape[0], 0)
    metti(m, t, w - t.shape[1], h - t.shape[0], 2)
    return {"vallisa_travertino": luce(m, 1.1)}


def main():
    CALIBRA.mkdir(exist_ok=True)
    g = {n: raddrizza(*v) for n, v in GREZZE.items()}
    if "--grezze" in sys.argv:
        for n, i in g.items():
            griglia(i).save(CALIBRA / ("grezza_%s.png" % n))
        return
    tutte = {**colonna(g), **strada(g), **vallisa(g), **travertino(g)}
    for n, i in tutte.items():
        o = Image.fromarray(np.uint8(np.clip(i, 0, 255)))
        o = o.resize((round(o.width / 4) * 4, round(o.height / 4) * 4), Image.LANCZOS)     # multipli di 4: compressione video
        o.save(USCITA / (n + ".webp"), quality=92)
        o.save(CALIBRA / ("finita_%s.png" % n))
        print("%-26s %4d x %4d" % (n, *o.size))


if __name__ == "__main__":
    main()
