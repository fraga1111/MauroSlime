# Disegna DA ZERO (niente foto copiate) le texture dei negozi di una mappa:
# insegne, serrande, serrande con graffiti, pannelli di pietra.
#   python tools/mappa_insegne.py ../mappe/largo_adua
# Scrive in <zona>/insegne/*.png. Le usa tools/blender_mappa.py (e poi il gioco).
import os, random, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

cart = os.path.join(sys.argv[1], "insegne")
os.makedirs(cart, exist_ok=True)
F = "C:/Windows/Fonts/"


def font(nome, size):
    try: return ImageFont.truetype(F + nome, size)
    except OSError: return ImageFont.load_default()


def testo_centro(d, box, s, f, col):
    x0, y0, x1, y1 = box
    l, t, r, b = d.textbbox((0, 0), s, font=f)
    d.text(((x0 + x1 - (r - l)) / 2 - l, (y0 + y1 - (b - t)) / 2 - t), s, font=f, fill=col)


def serranda(w=512, h=512, base=(150, 150, 148), scura=False, seme=0):
    rnd = random.Random(seme)
    if scura: base = (52, 54, 56)
    im = Image.new("RGB", (w, h), base)
    d = ImageDraw.Draw(im)
    for y in range(0, h, 9):                    # doghe orizzontali
        c = tuple(max(0, v - 28) for v in base)
        d.line([(0, y), (w, y)], fill=c, width=2)
        d.line([(0, y + 3), (w, y + 3)], fill=tuple(min(255, v + 15) for v in base), width=1)
    for _ in range(40):                          # sporco
        x, y = rnd.randrange(w), rnd.randrange(h)
        d.ellipse([x, y, x + rnd.randrange(5, 30), y + rnd.randrange(3, 12)],
                  fill=tuple(max(0, v - rnd.randrange(5, 25)) for v in base))
    return im


def graffiti(im, seme):
    """Scarabocchi colorati inventati: tag, contorni, stelle (stile murales di strada)."""
    rnd = random.Random(seme)
    d = ImageDraw.Draw(im)
    w, h = im.size
    colori = [(230, 60, 140), (60, 200, 90), (40, 120, 230), (250, 210, 40), (240, 90, 30),
              (20, 20, 20), (240, 240, 240), (160, 60, 200), (40, 200, 200)]
    for _ in range(rnd.randrange(3, 6)):        # macchie piene
        c = rnd.choice(colori)
        x, y = rnd.randrange(-50, w), rnd.randrange(h // 4, h)
        pts = [(x + rnd.randrange(-90, 90), y + rnd.randrange(-70, 70)) for _ in range(7)]
        d.polygon(pts, fill=c)
    tag = font(rnd.choice(["impact.ttf", "segoeprb.ttf", "comicbd.ttf", "BRUSHSCI.TTF"]), rnd.randrange(70, 130))
    for _ in range(rnd.randrange(2, 4)):        # scritte inventate
        s = "".join(rnd.choice("AEKOSRZXMWBQ") for _ in range(rnd.randrange(3, 6)))
        x, y = rnd.randrange(-20, w - 150), rnd.randrange(h // 5, h - 120)
        c = rnd.choice(colori)
        for dx in (-3, 3):
            d.text((x + dx, y + dx), s, font=tag, fill=(15, 15, 15))
        d.text((x, y), s, font=tag, fill=c)
    for _ in range(rnd.randrange(6, 14)):       # linee spray
        c = rnd.choice(colori)
        p = [(rnd.randrange(w), rnd.randrange(h // 3, h)) for _ in range(rnd.randrange(2, 5))]
        d.line(p, fill=c, width=rnd.randrange(4, 10), joint="curve")
    return im.filter(ImageFilter.GaussianBlur(0.8))


def pietra(w=512, h=512, seme=0):
    """Rivestimento a lastre di pietra grigio-beige del piano terra (foto 18-20)."""
    rnd = random.Random(seme)
    im = Image.new("RGB", (w, h), (168, 160, 146))
    d = ImageDraw.Draw(im)
    for y in range(0, h, 128):
        for x in range(0, w, 256):
            k = rnd.randrange(-14, 14); c = tuple(v + k for v in (168, 160, 146))
            d.rectangle([x + 2, y + 2, x + 254, y + 126], fill=c)
    for _ in range(300):
        x, y = rnd.randrange(w), rnd.randrange(h)
        d.point((x, y), fill=(130, 124, 112))
    return im


def mattoni(w=512, h=512):
    """Paramano color sabbia dei piani alti con fughe chiare."""
    im = Image.new("RGB", (w, h), (196, 170, 132))
    d = ImageDraw.Draw(im)
    rnd = random.Random(5)
    for r, y in enumerate(range(0, h, 16)):
        off = 0 if r % 2 else 32
        for x in range(-64, w, 64):
            k = rnd.randrange(-14, 14); c = tuple(v + k for v in (196, 170, 132))
            d.rectangle([x + off + 1, y + 1, x + off + 62, y + 14], fill=c)
        d.line([(0, y), (w, y)], fill=(225, 214, 194), width=1)
    return im


# --- insegne (testi dei locali veri, grafica nostra) ---
def insegna_piccolo():
    im = Image.new("RGB", (1024, 160), (245, 243, 238))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1023, 159], outline=(60, 60, 60), width=6)
    f = font("arialbd.ttf", 110)
    d.text((40, 18), "PICCOLO", font=f, fill=(200, 25, 30))
    d.text((620, 18), "BAR", font=f, fill=(200, 25, 30))
    return im


def cassonetto_bar():
    im = Image.new("RGB", (256, 256), (40, 40, 40))
    d = ImageDraw.Draw(im)
    d.rectangle([14, 14, 241, 241], fill=(250, 240, 215))
    testo_centro(d, (14, 30, 241, 110), "piccolo", font("segoeprb.ttf", 54), (200, 30, 30))
    testo_centro(d, (14, 110, 241, 230), "BAR", font("arialbd.ttf", 90), (30, 30, 30))
    return im


def insegna_josa():
    im = Image.new("RGB", (1024, 200), (18, 18, 18))
    d = ImageDraw.Draw(im)
    testo_centro(d, (0, 10, 1024, 140), "JOSA", font("arialbd.ttf", 120), (235, 110, 40))
    testo_centro(d, (0, 140, 1024, 195), "Drink & Laugh", font("ariali.ttf", 42), (230, 230, 230))
    return im


def segnale_p():
    im = Image.new("RGB", (256, 256), (25, 80, 180))
    d = ImageDraw.Draw(im)
    d.rectangle([8, 8, 247, 247], outline=(255, 255, 255), width=10)
    testo_centro(d, (0, 0, 256, 256), "P", font("arialbd.ttf", 200), (255, 255, 255))
    return im


uscite = {
    "serranda": serranda(seme=1),
    "serranda_scura": serranda(scura=True, seme=2),
    "pietra": pietra(),
    "mattoni": mattoni(),
    "insegna_piccolo_bar": insegna_piccolo(),
    "cassonetto_bar": cassonetto_bar(),
    "insegna_josa": insegna_josa(),
    "segnale_p": segnale_p(),
}
for k in range(4):
    uscite[f"graffiti{k}"] = graffiti(serranda(seme=10 + k), seme=20 + k)
for nome, im in uscite.items():
    im.save(os.path.join(cart, nome + ".png"))
print(len(uscite), "texture in", cart)
