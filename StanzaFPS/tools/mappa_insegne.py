# Disegna DA ZERO (niente foto copiate) le texture dei negozi di una mappa:
# insegne, serrande, serrande con graffiti, pannelli di pietra.
#   python tools/mappa_insegne.py ../mappe/largo_adua
# Scrive in <zona>/insegne/*.png. Le usa tools/blender_mappa.py (e poi il gioco).
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

cart = os.path.join(sys.argv[1], "insegne")
os.makedirs(cart, exist_ok=True)
F = "C:/Windows/Fonts/"


def font(nome, size):
    ripiego = "DejaVuSans-Bold.ttf" if "bd" in nome.lower() else "DejaVuSans.ttf"
    for percorso in (F + nome, nome, ripiego):
        try:
            return ImageFont.truetype(percorso, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def testo_centro(d, box, s, f, col):
    x0, y0, x1, y1 = box
    l, t, r, b = d.textbbox((0, 0), s, font=f)
    d.text(((x0 + x1 - (r - l)) / 2 - l, (y0 + y1 - (b - t)) / 2 - t), s, font=f, fill=col)


def serranda(w=512, h=512, base=(150, 150, 148), scura=False, seme=0):
    rnd = random.Random(seme)
    if scura: base = (52, 54, 56)
    im = Image.new("RGB", (w, h), base)
    d = ImageDraw.Draw(im)
    for y in range(0, h, 16):                   # doghe orizzontali
        c = tuple(max(0, v - 28) for v in base)
        d.line([(0, y), (w, y)], fill=c, width=2)
        d.line([(0, y + 3), (w, y + 3)], fill=tuple(min(255, v + 15) for v in base), width=1)
    for _ in range(95):                          # scalfitture minute sulle doghe
        x, y = rnd.randrange(0, w - 14), rnd.randrange(2, h - 2)
        d.line((x, y, x + rnd.randrange(2, 14), y), fill=tuple(v - 9 for v in base))
    return im


def _firma(d, rnd, x, y, larg, alt, colore, tratto):
    """Segni inventati a pennarello: lettere legate, occhielli e svolazzo finale."""
    glifi = (((0, .8), (.5, 0), (1, .82), (.15, .57), (.9, .5)),
             ((0, .08), (.85, .03), (.15, .83), (1, .72)),
             ((.05, .85), (.24, .12), (.96, .03), (.84, .39), (.21, .51), (1, .91)),
             ((0, .1), (.12, .82), (.56, .42), (.78, .86), (1, 0)),
             ((.94, .03), (.20, .14), (0, .45), (.86, .52), (.93, .77), (.08, .9)))
    for i in range(4):
        glifo = rnd.choice(glifi)
        dy = rnd.uniform(-.10, .10)
        punti = [(x + (i + u + .20 * (1 - v)) * larg / 4, y + (v + dy) * alt) for u, v in glifo]
        d.line(punti, fill=colore, width=tratto, joint="curve")
    d.line([(x, y + alt), (x + larg * .91, y + alt * .87),
            (x + larg * .75, y + alt * 1.13)], fill=colore, width=tratto)


def graffiti(im, seme):
    """Vernice sovrapposta alle doghe; la lamiera resta visibile nelle ombre."""
    rnd = random.Random(seme)
    vernice = im.copy()
    d = ImageDraw.Draw(vernice)
    w, h = im.size
    tavolozza = [(41, 37, 43), (119, 39, 50), (65, 90, 99), (119, 105, 129), (72, 115, 96)]
    if seme % 3:
        parola = rnd.choice(("ORA", "SUD", "EKO", "ONDA"))
        f = font("arialbd.ttf", rnd.randint(88, 129))
        d.text((w * .10, h * .47), parola, font=f, fill=rnd.choice(tavolozza[2:]),
               stroke_width=6, stroke_fill=tavolozza[0])
    for _ in range(13):
        _firma(d, rnd, rnd.uniform(-.08, .80) * w, rnd.uniform(.31, .91) * h,
               rnd.uniform(.20, .50) * w, rnd.uniform(.045, .17) * h, rnd.choice(tavolozza),
               rnd.choice((2, 3, 4)))
    return Image.blend(im, vernice.filter(ImageFilter.GaussianBlur(.45)), .84)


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
        for x in range(0, w, 64):
            k = rnd.randrange(-14, 14); c = tuple(v + k for v in (196, 170, 132))
            for xx in (x + off, x + off - w):
                d.rectangle([xx + 1, y + 1, xx + 62, y + 14], fill=c)
        d.line([(0, y), (w, y)], fill=(225, 214, 194), width=1)
    return im


# --- insegne (testi dei locali veri, grafica nostra) ---
def insegna_piccolo():
    im = Image.new("RGB", (1024, 160), (105, 25, 32))
    d = ImageDraw.Draw(im)
    d.rectangle([3, 3, 1020, 156], outline=(66, 45, 42), width=7)
    d.line((16, 18, 1008, 18), fill=(186, 77, 67), width=2)
    testo_centro(d, (20, 20, 650, 143), "PICCOLO", font("arialbd.ttf", 118), (250, 225, 203))
    testo_centro(d, (643, 16, 993, 146), "BAR", font("arialbd.ttf", 137), (255, 115, 94))
    return im


def cassonetto_bar():
    im = Image.new("RGB", (256, 256), (40, 40, 40))
    d = ImageDraw.Draw(im)
    d.rectangle([14, 14, 241, 241], fill=(250, 240, 215))
    testo_centro(d, (14, 30, 241, 110), "piccolo", font("segoeprb.ttf", 54), (200, 30, 30))
    testo_centro(d, (14, 110, 241, 230), "BAR", font("arialbd.ttf", 90), (30, 30, 30))
    return im


def insegna_josa():
    im = Image.new("RGB", (416, 198), (18, 16, 16))
    d = ImageDraw.Draw(im)
    testo_centro(d, (0, 16, 416, 136), "JOSA", font("arialbd.ttf", 115), (229, 114, 57))
    testo_centro(d, (0, 142, 416, 182), "Drink & Laugh", font("ariali.ttf", 34), (234, 209, 171))
    return im


def scritta_pergolato():
    """Fascia di legno del pergolato sul Molo San Nicola con la scritta bianca (dettagli/1 foto 1)."""
    im = Image.new("RGB", (2048, 128), (74, 52, 34))
    d = ImageDraw.Draw(im)
    rnd = random.Random(7)
    for x in range(0, 2048, 6):                       # venature del legno
        d.line((x, 0, x + rnd.randint(-3, 3), 128), fill=(66 + rnd.randint(0, 14), 46 + rnd.randint(0, 10), 30), width=2)
    for y in (0, 63, 127):
        d.line((0, y, 2048, y), fill=(48, 33, 22), width=3)
    f = font("arialbd.ttf", 50)
    testo_centro(d, (0, 4, 2048, 62), "SAN NICOLA PROTEGGICI", f, (246, 244, 238))
    testo_centro(d, (0, 64, 2048, 124), "DA LE RIZZ VACAND", f, (246, 244, 238))
    l, t, r, b = d.textbbox((0, 0), "SAN NICOLA PROTEGGICI", font=f)
    x0 = (2048 - (r - l)) / 2 - l
    d.text((x0, (66 - (b - t)) / 2 - t), "S", font=f, fill=(220, 40, 35))       # iniziali rosse
    return im.crop((512, 0, 1536, 128))               # 8:1, come la trave di testata (6,5 x 0,8 m)


def insegna_chiosco():
    """Insegna verde del chiosco sul molo (generica, dettagli/1 foto 4)."""
    im = Image.new("RGB", (640, 128), (28, 118, 52))
    d = ImageDraw.Draw(im)
    d.rectangle([4, 4, 635, 123], outline=(235, 200, 60), width=6)
    testo_centro(d, (10, 8, 630, 120), "CHIOSCO  BAR", font("arialbd.ttf", 78), (245, 205, 70))
    return im


def tavole_legno(seme=61):
    """Parete di tavole orizzontali marroni del chiosco sul molo (dettagli/1 foto 4): 1,5 x 1,5 m, si ripete."""
    rnd = random.Random(seme)
    w = h = 256
    im = Image.new("RGB", (w, h), (70, 46, 30))
    d = ImageDraw.Draw(im)
    for k in range(8):                                    # 8 tavole da ~19 cm
        y0 = k * 32
        b = (118 + rnd.randrange(-14, 15), 82 + rnd.randrange(-10, 11), 54 + rnd.randrange(-8, 9))
        d.rectangle((0, y0 + 2, w, y0 + 30), fill=b)
        for _ in range(9):                                # venature
            yy = y0 + rnd.randrange(5, 28); x0 = rnd.randrange(-40, w)
            c = tuple(max(0, v - rnd.randrange(12, 30)) for v in b)
            d.line((x0, yy, x0 + rnd.randrange(60, 200), yy + rnd.choice((-1, 0, 1))), fill=c, width=1)
        x = rnd.randrange(40, 200)                        # giunta tra due tavole + chiodi
        d.line((x, y0 + 2, x, y0 + 30), fill=(60, 40, 26), width=2)
        for xx in (x - 6, x + 6):
            d.ellipse((xx - 2, y0 + 14, xx + 2, y0 + 18), fill=(55, 52, 50))
        d.line((0, y0 + 2, w, y0 + 2), fill=(150, 112, 78), width=1)   # spigolo chiaro in alto
    return im.filter(ImageFilter.SMOOTH)


def porta_chiringuito():
    """Ingresso del chiosco: vano scuro con lo stipite rosso, tenda a strisce e locandine generiche."""
    im = Image.new("RGB", (256, 512), (34, 30, 28))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 255, 511), outline=(150, 28, 22), width=22)          # stipite rosso
    for x in range(30, 226, 18):                                             # tenda a strisce
        d.rectangle((x, 26, x + 8, 300), fill=(78, 70, 60))
    d.rectangle((38, 330, 120, 450), fill=(220, 205, 170))                  # locandine
    d.rectangle((44, 340, 114, 370), fill=(40, 120, 160))
    d.rectangle((140, 320, 220, 430), fill=(235, 190, 60))
    d.rectangle((150, 380, 210, 420), fill=(170, 40, 40))
    d.rectangle((22, 480, 233, 489), fill=(95, 60, 40))                      # soglia di legno
    return im


