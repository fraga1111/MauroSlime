"""TEXTURE DAGLI SCORCI (foto di map/): per ogni MURO del gioco una texture frontale fatta coi pixel delle foto.

Metodo (come scorcio_vallisa.py per la foto 5, ma per più foto e più muri):
  1. la camera di ogni foto è calibrata con tools/scorcio_camera.py (mappa disegnata sopra la foto): CAMERE;
  2. ogni muro è un rettangolo verticale sul piano della facciata del gioco (tools/scorcio_muri.py ne dà i punti):
     MURI; ogni texel del muro si proietta in tutte le foto che lo vedono e prende il colore da quella che lo vede
     PIÙ GRANDE (più pixel per metro), con una sfumatura dove si passa da una foto all'altra;
  3. fuori dalle foto, o dove davanti al muro c'è qualcosa (persone, motorini, cestini, scritte di Street View:
     ESCLUDI), il buco si riempie coi colori del muro intorno (push-pull) e un po' di grana dello stesso intonaco;
  4. costruisci() (Blender, da dettagli_bari_vecchia.py) mette un pannello con la texture STACCO metri davanti
     alla facciata e toglie le aperture finte della mappa che ci finirebbero dietro (nascosti()).

    python tools/scorcio_texture.py            -> map/scorci/<muro>.jpg + map/scorci/<muro>_fonte.png (quale foto)
"""
from pathlib import Path
import json
import math
import sys

import numpy as np

QUI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QUI / "tools"))
USCITA = QUI / "map" / "scorci"

## Camere calibrate: x est, y nord, quota sul suolo, bussola, inclinazione, campo visivo orizzontale (gradi).
## (la quota del suolo sotto la camera la trova scorcio_camera.quota_suolo)
CAMERE = {
    "6": [-401.5, 367.5, 1.8, 90.0, 14.0, 85.0],    # Strada Vallisa verso est (ramo verso il Ferrarese), dall'incrocio
    "7": [-403.0, 367.5, 1.8, 90.0, 20.0, 80.0],    # stessa strada, un passo più indietro, guarda più in alto
}

## Cose davanti ai muri da NON copiare sul muro (pixel della foto): poligoni o rettangoli (x0, y0, x1, y1).
ESCLUDI = {
    "6": [(0, 535, 140, 590),              # scritta "Vallisa" di Street View
          (250, 530, 490, 713),            # tre persone e la signora
          (470, 540, 700, 713),            # motorini
          (1165, 480, 1290, 605),          # insegna appesa "vini e cucina"
          (0, 0, 36, 713)],                # l'altra faccia dello spigolo
    "7": [(285, 775, 365, 910),            # cestino
          (345, 730, 440, 800),            # motorino
          (340, 645, 475, 770),            # ombrellone e tavolini in fondo
          (570, 740, 960, 956),            # palma in vaso
          (380, 800, 500, 956),            # scritta "Strada Vallisa" e frecce di Street View
          (890, 620, 1015, 735),           # insegna appesa
          (990, 0, 1039, 40)],             # pulsante di Street View
}

## Muri: punto A e B in pianta (A = sinistra della texture guardando il muro), quota bassa e alta, stacco dalla
## facciata (m), pixel per metro della texture, colore di base dell'intonaco (dove nessuna foto vede).
MURI = [
    {"nome": "Vallisa sud - ramo est", "a": (-387.4, 371.92), "b": (-396.40, 371.13), "z": (0.0, 9.0),
     "stacco": 0.17, "px_m": 44, "base": (178, 150, 104), "foto": ["6", "7"]},
    {"nome": "Paglionico - fronte est", "a": (-393.10, 364.10), "b": (-383.59, 364.20), "z": (0.32, 14.12),
     "stacco": 0.18, "px_m": 40, "base": (176, 160, 128), "foto": ["6", "7"]},
]


def camere(tri):
    from PIL import Image
    from scorcio_camera import Camera, quota_suolo
    out = {}
    for k, c in CAMERE.items():
        with Image.open(QUI / "map" / ("%s.png" % k)) as f:
            w, h = f.size
        out[k] = Camera(*c, w, h, quota_suolo(tri, c[0], c[1]))
    return out


