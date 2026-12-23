"""TEXTURE DEI MATERIALI che prima erano a tinta unita (serrande, persiane, portoni, alberi, cornici, tetti) e delle
AUTO (muso, coda, fianco, vetri, cerchi). Scrive i png in mappe/<zona>/texture/ e mappe/<zona>/insegne/.

Le texture dei materiali sono "neutre" (media chiara, poco colore): il colore resta quello di COL nella zona, che le
moltiplica (tabella TEXTURE_TINTE in tools/mappa/zone/<zona>.py). Fonti: Poly Haven (CC0); foglie, persiane e auto
sono disegnate qui.

Uso (cartella StanzaFPS):  python tools/mappa_materiali.py ../mappe/largo_adua      (Pillow + numpy + internet)
"""
import io
import json
import math
import os
import random
import sys
import urllib.request

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PX = 512
# nome -> (materiale di Poly Haven, contrasto, quanto colore suo tenere[, media])
FOTO = {
    "lamiera": ("rusty_metal_shutter", 1.5, 1.0),
    "assi": ("wood_shutter", 1.0, 0.5),
    "corteccia": ("bark_brown_02", 1.0, 0.5),
    "prato": ("leafy_grass", 1.0, 0.5),
    "guaina": ("concrete_floor_02", 0.7, 0.3),
    "pietra_liscia": ("painted_plaster_wall", 1.3, 0.6, 0.9),   # più chiara: le cornici bianche restano bianche
}


def scarica(url):
    r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(r, timeout=60).read()


def polyhaven(nome):
    d = json.loads(scarica("https://api.polyhaven.com/files/" + nome))
    k = next(x for x in d if x.lower().startswith(("diff", "col")))
    return Image.open(io.BytesIO(scarica(d[k]["1k"]["jpg"]["url"]))).convert("RGB").resize((PX, PX), Image.LANCZOS)


def neutra(im, contrasto=1.0, colore=0.5, media=0.78):
    """Porta la media (in luce lineare) a 'media' su ogni canale: moltiplicata per una tinta la lascia giusta."""
    a = (np.asarray(im.convert("RGB"), float) / 255) ** 2.2
    a = a / a.mean((0, 1))
    g = a.mean(2, keepdims=True)
    a = g + (a - g) * colore
    a = np.clip((1 + (a - 1) * contrasto) * media, 0.02, 1) ** (1 / 2.2)
    return Image.fromarray((a * 255).astype(np.uint8))


def foglie(seme=5):
    """Chioma: foglie a strati, quelle sotto in ombra. Si ripete senza giunte."""
    r = random.Random(seme); n = PX * 2
    im = Image.new("RGB", (n, n), (72, 80, 66)); d = ImageDraw.Draw(im)
    for strato in range(5):
        for _ in range(1500):
            x, y, a = r.uniform(0, n), r.uniform(0, n), r.uniform(0, math.tau)
            lu, la = r.uniform(26, 44), r.uniform(9, 16)
            v = 95 + strato * 32 + r.uniform(-22, 22)
            c = (int(v * r.uniform(0.92, 1.08)), int(v), int(v * r.uniform(0.75, 1.0)))
            ca, sa = math.cos(a), math.sin(a)
            for dx in (-n, 0, n):
                for dy in (-n, 0, n):
                    if not (-50 < x + dx < n + 50 and -50 < y + dy < n + 50): continue
                    p = [(x + dx + ca * u * lu - sa * w * la, y + dy + sa * u * lu + ca * w * la)
                         for u, w in ((-.5, 0), (-.2, .45), (.15, .4), (.5, 0), (.15, -.4), (-.2, -.45))]
                    d.polygon(p, fill=c)
                    d.line([p[0], p[3]], fill=tuple(int(k * 0.8) for k in c), width=2)
    return neutra(im.resize((PX, PX), Image.LANCZOS), 1.0, 1.0, 0.72)