def insegna_molo():
    """Insegna verde dipinta a mano sopra la trave del chiosco (generica, dettagli/1 foto 4)."""
    im = Image.new("RGB", (640, 128), (34, 112, 50))
    d = ImageDraw.Draw(im)
    d.rectangle((3, 3, 636, 124), outline=(22, 70, 32), width=6)
    d.rectangle((12, 12, 627, 115), outline=(210, 190, 70), width=3)
    testo_centro(d, (16, 10, 624, 118), "BAR  DEL  MOLO", font("segoeprb.ttf", 58), (240, 212, 72))
    return im


def murale_pesce():
    """Muro giallo con un grande pesce nero stilizzato (generico, dettagli/3 foto 2)."""
    im = Image.new("RGB", (1024, 512), (226, 196, 92))
    d = ImageDraw.Draw(im)
    d.ellipse([170, 130, 760, 390], fill=(18, 18, 18))                     # corpo
    d.polygon([(720, 260), (930, 120), (900, 260), (930, 400)], fill=(18, 18, 18))   # coda
    d.ellipse([260, 200, 330, 270], fill=(226, 196, 92))                   # occhio
    d.ellipse([282, 222, 310, 250], fill=(18, 18, 18))
    for x in (430, 520, 610):                                              # squame chiare
        d.arc([x - 60, 170, x + 40, 350], 300, 60, fill=(226, 196, 92), width=10)
    return im


