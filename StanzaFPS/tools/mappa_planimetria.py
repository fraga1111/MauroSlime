# PLANIMETRIA della mappa reale (vista dall'alto, nord in su), per chiedere modifiche indicando il posto:
#   - griglia a CASELLE da 20 m (colonne A, B, C... da ovest a est; righe 1, 2, 3... da nord a sud),
#     con i metri ai bordi (x = est, y = nord, gli stessi di tools/mappa/ e di mappa_cerca.py)
#   - strade col nome, marciapiedi, piazze, verde, lungomare (passeggiata, ciclabile), mare
#   - PALAZZI NUMERATI (P1, P2...) con l'altezza; quelli rifatti dalle foto (speciali/) in arancio col nome
#   - locali di OSM, area giocabile (rosso tratteggiato), punti del gioco (tu, nemici, macchinina, aeroplanino)
#   python tools/mappa_planimetria.py [--zona=largo_adua] [--px=7]   (pixel per metro)
# Scrive mappe/<zona>/planimetria.png e planimetria_palazzi.txt (numero -> centro, altezza, strada).
# I numeri dei palazzi restano uguali finché non cambia mappa.json.
import json, math, os, re, sys
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mappa import geo2d

args = dict(a.lstrip("-").split("=", 1) for a in sys.argv[1:] if "=" in a)
zona = args.get("zona", "largo_adua")
PX = float(args.get("px", 7))
Z, D, CART = geo2d.carica(zona)
asse, riva, dv, mn, ang = geo2d.costa(Z, D)
c_bordo, bordo = geo2d.bordo(Z, D)
T0, T1 = geo2d.tratto(Z, D)

CELLA = 20
M = 30                                                   # margine intorno all'area giocabile (m)
x0 = math.floor((min(p[0] for p in bordo) - M) / CELLA) * CELLA
x1 = math.ceil((max(p[0] for p in bordo) + M) / CELLA) * CELLA
y0 = math.floor((min(p[1] for p in bordo) - M) / CELLA) * CELLA
y1 = math.ceil((max(p[1] for p in bordo) + M) / CELLA) * CELLA
BX, BY = 60, 60                                          # bordo bianco per le etichette della griglia
LEG = 420                                                # colonna della legenda a destra
W = int((x1 - x0) * PX) + 2 * BX
H = int((y1 - y0) * PX) + 2 * BY


def P(x, y):
    return (BX + (x - x0) * PX, BY + (y1 - y) * PX)


def F(size, bold=False):
    for n in (("arialbd.ttf" if bold else "arial.ttf"), "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"):
        try: return ImageFont.truetype("C:/Windows/Fonts/" + n, size)
        except OSError:
            try: return ImageFont.truetype(n, size)
            except OSError: pass
    return ImageFont.load_default()


img = Image.new("RGB", (W + LEG, H), (250, 250, 247))
d = ImageDraw.Draw(img)
d.rectangle([BX, BY, W - BX, H - BY], fill=(170, 205, 230))           # mare


def lungo(t, off):
    return (riva[0] + dv[0] * t - mn[0] * off, riva[1] + dv[1] * t - mn[1] * off)


def striscia(o0, o1, col):
    d.polygon([P(*lungo(T0, o0)), P(*lungo(T1, o0)), P(*lungo(T1, o1)), P(*lungo(T0, o1))], fill=col)


for t in D.get("terra", []):                                          # terraferma (costa di OSM)
    d.polygon([P(*v) for v in t], fill=(232, 230, 224))
striscia(0, 9.2, (222, 214, 196))                                     # passeggiata in pietra
striscia(9.2, 25, (95, 95, 100))                                      # strada del lungomare
striscia(22.1, 24.3, (175, 90, 80))                                   # ciclabile rossa

COLP = {"piazza": (214, 206, 188), "verde": (150, 190, 120), "giochi": (215, 170, 120),
        "parcheggio": (150, 150, 155), "scogli": (140, 135, 128)}
for q in D["poligoni"]:
    if q["tipo"] in COLP:
        d.polygon([P(*v) for v in q["p"]], fill=COLP[q["tipo"]])
for l in D["linee"]:
    if l["tipo"] == "marciapiede":
        d.line([P(*v) for v in l["p"]], fill=(205, 200, 190), width=max(1, int(l["larg"] * PX)), joint="curve")
