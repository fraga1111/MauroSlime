"""FACCIATE DALLE FOTO, senza Blender: dagli screenshot di map/ alle texture raddrizzate in gioco/facciate/.
Le monta sui palazzi scripts/pista/facciate.gd (muri, balconi e pluviali in gioco/facciate/facciate.json).

    python tools/facciate_foto.py [--grezze] [--solo=2|3|7|21|pavimento]      (serve numpy + opencv: pip install opencv-python)
        -> gioco/facciate/*.webp + map/calibra/facciate.png (tutte insieme, per guardarle)

Come si fa una facciata nuova:
  1. trova da dove guarda la foto: tools/scorcio_camera.py (cono della piantina "plan1 dettagli.png");
  2. prendi nella foto i 4 spigoli della facciata (alto-sx, alto-dx, basso-dx, basso-sx) e chiama raddrizza();
  3. togli quello che sta DAVANTI al muro (piante, persone, segnaposto) copiando pezzi puliti della stessa foto;
  4. aggiungi il muro in facciate.json (A = sinistra guardando il muro, metri x est, y nord).
Qui dentro le misure sono in CENTIMETRI di facciata (x da sinistra, y dall'alto); S = pixel per centimetro.
"""
from pathlib import Path
import sys

import cv2
import numpy as np

QUI = Path(__file__).resolve().parents[1]
USCITA = QUI / "gioco" / "facciate"
S = 1.5


