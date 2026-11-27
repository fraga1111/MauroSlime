# COSTRUISCE IN BLENDER UNA MAPPA REALE (anteprima, confronti con le foto, esportazione per il gioco).
# Legge mappe/<zona>/mappa.json (creato da tools/mappa_osm.py) e le impostazioni tools/mappa/zone/<zona>.py.
# Salva mappe/<zona>/<zona>.blend, le viste anteprima_*.png e i confronti con le foto (streetview/render_NN.png).
#
#   "/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup \
#       --python tools/blender_mappa.py -- --zona=largo_adua [opzioni]
#   poi:  python tools/mappa_confronti.py ../mappe/largo_adua   (foto e render affiancati)
#
# Opzioni:
#   --esporta          scrive anche StanzaFPS/mappe/<zona>/<zona>.glb + punti_gioco.json (per il gioco)
#   --solo_confronti   rende solo le viste uguali alle foto (niente anteprime generali)
#   --confronti=18,20  rende SOLO quelle foto (implica --solo_confronti): la prova più veloce
#   --niente_render    nessuna immagine (es. solo --esporta)
#
# DOVE STA COSA (cartella tools/mappa/, ogni file ha il suo indice in cima):
#   zone/<zona>.py      NUMERI della zona: area giocabile, quante auto, palme, colori, foto di confronto
#   base.py             fondamenta: Unione (pezzi uniti per materiale), U[...], geometria, costa, quadro()
#   lungomare.py        terreno, mare, passeggiata, ringhiera, lampioni classici, ciclabile, palme
#   suolo.py            strade, marciapiedi, piazze, aiuole, giardini lastricati
#   arredo.py           alberi, panchine, lampioni, fermate, auto parcheggiate
#   palazzi.py          palazzi Liberty normali (finestre, serrande, balconi)
#   banchine.py         ringhiere e muri invisibili dove la terra (o un molo) finisce sul mare
#   strade_dettagli.py  strisce pedonali, mezzeria, tombini, cordoli, cestini, cassonetti, segnali
#   giardini.py         aiuole verdi -> giardini (cordolo, fiori, palme, cespugli) e fontane (Z.FONTANE)
#   rotonde.py          piazze sul mare (fasce bianche a zig-zag, gradone) e scogliere di massi (Z.ROTONDE, Z.SCOGLIERE)
#   bari_vecchia.py     vicoli di Bari Vecchia: archi tra le case, tavolini delle orecchiette
#   via_sparano.py      Via Sparano: pavimento di lastre con le fasce bianche, lampioni, panchine, fioriere
#   terreno.py          quote vere: la mappa si fa piatta e alla fine si alza sul terreno triangolato
#   muraglia.py         Muraglia di Bari Vecchia: muro con la scarpa, piano di Via Venezia in alto, rampe
#   giardino_muraglia.py  prati in salita ai piedi delle mura (Carofiglio, Croce Rossa, Catinella)
#   speciali/<nome>.py  palazzi rifatti dalle foto (es. angolo_piccolo_bar_josa.py = Piccolo Bar / Josa)
#   render.py           cielo, sole, telecamera, confronti e anteprime
#   esporta.py          .glb e punti del gioco
# La LUCE del gioco (giorno/sera) è in StanzaFPS/mappe/<zona>/atmosfera.json: si cambia senza Blender.

import os, sys, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mappa.base import *          # legge zona, dati e prepara la scena vuota
from mappa import lungomare, suolo, arredo, palazzi, banchine, strade_dettagli, giardini, bari_vecchia, via_sparano, muraglia, giardino_muraglia, render, esporta

# L'ORDINE conta: i numeri casuali escono sempre uguali solo se i pezzi si costruiscono in quest'ordine
# (per aggiungere cose senza cambiare il resto della mappa, mettile DOPO palazzi).
import time
_t0 = time.time()
def fase(nome): print(f"[{time.time() - _t0:6.1f} s] {nome}", flush=True)   # tempi di ogni fase (build lento?)
lungomare.costruisci(); fase("lungomare")
aiuole, alberi_bordo = suolo.costruisci(); fase("suolo")
arredo.alberi(aiuole, alberi_bordo)
arredo.punti_osm()
arredo.auto_parcheggiate(); fase("arredo")

speciali = [importlib.import_module(f"mappa.speciali.{n}") for n in Z.SPECIALI]
SPECIALI_POLI.extend(s.pianta() for s in speciali)
palazzi.costruisci(); fase("palazzi")
for s in speciali:
    s.costruisci(); fase(s.__name__.split(".")[-1])
banchine.costruisci(); fase("banchine")             # ringhiere e muri invisibili dove la terra finisce sul mare
strade_dettagli.costruisci(); fase("strade")        # strisce, tombini, cordoli, cestini, cassonetti, segnali
giardini.costruisci(); fase("giardini")             # aiuole fiorite, palme, cespugli, fontane
from mappa import viali; viali.costruisci(); fase("viali")               # viali di palme: palme, aiuole, chioschi
from mappa import rotonde; rotonde.costruisci(); fase("rotonde")         # rotonde sul mare: fasce a zig-zag, scogliera
bari_vecchia.costruisci(); fase("bari vecchia")     # archi nei vicoli, tavolini delle orecchiette
via_sparano.costruisci(); fase("via sparano")       # pavimento, fasce bianche, lampioni, panchine
muraglia.costruisci(); fase("muraglia")           # muro, scarpa, piano di Via Venezia, rampe
giardino_muraglia.costruisci(); fase("giardini della muraglia")  # prati in salita ai piedi delle mura
fine_quadri()

render.riquadro_bordo()
oggetti = {k: u.fine() for k, u in U.items()}; fase("mesh")
from mappa import terreno
print("terreno vero (quote_suolo.json):", terreno.alza_tutto(), "vertici alzati"); fase("terreno")
_tri = {k: sum(len(f.vertices) - 2 for f in o.data.polygons) for k, o in oggetti.items() if o and o.type == "MESH"}
print("triangoli in tutto:", sum(_tri.values()), "- i piu' pesanti:", sorted(_tri.items(), key=lambda kv: -kv[1])[:8])
if "muro_invisibile" in oggetti: oggetti["muro_invisibile"].hide_render = True   # nel gioco è nascosto
cam = render.luce_e_telecamera()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(CART, f"{ZONA}.blend")); fase("salvato .blend")

if not ARGS.get("niente_render"):
    solo = ARGS["confronti"].split(",") if "confronti" in ARGS else None
    render.confronti(cam, oggetti, solo); fase("confronti")
    if not (ARGS.get("solo_confronti") or solo):
        render.anteprime(cam)

if ARGS.get("esporta"):
    esporta.esporta(oggetti)