for l in D["linee"]:
    if l["tipo"] == "strada" and not (l.get("nome") or "").startswith(Z.LUNGOMARE["nome_strada"]):
        d.line([P(*v) for v in l["p"]], fill=(95, 95, 100), width=max(1, int(l["larg"] * PX)), joint="curve")
for l in D["linee"]:
    if l["tipo"] in ("molo", "scogli"):                                # pontili e frangiflutti
        d.line([P(*v) for v in l["p"]], fill=(150, 140, 125), width=max(2, int(l["larg"] * PX)))
for l in D["linee"]:
    if l["tipo"] == "siepe":
        d.line([P(*v) for v in l["p"]], fill=(70, 120, 60), width=max(1, int(l["larg"] * PX)))

# palazzi speciali: quale palazzo OSM contiene lo spigolo (letto dal file, senza Blender)
NOMI_SPECIALI = {"angolo_piccolo_bar_josa": "PICCOLO BAR / JOSA", "liberty_cognetti_largo_adua": "LIBERTY + dehors"}
speciali = {}
for nome in getattr(Z, "SPECIALI", []):
    src = open(os.path.join(geo2d.TOOLS, "mappa", "speciali", nome + ".py"), encoding="utf-8").read()
    num = r"(-?[\d.]+)"
    ma = re.search(r'"angolo": Vector\(\(' + num + r", " + num, src)
    la = re.search(r'"lato_a": \(Vector\(\(' + num + r", " + num + r"\)\)(?:\.normalized\(\))?, " + num, src)
    lb = re.search(r'"lato_b": \(Vector\(\(' + num + r", " + num + r"\)\)(?:\.normalized\(\))?, " + num, src)
    if not (ma and la and lb):
        continue
    C = (float(ma[1]), float(ma[2]))
    pianta = [C]
    for m in (la, lb):
        dx, dy = float(m[1]), float(m[2]); n = math.hypot(dx, dy)
        pianta.append((dx / n * float(m[3]), dy / n * float(m[3])))
    (ax_, ay_), (bx_, by_) = pianta[1], pianta[2]
    speciali[nome] = [C, (C[0] + ax_, C[1] + ay_), (C[0] + ax_ + bx_, C[1] + ay_ + by_), (C[0] + bx_, C[1] + by_)]


def dentro(pt, poly):
    x, y = pt; ok = False
    for i in range(len(poly)):
        xa, ya = poly[i - 1]; xb, yb = poly[i]
        if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa: ok = not ok
    return ok


def centro(p):
    return (sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p))


def nella_vista(p):
    return any(x0 <= v[0] <= x1 and y0 <= v[1] <= y1 for v in p)


def strada_vicina(pt):
    best = (1e9, "")
    for l in D["linee"]:
        if l["tipo"] != "strada" or not l.get("nome"): continue
        for i in range(len(l["p"]) - 1):
            (ax, ay), (bx, by) = l["p"][i], l["p"][i + 1]
            dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy or 1e-9
            t = max(0, min(1, ((pt[0] - ax) * dx + (pt[1] - ay) * dy) / L2))
            best = min(best, (math.hypot(ax + dx * t - pt[0], ay + dy * t - pt[1]), l["nome"]))
    return best[1]


edifici = [q for q in D["poligoni"] if q["tipo"] == "edificio" and nella_vista(q["p"])]
righe_txt = []
etichette = []


def punto_etichetta(p):
    c = centro(p)
    if not dentro(c, p):                                               # pianta a L: punto dentro
        c = min((v for v in p), key=lambda v: (v[0] - c[0]) ** 2 + (v[1] - c[1]) ** 2)
    return c


# NUMERI STABILI: chi era già in planimetria_palazzi.txt tiene il suo numero (anche se la vista si allarga),
# i palazzi nuovi prendono i numeri dopo l'ultimo
_txt = os.path.join(CART, "planimetria_palazzi.txt")
vecchi = {}
if os.path.exists(_txt):
    for r in open(_txt, encoding="utf-8"):
        m_ = re.match(r"P(\d+)	centro \((-?\d+), (-?\d+)\)", r)
        if m_: vecchi.setdefault((int(m_.group(2)), int(m_.group(3))), []).append(int(m_.group(1)))   # stesso centro: più numeri