def segnale_p():
    im = Image.new("RGB", (256, 256), (25, 80, 180))
    d = ImageDraw.Draw(im)
    d.rectangle([8, 8, 247, 247], outline=(255, 255, 255), width=10)
    testo_centro(d, (0, 0, 256, 256), "P", font("arialbd.ttf", 200), (255, 255, 255))
    return im


def bugnato():
    """Modulo di 3,20 m: quattro corsi sfalsati, blocchi a cavallo del bordo ripetuti interi."""
    w, h = 512, 320
    im = Image.new("RGB", (w, h), (142, 127, 103))
    d = ImageDraw.Draw(im)
    rnd = random.Random(21)
    for r in range(4):
        y = r * 80
        for j in range(2):
            x = 256 * j + 128 * (r % 2)
            tono = rnd.randrange(-5, 6)
            col = tuple(v + tono for v in (205, 187, 155))
            for xx in (x, x - w):
                d.rectangle((xx + 2, y + 4, xx + 254, y + 76), fill=col)
                d.line((xx + 3, y + 4, xx + 254, y + 4), fill=(222, 204, 174), width=3)
                d.line((xx + 2, y + 77, xx + 254, y + 77), fill=(161, 144, 117), width=2)
    for _ in range(7000):
        x, y = rnd.randrange(w), rnd.randrange(h)
        k = rnd.randrange(-5, 5)
        d.point((x, y), fill=tuple(v + k for v in im.getpixel((x, y))))
    return im


def finestra_liberty():
    im = Image.new("RGB", (256, 320), (125, 105, 79))
    d = ImageDraw.Draw(im)
    d.rectangle((5, 7, 250, 316), fill=(63, 51, 44))
    for x in (10, 194):
        d.rectangle((x, 12, x + 51, 307), fill=(75, 56, 49), outline=(110, 85, 67), width=3)
        for y in range(20, 300, 8):
            d.line((x + 7, y, x + 45, y), fill=(110, 84, 66), width=2)
            d.line((x + 7, y + 3, x + 45, y + 3), fill=(56, 42, 37), width=2)
        d.rectangle((x + 4, 153, x + 47, 161), fill=(86, 68, 53))
    d.rectangle((67, 12, 189, 308), fill=(55, 60, 60), outline=(103, 80, 62), width=5)
    d.polygon([(72, 17), (183, 17), (183, 86), (72, 167)], fill=(86, 87, 81))
    for x in (75, 171):
        d.rectangle((x, 24, x + 9, 297), fill=(139, 131, 117))
    d.rectangle((125, 14, 130, 305), fill=(106, 87, 68))
    d.rectangle((69, 91, 186, 97), fill=(104, 85, 66))
    return im


