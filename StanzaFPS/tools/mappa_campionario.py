# CAMPIONARIO DEGLI STILI dei palazzi (catalogo in mappa/palazzi.py, "CATALOGO STILI"): un palazzo per stile,
# costruito da solo in una scena vuota e fotografato da vicino. Serve per provare gli stili in ~20 s senza
# ricostruire tutta la mappa (e senza cercare inquadrature nel gioco).
#   "$B" -b --factory-startup --python tools/mappa_campionario.py -- --zona=largo_adua [--stili=liberty,moderno]
#   -> ../mappe/<zona>/campionario/<stile>.png  (+ campionario.png: tutti affiancati, lo fa Pillow se c'è)
# Luce: sole del pomeriggio (come le anteprime), NON quella del gioco (atmosfera.json).
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mappa.base import *
from mappa import palazzi, render, terreno

# fuori dalla mappa vera: ogni punto è "vicino a dove si gioca", nessun palazzo attaccato, niente terreno
palazzi.dettagli = lambda pt: True
palazzi.ricchezza = lambda p: True
palazzi.in_edificio = lambda pt: False
palazzi.solo_facciata = lambda q: False
terreno.taglia = lambda bm: None

# (stile, colore della facciata = Unione di base.py, altezza in metri)
CAMPIONI = [("ottocento", "facciata2v1", 18.0), ("liberty", "facciata5v2", 18.0),
            ("moderno", "facciata9v1", 24.0), ("anni70", "facciata0v3", 21.0)]
scelti = ARGS.get("stili")
if scelti: CAMPIONI = [c for c in CAMPIONI if c[0] in scelti.split(",")]

palazzi.materiali()
LARGO, FONDO, PASSO = 22.0, 14.0, 60.0
for n, (stile, col, h) in enumerate(CAMPIONI):
    x0 = n * PASSO
    p = [(x0, 0.0), (x0 + LARGO, 0.0), (x0 + LARGO, FONDO), (x0, FONDO)]     # antiorario: davanti = sud
    palazzi.palazzo({"p": p, "h": h}, col if col in U else "facciata0", stile={"stile": stile})
    U["piazza"].poli([(x0 - 15, -25), (x0 + LARGO + 15, -25), (x0 + LARGO + 15, FONDO + 5), (x0 - 15, FONDO + 5)], 0.0)
fine_quadri()
for u in U.values(): u.fine()

cam = render.luce_e_telecamera()
cam.data.lens = 24
uscita = os.path.join(CART, "campionario"); os.makedirs(uscita, exist_ok=True)
for n, (stile, col, h) in enumerate(CAMPIONI):
    cam.location = (n * PASSO + LARGO * 0.5 - 6, -24.0, 6.0)          # da sud, un po' di lato: si vedono gli sporti
    cam.rotation_euler = (math.radians(90 - 2 + 12), 0, math.radians(-14))
    render.scatta(os.path.join("campionario", stile), res=(900, 900))

try:                                                   # tutti affiancati in un'immagine sola
    from PIL import Image
    ims = [Image.open(os.path.join(uscita, s + ".png")).convert("RGB").resize((450, 450)) for s, _, _ in CAMPIONI]
    tutto = Image.new("RGB", (450 * len(ims), 450))
    for i, im in enumerate(ims): tutto.paste(im, (450 * i, 0))
    tutto.save(os.path.join(uscita, "campionario.png")); print("campionario:", os.path.join(uscita, "campionario.png"))
except ImportError:
    print("(Pillow non c'è nel Python di Blender: guarda le immagini una per una)")