prossimo = max((n for v in vecchi.values() for n in v), default=0) + 1
numeri = []
for q in edifici:
    c = punto_etichetta(q["p"])
    k = (int(f"{c[0]:.0f}"), int(f"{c[1]:.0f}"))
    if vecchi.get(k): numeri.append(vecchi[k].pop(0))
    else: numeri.append(prossimo); prossimo += 1
for n, q in sorted(zip(numeri, edifici), key=lambda t: t[0]):
    spec = [k for k, pp in speciali.items() if min(math.hypot(v[0] - pp[0][0], v[1] - pp[0][1]) for v in q["p"]) < 1.5]
    d.polygon([P(*v) for v in q["p"]], fill=(200, 198, 205), outline=(60, 60, 70))
    for k in spec:                                                     # il palazzo rifatto: solo la sua pianta
        d.polygon([P(*v) for v in speciali[k]], fill=(245, 175, 95), outline=(150, 70, 0))
    c = punto_etichetta(q["p"])
    etichette.append((c, f"P{n}", spec, q))
    righe_txt.append(f"P{n}\tcentro ({c[0]:.0f}, {c[1]:.0f})\talto {q['h']:.0f} m\t{strada_vicina(c)}"
                     + (f"\tSPECIALE: {spec[0]}" if spec else ""))

# area giocabile
for i in range(len(bordo)):
    a, b = P(*bordo[i]), P(*bordo[(i + 1) % len(bordo)])
    L = math.dist(a, b); k = 0.0
    while k < L:
        t0, t1 = k / L, min(1, (k + 14) / L)
        d.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)],
               fill=(220, 30, 30), width=4)
        k += 24

# nomi delle strade (sul tratto più lungo dentro la vista, ruotati)
fs = F(17, True)
visti = set()
for l in D["linee"]:
    nome = l.get("nome") or ""
    if l["tipo"] != "strada" or not nome or nome in visti: continue
    best = None
    for i in range(len(l["p"]) - 1):
        a, b = l["p"][i], l["p"][i + 1]
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if not (x0 + 10 < m[0] < x1 - 10 and y0 + 10 < m[1] < y1 - 10): continue
        L = math.dist(a, b)
        if best is None or L > best[0]: best = (L, a, b, m)
    if best is None or best[0] * PX < 120: continue
    visti.add(nome)
    corto = nome.replace("Via Francesco Saverio ", "Via ").replace("Via Salvatore ", "Via ").replace("Via Vito Nicola ", "Via ") \
        .replace("Via Matteo Renato ", "Via ").replace("Lungomare Araldo di Crollalanza", "LUNGOMARE ARALDO DI CROLLALANZA")
    _, a, b, m = best
    angolo = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    if angolo > 90: angolo -= 180
    if angolo < -90: angolo += 180
    tw = int(d.textlength(corto, font=fs)) + 12
    t = Image.new("RGBA", (tw, 26), (0, 0, 0, 0))
    ImageDraw.Draw(t).text((6, 2), corto, fill=(255, 255, 255), font=fs, stroke_width=2, stroke_fill=(40, 40, 45))
    t = t.rotate(angolo, expand=True, resample=Image.BICUBIC)
    X, Y = P(*m)
    img.paste(t, (int(X - t.width / 2), int(Y - t.height / 2)), t)

# piazze e giardini col nome
for q in D["poligoni"]:
    if q["tipo"] in ("piazza", "verde") and q.get("nome") and nella_vista(q["p"]):
        X, Y = P(*centro(q["p"]))
        d.text((X, Y), q["nome"].upper(), fill=(40, 70, 30), font=F(15, True), anchor="mm", stroke_width=2, stroke_fill=(255, 255, 255))
X, Y = P(*lungo(60, -25))
d.text((X, Y), "MARE ADRIATICO", fill=(40, 90, 140), font=F(28, True), anchor="mm")