def cantonale():
    # Corsi continui sul raccordo: stessa quota delle fughe, nessun giunto verticale
    # artificiale alla fine di ciascuna delle nove corde.
    im = Image.new("RGB", (96, 320), (203, 185, 153))
    d = ImageDraw.Draw(im)
    for y in range(0, 320, 80):
        d.rectangle((0, y, 95, y + 2), fill=(151, 134, 109))
        d.line((0, y + 5, 95, y + 5), fill=(223, 205, 173), width=2)
        d.line((0, y + 78, 95, y + 78), fill=(178, 159, 130), width=2)
    return im


def pilastro(seme):
    w, h = 144, 640
    im = Image.new("RGB", (w, h), (179, 166, 147))
    d = ImageDraw.Draw(im)
    rnd = random.Random(seme)
    for y in range(0, h, 80):
        v = rnd.randrange(-5, 6)
        d.rectangle((1, y + 1, w - 2, y + 78), fill=(182 + v, 169 + v, 149 + v))
        d.line((0, y, w, y), fill=(146, 135, 117))
    for _ in range(15):
        _firma(d, rnd, rnd.randrange(-12, 60), rnd.randrange(210, 585),
               rnd.randrange(52, 113), rnd.randrange(12, 38),
               rnd.choice(((88, 69, 77), (124, 53, 62), (67, 73, 67), (78, 103, 97))), 2)
    return im


def portafinestra_bar():
    im = Image.new("RGB", (192, 320), (43, 41, 38))
    d = ImageDraw.Draw(im)
    for x in (9, 99):
        d.rectangle((x, 12, x + 83, 308), fill=(72, 74, 72), outline=(96, 86, 72), width=3)
        d.polygon([(x + 4, 25), (x + 79, 25), (x + 79, 154), (x + 4, 203)], fill=(83, 86, 85))
        d.rectangle((x + 5, 16, x + 17, 300), fill=(103, 100, 89))
    d.rectangle((7, 7, 185, 80), fill=(71, 61, 52))
    for y in range(11, 78, 7):
        d.line((8, y, 183, y), fill=(52, 48, 42), width=2)
    return im


def portone():
    # Riflesso disegnato in tinte scure: cielo, sagome della strada e atrio in ombra.
    im = Image.new("RGB", (288, 480), (48, 53, 51))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 57), (111, 93), (166, 64), (288, 111), (288, 232), (0, 188)], fill=(85, 102, 105))
    d.polygon([(0, 169), (87, 146), (134, 166), (192, 135), (288, 165),
               (288, 248), (0, 209)], fill=(70, 73, 65))
    d.polygon([(14, 413), (206, 290), (288, 277), (288, 321), (43, 450)], fill=(76, 78, 73))
    d.rectangle((242, 77, 250, 322), fill=(99, 89, 73))
    return im


def targa_ristorante():
    im = Image.new("RGB", (576, 100), (64, 53, 44))
    d = ImageDraw.Draw(im)
    d.rectangle((6, 7, 569, 92), outline=(174, 146, 98), width=2)
    testo_centro(d, (12, 11, 564, 89), "RISTORANTE", font("georgia.ttf", 62), (231, 209, 161))
    return im


def sportello():
    im = Image.new("RGB", (128, 190), (154, 150, 136))
    d = ImageDraw.Draw(im)
    d.rectangle((7, 6, 120, 182), outline=(82, 83, 76), width=3)
    for y in range(22, 61, 7):
        d.line((24, y, 101, y), fill=(97, 98, 88), width=3)
    d.ellipse((96, 92, 103, 101), fill=(64, 62, 56))
    d.rectangle((20, 116, 49, 128), fill=(202, 196, 174))
    return im


def griglia():
    im = Image.new("RGB", (192, 140), (191, 181, 158))
    d = ImageDraw.Draw(im)
    for r in range(51, 3, -4):
        d.ellipse((76 - r, 70 - r, 76 + r, 70 + r), outline=(98, 95, 84), width=2)
    for a in range(0, 360, 45):
        t = math.radians(a)
        d.line((76, 70, 76 + 51 * math.cos(t), 70 + 51 * math.sin(t)), fill=(117, 114, 104), width=2)
    return im


