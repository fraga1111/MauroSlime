"""Ricostruzione dalla foto 5 del fronte in pietra che chiude il vicolo.

Le coordinate delle correzioni sono sul prospetto rettificato, in pixel
da sinistra e dall'alto. L'immagine finale va da cornicione a soglia.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def genera(foto_path, uscita_path):
    dimensioni = (832, 640)
    rettangolo = [(0, 0), (0, 640), (832, 640), (832, 0)]
    prospetto = [(389, 3), (323, 609), (1131, 606), (1037, 3)]
    equazioni = []
    for (u, v), (x, y) in zip(rettangolo, prospetto):
        equazioni.extend(((u, v, 1, 0, 0, 0, -u*x, -v*x),
                          (0, 0, 0, u, v, 1, -u*y, -v*y)))
    omografia = np.linalg.solve(equazioni, np.ravel(prospetto))
    with Image.open(foto_path) as foto:
        originale = foto.convert("RGB").transform(
            dimensioni, Image.Transform.PERSPECTIVE, omografia, Image.Resampling.BICUBIC)
    risultato = originale.copy()

    def innesta(sorgente, destinazione, sfumatura):
        x, y = destinazione
        w, h = sorgente.size
        livello = risultato.copy()
        livello.paste(sorgente, (x, y))
        maschera = Image.new("L", dimensioni)
        ImageDraw.Draw(maschera).rectangle((x, y, x+w-1, y+h-1), fill=255)
        risultato.paste(livello, mask=maschera.filter(ImageFilter.GaussianBlur(sfumatura)))

    # Il balcone in primo piano copre l'ultima campata alta. Il passo delle
    # finestre è di 294 pixel: riporta qui la campata contigua, fino al marcapiano.
    # Il taglio cade nel tratto di pietra fra le due aperture.
    campata = originale.crop((372, 0, 600, 281)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    innesta(campata, (604, 0), 2)

    # Lo striscione cartografico attraversa le ante centrali e il tufo ai lati.
    # Mantieni i montanti alle stesse ascisse e ricostruisci l'architrave in ombra.
    innesta(originale.crop((336, 544, 585, 570)).resize((249, 35)), (336, 504), 1.1)

    # In basso a sinistra la calca copre stipite e soglia: prosegui i pannelli
    # verticali dai pixel immediatamente sopra ciascuna sagoma.
    innesta(originale.crop((0, 551, 51, 581)).resize((51, 64)), (0, 576), 1.5)
    innesta(originale.crop((49, 545, 129, 583)).resize((80, 55)), (49, 585), 1)
    pannelli = originale.crop((220, 582, 279, 634)).resize((86, 45))
    innesta(pannelli.point(lambda v: int(v*.70)), (120, 595), 1)
    # Soglia di pietra sotto il portone centrale, alla stessa quota della strada.
    innesta(originale.crop((390, 636, 528, 640)).resize((210, 4)), (0, 636), .6)
    risultato.save(uscita_path, format="JPEG", quality=94, subsampling=0, optimize=True)