def piano(m):
    """Assi del muro: origine A alla quota bassa, t = da A a B, n = verso la strada (dalla parte della prima foto).
    A e B si scambiano se serve, così la texture si legge da sinistra a destra guardando il muro."""
    a, b = np.array(m["a"], float), np.array(m["b"], float)
    lung = float(np.linalg.norm(b - a))
    t = (b - a) / lung
    n = np.array((-t[1], t[0]))
    cam = np.array(CAMERE[m["foto"][0]][:2])
    if np.dot(cam - a, n) < 0:
        n = -n
    if t[0] * n[1] - t[1] * n[0] > 0:      # guardando il muro (verso -n), A deve stare a sinistra
        a, b, t = b, a, -t
    return a, t, n, lung


def _maschera(k, w, h):
    from PIL import Image, ImageDraw
    img = Image.new("L", (w, h), 255)
    d = ImageDraw.Draw(img)
    for e in ESCLUDI.get(k, []):
        if len(e) == 4 and not isinstance(e[0], tuple):
            d.rectangle(e, fill=0)
        else:
            d.polygon(e, fill=0)
    return np.asarray(img) > 128


def _riempi(col, peso):
    """Push-pull: i buchi (peso 0) prendono la media pesata dei dintorni, sempre più larga."""
    livelli = [(col * peso[..., None], peso)]
    while min(livelli[-1][1].shape) > 2:
        c, p = livelli[-1]
        hh, ww = (p.shape[0] // 2) * 2, (p.shape[1] // 2) * 2
        c2 = c[:hh, :ww].reshape(hh // 2, 2, ww // 2, 2, 3).sum((1, 3))
        p2 = p[:hh, :ww].reshape(hh // 2, 2, ww // 2, 2).sum((1, 3))
        livelli.append((c2, p2))
    c, p = livelli[-1]
    pieno = c / np.maximum(p, 1e-6)[..., None]
    for c, p in reversed(livelli[:-1]):
        su = np.repeat(np.repeat(pieno, 2, 0), 2, 1)
        su = np.pad(su, ((0, max(0, p.shape[0] - su.shape[0])), (0, max(0, p.shape[1] - su.shape[1])), (0, 0)),
                    mode="edge")[:p.shape[0], :p.shape[1]]
        a = np.clip(p, 0, 1)[..., None]
        pieno = (c / np.maximum(p, 1e-6)[..., None]) * a + su * (1 - a)
    return pieno


def texture(m, cams, foto, tri):
    a, t, n, lung = piano(m)
    z0, z1 = m["z"]
    W = int(round(lung * m["px_m"]))
    H = int(round((z1 - z0) * m["px_m"]))
    uu, vv = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H)
    xy = a + uu[..., None] * lung * t + n * m["stacco"]
    pts = np.dstack((xy, z1 - vv * (z1 - z0)))
    somma = np.zeros((H, W, 3))
    pesi = np.zeros((H, W))
    migliore = np.zeros((H, W))
    fonte = np.full((H, W), -1)
    for i, k in enumerate(m["foto"]):
        cam = cams[k]
        img = foto[k]
        w, h = cam.w, cam.h
        u, v, z = cam.proietta(pts)
        vede = (z > 0.5) & (np.dot(cam.c[:2] - a, n) > 0)
        dentro = vede & (u >= 1) & (u < w - 2) & (v >= 1) & (v < h - 2)
        ui = np.clip(np.rint(u).astype(int), 0, w - 1)
        vi = np.clip(np.rint(v).astype(int), 0, h - 1)
        dentro &= _maschera(k, w, h)[vi, ui]
        # risoluzione: pixel della foto per metro di muro (vicino e di fronte = meglio)
        dist = np.linalg.norm(pts - cam.c, axis=-1)
        di_fronte = np.abs(((cam.c[:2] - xy) / np.maximum(dist[..., None], 1e-6)) @ n)
        ris = cam.f / np.maximum(dist, 0.1) * np.sqrt(np.clip(di_fronte, 0.05, 1))
        # bordo morbido verso il bordo della foto
        bordo = np.clip(np.minimum.reduce((u, w - u, v, h - v)) / 25.0, 0, 1)
        p = np.where(dentro, ris ** 4 * bordo, 0.0)
        # campionamento bilineare
        x0 = np.clip(np.floor(u).astype(int), 0, w - 2)
        y0 = np.clip(np.floor(v).astype(int), 0, h - 2)
        fx = np.clip(u - x0, 0, 1)[..., None]
        fy = np.clip(v - y0, 0, 1)[..., None]
        c = (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) +
             img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)
        somma += c * p[..., None]
        pesi += p
        meglio = dentro & (ris > migliore)
        fonte[meglio] = i
        migliore = np.maximum(migliore, np.where(dentro, ris, 0))
    ok = pesi > 0
    col = np.where(ok[..., None], somma / np.maximum(pesi, 1e-12)[..., None], 0.0)
    pieno = _riempi(col, ok.astype(float))
    # grana dell'intonaco nei buchi (il push-pull da solo è troppo liscio)
    rng = np.random.default_rng(len(m["nome"]))
    from PIL import Image
    macchie = np.asarray(Image.fromarray(rng.integers(0, 255, (max(H // 24, 2), max(W // 24, 2)), dtype=np.uint8))
                         .resize((W, H), Image.Resampling.BICUBIC), float) - 128
    grana = macchie[..., None] * 0.07 + rng.normal(0, 3.0, (H, W, 1))
    lontano = np.clip(1 - _riempi(ok[..., None].repeat(3, 2).astype(float), np.ones((H, W)))[..., 0] * 1.0, 0, 1)
    pieno = pieno + grana * (~ok)[..., None]
    pieno = pieno * (1 - 0.35 * lontano[..., None]) + np.array(m["base"]) * 0.35 * lontano[..., None]
    out = np.where(ok[..., None], col, pieno)
    return np.uint8(np.clip(out, 0, 255)), fonte, ok


def prepara(cartella=USCITA):
    from PIL import Image
    from scorcio_camera import triangoli
    cartella = Path(cartella)
    cartella.mkdir(parents=True, exist_ok=True)
    USCITA.mkdir(parents=True, exist_ok=True)
    tri = triangoli([-470, -330, 330, 560])
    cams = camere(tri)
    foto = {}
    for k in CAMERE:
        with Image.open(QUI / "map" / ("%s.png" % k)) as f:
            foto[k] = np.asarray(f.convert("RGB"), float)
    for m in MURI:
        img, fonte, ok = texture(m, cams, foto, tri)
        for c in {cartella, USCITA}:
            Image.fromarray(img).save(c / (m["nome"] + ".jpg"), quality=90, optimize=True)
        tav = [(255, 80, 80), (80, 200, 255), (120, 255, 120), (255, 220, 60)]
        f = np.zeros(img.shape, np.uint8) + 40
        for i in range(len(m["foto"])):
            f[fonte == i] = tav[i]
        Image.fromarray(np.uint8(img * 0.6 + f * 0.4)).save(USCITA / (m["nome"] + "_fonte.png"))
        print("%-26s %4d x %4d px, visto dalle foto: %2.0f%%" % (m["nome"], img.shape[1], img.shape[0], ok.mean() * 100))


def costruisci(cartella, settore=None):
    """Blender: un pannello fotografico per muro (UV 0..1 su tutta la texture)."""
    from scorcio_vallisa import fotografico
    cartella = Path(cartella)
    for m in MURI:
        a, t, n, lung = piano(m)
        z0, z1 = m["z"]
        p0 = a + n * m["stacco"]
        p1 = a + t * lung + n * m["stacco"]
        verts = [(*p0, z0), (*p1, z0), (*p1, z1), (*p0, z1)]
        fotografico("Scorcio " + m["nome"], cartella / (m["nome"] + ".jpg"), verts, [(0, 1, 2, 3)],
                    [(0, 0), (1, 0), (1, 1), (0, 1)])


def nascosti(p, margine=0.6):
    """True se il punto p (x, y) della mappa è dietro un pannello fotografico (le finestre finte lì vanno tolte)."""
    for m in MURI:
        a, t, n, lung = piano(m)
        d = np.asarray(p[:2], float) - a
        s = d @ t
        if -0.2 < s < lung + 0.2 and -margine < d @ n < m["stacco"] + 0.05:
            return True
    return False


if __name__ == "__main__":
    prepara()