def testata():
    im = Image.new("RGB", (96, 248), (234, 213, 179))
    d = ImageDraw.Draw(im)
    for i, lettera in enumerate("BAR"):
        testo_centro(d, (4, 7 + 77 * i, 92, 83 + 77 * i), lettera,
                     font("arialbd.ttf", 76), (110, 40, 37))
    return im


def scritta_petruzzelli():
    """Fascia del coronamento del Petruzzelli: scritta in rilievo chiara su fondo crema (nome del monumento)."""
    im = Image.new("RGB", (1024, 104), (214, 206, 188))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 1023, 103], outline=(170, 160, 140), width=6)
    f = font("timesbd.ttf", 70)
    testo_centro(d, (0, 4, 1024, 100), "TEATRO  PETRUZZELLI", f, (120, 110, 95))
    testo_centro(d, (2, 2, 1022, 98), "TEATRO  PETRUZZELLI", f, (246, 240, 226))
    return im


def tegole_rombi():
    """Tetto della torre scenica del Petruzzelli: tegole smaltate a rombi rossi, bruni e crema (va in texture/)."""
    im = Image.new("RGB", (512, 512), (150, 60, 40))
    d = ImageDraw.Draw(im)
    passo = 64
    for i in range(-1, 9):
        for j in range(-1, 9):
            cx, cy = i * passo + (passo // 2 if j % 2 else 0), j * passo // 2 * 2 // 2 + j * 0 + j * passo // 2
            for k, col in enumerate(((120, 40, 28), (215, 190, 150), (165, 70, 45), (95, 35, 25))):
                r = passo // 2 - k * 7
                d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=col)
    for y in range(0, 512, 8):                      # file di tegole
        d.line([(0, y), (512, y)], fill=(80, 35, 25), width=1)
    return im


def scritta_fregio(testo, fondo=(214, 206, 188), lettere=(70, 64, 56)):
    """Scritta incisa sul fregio sopra un portale (nomi di edifici pubblici)."""
    im = Image.new("RGB", (1024, 96), fondo)
    d = ImageDraw.Draw(im)
    f = font("timesbd.ttf", 62)
    testo_centro(d, (0, 2, 1024, 96), testo, f, tuple(min(255, c + 30) for c in fondo))
    testo_centro(d, (0, 0, 1024, 92), testo, f, lettere)
    return im


def orologio():
    """Quadrante bianco con numeri romani a tacche e lancette nere (torretta della Camera di Commercio)."""
    im = Image.new("RGB", (256, 256), (225, 215, 190))
    d = ImageDraw.Draw(im)
    d.ellipse([18, 18, 238, 238], fill=(60, 55, 50)); d.ellipse([26, 26, 230, 230], fill=(246, 244, 236))
    for k in range(12):
        a = k * math.tau / 12
        r0, r1 = (88, 100) if k % 3 else (80, 100)
        d.line([(128 + r0 * math.sin(a), 128 - r0 * math.cos(a)), (128 + r1 * math.sin(a), 128 - r1 * math.cos(a))],
               fill=(30, 30, 30), width=6 if k % 3 == 0 else 3)
    d.line([(128, 128), (128 + 45 * math.sin(5.2), 128 - 45 * math.cos(5.2))], fill=(20, 20, 20), width=7)
    d.line([(128, 128), (128 + 75 * math.sin(2.1), 128 - 75 * math.cos(2.1))], fill=(20, 20, 20), width=4)
    d.ellipse([120, 120, 136, 136], fill=(20, 20, 20))
    return im