# etichette dei palazzi
for c, lab, spec, q in etichette:
    X, Y = P(*c)
    d.text((X, Y - 8), lab, fill=(20, 20, 30), font=F(17, True), anchor="mm", stroke_width=3, stroke_fill=(255, 255, 255))
    d.text((X, Y + 10), f"{q['h']:.0f} m", fill=(70, 70, 80), font=F(12), anchor="mm")
    for k in spec:
        SX, SY = P(*centro(speciali[k]))
        d.text((SX, SY + 30), NOMI_SPECIALI.get(k, k), fill=(170, 70, 0), font=F(14, True), anchor="mm",
               stroke_width=3, stroke_fill=(255, 255, 255))

# locali di OSM
for o in D["punti"]:
    if o["tipo"] == "locale" and o.get("nome") and x0 < o["p"][0] < x1 and y0 < o["p"][1] < y1:
        X, Y = P(*o["p"])
        d.ellipse([X - 5, Y - 5, X + 5, Y + 5], fill=(140, 40, 160), outline=(255, 255, 255))
        d.text((X + 7, Y - 8), o["nome"], fill=(110, 30, 130), font=F(13, True), stroke_width=2, stroke_fill=(255, 255, 255))

# punti del gioco (punti_gioco.json: [x, altezza, -y])
pg_path = os.path.join(geo2d.TOOLS, "..", "mappe", zona, "punti_gioco.json")
if os.path.exists(pg_path):
    pg = json.load(open(pg_path, encoding="utf-8"))
    g = lambda v: (v[0], -v[2])
    for v in pg.get("nemici", []):
        X, Y = P(*g(v)); d.line([X - 7, Y - 7, X + 7, Y + 7], fill=(220, 0, 0), width=4); d.line([X - 7, Y + 7, X + 7, Y - 7], fill=(220, 0, 0), width=4)
    for v in pg.get("graffette", []):
        X, Y = P(*g(v)); d.rectangle([X - 4, Y - 4, X + 4, Y + 4], fill=(240, 200, 0), outline=(80, 60, 0))
    for chiave, col, lab in (("macchinina", (30, 110, 230), "AUTO"), ("aeroplanino", (0, 170, 170), "AEREO"), ("giocatore", (0, 170, 60), "TU")):
        if chiave in pg:
            X, Y = P(*g(pg[chiave]))
            d.ellipse([X - 9, Y - 9, X + 9, Y + 9], fill=col, outline=(255, 255, 255), width=2)
            d.text((X + 12, Y - 10), lab, fill=col, font=F(16, True), stroke_width=3, stroke_fill=(255, 255, 255))

# taglia ciò che esce dal riquadro della mappa
SFONDO = (250, 250, 247)
for r in ([0, 0, W + LEG, BY - 1], [0, H - BY + 1, W + LEG, H], [0, 0, BX - 1, H], [W - BX + 1, 0, W + LEG, H]):
    d.rectangle(r, fill=SFONDO)
d.rectangle([BX, BY, W - BX, H - BY], outline=(40, 40, 50), width=2)

