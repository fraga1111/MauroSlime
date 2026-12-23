"""RILIEVO (normal map) delle texture della mappa di Bari -> StanzaFPS/mappe/rilievo/<texture>.webp (512 px).
Lo applica in partita world/mappa_reale.gd (tabella RILIEVO), senza rifare la mappa in Blender.

- Le texture che vengono da Poly Haven (CC0) usano il LORO rilievo vero: combacia al pixel. Si scarica da solo.
- Le altre (tufo, chianche, marciapiede...) lo ricavano dalla loro immagine: le FUGHE (linee sottili diverse
  dalla pietra intorno, chiare o scure) vanno in dentro, la grana resta leggera.

Uso (cartella StanzaFPS):  python tools/mappa_rilievo.py      (Python + Pillow + numpy)
Nuova texture: una riga in POLYHAVEN o in DA_IMMAGINE, poi una riga in RILIEVO di world/mappa_reale.gd.
"""
import io
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

QUI = Path(__file__).resolve().parent.parent
TEX = QUI.parent / "mappe" / "largo_adua" / "texture"
OUT = QUI / "mappe" / "rilievo"
PX = 512
URL = "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{0}/{0}_nor_gl_1k.jpg"

# texture del gioco -> nome su Poly Haven
POLYHAVEN = {
    "pietra_blocchi": "white_sandstone_blocks_02",
    "intonaco_liscio": "painted_plaster_wall",
    "intonaco_pannelli": "plastered_wall_02",
    "intonaco_vecchio": "concrete_wall_003",
    "asfalto": "asphalt_02",             # la grana è casuale: va bene anche se l'immagine è un'altra
}
# texture -> (profondità delle fughe, forza della grana)
DA_IMMAGINE = {
    "tufo": (5.0, 1.6), "intonaco": (5.0, 1.6), "chianche": (6.0, 1.2), "marciapiede": (6.0, 1.0),
    "basolato": (9.0, 2.0), "basolato_chiaro": (9.0, 2.0), "spina_pesce": (5.0, 0.6),
}
# il basolato chiaro è quello scuro schiarito: il rilievo si legge meglio dall'originale
FONTE = {"basolato_chiaro": "basolato", "intonaco": "tufo"}


def sfoca(a, s):
    """Sfocatura gaussiana che si ripete ai bordi (la texture resta senza giunte)."""
    f = np.fft.fftfreq(a.shape[0])[:, None] ** 2 + np.fft.fftfreq(a.shape[1])[None, :] ** 2
    return np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * s) ** 2 * f)).real


def da_immagine(nome, fughe, grana):
    im = Image.open(TEX / (FONTE.get(nome, nome) + ".png")).convert("L").resize((PX, PX), Image.LANCZOS)
    a = np.asarray(im, float) / 255.0
    d = sfoca(a, 1.0) - sfoca(a, 9.0)                       # quanto il punto è diverso dalla pietra intorno
    lim = 1.2 * d.std()
    solco = np.clip((np.abs(d) - lim) / (2.0 * lim), 0, 1)  # 1 = fuga (o buco)
    h = -fughe * sfoca(solco, 0.8) + grana * (sfoca(a, 0.7) - sfoca(a, 4.0)) / (a.std() + 1e-6) * 0.5
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    n = np.dstack([-dx, dy, np.full_like(h, 2.0)])          # formato OpenGL (verde = su), come vuole Godot
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return Image.fromarray(((n * 0.5 + 0.5) * 255).round().astype(np.uint8))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pronte = {}
    for nome, ph in POLYHAVEN.items():
        r = urllib.request.Request(URL.format(ph), headers={"User-Agent": "Mozilla/5.0"})
        dati = urllib.request.urlopen(r, timeout=60).read()
        pronte[nome] = Image.open(io.BytesIO(dati)).convert("RGB").resize((PX, PX), Image.LANCZOS)
    for nome, (f, g) in DA_IMMAGINE.items():
        pronte[nome] = da_immagine(nome, f, g)
    for nome, im in pronte.items():
        im.save(OUT / (nome + ".webp"), quality=92)
        imp = OUT / (nome + ".webp.import")
        if not imp.exists():                                # Godot completa il resto da solo
            imp.write_text('[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\n'
                           'compress/mode=2\ncompress/normal_map=1\nmipmaps/generate=true\ndetect_3d/compress_to=0\n',
                           encoding="utf8")
        print(nome, (OUT / (nome + ".webp")).stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