def ringhiera_bacchette(w=256, h=112, n=13, fianco=False):
    """Ringhiera di ferro dei balconi DISEGNATA (palazzi.py, un rettangolo al posto di 9 pezzi 3D): bacchette,
    traverso in basso e in alto, trasparente in mezzo (canale alfa). Il pannello è largo 1,9 m (fianco: 0,85 m)
    e alto 0,82 m; il corrimano resta in 3D sopra."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); col = (74, 78, 78, 255)
    d.rectangle([0, h - 12, w, h - 5], fill=col)                     # traverso basso
    d.rectangle([0, 0, w, 6], fill=col)                              # traverso alto (sotto il corrimano)
    for k in range(n):                                               # bacchette
        x = round(k * (w - 7) / (n - 1))
        d.rectangle([x, 0, x + 6, h], fill=col)
    if not fianco:                                                   # due ricciolini sopra il traverso basso
        for k in range(1, n - 1, 3):
            x = round((k + 0.5) * (w - 7) / (n - 1)) + 3
            d.ellipse([x - 8, h - 30, x + 8, h - 14], outline=col, width=3)
    return im


# ---------------------------------------------------------------- CATALOGO STILI (palazzi.py, 27/11/2026)
# Finestre e fasce DISEGNATE: un rettangolo (2 triangoli) al posto delle scatole scure, con vetri, riflessi, tende.
def _vetro(im, box, seme):
    """Vetro con il riflesso del cielo: chiaro in alto, scuro in basso, una lama di luce in diagonale."""
    x0, y0, x1, y1 = box; rnd = random.Random(seme)
    w, h = x1 - x0 + 1, y1 - y0 + 1
    v = Image.new("RGB", (w, h)); d = ImageDraw.Draw(v)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line((0, y, w, y), fill=(int(150 - 95 * t), int(166 - 100 * t), int(178 - 100 * t)))
    k = rnd.randrange(0, max(1, w))
    d.polygon([(k, 0), (k + 12, 0), (k - 34, h), (k - 46, h)], fill=(128, 140, 150))
    im.paste(v, (x0, y0))


def finestra(telaio=(232, 228, 216), tenda=False, seme=0, w=128, h=236):
    """Finestra a due ante con sopraluce (1,25 x 2,30 m): telaio chiaro o di legno scuro, vetri col riflesso,
    a volte le tende dietro."""
    im = Image.new("RGB", (w, h), telaio); d = ImageDraw.Draw(im)
    sop = int(h * 0.24)                                           # sopraluce in alto
    m = 7
    _vetro(im, (m, m, w - m, sop - 3), seme)
    for i, (a, b) in enumerate(((m, w // 2 - 3), (w // 2 + 3, w - m))):
        _vetro(im, (a, sop + 3, b, h - m), seme + i + 1)
        if tenda:                                                 # tenda di tulle con le pieghe
            for x in range(a, b + 1):
                v = 205 + int(12 * math.sin(x * 0.7))
                d.line((x, sop + 3, x, h - m - 18), fill=(v, v - 6, v - 18))
        d.line((a + 2, sop + (h - sop) // 2, b - 2, sop + (h - sop) // 2), fill=telaio, width=3)   # traverso
    d.rectangle((0, h - 4, w, h), fill=tuple(int(v * 0.7) for v in telaio))
    return im


def finestra_arco(seme=0, w=128, h=256):
    """Finestra ad arco dell'ultimo piano (Liberty): fuori dall'arco è trasparente (il muro si vede)."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = w // 2
    tel = (226, 220, 204, 255)
    d.pieslice((0, 0, w - 1, 2 * r), 180, 360, fill=tel); d.rectangle((0, r, w - 1, h - 1), fill=tel)
    vetro = Image.new("RGB", (w, h)); _vetro(vetro, (0, 0, w - 1, h - 1), seme)
    mask = Image.new("L", (w, h), 0); dm = ImageDraw.Draw(mask)
    dm.pieslice((8, 8, w - 9, 2 * r - 8), 180, 360, fill=255); dm.rectangle((8, r, w - 9, h - 9), fill=255)
    im.paste(vetro, (0, 0), mask)
    d.line((r, 8, r, h - 9), fill=tel, width=5); d.line((8, r, w - 9, r), fill=tel, width=4)
    for k in range(-3, 4):                                         # raggiera nella lunetta
        a = math.pi * (k + 3) / 6
        d.line((r, r, r - math.cos(a) * (r - 8), r - math.sin(a) * (r - 8)), fill=tel, width=2)
    d.arc((0, 0, w - 1, 2 * r), 180, 360, fill=(190, 182, 164, 255), width=6)   # cornice ad arco
    return im