# griglia a caselle
fg, fb = F(15), F(18, True)
for i, x in enumerate(range(x0, x1 + 1, CELLA)):
    X, _ = P(x, 0)
    d.line([(X, BY), (X, H - BY)], fill=(120, 120, 140), width=1)
    d.text((X + 2, H - BY + 4), f"{x}", fill=(90, 90, 100), font=fg)
    if x < x1:
        lab = chr(ord("A") + i) if i < 26 else chr(ord("A") + i // 26 - 1) + chr(ord("A") + i % 26)   # A..Z, AA, AB...
        for yy in (BY - 30, H - BY + 24):
            d.text((X + CELLA * PX / 2 - 6, yy), lab, fill=(20, 20, 30), font=fb)
for j, y in enumerate(range(y1, y0 - 1, -CELLA)):
    _, Y = P(0, y)
    d.line([(BX, Y), (W - BX, Y)], fill=(120, 120, 140), width=1)
    d.text((W - BX + 4, Y + 2), f"{y}", fill=(90, 90, 100), font=fg)
    if y > y0:
        for xx in (BX - 34, W - BX + 8):
            d.text((xx, Y + CELLA * PX / 2 - 10), str(j + 1), fill=(20, 20, 30), font=fb)

# nord e scala
X, Y = W - BX - 50, BY + 60
d.polygon([(X, Y - 40), (X - 14, Y), (X + 14, Y)], fill=(30, 30, 40))
d.text((X, Y + 14), "N", fill=(30, 30, 40), font=F(22, True), anchor="mm")
sx, sy = BX + 20, H - BY - 30
d.rectangle([sx - 6, sy - 26, sx + 50 * PX + 30, sy + 12], fill=(255, 255, 255))
d.line([(sx, sy), (sx + 50 * PX, sy)], fill=(30, 30, 40), width=4)
for k in range(6):
    d.line([(sx + k * 10 * PX, sy - 6), (sx + k * 10 * PX, sy + 6)], fill=(30, 30, 40), width=2)
d.text((sx, sy - 24), "0          50 m", fill=(30, 30, 40), font=F(14, True))

# legenda
lx = W + 20
d.text((lx, BY - 30), f"PLANIMETRIA  {zona.upper().replace('_', ' ')}", fill=(20, 20, 30), font=F(24, True))
voci = [((200, 198, 205), "Palazzo (P = numero, altezza)"), ((245, 175, 95), "Palazzo rifatto dalle foto"),
        ((95, 95, 100), "Strada"), ((205, 200, 190), "Marciapiede"), ((214, 206, 188), "Piazza"),
        ((150, 190, 120), "Verde / aiuole"), ((150, 150, 155), "Parcheggio"), ((222, 214, 196), "Passeggiata"),
        ((175, 90, 80), "Ciclabile"), ((170, 205, 230), "Mare")]
y = BY + 20
for col, t in voci:
    d.rectangle([lx, y, lx + 28, y + 20], fill=col, outline=(60, 60, 70)); d.text((lx + 38, y + 1), t, fill=(30, 30, 40), font=F(16)); y += 30
for disegna, t in ((lambda X, Y: d.line([X, Y - 9, X + 28, Y + 9], fill=(220, 30, 30), width=4), "Area giocabile (muri invisibili)"),
                   (lambda X, Y: d.ellipse([X + 6, Y - 9, X + 24, Y + 9], fill=(0, 170, 60)), "TU: dove nasci"),
                   (lambda X, Y: (d.line([X + 7, Y - 7, X + 21, Y + 7], fill=(220, 0, 0), width=4), d.line([X + 7, Y + 7, X + 21, Y - 7], fill=(220, 0, 0), width=4)), "Nemici: dove compaiono"),
                   (lambda X, Y: d.rectangle([X + 10, Y - 5, X + 18, Y + 5], fill=(240, 200, 0)), "Graffette (munizioni)"),
                   (lambda X, Y: d.ellipse([X + 6, Y - 9, X + 24, Y + 9], fill=(30, 110, 230)), "Macchinina"),
                   (lambda X, Y: d.ellipse([X + 6, Y - 9, X + 24, Y + 9], fill=(0, 170, 170)), "Aeroplanino"),
                   (lambda X, Y: d.ellipse([X + 9, Y - 5, X + 19, Y + 5], fill=(140, 40, 160)), "Locale (OpenStreetMap)")):
    disegna(lx, y + 10); d.text((lx + 38, y + 1), t, fill=(30, 30, 40), font=F(16)); y += 30
y += 20
for riga in ("COME CHIEDERE UNA MODIFICA", "", "Indica la CASELLA (es. C4) e/o il PALAZZO", "(es. P12), e cosa vuoi:",
             "", "  \"in C4, sul lato di P12 che guarda", "   la strada, metti un'edicola\"",
             "  \"togli le auto in D3\"", "  \"P7 più alto, 8 piani\"", "",
             f"Caselle da {CELLA} m. Numeri ai bordi =", "metri (x = est, y = nord).",
             "Elenco palazzi: planimetria_palazzi.txt"):
    d.text((lx, y), riga, fill=(20, 20, 30) if riga.isupper() else (50, 50, 60), font=F(18 if riga.isupper() else 15, riga.isupper())); y += 22

out = os.path.join(CART, "planimetria.png")
img.save(out)
open(os.path.join(CART, "planimetria_palazzi.txt"), "w", encoding="utf-8").write(
    "# Palazzi della planimetria (numero, centro in metri x=est y=nord, altezza, strada più vicina)\n" + "\n".join(righe_txt) + "\n")
print("scritto", os.path.normpath(out), f"({img.width}x{img.height}),", len(edifici), "palazzi")
