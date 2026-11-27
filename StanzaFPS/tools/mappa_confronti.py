# Mette affiancati foto di Street View e render della mappa dalla stessa posizione.
#   python tools/mappa_confronti.py ../mappe/largo_adua
# Legge streetview/NN_*.jpg e streetview/render_NN.png, scrive streetview/confronto_NN.png
# e un riassunto unico confronti.png nella cartella della zona.
import glob, os, sys
from PIL import Image, ImageDraw

cart = sys.argv[1]
sv = os.path.join(cart, "streetview")
coppie = []
for r in sorted(glob.glob(os.path.join(sv, "render_*.png"))):
    num = os.path.basename(r)[7:-4]                     # anche a 3 cifre (render_100)
    foto = [f for f in glob.glob(os.path.join(sv, num + "_*")) if f.endswith((".jpg", ".webp"))]
    if not foto: continue
    a = Image.open(foto[0]).convert("RGB"); a = a.resize((800, int(800 * a.height / a.width)))
    b = Image.open(r).convert("RGB").resize(a.size)
    out = Image.new("RGB", (a.width * 2 + 10, a.height), "white")
    out.paste(a, (0, 0)); out.paste(b, (a.width + 10, 0))
    ImageDraw.Draw(out).text((a.width + 20, 10), f"render {num}", fill="red")
    out.save(os.path.join(sv, f"confronto_{num}.png"))
    coppie.append(out)
if coppie:
    s = 0.5
    w, h = int(coppie[0].width * s), int(coppie[0].height * s)
    tutto = Image.new("RGB", (w * 2, h * ((len(coppie) + 1) // 2)), "white")
    for i, c in enumerate(coppie):
        tutto.paste(c.resize((w, h)), ((i % 2) * w, (i // 2) * h))
    tutto.save(os.path.join(cart, "confronti.png"))
print(len(coppie), "confronti")
