"""Raddrizza le due pareti in primo piano nel riferimento 5 di Strada Vallisa."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def _parete(foto, angoli, contorno, misura):
    """Proiezione inversa dal piano del muro ai pixel originali della fotografia."""
    w, h = misura
    piano = ((0, 0), (w, 0), (w, h), (0, h))
    righe, valori = [], []
    for (x, y), (u, v) in zip(piano, angoli):
        righe.extend(((x, y, 1, 0, 0, 0, -x*u, -y*u),
                      (0, 0, 0, x, y, 1, -x*v, -y*v)))
        valori.extend((u, v))
    coeff = np.linalg.solve(righe, valori)
    mappa = Image.Transform.PERSPECTIVE
    colore = np.array(foto.transform(misura, mappa, coeff, Image.Resampling.BICUBIC))
    sagoma = Image.new("L", foto.size)
    ImageDraw.Draw(sagoma).polygon(contorno, fill=255)
    valido = np.asarray(sagoma.transform(misura, mappa, coeff, Image.Resampling.NEAREST))

    # La parte bassa esce dall'inquadratura. Continua solo la finitura dello stesso
    # filare, fermandoti al contorno per escludere strada, passanti e vani porta.
    utili = np.flatnonzero(np.count_nonzero(valido, axis=1) > w//5)
    if not len(utili):
        raise ValueError("Il cantonale è fuori dall'inquadratura")
    for y in utili:
        riga = valido[y]
        visibili = np.flatnonzero(riga)
        a, b = visibili[0], visibili[-1]
        distanza = max(int(b-a), 1)
        fuori = np.flatnonzero(riga == 0)
        coordinate = a + distanza - abs((fuori-a) % (2*distanza) - distanza)
        colore[y, fuori] = colore[y, coordinate]
    for y in range(utili[0]):
        colore[y] = colore[min(2*utili[0]-y, utili[-1])]
    for y in range(utili[-1]+1, h):
        colore[y] = colore[max(2*utili[-1]-y, utili[0])]
    return Image.fromarray(colore)


def genera(foto_path, uscita_sinistra, uscita_destra):
    """Produce due JPEG frontali, con l'alto e i lati come appaiono dallo sbocco."""
    with Image.open(foto_path) as originale:
        foto = originale.convert("RGB")
    if foto.size != (1295, 768):
        raise ValueError("Il riferimento 5 utilizzato per la rettifica misura 1295 × 768 pixel")

    sinistra = _parete(foto,
        ((34, -22), (329, 176), (247, 705), (-100, 803)),
        [(0, 0), (346, 0), (294, 235), (237, 762), (0, 764)],
        (448, 768))
    destra = _parete(foto,
        ((1092, 211), (1205, 136), (1349, 779), (1182, 735)),
        [(1094, 206), (1200, 143), (1212, 248), (1227, 260), (1291, 522),
         (1291, 765), (1192, 765), (1157, 577), (1129, 422)],
        (256, 704))
    for img, out in ((sinistra, uscita_sinistra), (destra, uscita_destra)):
        img.save(Path(out), "JPEG", quality=94, subsampling=0, optimize=True)