def stecche(n=14):
    """Persiana: stecche orizzontali inclinate, 1 m di altezza = n stecche (luce sopra, ombra sotto)."""
    y = (np.arange(PX) * n / PX) % 1.0
    v = np.interp(y, [0, 0.12, 0.7, 0.8, 0.93, 1.0], [0.75, 1.0, 0.82, 0.30, 0.22, 0.75])
    rnd = np.random.default_rng(3)
    v = v * (1 + 0.10 * (rnd.random(n)[(np.arange(PX) * n // PX)] - 0.5))
    a = np.repeat(v[:, None], PX, 1) * (1 + 0.05 * (rnd.random((PX, PX)) - 0.5))
    return Image.fromarray((np.clip(a, 0, 1) ** (1 / 1.4) * 255).astype(np.uint8)).convert("RGB")


# ------------------------------------------------------------------ auto (png trasparenti: sotto c'è la carrozzeria)
def _lavoro(w, h):
    im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im), lambda *v: [k * 2 for k in v]


def _fine(im, w, h):
    return im.resize((w, h), Image.LANCZOS)


def targa(d, S, x, y, testo, w=66, h=16):
    from PIL import ImageFont
    d.rectangle(S(x, y, x + w, y + h), fill=(240, 240, 236, 255), outline=(40, 40, 40, 255), width=2)
    d.rectangle(S(x, y, x + 7, y + h), fill=(20, 60, 160, 255)); d.rectangle(S(x + w - 7, y, x + w, y + h), fill=(20, 60, 160, 255))
    try: f = ImageFont.truetype("arialbd.ttf", 18)
    except OSError: f = ImageFont.load_default(size=22)
    d.text(S(x + w / 2, y + h / 2), testo, fill=(20, 20, 20, 255), font=f, anchor="mm")


def auto_muso():
    im, d, S = _lavoro(256, 112)
    for x in (10, 196):
        d.rounded_rectangle(S(x, 26, x + 50, 52), 18, fill=(60, 64, 68, 255))
        d.rounded_rectangle(S(x + 4, 29, x + 46, 49), 14, fill=(225, 232, 238, 255))
        d.ellipse(S(x + 15, 29, x + 35, 49), fill=(250, 252, 255, 255), outline=(120, 128, 134, 255), width=4)
    d.rounded_rectangle(S(72, 30, 184, 54), 12, fill=(22, 23, 25, 255))
    for y in (36, 42, 48): d.line(S(76, y, 180, y), fill=(95, 98, 102, 255), width=3)
    d.rounded_rectangle(S(30, 74, 226, 104), 16, fill=(26, 27, 29, 255))
    for x in (38, 200): d.ellipse(S(x, 80, x + 18, 98), fill=(215, 218, 210, 255), outline=(70, 70, 70, 255), width=3)
    targa(d, S, 95, 66, "MB 123 PC")
    return _fine(im, 256, 112)


def auto_coda():
    im, d, S = _lavoro(256, 112)
    for x in (8, 206):
        d.rounded_rectangle(S(x, 16, x + 42, 54), 14, fill=(150, 14, 16, 255))
        d.rectangle(S(x + 6, 28, x + 36, 35), fill=(235, 150, 40, 255)); d.rectangle(S(x + 6, 38, x + 36, 45), fill=(235, 235, 230, 255))
    d.line(S(56, 12, 200, 12), fill=(20, 20, 20, 255), width=4)
    d.rounded_rectangle(S(34, 78, 222, 106), 14, fill=(30, 31, 33, 255))
    d.rounded_rectangle(S(112, 24, 144, 32), 6, fill=(150, 152, 155, 255))
    targa(d, S, 95, 46, "MB 123 PC")
    return _fine(im, 256, 112)


def auto_fianco():
    """Fianco 4,1 x 0,75 m: porte, maniglie, passaruota, fascia paracolpi."""
    im, d, S = _lavoro(560, 104)
    for x in (280 - 184, 280 + 184): d.ellipse(S(x - 52, 36, x + 52, 140), fill=(14, 14, 15, 255))
    for x in (178, 286, 384): d.line(S(x, 2, x, 90), fill=(25, 25, 27, 255), width=4)
    d.line(S(178, 90, 384, 90), fill=(25, 25, 27, 255), width=4)
    for x in (190, 298): d.rounded_rectangle(S(x, 16, x + 24, 23), 6, fill=(45, 46, 48, 255))
    d.rectangle(S(150, 62, 410, 69), fill=(35, 36, 38, 255))
    for x in (2, 540): d.rounded_rectangle(S(x, 18, x + 18, 34), 6, fill=(205, 70, 40, 255) if x > 9 else (228, 232, 236, 255))
    return _fine(im, 560, 104)


def auto_vetro(lato=True):
    """Finestrini: riflesso del cielo in diagonale e montanti neri."""
    w, h = (300, 96) if lato else (200, 96)
    im = Image.new("RGB", (w, h)); p = im.load()
    for y in range(h):
        for x in range(w):
            k = 1 - y / h; r = 34 * (0.5 + 0.5 * math.sin((x + y * 1.4) / 34.0)) ** 4
            p[x, y] = (int(28 + 46 * k + r), int(36 + 58 * k + r), int(44 + 72 * k + r))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w - 1, h - 1), outline=(14, 14, 15), width=5)
    if lato:
        for x in (150,): d.rectangle((x - 6, 0, x + 6, h), fill=(14, 14, 15))
    return im


def auto_cerchio():
    im, d, S = _lavoro(128, 128)
    d.ellipse(S(1, 1, 127, 127), fill=(20, 20, 21, 255))
    d.ellipse(S(22, 22, 106, 106), fill=(168, 172, 176, 255), outline=(90, 92, 95, 255), width=4)
    for k in range(5):
        a = k * math.tau / 5 + 0.31
        d.polygon([v * 2 for q in (-0.34, 0, 0.34) for v in ((64 + math.cos(a + q) * 37, 64 + math.sin(a + q) * 37))]
                  + [128 + math.cos(a) * 24, 128 + math.sin(a) * 24], fill=(30, 31, 33, 255))
    d.ellipse(S(55, 55, 73, 73), fill=(120, 124, 128, 255), outline=(60, 62, 64, 255), width=3)
    return _fine(im, 128, 128)


def main():
    cart = sys.argv[1]
    tex, ins = os.path.join(cart, "texture"), os.path.join(cart, "insegne")
    for nome, (ph, *n) in FOTO.items():
        neutra(polyhaven(ph), *n).save(os.path.join(tex, nome + ".png"))
    foglie().save(os.path.join(tex, "foglie.png"))
    stecche().save(os.path.join(tex, "stecche.png"))
    for nome, im in {"auto_muso": auto_muso(), "auto_coda": auto_coda(), "auto_fianco": auto_fianco(),
                     "auto_vetro_lato": auto_vetro(True), "auto_vetro_fronte": auto_vetro(False),
                     "auto_cerchio": auto_cerchio()}.items():
        im.save(os.path.join(ins, nome + ".png"))
    print("fatte:", ", ".join(list(FOTO) + ["foglie", "stecche", "auto_*"]))


if __name__ == "__main__":
    main()