def raddrizza(foto, spigoli, larga, alta, zona=None):
    """Facciata vista di fronte. spigoli: 4 punti della foto <-> rettangolo larga x alta (cm).
    zona (x0, y0, x1, y1) in cm: quale parte tenere (può uscire dal rettangolo). Fuori dalla foto alfa = 0."""
    x0, y0, x1, y1 = zona or (0, 0, larga, alta)
    h = cv2.getPerspectiveTransform(np.float32(spigoli), np.float32([(0, 0), (larga, 0), (larga, alta), (0, alta)]))
    t = np.array([[S, 0, -x0 * S], [0, S, -y0 * S], [0, 0, 1.0]])
    m = (round((x1 - x0) * S), round((y1 - y0) * S))
    img = cv2.warpPerspective(foto, t @ h, m, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    c_e = cv2.warpPerspective(np.full(foto.shape[:2], 255, np.uint8), t @ h, m, flags=cv2.INTER_NEAREST)
    return img, cv2.erode(c_e, np.ones((5, 5), np.uint8)) > 0


def px(*v):
    return [int(round(k * S)) for k in v]


def ritaglio(img, x0, y0, x1, y1, specchio=False):
    a, b, c, d = px(x0, y0, x1, y1)
    r = img[b:d, a:c].copy()
    return r[:, ::-1] if specchio else r


def incolla(img, pezzo, x, y, larga=None, alta=None, sfuma=3.0, maschera=None):
    """Mette pezzo con l'angolo in (x, y) cm, bordo sfumato di `sfuma` cm; larga/alta = lo ridimensiona."""
    if larga or alta:
        pezzo = cv2.resize(pezzo, (px(larga)[0] if larga else pezzo.shape[1], px(alta)[0] if alta else pezzo.shape[0]),
                           interpolation=cv2.INTER_CUBIC)
    a, b = px(x, y)
    a0, b0 = max(a, 0), max(b, 0)
    a1, b1 = min(a + pezzo.shape[1], img.shape[1]), min(b + pezzo.shape[0], img.shape[0])
    if a1 <= a0 or b1 <= b0:
        return
    p = pezzo[b0 - b:b1 - b, a0 - a:a1 - a].astype(float)
    m = np.ones(p.shape[:2]) if maschera is None else maschera[b0 - b:b1 - b, a0 - a:a1 - a].astype(float)
    if sfuma > 0:
        k = max(1, px(sfuma)[0])
        bordo = np.zeros((m.shape[0] + 2 * k, m.shape[1] + 2 * k))
        bordo[k:-k, k:-k] = m
        # sul bordo dell'immagine non si sfuma verso il nulla
        if a0 == 0: bordo[:, :k] = bordo[:, k:k + 1]
        if b0 == 0: bordo[:k] = bordo[k:k + 1]
        if a1 == img.shape[1]: bordo[:, -k:] = bordo[:, -k - 1:-k]
        if b1 == img.shape[0]: bordo[-k:] = bordo[-k - 1:-k]
        m = np.minimum(m, cv2.blur(bordo, (k, k))[k:-k, k:-k])
    z = img[b0:b1, a0:a1].astype(float)
    img[b0:b1, a0:a1] = np.uint8(np.clip(z * (1 - m[..., None]) + p * m[..., None], 0, 255))


def toppa(img, x0, y0, x1, y1, raggio=4):
    """Buco piccolo richiuso coi pixel intorno."""
    m = np.zeros(img.shape[:2], np.uint8)
    a, b, c, d = px(x0, y0, x1, y1)
    m[max(b, 0):d, max(a, 0):c] = 255
    img[:] = cv2.inpaint(img, m, raggio, cv2.INPAINT_TELEA)


def fondi(img, pezzo, x, y):
    """Come incolla, ma il pezzo prende il tono del muro intorno (Poisson): niente rettangolo che si vede."""
    a, b = px(x, y)
    h, w = pezzo.shape[:2]
    img[:] = cv2.seamlessClone(pezzo, img, np.full((h, w), 255, np.uint8), (a + w // 2, b + h // 2), cv2.NORMAL_CLONE)


def muro_da(pezzi, larga, alta, seme=1, lato=46, nitido=False):
    """Muro largo quanto serve fatto con tanti ritagli dello stesso intonaco (o pietra), presi a caso e cuciti morbidi:
    niente ripetizioni a scacchiera. nitido = cuciture strette (pietre: i giunti non si confondono)."""
    rng = np.random.default_rng(seme)
    W, H = px(larga, alta)
    out = np.zeros((H, W, 3))
    peso = np.zeros((H, W, 1))
    L = px(lato)[0]
    media = np.mean([p.reshape(-1, 3).mean(0) for p in pezzi], 0)
    fin = np.hanning(L + 2)[1:-1]
    fin = (np.outer(fin, fin) ** (4 if nitido else 0.7))[..., None] + 1e-6
    for y in range(-L // 2, H, L // 2):
        for x in range(-L // 2, W, L // 2):
            p = pezzi[rng.integers(len(pezzi))]
            k = max(L / p.shape[0], L / p.shape[1], 1.0)
            if k > 1:
                p = cv2.resize(p, None, fx=k + 0.01, fy=k + 0.01, interpolation=cv2.INTER_CUBIC)
            yy, xx = rng.integers(p.shape[0] - L + 1), rng.integers(p.shape[1] - L + 1)
            q = p[yy:yy + L, xx:xx + L].astype(float)
            if rng.random() < 0.5:
                q = q[:, ::-1]
            q = q + (media - q.reshape(-1, 3).mean(0)) * 0.6
            a, b, c, d = max(x, 0), max(y, 0), min(x + L, W), min(y + L, H)
            if c <= a or d <= b:
                continue
            out[b:d, a:c] += (q * fin)[b - y:d - y, a - x:c - x]
            peso[b:d, a:c] += fin[b - y:d - y, a - x:c - x]
    chiazze = cv2.resize(rng.normal(0, 1, (max(2, H // px(90)[0]), max(2, W // px(90)[0]))), (W, H), interpolation=cv2.INTER_CUBIC)
    return np.uint8(np.clip(out / peso + chiazze[..., None] * 3.0, 0, 255))


def conci(pezzi, larga, alta, seme=1, corso=33):
    """Muro di blocchi di pietra a corsi sfalsati: ogni blocco è un ritaglio della pietra vera, coi giunti."""
    rng = np.random.default_rng(seme)
    W, H = px(larga, alta)
    out = np.zeros((H, W, 3))
    media = np.mean([p.reshape(-1, 3).mean(0) for p in pezzi], 0) * (0.94, 1.0, 1.05)      # un filo più calda
    y = 0
    while y < H:
        h = px(corso + rng.integers(-4, 5))[0]
        x = -int(rng.integers(0, px(50)[0]))
        while x < W:
            w = px(rng.integers(38, 78))[0]
            p = pezzi[rng.integers(len(pezzi))]
            k = max(h / p.shape[0], w / p.shape[1], 1.0) * 1.02
            p = cv2.resize(p, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
            yy, xx = rng.integers(p.shape[0] - h + 1), rng.integers(p.shape[1] - w + 1)
            q = p[yy:yy + h, xx:xx + w].astype(float)
            q = (q + (media - q.reshape(-1, 3).mean(0)) * 0.65) * rng.uniform(0.96, 1.04)
            q[:2] = q[:2] * 0.86
            q[:, :2] = q[:, :2] * 0.88
            q[2:3] = q[2:3] * 1.05
            a, b = max(x, 0), min(x + w, W)
            z = min(h, H - y)
            if b > a:
                out[y:y + z, a:b] = q[:z, a - x:b - x]
            x += w
        y += h
    return np.uint8(np.clip(cv2.GaussianBlur(out, (3, 3), 0.6), 0, 255))


# ---------------------------------------------------------------- foto 3: Strada Vallisa da Piazza Mercantile

def foto3(grezze=False):
    foto = cv2.imread(str(QUI / "map" / "3.png"))[:, :, :3]
    out = {}

    # --- casa rosa (Yogurteria) con la casa in pietra a sinistra: 473 x 1140 cm
    a, c_e = raddrizza(foto, [(242.8, -73.9), (469, 98), (440, 745), (-8.9, 818.7)], 473, 1140)
    if not grezze:
        pietra = [ritaglio(a, 4, 345, 146, 565), ritaglio(a, 100, 700, 148, 825)]
        sopra = muro_da(pietra, 150, 215, 3)
        buco = cv2.blur((~c_e).astype(np.float32), (15, 15))
        incolla(a, sopra, 0, 0, sfuma=0, maschera=np.clip(buco * 2, 0, 1))
        # portone ad arco: dietro il cespuglio e il segnaposto di Maps. Asse a x = 277.
        toppa(a, 246, 1038, 308, 1098)
        anta = ritaglio(a, 281, 985, 337, 1140)
        lato = ritaglio(a, 337, 985, 380, 1140, True)
        incolla(a, anta, 217, 985, sfuma=1)
        incolla(a, lato, 175, 985, sfuma=1)
        # stipite in pietra a sinistra dell'arco: dallo stipite destro
        toppa(a, 418, 1106, 440, 1138)                                  # anello di ferro: una volta basta
        pilastro = ritaglio(a, 383, 1030, 440, 1140, True)
        base = muro_da([pilastro, ritaglio(a, 383, 1030, 452, 1140)], 72, 165, 5, 40)
        incolla(a, base, 106, 975, sfuma=5)
        incolla(a, pilastro, 119, 1030, sfuma=4)
        # palma davanti al portoncino
        incolla(a, ritaglio(a, 0, 1062, 104, 1098), 0, 1104, alta=37, sfuma=2)
        # spigolo destro: via la striscia di cielo
        incolla(a, ritaglio(a, 436, 0, 456, 330, True), 455, 0, sfuma=2)
        a = a[px(22)[0]:, :px(462)[0]]                                   # via anche il cielo sopra la gronda
    out["vallisa_rosa"] = a
    a = np.concatenate([a[:px(22)[0]], a])                                # quote come prima del taglio

    if not grezze:
        # --- fianco e muro arretrato: stesso intonaco sopra, stessa pietra sotto, porte e finestre della stessa casa
        rosa = [ritaglio(a, 158, 440, 425, 525), ritaglio(a, 392, 560, 415, 800), ritaglio(a, 156, 560, 200, 655)]
        bugne = [ritaglio(a, 383, 1032, 452, 1102), ritaglio(a, 385, 1032, 415, 1102)]
        # tono dell'intonaco a ogni altezza, come nella facciata vera (rosa in alto, più grigio in basso)
        tono = ritaglio(a, 158, 0, 198, 830).astype(np.float32).mean(1).reshape(-1, 1, 3)
        k = px(121)[0] | 1
        tono = cv2.blur(cv2.copyMakeBorder(tono, k, k, 0, 0, cv2.BORDER_REPLICATE), (1, k))[k:-k].reshape(-1, 1, 3)

        def casa(larga, seme):
            m = muro_da(rosa, larga, 1140, seme, 72).astype(float)
            n = len(tono)
            m[:n] += (tono - m[:n].mean(1, keepdims=True)) * 0.9
            m = np.uint8(np.clip(m, 0, 255))
            incolla(m, conci(bugne, larga, 300, seme + 1), 0, 840, sfuma=2)
            for k in range(0, int(larga), 60):                          # i cavi che girano l'angolo
                incolla(m, ritaglio(a, 392, 822, 455, 846, k // 60 % 2 == 1), k, 822, sfuma=1.5)
            return m[px(22)[0]:]
        fianco = casa(390, 11)
        fondi(fianco, ritaglio(a, 6, 196, 104, 348), 150, 188)
        dietro = casa(372, 21)
        fondi(dietro, ritaglio(a, 196, 532, 402, 820), 88, 510)
        fondi(dietro, ritaglio(a, 196, 96, 412, 455), 83, 74)
        incolla(dietro, ritaglio(a, 0, 965, 104, 1140), 134, 943, sfuma=1.5)
        out["vallisa_fianco"], out["vallisa_dietro"] = fianco, dietro

    # --- casa gialla coi balconi, poi la lista bianca e la casa color pesca
    q = np.float32([(588, 148), (707, 22), (805, 718), (615, 692)])
    h = cv2.getPerspectiveTransform(np.float32([(0, 0), (440, 0), (440, 1620), (0, 1620)]), q)
    # raddrizzata sulle solette dei balconi (in alto pendevano): stessi punti, quota giusta
    storti = np.float32([(0, 291), (440, 236), (440, 1290), (0, 1290)])
    p = cv2.perspectiveTransform(storti[None], h)[0]
    b, _ = raddrizza(foto, p, 440, 1028, (0, 0, 840, 1358))
    if grezze:
        out["vallisa_gialla"] = b
        return out
    # cavo che attraversa il secondo piano
    m = np.zeros(b.shape[:2], np.uint8)
    cavo = [(-4, 555), (147, 601), (233, 626.5), (333, 653), (470, 684)]
    cv2.polylines(m, [np.int32([px(*k) for k in cavo])], False, 255, px(10)[0])
    b = cv2.inpaint(b, m, 5, cv2.INPAINT_TELEA)
    # primo piano: la finestra di destra (davanti c'è il lampione) è uguale a quella di sinistra
    fondi(b, ritaglio(b, 124, 770, 228, 1024), 343, 770)
    # piano terra: via ombrellone, vetrate e braccio della tenda; vetrine e muro fino a terra
    muro = [ritaglio(b, 22, 1150, 116, 1250)]
    vetrina = ritaglio(b, 352, 1126, 440, 1236)
    insegna = ritaglio(b, 260, 1106, 320, 1204)
    k = px(32)[0]
    insegna[:k] = insegna[::-1][:k]                                       # sopra passava il braccio della tenda
    lampada = ritaglio(b, 40, 1098, 84, 1146)
    incolla(b, muro_da(muro, 470, 268, 7, 60), 0, 1094, sfuma=5)
    incolla(b, ritaglio(b, 40, 1076, 340, 1092), 160, 1076, sfuma=1)
    fondi(b, insegna, 262, 1112)
    fondi(b, lampada, 40, 1100)
    for x in (132, 346):
        incolla(b, np.full((px(246)[0], px(108)[0], 3), (150, 156, 160), np.uint8), x - 4, 1112, sfuma=0)   # stipite
        incolla(b, vetrina, x, 1117, larga=100, alta=241, sfuma=0)
    # piani (cm nella foto): terra, primo e secondo sono nitidi; terzo e quarto, visti troppo di scorcio, si rifanno col secondo
    dx0, dx1 = 14, 436
    piani = [(ritaglio(b, dx0, 1028, dx1, 1358), 330), (ritaglio(b, dx0, 640, dx1, 1028), 340)]
    secondo = ritaglio(b, dx0, 323, dx1, 640)
    piani += [(secondo, 300), (secondo[:, ::-1], 300), (secondo, 300)]
    lar = 520
    casa_gialla = np.concatenate([cv2.resize(p, (px(lar)[0], px(z)[0]), interpolation=cv2.INTER_CUBIC) for p, z in piani[::-1]])
    alta = casa_gialla.shape[0] / S
    pesca = muro_da([ritaglio(b, 505, 60, 575, 330)], 85, alta, 31, 60)
    lista = muro_da([ritaglio(b, 452, 60, 486, 330)], 45, alta, 32, 32)
    out["vallisa_gialla"] = np.concatenate([casa_gialla, lista, pesca], 1)

    # --- casa color pesca (il palazzo sporgente a destra): 700 x 1550 cm. Nella foto se ne vede metà balcone:
    #     l'altra metà è specchiata sull'asse della finestra (x = 705), e la campata si ripete.
    ombra = np.zeros(b.shape[:2], np.uint8)                                 # l'ombra del palazzo di fronte taglia il muro
    cv2.fillPoly(ombra, [np.int32([px(*k) for k in [(440, 372), (490, 401), (610, 469), (700, 526), (820, 603), (820, 850), (440, 850)]])], 255)
    ombra = cv2.GaussianBlur(ombra, (0, 0), 3 * S).astype(float)[..., None] / 255
    chiaro = ritaglio(b, 505, 320, 575, 385).reshape(-1, 3).mean(0)
    scuro = ritaglio(b, 505, 470, 570, 560).reshape(-1, 3).mean(0)
    meta = chiaro * 0.45 + scuro * 0.55
    sole = np.zeros(b.shape[:2], np.uint8)
    cv2.rectangle(sole, (0, 0), tuple(px(840, 850)), 255, -1)
    sole = cv2.GaussianBlur(sole, (0, 0), 3 * S).astype(float)[..., None] / 255
    guadagno = 1 + sole * ((1 - ombra) * (meta / chiaro) + ombra * (meta / scuro) - 1)
    g = np.uint8(np.clip(b * guadagno, 0, 255))
    riga = np.zeros(b.shape[:2], np.uint8)                                  # il filo che resta sul bordo dell'ombra
    cv2.polylines(riga, [np.int32([px(*k) for k in [(494, 399), (552, 432), (604, 463)]])], False, 255, px(20)[0])
    g = cv2.inpaint(g, riga, 6, cv2.INPAINT_TELEA)
    toppa(g, 572, 474, 602, 502)                                            # faretto
    intonaco = [ritaglio(g, 502, 200, 576, 372)]
    c = muro_da(intonaco, 700, 1550, 41, 68)

    def meta_doppia(x0, y0, asse, y1, k=0.8):
        m = ritaglio(g, x0, y0, asse, y1)
        m = np.concatenate([m, m[:, ::-1]], 1)
        return cv2.resize(m, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    alto, basso = meta_doppia(497, 374, 705, 838), meta_doppia(497, 848, 705, 903)
    for asse in (178, 522):
        fondi(c, basso, asse - basso.shape[1] / S / 2, 1550 - 450 + (848 - 805) * 0.8)
    for z, pezzo in ((1190, alto), (820, alto), (450, alto)):                # quota delle solette
        for asse in (178, 522):
            incolla(c, pezzo, asse - pezzo.shape[1] / S / 2, 1550 - z - (805 - 374) * 0.8, sfuma=2.5)
    ammezzato = meta_doppia(634, 916, 722, 1012)
    for asse in (178, 522):
        incolla(c, ammezzato, asse - ammezzato.shape[1] / S / 2, 1550 - 368, sfuma=0.7)
    incolla(c, conci(bugne, 700, 95, 43), 0, 1550 - 95, sfuma=0)
    incolla(c, np.full((px(246)[0], px(118)[0], 3), (150, 156, 160), np.uint8), 178 - 59, 1550 - 246, sfuma=0)
    incolla(c, vetrina, 178 - 55, 1550 - 241, larga=110, alta=241, sfuma=0)
    incolla(c, ritaglio(a, 4, 965, 104, 1140), 522 - 60, 1550 - 210, larga=120, alta=210, sfuma=0.7)
    out["vallisa_pesca"] = c
    return out


# ---------------------------------------------------------------- foto 2.1: i due palazzi in fondo a Piazza del Ferrarese

def nitida(img, volte=2):
    """Ingrandisce (2 volte ogni giro) riprendendo i bordi: per le foto dove il palazzo è lontano e piccolo."""
    for _ in range(volte):
        img = cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
        img = cv2.bilateralFilter(img, 5, 14, 2.0)
        img = np.uint8(np.clip(img * 1.9 - cv2.GaussianBlur(img, (0, 0), 1.7) * 0.9, 0, 255))
    return img


def raddrizza_punti(foto, punti, zona):
    """Come raddrizza, ma con quanti punti si vuole: (u, v nella foto, x, z in cm; z = quota). zona = (x0, x1, z in alto,
    z in basso). Più punti (le cornici che girano intorno al palazzo) = meno errore quando la foto è piccola."""
    x0, x1, za, zb = zona
    a = np.float32([p[:2] for p in punti])
    b = np.float32([((p[2] - x0) * S, (za - p[3]) * S) for p in punti])
    h, _ = cv2.findHomography(a, b, 0)
    return cv2.warpPerspective(foto, h, (px(x1 - x0)[0], px(za - zb)[0]), flags=cv2.INTER_AREA)


def tinta(img, colore, forza=1.0):
    """Porta il tono medio di img a `colore` (BGR)."""
    return np.uint8(np.clip(img + (np.float32(colore) - img.reshape(-1, 3).mean(0)) * forza, 0, 255))


def foto21(grezze=False):
    """Le quote (z) sono in cm da terra; ogni facciata è alta ALTO cm nella foto e viene adattata al muro del gioco."""
    global S
    S_prima, S = S, 0.8
    k = 4
    foto = nitida(cv2.imread(str(QUI / "map" / "2.1.png"))[:, :, :3])

    def p4(punti):
        return [(u * k + k / 2, v * k + k / 2, x, z) for u, v, x, z in punti]
    ALTO, TETTO = 1840, 1962
    f = raddrizza_punti(foto, p4([(292, 399, 0, 0), (511, 402, 1518, 0), (289, 326, 0, 472), (513, 326, 1518, 472), (286, 262, 0, 867),
                                  (514, 260, 1518, 867), (277, 196, 0, 1284), (512, 190, 1518, 1284)]), (0, 1518, 1900, 0))
    q = raddrizza_punti(foto, p4([(565, 386, 0, 0), (857, 393, 2415, 0), (563, 320, 0, 623), (861, 308, 2415, 623), (562, 199, 0, 1594),
                                  (866, 188, 2415, 1594), (560, 154, 0, 1978), (870, 136, 2415, 1978)]), (0, 2400, 2200, 0))
    if grezze:
        S = S_prima
        return {"ferrarese_fronte": f, "ferrarese_palazzo": q}
    out = {}

    # --- palazzo d'angolo, fronte sulla piazza: 1518 x 1840 cm. Il cornicione sporge, quindi nella foto sale verso destra: si raddrizza
    H, W = f.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    z = 1900 - yy / S
    f = cv2.remap(f, xx, yy - np.clip((z - 1640) / 50, 0, 1) * 0.024 * xx, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    f = f[px(1900 - ALTO)[0]:]

    def pezzo(x0, x1, za, zb, da=None):
        return ritaglio(f if da is None else da, x0, ALTO - za, x1, ALTO - zb)

    def metti(img, r, x, za, **kw):
        incolla(img, r, x, ALTO - za, **kw)
    rosa = [np.median(pezzo(880, 930, za, zb).reshape(-1, 3), 0) for za, zb in ((1560, 1340), (1150, 1010))]
    liscio = [ritaglio(q, 2175, 2200 - 1420, 2365, 2200 - 1170)]             # intonaco pulito (palazzo lungo), poi si tinge
    medio = np.median(pezzo(975, 1125, 690, 490).reshape(-1, 3), 0)
    PASSO, FASE = 27.7, 12.0                                                 # fughe del bugnato, come nella foto

    def intonaco(larga, alta, colore, seme):
        return tinta(muro_da(liscio, larga, alta, seme, 80), colore)

    def bugnato(larga, za, zb, seme):
        """Muro a fasce orizzontali (piano terra e primo piano)."""
        m = intonaco(larga, za - zb, medio * 1.05, seme).astype(float)
        zz = za - (np.arange(m.shape[0]) + 0.5) / S
        d = (zz - FASE) % PASSO
        m *= (1 - 0.42 * np.exp(-((d - 1.8) / 1.7) ** 2) + 0.07 * np.exp(-((d - 5.0) / 1.6) ** 2))[:, None, None]
        return np.uint8(np.clip(m, 0, 255))

    def apertura(img, c, larga=186, alta=330):
        """Vetrina ad arco del caffè: cornice di pietra, vetro scuro con dentro la luce calda del locale, telaio di legno."""
        g = 4                                                                 # disegnata più grande, poi ridotta: bordi puliti
        w, h, b = int(larga * g * S), int(alta * g * S), int(20 * g * S)
        r = w // 2
        def sagoma(m):
            o = np.zeros((h + b, w + 2 * b), np.uint8)
            cv2.circle(o, (b + r, b + r), r + m, 255, -1)
            cv2.rectangle(o, (b - m, b + r), (b + w + m, h + b), 255, -1)
            return o
        fuori, dentro = sagoma(b), sagoma(0)
        v = np.zeros((h + b, w + 2 * b, 3), np.float32)
        v[:] = medio * 1.16
        s = np.linspace(0, 1, h + b)[:, None, None]
        vetro = np.float32([30, 29, 27]) * (1 - s) + np.float32([44, 46, 50]) * s
        locale = cv2.resize(pezzo(900, 1140, 212, 142), (w + 2 * b, int(h * 0.42))).astype(np.float32)
        y0 = int(h * 0.42)
        vetro = np.broadcast_to(vetro, v.shape).copy()
        vetro[y0:y0 + locale.shape[0]] = vetro[y0:y0 + locale.shape[0]] * 0.45 + locale * 0.5
        legno = np.float32([44, 52, 74])
        t = int(5 * g * S)
        for x in (b, b + w // 2 - t // 2, b + w - t):
            vetro[:, x:x + t] = legno
        for y in (b + r, h - int(62 * g * S), h + b - t * 2):
            vetro[y:y + t] = legno
        vetro[h - int(56 * g * S):h + b - t * 2] = legno * 0.8
        v = np.where(dentro[..., None] > 0, vetro, v)
        ombra = (fuori > 0) & (cv2.erode(fuori, np.ones((2 * g + 1,) * 2)) == 0)
        v[ombra] *= 0.72
        dim = (px(larga + 40)[0], px(alta + 20)[0])
        metti(img, np.uint8(np.clip(cv2.resize(v, dim, interpolation=cv2.INTER_AREA), 0, 255)), c - larga / 2 - 20, alta + 20, sfuma=0,
              maschera=cv2.resize(fuori, dim, interpolation=cv2.INTER_AREA) / 255.0)

    def terra(img, larga, seme, archi=(), finestrelle=()):
        """Piano terra (nella foto è dietro ombrelloni, dehors e bici): zoccolo, bugnato, vetrine."""
        metti(img, bugnato(larga, 438, 96, seme), 0, 438, sfuma=0)
        zoccolo = intonaco(larga, 96, medio * 1.12, seme + 1)
        zoccolo[:px(3)[0]] = np.uint8(zoccolo[:px(3)[0]] * 0.74)
        for x in range(60, int(larga), 118):
            a = px(x)[0]
            zoccolo[px(4)[0]:, a:a + 2] = np.uint8(zoccolo[px(4)[0]:, a:a + 2] * 0.8)
        metti(img, zoccolo, 0, 96, sfuma=0)
        for c in archi:
            apertura(img, c)
        for c in finestrelle:
            a, b = px(c - 52, ALTO - 316)
            c1, d = px(c + 52, ALTO - 196)
            cv2.rectangle(img, (a, b), (c1, d), (medio * 1.17).tolist(), -1)
            m = px(11)[0]
            cv2.rectangle(img, (a + m, b + m), (c1 - m, d - m), (46, 44, 42), -1)
            cv2.rectangle(img, (a + m, b + m), (c1 - m, b + m + 3), (26, 25, 24), -1)
            cv2.line(img, ((a + c1) // 2, b + m), ((a + c1) // 2, d - m), (70, 82, 104), 2)

    insegne = [pezzo(668, 892, 441, 374), pezzo(1138, 1362, 441, 392)]
    fronte = f.copy()
    terra(fronte, 1518, 51, archi=(282, 780, 1250))
    metti(fronte, insegne[0], 668, 441, sfuma=0)
    metti(fronte, insegne[0], 1138, 441, sfuma=0)
    out["ferrarese_fronte"] = fronte

    # --- gli altri lati dello stesso palazzo: nella foto sono di scorcio (o non si vedono), si compongono coi pezzi del fronte
    def campate(x0, x1, larga, seme, archi, specchio=False):
        """Un lato fatto con le campate intere del fronte (da x0 a x1), piano terra nuovo."""
        m = pezzo(x0, x1, ALTO, 0)
        m = cv2.resize(m[:, ::-1] if specchio else m, (px(larga)[0], m.shape[0]), interpolation=cv2.INTER_AREA)
        terra(m, larga, seme, archi)
        return m
    out["ferrarese_obliquo"] = np.uint8(campate(451, 1518, 1067, 61, (329, 799)) * 0.9)
    out["ferrarese_mercantile"] = np.uint8(campate(0, 1518, 1350, 81, (238, 656, 1099), True) * 0.95)

    def fascia(x0, x1, za, zb, larga, da=None, alto=ALTO):
        """Cornice orizzontale: il colore riga per riga, tirato per tutta la lunghezza."""
        r = np.median(ritaglio(f if da is None else da, x0, alto - za, x1, alto - zb), 1, keepdims=True)
        n = np.random.default_rng(int(za)).normal(0, 1.6, (r.shape[0], px(larga)[0], 1))
        return np.uint8(np.clip(r + n, 0, 255))

    # fianco: finestre senza balconi, frontoncini piatti al secondo piano, finestrelle a terra
    larga = 1477
    m = np.zeros((f.shape[0], px(larga)[0], 3), np.uint8)
    cornicione = pezzo(150, 1400, ALTO, 1652)
    metti(m, np.concatenate([cornicione, cornicione[:, ::-1]], 1)[:, :m.shape[1]], 0, ALTO, sfuma=0)
    metti(m, intonaco(larga, 372, rosa[0], 71), 0, 1653, sfuma=0)
    metti(m, intonaco(larga, 400, rosa[1], 72), 0, 1268, sfuma=0)
    metti(m, fascia(908, 940, 1296, 1258, larga), 0, 1296, sfuma=0)
    metti(m, bugnato(larga, 838, 474, 73), 0, 838, sfuma=0)
    metti(m, fascia(1384, 1412, 884, 760, larga), 0, 884, sfuma=0)
    terra(m, larga, 74, finestrelle=(250, 735, 1215))
    metti(m, fascia(905, 1120, 480, 436, larga), 0, 480, sfuma=0)
    for x in (4, 1372):
        metti(m, pezzo(1412, 1516, 1668, 884), x, 1668, sfuma=1)
    davanzale = np.full((px(9)[0], px(10)[0], 3), np.uint8(np.clip(medio * 1.2, 0, 255)), np.uint8)
    davanzale[-px(3)[0]:] = np.uint8(medio * 0.62)
    tettuccio = ritaglio(q, 1330, 2200 - 1556, 1592, 2200 - 1482)
    for i, c in enumerate((250, 735, 1215)):
        fondi(m, tettuccio, c - 128, ALTO - 1276)
        metti(m, pezzo(690, 850, 1190, 890), c - 80, 1190, sfuma=0.8)
        metti(m, davanzale, c - 88, 892, larga=176, alta=9, sfuma=0)
        x0, x1 = ((636, 862), (1098, 1332))[i % 2]
        metti(m, pezzo(x0, x1, 1608, 1340), c - (x1 - x0) / 2, 1620, alta=250, sfuma=0.8)
        metti(m, davanzale, c - 124, 1372, larga=248, alta=9, sfuma=0)
        x0, x1 = ((654, 896), (1174, 1322), (1174, 1322))[i]
        metti(m, pezzo(x0, x1, 740, 482), c - (x1 - x0) / 2, 740, sfuma=0.8)
    grigio = m.mean(2, keepdims=True) * (0.985, 1.0, 1.03)                    # il fianco vero è più chiaro e grigio
    out["ferrarese_fianco"] = np.uint8(np.clip((m * 0.5 + grigio * 0.5) * 1.04, 0, 255))

    # --- palazzo lungo con l'orologio: 2400 cm, da quota 50 (la piazza lì è più alta) a 1975
    def pq(x0, x1, za, zb):
        return ritaglio(q, x0, 2200 - za, x1, 2200 - zb)

    def mq(r, x, za, **kw):
        incolla(q, r, x, 2200 - za, **kw)
    stemma = pq(1010, 1390, 2190, 1960)
    pietra = [pq(425, 640, 470, 262), pq(530, 760, 440, 262)]
    chiaro = pq(2170, 2370, 1420, 1160)
    tono = np.median(pq(1450, 1690, 470, 370).reshape(-1, 3), 0)
    # furgone, scala con la tettoia e la sua ombra
    mq(tinta(muro_da(pietra, 640, 470, 91, 90), tono), 1800, 590, sfuma=22)
    mq(tinta(muro_da(pietra, 960, 330, 92, 90), tono), 1440, 365, sfuma=22)
    mq(muro_da([chiaro], 284, 260, 93, 90), 2124, 860, sfuma=5)
    mq(np.uint8(fascia(2165, 2390, 1122, 1068, 540, q, 2200) * 0.93), 1866, 654, sfuma=1.5)
    # cartelli e paletti
    fondi(q, pq(1446, 1536, 432, 262), 1350, 2200 - 432)
    fondi(q, pq(1446, 1536, 300, 100), 1350, 2200 - 272)
    fondi(q, pq(420, 476, 420, 262), 70, 2200 - 420)
    fondi(q, pq(424, 480, 440, 262), 70, 2200 - 270)
    # portone di sinistra: davanti c'è il lampione, l'altro è uguale
    mq(pq(1046, 1272, 506, 50), 148, 506, larga=220, sfuma=1.5)
    mq(pq(1112, 1206, 566, 488), 212, 566, larga=92, sfuma=3)
    # zoccolo: via panettoni, bidone e fioriere
    zoccolo = np.uint8(muro_da(pietra, 2400, 95, 94, 60) * 0.93)
    zoccolo[:px(3)[0]] = np.uint8(zoccolo[:px(3)[0]] * 0.8)
    for x0, x1 in ((0, 128), (386, 1016), (1300, 2400)):
        mq(zoccolo[:, px(x0)[0]:px(x1)[0]], x0, 145, sfuma=0)
    out["ferrarese_palazzo"] = q[px(2200 - TETTO)[0]:px(2200 - 50)[0]].copy()
    # fianco verso il mare: nella foto non si vede. Le tre campate di destra (senza portoni) e le stesse a specchio
    meta = pq(1350, 2400, TETTO, 50)
    est = np.concatenate([meta[:, ::-1], meta], 1)
    out["ferrarese_palazzo_est"] = np.uint8(cv2.resize(est, (px(1986)[0], est.shape[0]), interpolation=cv2.INTER_AREA) * 0.95)

    # --- lo stemma con l'orologio in cima: ritagliato dal cielo (alfa)
    b_, g_, r_ = [stemma[..., i].astype(int) for i in range(3)]
    pieno = np.uint8((b_ - r_ < 22) * 255)
    pieno = cv2.morphologyEx(pieno, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, segni, dati, _ = cv2.connectedComponentsWithStats(pieno)
    pieno = np.uint8(segni == 1 + int(np.argmax(dati[1:, cv2.CC_STAT_AREA]))) * 255
    pieno = cv2.morphologyEx(pieno, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    out["ferrarese_orologio"] = np.dstack([stemma, cv2.GaussianBlur(cv2.erode(pieno, np.ones((3, 3), np.uint8)), (3, 3), 0)])
    for i in out.values():                                                    # un filo più caldo, come la luce del gioco
        i[..., :3] = np.uint8(np.clip(i[..., :3] * (0.92, 1.01, 1.08), 0, 255))
    S = S_prima
    return out


# ---------------------------------------------------------------- foto 2: le case bianche di Piazza del Ferrarese

# Spigoli veri dei muri (pianta) e dove cadono nella foto: u, v sotto il cornicione, v a quota 8.20 (dalla camera).
CASE2 = {"alta1": ((436.5, 17.2, 194), (546, 24.5, 195), 541.6, 1670), "alta2": ((546, 24.5, 195), (653, 38.5, 197), 562.9, 1670),
         "alta3": ((653, 38.5, 197), (768.5, 44, 197), 649.2, 1670), "rosa0": ((820, 83, 194), (849, 78.5, 192), 152.5, 1395),
         "rosa": ((849, 78.5, 192), (1013, 75, 188), 854, 1395), "bianca1": ((1022, 81, 184), (1186, 71.5, 180), 668.3, 1315),
         "bianca2": ((1186, 71.5, 180), (1318, 57.7, 171), 623.1, 1315)}
FONDO2 = 590                                                                  # le case arrivano sotto la terrazza (cm)


def liscia(come, larga, alta, seme=1):
    """Intonaco pulito del colore di `come` (ritaglio): chiazze larghe e grana appena visibili, niente buchi copiati."""
    rng = np.random.default_rng(seme)
    W, H = px(larga, alta)
    colore = np.median(come.reshape(-1, 3), 0)
    def nuvole(passo, forza):
        n = rng.normal(0, 1, (max(3, H // px(passo)[0] + 2), max(3, W // px(passo)[0] + 2)))
        return cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC) * forza
    v = nuvole(110, 2.6) + nuvole(28, 1.3) + cv2.GaussianBlur(rng.normal(0, 1, (H, W)), (0, 0), 0.8) * 2.6
    return np.uint8(np.clip(colore + v[..., None], 0, 255))


def foto2(grezze=False):
    """Botteghe basse con la terrazza davanti, tre case dietro. Quote (z) in cm da terra."""
    global S
    S_prima, S = S, 0.8
    k = 4
    foto = nitida(cv2.imread(str(QUI / "map" / "2.png"))[:, :, :3])
    out = {}

    def p4(punti):
        return [(u * k + k / 2, v * k + k / 2, x, z) for u, v, x, z in punti]

    # --- le botteghe: 4199 cm. y dell'immagine = 830 - z; terra a y 785, bordo della terrazza a y 165
    g = np.float32([(342, 193), (1361, 203), (1361, 355), (342, 353)]) * k + k / 2
    f, _ = raddrizza(foto, g, 4199, 630, (0, -157, 4199, 663))
    siepe = ritaglio(f, 0, 0, 2130, 176)
    if not grezze:
        calce = ritaglio(f, 1048, 470, 1140, 640)
        # negozio a sinistra: via il segnaposto blu (tenda, sopraluce e anta copiati dalla metà di destra)
        incolla(f, ritaglio(f, 427, 458, 517, 534, True), 338, 458, sfuma=1)
        incolla(f, ritaglio(f, 432, 534, 517, 590, True), 338, 534, sfuma=1)
        incolla(f, ritaglio(f, 294, 566, 338, 640), 294, 455, alta=112, sfuma=1.5)
        incolla(f, ritaglio(f, 430, 420, 536, 466, True), 324, 420, sfuma=1.5)
        incolla(f, ritaglio(f, 430, 420, 536, 466), 240, 420, larga=100, sfuma=1.5)
        # portone 1: via il segnaposto arancio
        incolla(f, ritaglio(f, 932, 426, 1000, 472), 792, 426, larga=150, sfuma=2)
        incolla(f, ritaglio(f, 936, 472, 984, 517), 790, 472, larga=150, sfuma=1.5)
        incolla(f, ritaglio(f, 788, 560, 984, 616), 788, 516, sfuma=1.5)
        # bidone
        incolla(f, liscia(calce, 88, 150, 4), 640, 645, sfuma=9)
        # portone 4 pulito: sotto c'erano il passante e il vetro del dehors
        incolla(f, ritaglio(f, 1000, 520, 1042, 650), 1000, 640, alta=148, sfuma=2)          # stipite destro del portone 1
        incolla(f, ritaglio(f, 1806, 545, 2020, 695), 1806, 645, sfuma=2)
        for x0, x1 in ((1762, 1806), (2020, 2067)):
            incolla(f, ritaglio(f, x0, 560, x1, 700), x0, 648, sfuma=2)
        incolla(f, ritaglio(f, 1600, 640, 1755, 715), 1590, 712, larga=174, alta=74, sfuma=3)
        porta = ritaglio(f, 1757, 372, 2070, 787)
        # muro tra i due portoni, con l'ombrellone chiuso, la pianta e il passante: calce
        incolla(f, liscia(calce, 240, 425, 5), 1043, 366, sfuma=5)
        # tettoia di vetro: una campata pulita ripetuta, poi il portone 3 uguale al 4
        campata = ritaglio(f, 1650, 360, 1750, 520)
        for x in (1213, 1313, 1413, 1513):
            incolla(f, campata, x, 360, sfuma=2)
        incolla(f, porta, 1270, 372, sfuma=2)
        incolla(f, ritaglio(f, 1590, 520, 1640, 700), 1580, 520, sfuma=3)
        # fine del muro bianco (pannello di vetro davanti)
        incolla(f, liscia(calce, 72, 285, 6), 2064, 505, sfuma=5)
        # tabacchi: la parte bassa coperta dal vetro del dehors
        nero = ritaglio(f, 2430, 755, 2480, 780)
        incolla(f, liscia(nero, 205, 100, 14), 2138, 700, sfuma=2)
        # bar: sotto gli ombrelloni non si vede. Architrave, pilastri di pietra e vetrine composte, con l'interno della foto
        pietra = ritaglio(f, 3000, 262, 3180, 370)
        dentro = cv2.GaussianBlur(ritaglio(f, 3199, 588, 3560, 680), (0, 0), 2.2)
        incolla(f, np.uint8(liscia(pietra, 1500, 70, 7) * 0.86), 2700, 388, sfuma=2)
        a0, b0, c0, d0 = px(2700, 386, 4199, 412)
        f[b0:d0, a0:c0] = np.uint8(f[b0:d0, a0:c0] * np.linspace(0.55, 1.0, d0 - b0)[:, None, None])
        incolla(f, liscia(pietra, 1500, 340, 8), 2700, 452, sfuma=2)
        larga, passo = 262, 318
        for i in range(4):
            x = 2742 + i * passo
            v = cv2.resize(dentro[:, ::-1] if i % 2 else dentro, px(larga, 215), interpolation=cv2.INTER_CUBIC).astype(float) * 0.8
            h, w = v.shape[:2]
            yy, xx = np.mgrid[0:h, 0:w]
            v += (np.sin((xx + yy * 0.7) / w * 7.0 + i) > 0.55)[..., None] * 9.0                # riflessi
            incolla(f, np.uint8(np.clip(v, 0, 255)), x, 470, sfuma=0)
            f[px(685)[0]:px(787)[0], px(x)[0]:px(x + larga)[0]] = (52, 56, 54)
            telaio = (44, 48, 47)
            for q in (0, larga / 3, larga * 2 / 3, larga):
                cv2.rectangle(f, px(x + q - 3, 470), px(x + q + 3, 787), telaio, -1)
            for q in (470, 530, 685, 783):
                cv2.rectangle(f, px(x - 3, q - 3), px(x + larga + 3, q + 3), telaio, -1)
            for q in range(3):
                cv2.rectangle(f, px(x + larga / 3 * q + 14, 700), px(x + larga / 3 * (q + 1) - 14, 770), (62, 67, 65), 1)
        fine = [ritaglio(f, 3985, 232, 4185, 372)]
        incolla(f, conci(fine, 190, 420, 9, 30), 4012, 380, sfuma=6)
        y0 = px(784)[0]                                                           # sotto terra: niente piedi e biciclette
        f[y0:] = cv2.blur(f[y0 - 4:y0 - 3], (9, 1))
    out["piazza_botteghe"] = f[px(830 - 660)[0]:px(830 - 10)[0]].copy()

    # --- la siepe sul bordo della terrazza: ritagliata (alfa) dal muro chiaro e dagli infissi scuri dietro
    hsv = cv2.cvtColor(siepe, cv2.COLOR_BGR2HSV).astype(int)
    verde = np.uint8(((hsv[..., 0] > 8) & (hsv[..., 0] < 75) & (hsv[..., 1] > 62) & (hsv[..., 2] < 205)) * 255)
    verde = cv2.morphologyEx(cv2.morphologyEx(verde, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    verde[:, :px(62)[0]] = verde[:, px(1745)[0]:] = 0                            # tetto della chiesa e palo
    verde[:px(82)[0], :px(200)[0]] = 0
    verde = cv2.morphologyEx(verde, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    a, b, c, d = px(1080, 112, 1230, 160)                                        # sotto i cespugli c'era un telo bianco
    for x in px(690, 830):
        siepe[b:d, x:x + c - a], verde[b:d, x:x + c - a] = siepe[b:d, a:c].copy(), verde[b:d, a:c].copy()
    n, segni, dati, _ = cv2.connectedComponentsWithStats(verde)
    buone = [i for i in range(1, n) if dati[i, 1] + dati[i, 3] > siepe.shape[0] * 0.8 and dati[i, cv2.CC_STAT_AREA] > 300]
    verde = np.uint8(np.isin(segni, buone) * 255)
    out["piazza_siepe"] = np.dstack([siepe, cv2.GaussianBlur(verde, (3, 3), 0)])

    # --- le tre case dietro, un pezzo per ogni lato della pianta
    case = {}
    for nome, (a, b, larga, alto) in CASE2.items():
        case[nome] = raddrizza_punti(foto, p4([(a[0], a[1], 0, alto), (b[0], b[1], larga, alto), (b[0], b[2], larga, 820), (a[0], a[2], 0, 820)]),
                                     (0, larga, alto, FONDO2))
    if not grezze:
        ZT = 1670

        def y(z, alto=ZT):
            return alto - z
        # casa alta: sotto z 1000 ci sono le piante della terrazza. Muro pulito, e le porte finestra allungate fino al balcone
        mu = ritaglio(case["alta3"], 330, y(1180), 560, y(1040))
        for nome, p0, p1 in (("alta1", 147, 388), ("alta2", 180, 416), ("alta3", 104, 300)):
            c = case[nome]
            larga = CASE2[nome][2]
            porta = ritaglio(c, p0, y(1130), p1, y(1030))
            incolla(c, liscia(ritaglio(c, larga - 120, y(1140), larga - 20, y(1050)), larga, 440, 11), 0, y(1025), sfuma=14)
            incolla(c, porta, p0, y(1080), alta=205, sfuma=2)
        # casa rosa e casa bianca: sotto z 760 non si vede
        for nome, alto, zz, cx in (("rosa0", 1395, 960, (30, 120)), ("rosa", 1395, 770, (335, 450)), ("bianca1", 1315, 745, (230, 400)), ("bianca2", 1315, 745, (60, 260))):
            c = case[nome]
            q = ritaglio(c, cx[0], y(855, alto), cx[1], y(825, alto)) if nome == "rosa" else ritaglio(c, cx[0], y(1000, alto), cx[1], y(880, alto))
            incolla(c, liscia(q, CASE2[nome][2], zz - FONDO2 + 8, 12), 0, y(zz, alto), sfuma=8)
        c = case["rosa"]
        incolla(c, liscia(ritaglio(c, 335, y(855, 1395), 450, y(825, 1395)), 330, 52, 15), 232, y(812, 1395), sfuma=5)
        c = case["bianca1"]                                                       # palo della luce davanti allo spigolo
        incolla(c, liscia(ritaglio(c, 90, y(940, 1315), 380, y(880, 1315)), 62, 300, 13), 0, y(960, 1315), sfuma=8)
    for nome, c in case.items():
        out["piazza_" + nome] = c
    # vasi sul tetto della casa bianca: ritagliati dal cielo
    a, b, larga, alto = CASE2["bianca1"]
    vasi = raddrizza_punti(foto, p4([(a[0], a[1], 0, alto), (b[0], b[1], larga, alto), (b[0], b[2], larga, 820), (a[0], a[2], 0, 820)]), (0, larga, 1480, 1372))
    pieno = np.uint8((vasi[..., 0].astype(int) - vasi[..., 2] < 6) * 255)
    out["piazza_vasi"] = np.dstack([vasi, cv2.GaussianBlur(cv2.morphologyEx(pieno, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), (3, 3), 0)])
    # fianchi che nella foto non si vedono: calce liscia
    if not grezze:
        out["piazza_calce"] = liscia(mu, 640, 640, 21)
        r = case["rosa"]
        out["piazza_calcerosa"] = liscia(ritaglio(r, 260, 235, 520, 330), 640, 400, 22)
    for i in out.values():                                                    # più caldo, come la luce del gioco
        i[..., :3] = np.uint8(np.clip(i[..., :3] * (0.93, 1.0, 1.05), 0, 255))
    S = S_prima
    return out


# ---------------------------------------------------------------- foto 7: il palazzo giallo d'angolo di Strada Vallisa

def foto7(grezze=False):
    """Palazzo giallo tra Strada Vallisa e la traversa verso il Ferrarese (lato lungo sulla traversa, spigolo smussato, lato
    sul vicolo) e la fine del Paglionico verso il Ferrarese (pietra, cornice e finestre da map/5.png, dove è di fronte).
    Il piano terra del lato lungo è quello vero; i piani alti e il lato sul vicolo sono COMPOSTI coi pezzi veri."""
    global S
    S_prima, S = S, 0.9
    k = 4
    foto = nitida(cv2.imread(str(QUI / "map" / "7.png"))[:, :, :3])
    foto = np.uint8(np.clip(foto * 1.22, 0, 255))                             # giornata grigia: un po' più di luce

    def p4(punti):
        return [(u * k + k / 2, v * k + k / 2, x, z) for u, v, x, z in punti]

    def quadro(punti, larga, alta):
        """4 punti della foto (alto-sx, alto-dx, basso-dx, basso-sx) -> rettangolo larga x alta cm."""
        return raddrizza(foto, [(u * k + k / 2, v * k + k / 2) for u, v in punti], larga, alta)[0]

    def grezzo(u0, v0, u1, v1):
        return foto[int(v0 * k):int(v1 * k), int(u0 * k):int(u1 * k)]
    # lato lungo: punti calcolati dai punti di fuga (focale 588 px, orizzonte a v = 715, macchina fotografica a 2,5 m)
    sud = raddrizza_punti(foto, p4([(167.91, 891.0, 66, 0), (306.4, 792.35, 894.3, 0), (317.31, 95.59, 66, 1327.9),
                                    (358.64, 357.67, 894.3, 1327.9)]), (0, 900, 1330, 0))
    if grezze:
        S = S_prima
        return {"vallisa_sud": sud}

    def pezzo(x0, x1, za, zb, specchio=False):
        return ritaglio(sud, x0, 1330 - za, x1, 1330 - zb, specchio)
    out = {}
    ALTO = 1412

    def metti(img, r, x, za, **kw):
        incolla(img, r, x, ALTO - za, **kw)

    def riga(img, punti, spessa, colore):
        """Cavo o tubo: punti (x, z) in cm."""
        q = np.int32([[px(x)[0], px(ALTO - z)[0]] for x, z in punti])
        cv2.polylines(img, [q], False, [int(c) for c in colore], max(1, px(spessa)[0]), cv2.LINE_AA)

    def cavi(img, larga, seme):
        rng = np.random.default_rng(seme)
        for z0 in (486, 474):
            xs = np.linspace(0, larga, max(4, int(larga / 45)))
            z = z0 + np.interp(xs, np.linspace(0, larga, max(3, int(larga / 160) + 1)),
                               np.r_[0, rng.uniform(-5, 4, max(1, int(larga / 160) - 1)), 0]) - 3 * np.abs(np.sin(xs / 95))
            riga(img, list(zip(xs, z)), 3.2, (38, 40, 44))

    # --- finestre del lato lungo: persiane grigie. Nella foto sono di sbieco, quindi le stecche vengono dalla persiana di
    # map/5.png (di fronte, stessa strada) col grigio di quelle della foto 7
    prosp = cv2.imread(str(QUI / "gioco" / "mappa" / "bari_vecchia_dettagli_Vallisa prospetto.jpg"))   # map/5.png gia' raddrizzata
    kx, kz = prosp.shape[1] / 1560.0, prosp.shape[0] / 1380.0                 # px per cm (15,6 x 13,8 m)
    prosp = cv2.resize(nitida(prosp, 1), None, fx=0.5 / kx, fy=0.5 / kz, interpolation=cv2.INTER_CUBIC)            # 1 px = 1 cm
    anta = prosp[712:920, 318:384]
    grigio = np.median(pezzo(125, 160, 800, 700).reshape(-1, 3), 0)
    chiaro = np.median(pezzo(300, 400, 870, 800).reshape(-1, 3), 0)

    def persiana(larga, alta, tono):
        a = cv2.resize(anta, tuple(px(larga, alta)), interpolation=cv2.INTER_CUBIC).astype(float)
        a = (a.mean(2, keepdims=True) - a.mean()) * 0.9 + grigio * tono
        b = max(2, px(5)[0])                                                  # telaio
        q = np.ones(a.shape[:2], bool)
        q[b:-b, b:-b] = False
        m_ = a.shape[0] * 5 // 9
        q[m_:m_ + b] = True
        a[q] = grigio * tono * 1.12
        a[:, :1] *= 0.6
        a[:, -1:] *= 0.6
        return np.uint8(np.clip(a, 0, 255))

    def finestra(img, x, z, larga, alta, aperta, tono=1.0):
        """Finestra col centro in x e la soglia a quota z, nella cornice di pietra chiara. aperta: 0 = chiusa, 1 = un'anta
        accostata, 2 = tutt'e due contro il muro."""
        metti(img, liscia((chiaro * np.float64((1.12, 1.03, 0.98)))[None, None], larga + 34, alta + 18, int(x)), x - larga / 2 - 17, z + alta + 18, sfuma=2)
        vetro = np.zeros((*px(alta, larga)[:2], 3), np.float32)
        vetro[:] = (44, 40, 38)
        h_, w_ = vetro.shape[:2]
        vetro += np.linspace(26, 0, h_)[:, None, None]
        b = max(2, px(7)[0])
        for q in (slice(0, b), slice(w_ // 2 - b // 2, w_ // 2 + b // 2 + 1), slice(w_ - b, w_)):
            vetro[:, q] = (150, 160, 166)
        for q in (slice(0, b), slice(h_ * 5 // 12, h_ * 5 // 12 + b // 2 + 1)):
            vetro[q] = (142, 152, 158)
        vetro[b:b + px(22)[0]] *= np.linspace(0.45, 1, px(22)[0])[:, None, None]
        metti(img, np.uint8(vetro), x - larga / 2, z + alta, sfuma=1)
        meta = larga / 2
        if aperta < 2:
            metti(img, persiana(meta, alta, tono), x - meta, z + alta, sfuma=0)
        else:
            metti(img, persiana(meta, alta, tono), x - larga - 4, z + alta, sfuma=0)
        if aperta < 1:
            metti(img, persiana(meta, alta, tono * 1.04), x, z + alta, sfuma=0)
        else:
            metti(img, persiana(meta, alta, tono * 1.04), x + meta + 4, z + alta, sfuma=0)

    # --- lato lungo (1875 cm): piano terra vero, poi specchiato e ripreso
    L = 1875
    sopra = pezzo(15, 85, 1190, 1010)
    m = np.uint8(np.clip(liscia(sopra, L, ALTO, 71) * (0.97, 0.955, 0.93), 0, 255))
    TERRA = 492
    terra = pezzo(0, 885, TERRA, 0)
    bruna = terra.astype(float)                                               # le porte copiate cambiano colore
    a, b, c, d = px(120, 268, TERRA - 238, TERRA)
    bruna[c:d, a:b] = bruna[c:d, a:b].mean(2, keepdims=True) * (0.62, 0.74, 0.92)
    a, b, c, d = px(462, 640, TERRA - 300, TERRA)
    bruna[c:d, a:b] = bruna[c:d, a:b].mean(2, keepdims=True) * (0.66, 0.80, 0.86)
    bruna = np.uint8(np.clip(bruna, 0, 255))
    rng = np.random.default_rng(12)
    colature = cv2.GaussianBlur(rng.normal(0, 1, (m.shape[0] // 40, m.shape[1])).astype(np.float32), (0, 0), 2.0)
    colature = cv2.GaussianBlur(cv2.resize(colature, (m.shape[1], m.shape[0]), interpolation=cv2.INTER_CUBIC), (0, 0), 1.2)
    m = np.uint8(np.clip(m * (1 - 0.13 * np.clip(colature * 2.2 - 0.25, 0, 1))[..., None], 0, 255))
    muro_alto = m.copy()
    metti(m, pezzo(752, 885, TERRA, 0, True), 1745, TERRA, sfuma=16)
    metti(m, bruna, 870, TERRA, sfuma=16)
    metti(m, terra, 0, TERRA, sfuma=0)
    z = ALTO - (np.arange(m.shape[0]) + 0.5) / S
    onda = cv2.resize(rng.normal(0, 16, (1, 24)).astype(np.float32), (m.shape[1], 1), interpolation=cv2.INTER_CUBIC)
    q = np.clip((z[:, None] - 425 - onda) / 55, 0, 1)[..., None]               # sopra i cavi l'intonaco e' piu' chiaro
    m = np.uint8(m * (1 - q) + muro_alto * q)
    cavi(m, L, 4)
    for i, x in enumerate((215, 680, 1145, 1610)):
        finestra(m, x, 528, 122, 300, (2, 0, 2, 1)[i], 1.0 - 0.06 * (i % 2))
        finestra(m, x, 912, 112, 262, (1, 2, 0, 2)[i], 0.94 + 0.06 * (i % 2))
    out["vallisa_sud"] = m

    # --- lato sul vicolo: intonaco ocra, finestrelle col davanzale, zoccolo di blocchi (tutti pezzi della foto)
    ocra = [grezzo(*q) for q in ((124, 190, 182, 285), (112, 240, 160, 300), (62, 345, 116, 400), (60, 300, 110, 340))]
    basso = [grezzo(*q) for q in ((105, 548, 190, 595), (72, 545, 118, 575), (20, 588, 60, 640), (165, 590, 192, 650))]
    pietre = [grezzo(*q) for q in ((124, 712, 150, 736), (80, 744, 104, 768), (42, 780, 84, 806), (112, 742, 144, 764), (10, 780, 44, 808),
                                   (52, 814, 84, 838), (106, 808, 136, 832), (4, 822, 44, 844), (62, 712, 108, 738), (56, 848, 72, 874),
                                   (20, 748, 66, 772), (100, 866, 122, 896))]
    davanzale = quadro([(77, 136.5), (137, 120), (109, 185), (46, 202)], 165, 165)
    foto5 = nitida(cv2.imread(str(QUI / "map" / "5.png"))[:, :, :3], 1)
    targa = raddrizza(foto5, [(u * 2 + 1, v * 2 + 1) for u, v in ((56, 103), (217, 189), (206, 263), (38, 188))], 112, 54)[0]
    TONO = np.mean([p.reshape(-1, 3).mean(0) for p in ocra], 0) * (0.98, 1.03, 1.06)
    GIALLO = np.mean([p.reshape(-1, 3).mean(0) for p in basso], 0) * (0.98, 1.04, 1.08)

    def vicolo(larga, seme):
        su = tinta(muro_da(ocra, larga, ALTO, seme, 95), TONO).astype(float)
        giu = tinta(muro_da(basso, larga, ALTO, seme + 1, 80), GIALLO).astype(float)
        z = ALTO - (np.arange(su.shape[0]) + 0.5) / S
        onda = cv2.resize(np.random.default_rng(seme).normal(0, 28, (1, max(3, larga // 60))), (su.shape[1], 1), interpolation=cv2.INTER_CUBIC)
        q = np.clip((z[:, None] - 430 - onda) / 60, 0, 1)[..., None]
        w = su * q + giu * (1 - q)
        w *= (1 - 0.10 * np.clip((330 - z) / 140, 0, 1))[:, None, None]       # in basso più sporco
        w = np.uint8(np.clip(w, 0, 255))
        sotto = np.uint8(conci(pietre, larga, 196, seme + 2, 36) * np.float64((0.80, 0.86, 0.90)))
        metti(w, sotto, 0, 196, sfuma=2)
        return w

    def sbreccia(w, x, za, q, specchio=False):
        """Pezzo di intonaco rovinato della foto, col tono del muro intorno."""
        r = grezzo(*q)
        r = cv2.resize(r, None, fx=S / 1.05, fy=S / 1.05, interpolation=cv2.INTER_AREA)
        fondi(w, r[:, ::-1] if specchio else r, x, ALTO - za)
    porta, serranda = pezzo(84, 300, 278, 0), pezzo(424, 742, 345, 0)

    def scura(r, tono):
        return np.uint8(np.clip(r.mean(2, keepdims=True) * tono, 0, 255))
    porta_b, serranda_b = porta.copy(), serranda.copy()
    a, b = px(36, 184)
    porta_b[px(40)[0]:, a:b] = scura(porta[px(40)[0]:, a:b], (0.60, 0.72, 0.90))
    a, b = px(38, 216)
    serranda_b[px(45)[0]:, a:b] = scura(serranda[px(45)[0]:, a:b], (0.64, 0.80, 0.84))

    w = vicolo(866, 81)
    sbreccia(w, 560, 405, (134, 500, 200, 530))
    sbreccia(w, 330, 330, (0, 660, 58, 702))
    for x in (250, 610):
        metti(w, davanzale, x - 82, 1075, sfuma=8)
        metti(w, davanzale[:, ::-1], x - 82, 745, sfuma=8)
    metti(w, porta_b, 90, 278, sfuma=5)
    cavi(w, 866, 5)
    metti(w, targa, 700, 440, sfuma=1)
    out["vallisa_ovest1"] = w

    w = vicolo(1494, 91)
    sbreccia(w, 700, 420, (134, 500, 200, 530), True)
    sbreccia(w, 1180, 330, (0, 660, 58, 702), True)
    for i, x in enumerate((190, 560, 930, 1300)):
        metti(w, davanzale[:, ::-1] if i % 2 else davanzale, x - 82, 1075, sfuma=8)
        metti(w, davanzale if i % 2 else davanzale[:, ::-1], x - 82, 745, sfuma=8)
    metti(w, serranda, 70, 345, sfuma=6)
    metti(w, porta, 480, 278, sfuma=5)
    metti(w, serranda_b[:, ::-1], 830, 345, sfuma=6)
    metti(w, porta_b[:, ::-1], 1230, 278, sfuma=5)
    cavi(w, 1494, 6)
    out["vallisa_ovest2"] = w

    # --- spigolo smussato (86 cm)
    canto = [grezzo(*q) for q in ((222, 130, 262, 210), (196, 300, 232, 380), (186, 400, 214, 455))]
    w = np.uint8(np.clip(liscia(np.median(np.vstack([p.reshape(-1, 3) for p in canto]), 0)[None, None], 86, ALTO, 95) * np.float64((0.94, 0.97, 0.98)), 0, 255))
    metti(w, np.uint8(conci(pietre, 86, 196, 96, 36) * np.float64((0.80, 0.86, 0.90))), 0, 196, sfuma=2)
    x = np.linspace(-1, 1, w.shape[1])[None, :, None]
    w = np.uint8(np.clip(w * (1.04 - 0.10 * np.abs(x) ** 4), 0, 255))
    cavi(w, 86, 7)
    out["vallisa_spigolo"] = w

    # --- fine del Paglionico (951 x 1380 cm; a sinistra lo spigolo verso il Ferrarese)
    ALTO = 1380

    def da5(x0, y0, x1, y1, larga=None, alta=None):
        """Ritaglio della facciata del Paglionico gia' montata (cm dal suo spigolo a sinistra, cm dall'alto)."""
        return cv2.resize(prosp[y0:y1, x0:x1], tuple(px(larga or x1 - x0, alta or y1 - y0)), interpolation=cv2.INTER_CUBIC)

    def di5(r):
        return np.uint8(np.clip(r * np.float64((1.12, 1.16, 1.18)), 0, 255))   # verso la luce della foto 5
    L = 951
    PIETRA5 = np.median(prosp[600:860, 28:92].reshape(-1, 3), 0)               # la pietra subito accanto
    pz = [da5(432, 690, 562, 866), da5(612, 690, 742, 866), da5(972, 690, 1112, 866)]
    striscia = []
    for i, q in enumerate((0, 2, 1, 2, 0, 1, 2, 0)):
        q_ = pz[q] + (PIETRA5 - np.median(pz[q].reshape(-1, 3), 0)) * 0.9
        striscia.append(q_[:, ::-1] if i % 2 else q_)
    fila = np.hstack(striscia)[:, :px(L)[0]]
    righe = [fila, np.roll(fila[::-1], px(205)[0], 1), np.roll(fila, px(410)[0], 1)]
    # (corsi della pietra vera, tre file sfalsate)
    m = np.vstack([righe[i % 3] for i in range(9)])[:px(ALTO)[0]]
    m = m + cv2.GaussianBlur(np.random.default_rng(3).normal(0, 60, m.shape[:2]), (0, 0), 38)[..., None] * 5
    z = (np.arange(m.shape[0]) / S)[:, None, None]                             # verso il cornicione la pietra e' piu' rosata
    alto5 = np.median(prosp[90:200, 440:640].reshape(-1, 3), 0)
    m = np.uint8(np.clip(m + (alto5 - PIETRA5) * np.clip((520 - z) / 380, 0, 1) * 0.85, 0, 255))
    base = da5(1088, 1245, 1192, 1366, 130, 150)
    base = tinta(base, np.median(prosp[1240:1370, 8:90].reshape(-1, 3), 0), 0.8)
    metti(m, np.hstack([base, base[:, ::-1]] * 4)[:, :px(L)[0]], 0, 150, sfuma=6)
    cornice = da5(600, 0, 1080, 96)
    metti(m, np.hstack([cornice, cornice[:, ::-1]])[:, :px(L)[0]], 0, ALTO, sfuma=8)
    for x in (440, 770):                                                       # finestre del secondo piano, col balconcino
        metti(m, da5(740, 158, 976, 632), x - 118, 1380 - 158, sfuma=10)
    metti(m, da5(1312, 735, 1530, 1062, 218, 320), 440 - 109, 606, sfuma=3)       # balcone del primo piano
    metti(m, da5(706, 1078, 1000, 1376, 214, 262), 440 - 107, 258, sfuma=3)     # porta di assi con la cornice di pietra
    calce = np.median(di5(grezzo(628, 690, 634, 740)).reshape(-1, 3), 0)       # pietra bianca del portone (foto 7)
    # portone ad arco come nella foto 7: cornice di pietra bianca, lunetta di ferro, due ante a riquadri
    largo_, alto_, bordo, g = 142, 300, 27, 3
    w_, h_, b = px(largo_ * g, alto_ * g, bordo * g)
    R = w_ // 2

    def sagoma(c):
        o = np.zeros((h_ + b, w_ + 2 * b), np.uint8)
        cv2.circle(o, (b + R, b + R), R + c, 255, -1)
        cv2.rectangle(o, (b - c, b + R), (b + w_ + c, h_ + b), 255, -1)
        return o
    p = np.zeros((h_ + b, w_ + 2 * b, 3), np.float32)
    p[:] = calce
    p += cv2.GaussianBlur(np.random.default_rng(9).normal(0, 40, p.shape[:2]), (0, 0), 5)[..., None]
    for a in np.linspace(0, np.pi, 10):                                        # conci dell'arco
        d = np.array((np.cos(a), -np.sin(a)))
        cv2.line(p, tuple(int(v) for v in (b + R, b + R) + d * R), tuple(int(v) for v in (b + R, b + R) + d * (R + b)), [float(v) for v in calce * 0.72], g)
    for y in range(b + R + px(55 * g)[0], h_ + b, px(55 * g)[0]):
        cv2.line(p, (0, y), (p.shape[1], y), [float(v) for v in calce * 0.72], g)
    dentro = sagoma(0)
    porta_ = np.full_like(p, 26)
    anta5 = cv2.resize(prosp[1118:1366, 104:204], (w_ // 2, h_ - R), interpolation=cv2.INTER_CUBIC) * 0.8
    porta_[b + R:, b:b + w_ // 2] = anta5
    porta_[b + R:, b + w_ // 2:b + 2 * (w_ // 2)] = anta5[:, ::-1]
    for a in np.linspace(0, np.pi, 12):                                        # raggi della lunetta
        cv2.line(porta_, (b + R, b + R), (int(b + R + np.cos(a) * R), int(b + R - np.sin(a) * R)), (62, 60, 62), 2 * g)
    for c in (0.35, 0.68):
        cv2.circle(porta_, (b + R, b + R), int(R * c), (62, 60, 62), 2 * g)
    porta_[b + R:b + R + 7 * g, b:b + w_] = (52, 58, 70)
    ombra = cv2.GaussianBlur(np.roll(np.roll(dentro, 14 * g, 0), 5 * g, 1), (0, 0), 5 * g) / 255.0      # spessore del muro
    porta_ *= (0.35 + 0.65 * ombra)[..., None]
    p[dentro > 0] = porta_[dentro > 0]
    d = (int(p.shape[1] / g), int(p.shape[0] / g))
    metti(m, cv2.resize(np.uint8(np.clip(p, 0, 255)), d, interpolation=cv2.INTER_AREA), 770 - largo_ / 2 - bordo, alto_ + bordo, sfuma=0,
          maschera=cv2.resize(sagoma(b - 1), d, interpolation=cv2.INTER_AREA) / 255.0)
    # finestrella chiusa sopra il portone, col davanzale
    metti(m, liscia(calce[None, None], 124, 212, 8), 770 - 62, 612, sfuma=2)
    metti(m, persiana(50, 188, 0.95), 770 - 50, 600, sfuma=0)
    metti(m, persiana(50, 188, 0.98), 770, 600, sfuma=0)
    metti(m, liscia((calce * 1.04)[None, None], 150, 13, 9), 770 - 75, 412, sfuma=1)
    metti(m, liscia((calce * 0.55)[None, None], 146, 5, 9), 770 - 73, 399, sfuma=2)
    metti(m, conci([da5(432, 690, 552, 860)], 46, 1255, 5, 44), 0, 1255, sfuma=1)         # pilastro d'angolo
    riga(m, [(48, 0), (48, 1255)], 3, PIETRA5 * 0.55)
    riga(m, [(905, 1290), (905, 244), (L, 244)], 9, (196, 204, 208))           # tubo bianco (gira come nella foto 5)
    riga(m, [(909, 1290), (909, 240), (L, 240)], 2, (120, 128, 134))
    for z in (782, 728):
        riga(m, [(x, z - 5 * np.sin(np.pi * x / L)) for x in np.linspace(0, L, 12)], 3.2, (44, 46, 50))
    out["paglionico_est"] = m
    S = S_prima
    return out


# Lastre pulite del pavimento di map/2.1.png: x0, y0, x1, y1 in cm nel riquadro raddrizzato QUADRO (file orizzontali)
QUADRO = [(617.2, 507.6), (1162.8, 591.1), (1980.2, 1173.8), (438.4, 652.6)]          # px della foto: riquadro di 600 x 400 cm a terra
LASTRE = [(96, 146, 192, 190), (212, 146, 260, 190), (270, 146, 335, 190), (343, 145, 410, 190), (419, 145, 484, 190),
          (82, 198, 157, 229), (163, 198, 234, 229), (240, 198, 296, 230), (302, 198, 374, 230),
          (183, 238, 250, 269), (255, 238, 307, 270), (313, 238, 403, 271), (412, 238, 480, 271),
          (214, 277, 281, 310), (288, 277, 355, 311), (362, 278, 451, 311), (242, 318, 303, 344), (311, 319, 369, 345),
          (190, 113, 249, 137), (255, 113, 299, 137), (305, 113, 374, 137), (381, 112, 440, 136),
          (233, 73, 288, 105), (294, 73, 354, 105), (362, 73, 404, 105), (412, 72, 501, 105),
          (271, 35, 318, 66), (325, 35, 386, 65), (394, 34, 489, 64)]


def pavimento(grezze=False):
    """Basolato di Piazza del Ferrarese: le lastre VERE della foto 2.1 rimesse in file da 40 cm come nella piazza, in un
    quadrato di 9,6 m che si ripete senza giunte (facciate.json, "pavimenti")."""
    k, lato, file_ = 2.0, 960, 24                                            # px per cm, cm, quante file
    foto = nitida(cv2.imread(str(QUI / "map" / "2.1.png"))[:, :, :3], 1)
    volte = foto.shape[1] / 1167.0
    g = 4                                                                     # px per cm nel riquadro raddrizzato
    m = cv2.getPerspectiveTransform(np.float32([(0, 0), (600 * g, 0), (600 * g, 400 * g), (0, 400 * g)]),
                                    np.float32([((u + 0.5) * volte, (v + 0.5) * volte) for u, v in QUADRO]))
    terra = cv2.warpPerspective(foto, np.linalg.inv(m), (600 * g, 400 * g), flags=cv2.INTER_CUBIC)
    if grezze:
        return {"pavimento_ferrarese": terra}
    lastre = [terra[int(y0 * g):int(y1 * g), int(x0 * g):int(x1 * g)].astype(np.float32) for x0, y0, x1, y1 in LASTRE]
    medio = np.mean([p.reshape(-1, 3).mean(0) for p in lastre], 0)
    rng = np.random.default_rng(7)
    n = int(lato * k)
    out = np.zeros((n, n, 3), np.float32)
    out[:] = medio * 0.6                                                      # fughe: malta scura
    h = lato / file_
    prima = -1
    for r_ in range(file_):
        larghe = []
        while sum(larghe) < lato - 100:
            larghe.append(rng.uniform(44, 96))
        larghe = np.array(larghe + [max(lato - sum(larghe), 40)])
        larghe *= lato / larghe.sum()
        x = rng.uniform(0, lato)                                              # file sfalsate; si richiudono sul bordo
        for w in larghe:
            voti = [abs(np.log((p.shape[1] / p.shape[0]) / (w / h))) + rng.uniform(0, 0.5) + (9 if i == prima else 0)
                    for i, p in enumerate(lastre)]
            prima = int(np.argmin(voti))
            p = lastre[prima]
            if rng.random() < 0.5:
                p = p[:, ::-1]
            if rng.random() < 0.5:
                p = p[::-1]
            f = 1.1                                                           # fuga (cm)
            pw, ph = int(round((w - f) * k)), int(round((h - f) * k))
            p = cv2.resize(p, (pw, ph), interpolation=cv2.INTER_AREA if p.shape[1] > pw else cv2.INTER_CUBIC)
            p = medio + (p - p.reshape(-1, 3).mean(0)) * 1.15 + (p.reshape(-1, 3).mean(0) - medio) * 1.3
            p = p * rng.uniform(0.94, 1.05) + rng.normal(0, 3.2, p.shape[:2])[:, :, None]     # la foto è liscia: grana
            yy, xx = np.mgrid[0:ph, 0:pw]
            bordo = np.minimum(np.minimum(xx, pw - 1 - xx), np.minimum(yy, ph - 1 - yy))
            p *= (0.86 + 0.14 * np.clip(bordo / (1.6 * k), 0, 1))[:, :, None]                 # spigoli consumati
            ix = (int(round(x * k)) + np.arange(pw)) % n
            iy = (int(round(r_ * h * k)) + np.arange(ph)) % n
            out[np.ix_(iy, ix)] = p
            x += w
    # macchie larghe e leggere (si ripetono anche loro)
    macchie = np.zeros((n, n), np.float32)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) * 2 * np.pi / n
    for _ in range(14):
        a, b, fase = rng.integers(-4, 5), rng.integers(-4, 5), rng.uniform(0, 6.28)
        macchie += np.sin(a * xx + b * yy + fase)
    out *= (1 + 0.014 * macchie)[:, :, None]
    return {"pavimento_ferrarese": np.uint8(np.clip(cv2.resize(out, (2048, 2048), interpolation=cv2.INTER_CUBIC), 0, 255))}


def main():
    grezze = "--grezze" in sys.argv
    USCITA.mkdir(parents=True, exist_ok=True)
    solo = [a[7:] for a in sys.argv if a.startswith("--solo=")]                  # --solo=3 o --solo=21: una foto sola
    tutte = {}
    for nome, fa in {"3": foto3, "21": foto21, "2": foto2, "7": foto7, "pavimento": pavimento}.items():
        if not solo or nome in solo:
            tutte.update(fa(grezze))
    h = max(i.shape[0] for i in tutte.values())
    foglio = np.zeros((h, sum(i.shape[1] + 20 for i in tutte.values()), 3), np.uint8)
    x = 0
    for nome, img in tutte.items():
        if not grezze:
            w4, h4 = round(img.shape[1] / 4) * 4, round(img.shape[0] / 4) * 4      # multipli di 4: compressione video
            cv2.imwrite(str(USCITA / (nome + ".webp")), cv2.resize(img, (w4, h4), interpolation=cv2.INTER_AREA),
                        [cv2.IMWRITE_WEBP_QUALITY, 92])
        foglio[:img.shape[0], x:x + img.shape[1]] = img[..., :3]
        x += img.shape[1] + 20
        print("%-18s %4d x %4d px" % (nome, img.shape[1], img.shape[0]))
    (QUI / "map" / "calibra").mkdir(exist_ok=True)
    cv2.imwrite(str(QUI / "map" / "calibra" / "facciate.png"), foglio)


if __name__ == "__main__":
    main()