def finestra_moderna_tex(seme=0, w=160, h=160):
    """Finestra del dopoguerra (1,6 x 1,6 m): alluminio, due ante scorrevoli, vetri larghi."""
    im = Image.new("RGB", (w, h), (176, 178, 176)); d = ImageDraw.Draw(im)
    _vetro(im, (6, 6, w // 2 - 2, h - 6), seme); _vetro(im, (w // 2 + 2, 6, w - 6, h - 6), seme + 5)
    d.rectangle((w // 2 - 3, 0, w // 2 + 3, h), fill=(150, 152, 150))
    return im


def timpano(w=192, h=56):
    """Frontone triangolare sopra le finestre del piano nobile (trasparente fuori dal triangolo)."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(0, h - 1), (w // 2, 0), (w - 1, h - 1)], fill=(206, 198, 180, 255))
    d.polygon([(14, h - 9), (w // 2, 9), (w - 15, h - 9)], fill=(186, 177, 158, 255))
    d.line((0, h - 3, w, h - 3), fill=(150, 142, 126, 255), width=4)
    return im


def fregio_mensole(w=256, h=64):
    """Fascia sotto il cornicione con le mensole (modiglioni), 1,6 x 0,4 m, si ripete."""
    im = Image.new("RGB", (w, h), (196, 187, 168)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 8), fill=(214, 206, 188)); d.line((0, 9, w, 9), fill=(150, 142, 126), width=2)
    for x in range(16, w, 64):
        d.rectangle((x, 12, x + 22, h - 6), fill=(214, 206, 190))
        d.rectangle((x + 22, 14, x + 27, h - 6), fill=(140, 132, 116))       # ombra della mensola
        d.ellipse((x + 4, h - 22, x + 18, h - 8), outline=(160, 152, 134), width=2)
    d.line((0, h - 3, w, h - 3), fill=(150, 142, 126), width=3)
    return im


def fregio_liberty(w=256, h=80):
    """Fascia decorata Liberty sotto il cornicione (0,5 m): girali e fiori stilizzati su fondo chiaro."""
    im = Image.new("RGB", (w, h), (222, 210, 182)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 6), fill=(170, 150, 112)); d.rectangle((0, h - 7, w, h), fill=(170, 150, 112))
    for x in range(0, w, 64):
        d.arc((x - 8, 14, x + 40, 62), 200, 340, fill=(116, 132, 92), width=4)
        d.arc((x + 24, 18, x + 72, 66), 20, 160, fill=(116, 132, 92), width=4)
        d.ellipse((x + 26, 30, x + 38, 42), fill=(176, 96, 70))
        for a in range(5):
            ang = a * 2 * math.pi / 5
            d.ellipse((x + 32 + math.cos(ang) * 9 - 4, 36 + math.sin(ang) * 9 - 4,
                       x + 32 + math.cos(ang) * 9 + 4, 36 + math.sin(ang) * 9 + 4), fill=(196, 140, 84))
    return im


def rivestimento_marmo(w=256, h=256, seme=7):
    """Lastre di travertino del piano terra dei palazzi moderni (1 x 0,5 m), si ripete ogni 2 m."""
    im = Image.new("RGB", (w, h), (214, 204, 184)); d = ImageDraw.Draw(im); rnd = random.Random(seme)
    for r in range(4):
        for c in range(2):
            v = rnd.randrange(-10, 8)
            x0, y0 = c * 128 + (64 if r % 2 else 0), r * 64
            for xx in (x0, x0 - w):
                d.rectangle((xx + 1, y0 + 1, xx + 126, y0 + 62), fill=(214 + v, 204 + v, 182 + v))
                for _ in range(5):                                # venature orizzontali
                    y = y0 + rnd.randrange(6, 58)
                    d.line((xx + 2, y, xx + 124, y + rnd.randrange(-2, 3)), fill=(196 + v, 184 + v, 160 + v))
    return im


def clinker(w=256, h=64, seme=9):
    """Fascia di mattoncini (clinker) tra le finestre dei palazzi anni '70, 2 x 0,5 m, si ripete."""
    im = Image.new("RGB", (w, h), (120, 104, 92)); d = ImageDraw.Draw(im); rnd = random.Random(seme)
    for r in range(4):
        y = r * 16
        for x in range(-16 if r % 2 else 0, w, 32):
            v = rnd.randrange(-14, 12)
            d.rectangle((x + 1, y + 1, x + 30, y + 14), fill=(150 + v, 72 + v // 2, 50 + v // 2))
    return im



def scritta_kursaal():
    """Fascia del Kursaal Santalucia (dettagli/5 foto 6): lettere liberty verde-grigio scuro sullo stucco crema
    (nome del monumento, si può scrivere)."""
    im = Image.new("RGB", (1024, 112), (222, 214, 196))
    d = ImageDraw.Draw(im)
    rnd = random.Random(55)
    for _ in range(900):                            # stucco un po' sporco
        x, y = rnd.randrange(1024), rnd.randrange(112)
        d.point((x, y), fill=(205, 197, 178))
    f = font("BRITANIC.TTF", 82)
    testo_centro(d, (0, 10, 1024, 106), "KURSAAL SANTALUCIA", f, (176, 170, 152))
    testo_centro(d, (0, 6, 1022, 102), "KURSAAL SANTALUCIA", f, (58, 78, 70))
    return im


def spina_pesce():
    """Passeggiata del lungomare (dettagli/5 foto 4): mattoncini di pietra chiara posati a spina di pesce
    (va in texture/, 512 px = 2 m: mattoncino 20 x 10 cm)."""
    im = Image.new("RGB", (512, 512), (172, 160, 140))
    d = ImageDraw.Draw(im)
    rnd = random.Random(31)
    u = 25.6                                         # 10 cm; 512 px = 20 u: la texture si ripete senza giunte
    for k in range(-8, 9):                           # scalette di mattoni a L, una ogni 4 u
        for n in range(-24, 24):
            ox, oy = n * u + k * 4 * u, n * u
            for (x0, y0, w, h) in ((ox, oy, 2 * u, u), (ox, oy + u, u, 2 * u)):
                if x0 > 512 or y0 > 512 or x0 + w < 0 or y0 + h < 0: continue
                v = rnd.randint(-14, 10)
                d.rectangle([x0 + 1.5, y0 + 1.5, x0 + w - 1.5, y0 + h - 1.5], fill=(205 + v, 192 + v, 168 + v))
    return im.filter(ImageFilter.SMOOTH)


def balaustra(w=256, h=128, n=5):
    """Balaustra di stucco dei balconi dell'Ottocento (dettagli/5 foto 2 3 6): colonnine a vaso tra zoccolo e
    corrimano. Alfa a taglio: tra le colonnine si vede attraverso."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    chiaro, ombra = (232, 224, 206, 255), (178, 168, 148, 255)
    d.rectangle([0, 0, w, 16], fill=chiaro); d.line([(0, 16), (w, 16)], fill=ombra, width=3)
    d.rectangle([0, h - 18, w, h], fill=chiaro); d.line([(0, h - 18), (w, h - 18)], fill=ombra, width=2)
    passo = w / n
    for k in range(n):
        cx = passo * (k + 0.5)
        for y in range(16, h - 18):
            t = (y - 16) / (h - 34)
            r = 7 + 9 * math.sin(math.pi * min(1, t * 1.25)) ** 2 if t > 0.12 else 6
            if t > 0.85: r = 8
            d.line([(cx - r, y), (cx + r, y)], fill=chiaro)
            d.point((cx + r - 1, y), fill=ombra); d.point((cx + r, y), fill=ombra)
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
    "bugnato_liberty": bugnato(),
    "cantonale_liberty": cantonale(),
    "finestra_liberty": finestra_liberty(),
    "serranda_ristorante": serranda(base=(92, 82, 72), seme=21),
    "targa_ristorante": targa_ristorante(),
    "portone_vetri": portone(),
    "portafinestra_bar": portafinestra_bar(),
    "sportello_contatore": sportello(),
    "griglia_clima": griglia(),
    "testata_bar": testata(),
    "scritta_pergolato": scritta_pergolato(),
    "insegna_chiosco": insegna_chiosco(),
    "murale_pesce": murale_pesce(),
    "tavole_legno": tavole_legno(),
    "porta_chiringuito": porta_chiringuito(),
    "insegna_molo": insegna_molo(),
    "scritta_petruzzelli": scritta_petruzzelli(),
    "scritta_banca_italia": scritta_fregio("BANCA  D'ITALIA"),
    "scritta_camera_commercio": scritta_fregio("CAMERA  DI  COMMERCIO", fondo=(222, 212, 186)),
    "orologio": orologio(),
    "ringhiera_bacchette": ringhiera_bacchette(),
    "ringhiera_fianco": ringhiera_bacchette(w=128, n=6, fianco=True),
    "scritta_kursaal": scritta_kursaal(),            # dettagli/5
    "balaustra": balaustra(),
}
for k in range(3):
    uscite[f"pilastro_tag{k}"] = pilastro(41 + k)
    uscite[f"liberty_saracinesca{k}"] = graffiti(serranda(base=(182, 170, 147), seme=k), 48 + k)
for k in range(4):
    uscite[f"graffiti{k}"] = graffiti(serranda(seme=10 + k), seme=20 + k)
# catalogo stili (palazzi.py): due varianti per tipo, così le finestre vicine non sono identiche
for k in range(2):
    uscite[f"fin_chiara{k}"] = finestra(seme=70 + k)
    uscite[f"fin_legno{k}"] = finestra(telaio=(92, 64, 44), seme=72 + k)
    uscite[f"fin_tenda{k}"] = finestra(tenda=True, seme=74 + k)
    uscite[f"fin_arco{k}"] = finestra_arco(seme=76 + k)
    uscite[f"fin_moderna{k}"] = finestra_moderna_tex(seme=78 + k)
uscite["timpano"] = timpano()
uscite["fregio_mensole"] = fregio_mensole()
uscite["fregio_liberty"] = fregio_liberty()
uscite["rivestimento_marmo"] = rivestimento_marmo()
uscite["clinker"] = clinker()
for nome, im in uscite.items():
    im.save(os.path.join(cart, nome + ".png"))
tex = os.path.join(sys.argv[1], "texture")          # texture che si ripetono (tetti): vanno con le altre
os.makedirs(tex, exist_ok=True)
tegole_rombi().save(os.path.join(tex, "tegole_rombi.png"))
spina_pesce().save(os.path.join(tex, "spina_pesce.png"))
print(len(uscite), "texture in", cart, "+ tegole_rombi in", tex)
