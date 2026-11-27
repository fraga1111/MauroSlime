# MAPPA DALL'ALTO CON LE FOTO: su mappe/<zona>/anteprima_dall_alto.png (fatta da blender_mappa.py senza
# --solo_confronti) disegna dove è stata scattata ogni foto di CONFRONTI (punto + freccia + campo visivo)
# e i palazzi speciali. Serve a chi lavora sulla mappa (anche un'altra IA) per capire dove sta ogni foto.
#   python tools/mappa_segna_foto.py [--zona=largo_adua] [--foto=18,19,20,21] [--zoom=x0,y0,x1,y1]
# Scrive mappe/<zona>/mappa_foto.png. Coordinate in metri: x = est, y = nord.
import importlib, json, math, os, sys
from PIL import Image, ImageDraw, ImageFont

args = dict(a.lstrip("-").split("=", 1) for a in sys.argv[1:] if "=" in a)
zona = args.get("zona", "largo_adua")
T = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, T)
Z = importlib.import_module(f"mappa.zone.{zona}")
CART = os.path.join(T, "..", "..", "mappe", zona)
D = json.load(open(os.path.join(CART, "mappa.json"), encoding="utf-8"))

# centro della vecchia area giocabile di Largo Adua (la vista dall'alto è centrata lì, 280 m di larghezza su 1600 px):
# le foto di Street View sono tutte intorno a Largo Adua
C = (8.6, -7.9)
PXM = 1600 / 280


def px(x, y):
    return (800 + (x - C[0]) * PXM, 500 - (y - C[1]) * PXM)


img = Image.open(os.path.join(CART, "anteprima_dall_alto.png")).convert("RGB")
dr = ImageDraw.Draw(img)
try: font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 22); small = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 15)
except OSError: font = small = ImageFont.load_default()

# griglia ogni 20 m con le coordinate, per leggere le posizioni a occhio
for g in range(-400, 401, 20):
    a, _ = px(g, 0); _, b = px(0, g)
    if 0 <= a <= 1600:
        dr.line([(a, 0), (a, 1000)], fill=(150, 150, 150), width=1); dr.text((a + 2, 2), str(g), fill=(60, 60, 60), font=small)
    if 0 <= b <= 1000:
        dr.line([(0, b), (1600, b)], fill=(150, 150, 150), width=1); dr.text((2, b + 2), str(g), fill=(60, 60, 60), font=small)

# palazzi speciali (pianta in blu)
for nome in Z.SPECIALI:
    src = open(os.path.join(T, "mappa", "speciali", nome + ".py"), encoding="utf-8").read()
    try:
        a = src.split('"angolo": Vector((')[1].split("))")[0]
        ax, ay = (float(v) for v in a.split(","))
        X, Y = px(ax, ay)
        dr.ellipse([X - 7, Y - 7, X + 7, Y + 7], outline=(20, 60, 220), width=4)
        dr.text((X + 9, Y - 26), nome, fill=(20, 60, 220), font=small)
    except (IndexError, ValueError):
        pass

solo = args["foto"].split(",") if "foto" in args else None
for num, v in Z.CONFRONTI.items():
    if solo and num not in solo: continue
    x, y, h = v[:3]; fov = v[3] if len(v) > 3 else 90
    X, Y = px(x, y)
    L = 120
    for s in (-fov / 2, fov / 2):                       # campo visivo
        a = math.radians(h + s)
        dr.line([(X, Y), (X + math.sin(a) * L, Y - math.cos(a) * L)], fill=(255, 140, 0), width=2)
    a = math.radians(h)
    dr.line([(X, Y), (X + math.sin(a) * L * 0.6, Y - math.cos(a) * L * 0.6)], fill=(220, 0, 0), width=5)
    dr.ellipse([X - 9, Y - 9, X + 9, Y + 9], fill=(220, 0, 0))
    dr.text((X - 30, Y + 8), f"foto {num}", fill=(220, 0, 0), font=font, stroke_width=3, stroke_fill=(255, 255, 255))

dr.text((10, 970), "nord in alto, x = est, y = nord (metri). Rosso = dove è stata scattata la foto e dove guarda; arancio = campo visivo; blu = spigolo dei palazzi speciali",
        fill=(0, 0, 0), font=small)
if "zoom" in args:
    x0, y0, x1, y1 = (float(v) for v in args["zoom"].split(","))
    a, b = px(x0, y1); c, d = px(x1, y0)
    img = img.crop((int(a), int(b), int(c), int(d)))
out = os.path.join(CART, "mappa_foto.png")
img.save(out)
print("scritto", os.path.normpath(out))
