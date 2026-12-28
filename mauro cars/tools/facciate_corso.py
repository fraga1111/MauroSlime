"""CORSO VITTORIO EMANUELE com'e' davvero, palazzo per palazzo (dal mercato del pesce a Piazza della Liberta').
Le facciate sono DISEGNATE da zero (disegna_facciata.py) guardando la strada vera: piani, assi delle finestre, colori,
persiane, balconi, cornicioni. Nessun pixel di Street View finisce nel gioco (non si puo' ridistribuire); il civico 22 invece
e' la foto libera di map/murat/corso22.jpg. Scrive gioco/facciate/corso_*.webp e le righe "Corso VE ..." di facciate.json.

    python tools/facciate_corso.py [--solo=nome,nome] [--niente_json]     (poi --import di Godot, vedi CLAUDE.md)
"""
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from disegna_facciata import Muro, rgb, taglia, unisci

QUI = Path(__file__).resolve().parent.parent
USCITA = QUI / "gioco" / "facciate"
SCURO, BRUNO, VERDE = "#5c4335", "#754636", "#436358"

# ------------------------------------------------------------------ LATO NORD (guardano a sud, al sole) da ovest a est


def economia(w, h):
    """Palazzo dell'Economia: pannelli a righe oblique bianche e nere, finestre a coppie, pilastri di pietra."""
    m = Muro(w, h, "#8d8f92", 1, 0.7)
    base, f = 4.1, (h - 4.1 - 0.5) / 4
    yy, xx = np.mgrid[0:m.H, 0:m.W].astype(np.float32) / 80
    yy = h - yy
    verso = np.where((xx // 2.1).astype(int) % 2 == 0, 1.0, -1.0)
    t = ((xx % 2.1) * verso * 0.75 + yy * 1.0) % 0.30 / 0.30
    riga = np.clip((np.abs(t - 0.5) - 0.23) * 14, 0, 1)[..., None]
    dentro = (yy > base + 0.25) & (yy < h - 0.45)
    col = rgb("#3a3d45") * (1 - riga) + rgb("#c9c7c1") * riga
    m.c[dentro] = col[dentro]
    m.z[dentro] = (riga[..., 0] * 0.04)[dentro]
    m.box(0, base - 0.2, w, base + 0.25, "#3c3d42", 0.12)
    for p in range(4):
        y = base + 0.5 + p * f
        if p == 0:                                                 # primo piano: finestre in fila
            x = 1.0
            while x < w - 1.4:
                m.finestra(x + 0.55, y + 0.2, 1.15, 1.7, bordo="#e4e4e2", largo=0.05, rientro=0.12, traverso=False)
                x += 1.75
            continue
        k = int((w - 0.6) // 4.2)
        for i in range(k):
            x = w / 2 + (i - (k - 1) / 2) * 4.2
            for d in (-0.75, 0.75):
                m.finestra(x + d, y + 0.35, 1.3, 1.65, bordo="#e4e4e2", largo=0.06, rientro=0.1, traverso=False)
    n = int(w // 4.2) + 1
    for i in range(n + 1):
        x = min(w - 0.35, max(0.0, i * w / n - 0.3))
        m.box(x, 0, x + 0.6, base - 0.2, "#cfc8b8", 0.12)
        if i < n:
            a = i * w / n + 0.4
            m.negozio(a, a + w / n - 0.8, 0, base - 0.25, "#8f9694", porta=None, luce=0.6, serranda=i % 4 == 1)
    m.box(0, h - 0.45, w, h, "#ece7da", 0.5)
    return m


def crema(w, h):
    m = Muro(w, h, "#e8dcbd", 2)
    ax = [w * k for k in (0.15, 0.385, 0.62, 0.855)]
    m.bugnato(0, 0, w, 4.6, 0.5, "#dccfae", scuro=0.9)
    m.cornice(4.6, 4.95, "#f0e9d8", 0.18)
    for i, x in enumerate(ax):
        m.negozio(x - 1.35, x + 1.35, 0, 3.5, "#2d2b29", tenda="#efe9da")
        m.finestra(x, 5.15, 1.25, 2.75, bordo="#f2ede0", cappello="piano", persiane="chiuse", legno=BRUNO)
        m.finestra(x, 9.6, 1.25, 2.3, bordo="#f2ede0", cappello="piano", persiane="aperte", legno="#6b3a28")
        m.balcone(x - 0.8, x + 0.8, 9.6, 0.28, 0.95, mensole=False)
    m.balcone(0.7, w - 0.7, 5.15, 0.85, 1.0)
    m.cornice(h - 0.75, h, "#f0ebdf", 0.4)
    return m


def arancio_moderno(w, h):
    """Anni '60: intonaco arancione, logge coi balconi lunghi e tondi, ringhiere color bronzo."""
    m = Muro(w, h, "#dd9166", 3)
    m.box(0, 0, w, 3.9, "#3a3532", -0.1)
    for a, b in ((0.4, 4.1), (4.6, 8.2), (8.7, w - 0.4)):
        m.negozio(a, b, 0, 3.7, "#26262a", tenda="#ede7d8")
    f = (h - 4.2 - 0.6) / 4
    for p in range(4):
        y = 4.2 + p * f
        m.box(1.0, y, 8.7, y + f - 0.5, "#a8674a", -0.45)
        for x, l in ((2.0, 1.4), (4.1, 1.7), (6.9, 1.9)):
            m.finestra(x + 0.3, y, l, f - 0.75, infisso="#6b4a38", rientro=0.5, persiane="tapparella", legno="#7a4a36")
        for x in (3.0, 5.7):
            m.box(x, y, x + 0.32, y + f - 0.5, "#d2845c", -0.05)
        m.box(0, y - 0.32, w, y, "#e9aa84", 0.1)
        m.finestra(w - 2.0, y, 1.1, f - 0.8, infisso="#e8e4da", rientro=0.2, persiane="tapparella", legno="#8c5a42")
        m.balcone(0.9, 8.9, y, 1.05, 0.95, "bronzo", "#e9b18e", mensole=False)
        m.balcone(w - 2.7, w - 1.3, y, 0.4, 0.95, "bronzo", "#e9b18e", mensole=False)
    m.box(0, h - 0.6, w, h, "#e9aa84", 0.25)
    return m


def liberty_bianco(w, h):
    m = Muro(w, h, "#dcd5c5", 4)
    pietra = "#ebe6da"
    ax = [1.95, 6.55, 8.9, w - 3.1]
    m.bugnato(0, 0, w, 4.7, 0.46, "#cfc7b5", scuro=0.86)
    for x0, x1 in ((0.7, 3.4), (4.4, 7.4), (8.2, 11.2), (12.2, 15.6)):
        m.negozio(x0, x1, 0, 3.7, "#2f2a27", tenda="#efeadc")
    m.cornice(4.75, 5.15, pietra, 0.25)
    f = (h - 5.3 - 2.0) / 3
    for a, b in ((0, 0.45), (3.75, 4.25), (10.9, 11.4), (w - 0.45, w)):
        m.box(a, 5.2, b, h - 1.9, pietra, 0.07)
    for p in range(3):
        y = 5.3 + p * f
        for x in ax:
            m.finestra(x, y, 1.15, f - 1.15 - (0 if p else 0.2), arco=p == 0, bordo=pietra, cappello=None if p == 0 else "piano",
                       persiane="chiuse", legno=SCURO)
        m.balcone(0.9, 3.0, y, 0.8, 1.0)
        m.balcone(5.4, 10.1, y, 0.8, 1.0)
        m.balcone(w - 4.2, w - 2.0, y, 0.8, 1.0)
        if p < 2:
            m.cornice(y + f - 0.55, y + f - 0.3, pietra, 0.14)
    m.cornice(h - 1.95, h - 1.15, pietra, 0.55, dentelli=0.3)
    m.box(0, h - 1.15, w, h, "#d5cdbb", -0.05)                      # balaustra sul tetto
    x = 0.3
    while x < w:
        m.box(x, h - 1.0, x + 0.14, h - 0.2, pietra, 0.05)
        x += 0.32
    m.box(0, h - 0.2, w, h, pietra, 0.12)
    for x in (0, 3.7, 10.9, w - 0.6):
        m.box(x, h - 1.15, x + 0.6, h, pietra, 0.12)
    return m


def crema_verde(w, h):
    m = Muro(w, h, "#dcc59a", 5)
    pietra = "#e9e0ca"
    ax = [2.2, 6.9, 11.0]
    m.bugnato(0, 0, w, 4.8, 0.48, "#d3bf9a", scuro=0.86)
    for x in ax:
        m.negozio(x - 1.4, x + 1.4, 0, 3.7, "#2b2b2b", tenda="#e9e2d0", fascia=None)
    m.scritta("BAR  RISTORANTE", w * 0.62, 4.25, 0.3, "#4a3a2c", "georgiab.ttf")
    m.cornice(4.8, 5.15, pietra, 0.22)
    f = (h - 5.3 - 1.0) / 3
    m.conci(0, 0.75, 5.2, h - 1.0, pietra)
    m.conci(w - 0.75, w, 5.2, h - 1.0, pietra, verso=-1)
    for p in range(3):
        y = 5.3 + p * f
        for x in ax:
            m.finestra(x, y, 1.2, f - 1.3, bordo=pietra, cappello="piano" if p < 2 else None, persiane="chiuse" if (p + int(x)) % 3 == 0 else None,
                       legno=VERDE, infisso="#35554c", tenda=True)
            m.balcone(x - 1.15, x + 1.15, y, 0.75, 1.0)
        if p < 2:
            m.cornice(y + f - 0.5, y + f - 0.28, pietra, 0.12)
    m.cornice(h - 1.0, h, pietra, 0.5, dentelli=0.34)
    return m


def bianco_angolo(w, h, ax=(4.9, 10.3, 15.8), lesene=(0.0, 2.2, 7.3, 12.8, None)):
    """Palazzo bianco all'angolo con Via Petrone: fasce a bugnato, mezzanino, due piani nobili coi balconcini."""
    m = Muro(w, h, "#efece4", 6, 0.8)
    b = "#f6f4ee"
    m.bugnato(0, 0, w, 6.0, 0.42, "#e9e5dc", scuro=0.9)
    m.cornice(6.0, 6.35, b, 0.22)
    for i, x in enumerate(ax):
        if i == 2:
            m.negozio(x - 0.95, x + 0.95, 0, 3.0, "#22262a", fascia="#2c4038", luce=0.6)
        else:
            m.negozio(x - 1.2, x + 1.2, 0, 2.9, "#2b2723", tenda="#f2eee2")
        m.finestra(x, 4.15, 1.2, 1.35, bordo=b, largo=0.1, infisso="#3b3f42", traverso=False, scuro=0.7, tenda=False)
        m.finestra(x, 6.45, 1.2, 2.75, bordo=b, cappello="arco", infisso="#3d4144", scuro=0.75, tenda=False)
        m.finestra(x, 11.4, 1.2, 2.6, bordo=b, cappello="piano", infisso="#3d4144", scuro=0.75, tenda=False)
        m.balcone(x - 1.15, x + 1.15, 6.45, 0.6, 0.95, pietra="#efebe1")
        m.balcone(x - 1.0, x + 1.0, 11.4, 0.55, 0.95, pietra="#efebe1")
    for x in lesene:
        x = w - 0.9 if x is None else x
        for y0, y1 in ((6.4, 10.2), (11.0, h - 1.5)):
            m.box(x, y0, x + 0.8, y1, b, 0.09)
            m.box(x + 0.16, y0 + 0.3, x + 0.64, y1 - 0.4, "#e6e2d8", 0.05)
    m.cornice(10.55, 10.95, b, 0.25)
    m.cornice(h - 1.35, h, b, 0.6, dentelli=0.36)
    return m


def bianco_angolo_lato(w, h):
    return bianco_angolo(w, h, (3.3, 9.6), (0.0, 6.0, None))


def bianco_lungo(w, h):
    m = Muro(w, h, "#ebe5d6", 7)
    b = "#f3efe4"
    ax = [2.9, 7.6, 12.3, 17.0, 22.0]
    m.bugnato(0, 0, w, 5.0, 0.5, "#e3dcca", scuro=0.88)
    for i, x in enumerate(ax):
        if i == 3:
            m.portone(x, 2.3, 4.0, legno="#6b3423", bordo=b)
        else:
            m.negozio(x - 1.7, x + 1.7, 0, 3.5, "#2b2927", tenda="#f0ebdd")
    m.cornice(5.0, 5.4, b, 0.25)
    for i, x in enumerate(ax):
        m.finestra(x, 5.75, 1.4, 3.1, bordo=b, cappello="piano", persiane="mezze" if i % 2 else "aperte", legno="#4b3227")
        m.finestra(x, 11.2, 1.4, 2.9, bordo=b, cappello="piano", persiane="aperte", legno="#4b3227")
        m.balcone(x - 1.6, x + 1.6, 11.2, 0.75, 1.0)
    m.balcone(1.0, 9.6, 5.75, 0.85, 1.0)
    m.balcone(10.4, w - 1.5, 5.75, 0.85, 1.0)
    m.cornice(10.2, 10.55, b, 0.2)
    m.conci(0, 0.7, 5.5, h - 1.2, b)
    m.conci(w - 0.7, w, 5.5, h - 1.2, b, verso=-1)
    m.cornice(h - 1.2, h, b, 0.6, dentelli=0.4)
    return m


def rosso(w, h):
    """Il palazzo rosso stretto."""
    m = Muro(w, h, "#b9685c", 8)
    b = "#efe6da"
    ax = [2.05, w - 2.05]
    m.box(0, 0, w, 4.1, "#d9cfc0", 0.05)
    m.negozio(0.5, w / 2 - 0.25, 0, 3.4, "#3a3836", tenda="#e6dfd0")
    m.negozio(w / 2 + 0.25, w - 0.5, 0, 3.4, "#55585a", serranda=True, fascia="#ddd6c8")
    m.cornice(4.1, 4.4, b, 0.2)
    f = (h - 4.5 - 0.6) / 4
    for p in range(4):
        y = 4.5 + p * f
        for x in ax:
            if p < 3:
                m.finestra(x, y, 1.15, f - 1.05, bordo=b, cappello="piano" if p < 2 else None, persiane="chiuse" if (p + int(x)) % 2 else "aperte" if p == 2 else "chiuse", legno="#9a7a55")
                m.balcone(x - 1.05, x + 1.05, y, 0.7, 0.95, pietra="#e2d8c8")
            else:
                m.finestra(x, y + 0.5, 1.3, 1.3, bordo=b, largo=0.1, infisso="#5a3a2c")
        m.cornice(y + f - 0.36, y + f - 0.16, b, 0.12) if p < 3 else None
    for x in (0, w - 0.35):
        m.box(x, 4.4, x + 0.35, h - 0.6, "#a5594e", 0.05)
    m.cornice(h - 0.55, h, b, 0.3)
    return m


def crema_portici(w, h):
    """Sette assi: porte ad arco al primo piano col balcone lungo, piano nobile, finestre piccole in alto."""
    m = Muro(w, h, "#efe4ca", 9)
    b = "#f5efe0"
    ax = [2.4 + i * (w - 4.8) / 6 for i in range(7)]
    m.bugnato(0, 0, w, 3.9, 0.44, "#e6dbc2", scuro=0.88)
    for i in range(4):
        m.negozio(0.8 + i * 5.7, 0.8 + i * 5.7 + 4.6, 0, 3.4, "#2d2c2a", tenda="#ece6d6")
    m.cornice(3.9, 4.2, b, 0.2)
    for i, x in enumerate(ax):
        m.finestra(x, 4.4, 1.25, 2.6, arco=True, bordo=b, largo=0.13, persiane="chiuse", legno="#6d3626")
        m.finestra(x, 8.7, 1.2, 2.7, bordo=b, cappello="piano", persiane="chiuse" if i % 3 else "aperte", legno="#6d3626")
        m.finestra(x, 13.1, 1.15, 2.2, bordo=b, persiane="aperte" if i % 2 == 0 else None, legno="#6d3626")
        m.balcone(x - 0.95, x + 0.95, 13.1, 0.45, 0.95, pietra="#e9e1cf")
    m.balcone(0.9, w - 0.9, 4.4, 0.8, 0.95, pietra="#e9e1cf")
    m.balcone(1.2, w * 0.48, 8.7, 0.8, 1.0, pietra="#e9e1cf")
    m.balcone(w * 0.52, w - 1.2, 8.7, 0.8, 1.0, pietra="#e9e1cf")
    m.cornice(7.85, 8.1, b, 0.16)
    m.cornice(12.35, 12.6, b, 0.14)
    m.cornice(h - 1.0, h, "#e9ddc6", 0.55, dentelli=0.36)
    return m


def beige_scuri(w, h, seme=10, colore="#e9d5b4", fiori=False, ax=None, righe=(3.75, 8.1, 12.8)):
    m = Muro(w, h, colore, seme)
    b = "#f3ece0"
    ax = ax or [1.75, 4.65, 7.75]
    m.box(0, 0, w, 3.2, "#e9e0cd", 0.03)
    for i, x in enumerate(ax):
        if fiori and i == 1:
            m.portone(x, 1.5, 2.7, legno="#8a4d2a", bordo="#efe6d4", largo=0.18)
        else:
            m.negozio(x - 0.95, x + 0.95, 0, 2.9, "#2f3a36", fascia=("#3d6b52", "#e9e3d4", "#54483c")[i], insegna=("CAFFE'", None, "TABACCHI")[i])
    m.cornice(3.2, 3.5, b, 0.18)
    alte = [2.6, 2.7, min(2.6, h - righe[2] - 1.5)]
    for p, y in enumerate(righe):
        for i, x in enumerate(ax):
            m.finestra(x, y, 1.15, alte[p], bordo=b, largo=0.12, cappello="piano" if p < 2 else None,
                       persiane="chiuse" if (p == 0 and not fiori) or (p == 2 and fiori and i) else "aperte", legno=SCURO, tenda=True)
            if p == 2 or fiori:
                m.balcone(x - 0.95, x + 0.95, y, 0.5, 0.95, pietra="#eae2d2", fiori=fiori and p > 0)
        if p < 2 and not fiori:
            m.balcone(ax[0] + 1.6 if p == 0 else 0.4, w - 0.5, y, 0.75, 0.95, pietra="#eae2d2")
    m.box(w - 0.12, 0, w, h, "#8f8475", 0.08)
    m.cornice(h - 0.8, h, b, 0.5, dentelli=0.3)
    return m


def beige_fiori(w, h):
    return beige_scuri(w, h, 11, "#ecdab6", True, [2.2, 5.9, 9.0], (3.75, 7.75, 12.0))


def bianco_archi(w, h):
    m = Muro(w, h, "#efece5", 12, 0.9)
    b = "#f8f6f0"
    ax = [2.6, 6.35, 10.1]
    m.box(0, 0, w, 3.7, "#e8e3d8", 0.04)
    for i, x in enumerate(ax):
        if i == 1:
            m.portone(x, 1.9, 3.3, legno="#8a6a4a", bordo="#e4dccb")
        else:
            m.negozio(x - 1.2, x + 1.2, 0, 3.2, "#33302c", arco=True)
        m.finestra(x, 4.5, 1.25, 2.9, bordo=b, cappello="piano", persiane="chiuse", legno="#5b3a30")
        m.finestra(x, 9.0, 1.2, 2.7, bordo=b, cappello="piano", persiane="chiuse", legno="#5b3a30")
        m.finestra(x, 14.7, 1.0, 1.8, bordo=b, largo=0.1, persiane="chiuse", legno="#6b4034")
        for y in (4.5, 9.0):
            m.balcone(x - 1.1, x + 1.1, y, 0.7, 0.95, pietra="#efece4")
    m.cornice(3.75, 4.0, b, 0.18)
    m.cornice(13.0, 13.45, b, 0.35)
    m.cornice(h - 0.8, h, b, 0.4)
    return m


def arancio(w, h):
    """Solo colore e finestre in generale: il proprietario ha chiesto a Google di sfocarlo, qui non si ricostruisce."""
    m = Muro(w, h, "#dc9a66", 13)
    b = "#f0e2cc"
    ax = [2.6, w / 2, w - 2.6]
    m.box(0, 0, w, 3.7, "#e2cfb2", 0.04)
    for x in ax:
        m.negozio(x - 1.4, x + 1.4, 0, 3.2, "#2f2b28", tenda="#efe7d6")
    m.cornice(3.75, 4.05, b, 0.2)
    for y in (4.4, 8.3, 12.2):
        for x in ax:
            m.finestra(x, y, 1.15, 2.4, bordo=b, largo=0.12, persiane="chiuse", legno=SCURO)
            m.balcone(x - 1.0, x + 1.0, y, 0.6, 0.95, pietra="#e8d8bf")
    m.cornice(h - 0.8, h, b, 0.45)
    return m


def pesca(w, h):
    m = Muro(w, h, "#e6b48e", 14)
    b = "#f2e6d4"
    ax = [2.1, 6.0, 10.1]
    m.bugnato(0, 0, w, 3.1, 0.42, "#d9b592", scuro=0.86)
    m.negozio(0.8, 3.6, 0, 2.9, "#3a332d", arco=True)
    m.portone(6.0, 1.7, 2.8, legno="#4a3024", bordo="#ead9bf")
    m.negozio(8.6, 11.6, 0, 2.9, "#2f2b28", arco=True)
    for x in ax:
        m.finestra(x, 3.5, 1.15, 2.3, bordo=b, largo=0.1, persiane="mezze", legno=SCURO)
        m.finestra(x, 7.1, 1.2, 2.8, bordo=b, cappello="piano", persiane="aperte", legno=SCURO)
        m.finestra(x, 11.9, 1.15, 2.5, bordo=b, cappello="piano", persiane="aperte" if x < 9 else "chiuse", legno=SCURO)
        m.finestra(x, 16.3, 1.05, 1.8, bordo=b, largo=0.1, persiane="aperte", legno=SCURO)
        m.balcone(x - 1.15, x + 1.15, 7.1, 0.7, 1.0, pietra="#ecdcc4")
        m.balcone(x - 0.95, x + 0.95, 11.9, 0.45, 0.95, pietra="#ecdcc4")
    for y in (6.2, 11.0, 15.3):
        m.cornice(y, y + 0.28, b, 0.16)
    m.conci(w - 1.0, w, 3.2, 15.2, "#d08f6c", 0.36, -1, 0.8)
    m.cornice(h - 0.9, h, b, 0.5, dentelli=0.32)
    return m


def pesca_lato(w, h):
    return pesca(w, h)


def crema_dietro(w, h):
    m = Muro(w, h, "#ecdfc2", 15)
    b = "#f4ecdb"
    n = max(2, round(w / 4.5))
    ax = [w * (i + 0.5) / n for i in range(n)]
    m.bugnato(0, 0, w, 4.0, 0.45, "#e2d5b8", scuro=0.88)
    for i, x in enumerate(ax):
        m.negozio(x - 1.2, x + 1.2, 0, 3.2, "#3a3633", serranda=i % 2 == 1)
        for y in (4.6, 9.2):
            m.finestra(x, y, 1.25, 2.8, bordo=b, cappello="piano", persiane="aperte", legno="#4a2f28")
            m.balcone(x - 1.2, x + 1.2, y, 0.7, 1.0, pietra="#ece3cf")
        m.finestra(x, 13.8, 1.1, 1.9, bordo=b, largo=0.1, persiane="aperte", legno="#4a2f28")
    m.cornice(8.3, 8.6, b, 0.16)
    m.cornice(h - 0.9, h, b, 0.5, dentelli=0.34)
    return m


def magazzino(w, h):
    """Il fabbricato basso e bianco coi negozi, all'inizio di Strada San Benedetto."""
    m = Muro(w, h, "#f0eee8", 16)
    n = max(2, round(w / 5))
    for i in range(n):
        x = (i + 0.5) * w / n
        a = 1.45
        if i == 1:
            m.negozio(x - a, x + a, 0, 3.4, "#8d9092", fascia="#1d1d1f", insegna="MATERIALE ELETTRICO", serranda=True)
        elif i in (4, 6):
            m.negozio(x - a, x + a, 0, 3.4, "#8d9092", fascia="#d9d5cb", serranda=True)
        else:
            m.negozio(x - a, x + a, 0, 3.4, "#2f3133", tenda="#f2eee3" if i % 2 else None, fascia=None if i % 2 else "#33505a", insegna=None if i % 2 else ("BAR", "GELATERIA", "OTTICA")[i % 3])
        m.finestra(x, 4.3, 0.7, 0.95, arco=True, bordo="#f7f5f0", largo=0.08, infisso="#4a4a4a", traverso=False, scuro=0.7, tenda=False)
        m.box(i * w / n, 0, i * w / n + 0.4, h - 0.9, "#f6f4ef", 0.08)
    m.box(0, 0, w, 0.35, "#c9c4b8", 0.06)
    m.cornice(h - 0.95, h - 0.45, "#f7f5f0", 0.35)
    m.box(0, h - 0.45, w, h, "#e9e6de", 0.05)
    return m


def civico22(w, h, lato=False):
    """La foto vera del civico 22 (Chabe01, CC BY-SA 4.0): facciate_murat.py l'ha gia' raddrizzata e ripulita."""
    i = Image.open(USCITA / "corso22.webp").convert("RGB")
    return i.crop((0, 0, int(i.width * 0.6), i.height)) if lato else i


def civico22_lato(w, h):
    return civico22(w, h, True)


# ------------------------------------------------------------------ LATO SUD (guardano a nord, in ombra) da est a ovest


def giallo28(w, h):
    """Civico 28: giallo e rosso mattone, finestre col timpano, balaustra lunga di pietra, balconcini di ferro."""
    m = Muro(w, h, "#ecca7a", 20, sole=False)
    b, ros, giu = "#f4efe4", "#8d4137", "#cf9f68"
    ax = [2.7, 7.4, 11.0, 14.75, 18.45, 22.15, 25.9, 29.5, w - 2.7]
    m.box(0, 0, w, 7.7, giu)
    for y in (4.35, 7.1):
        m.cornice(y, y + 0.25, "#d9ad78", 0.12)
    m.box(0, 0, w, 1.0, "#9a5642", 0.04)
    for i, x in enumerate(ax):
        if i == 2:
            continue
        m.negozio(x - 1.25, x + 1.25, 0, 3.6, "#33302e", fascia="#2a2523" if i in (0, 1, 4, 7) else None, insegna={0: "RISTORANTE", 1: "SUSHI", 4: "TELEFONIA", 7: "MODA"}.get(i), luce=1.2)
    m.box(ax[2] - 1.8, 0, ax[2] + 1.8, 5.0, "#ece7dc", 0.16)       # portale bianco bugnato
    m.bugnato(ax[2] - 1.8, 0, ax[2] + 1.8, 4.4, 0.55, "#ece7dc", scuro=0.86)
    m.portone(ax[2], 1.7, 3.7, arco=False, legno="#5a2f24", bordo="#f2eee5", largo=0.25)
    m.cornice(4.45, 5.0, "#f2eee5", 0.4, ax[2] - 2.0, ax[2] + 2.0)
    for x in ax:
        m.finestra(x, 5.0, 2.1, 1.75, infisso="#3a3d40", bordo=None, ante=5, traverso=True, scuro=0.75, tenda=False, rientro=0.25)
    f = (h - 8.0 - 2.4) / 4
    for x in (4.95, 12.9, 16.6, 20.3, 24.0, w - 4.95):             # lesene rosso mattone
        m.box(x - 0.33, 8.0, x + 0.33, h - 2.2 if x in (4.95, w - 4.95) else 8.0 + 3 * f, ros, 0.10)
        if x not in (4.95, w - 4.95):
            t = 8.0 + 3 * f
            m.forma([(x + 0.38 * np.cos(a), t + 0.4 + 0.42 * np.sin(a)) for a in np.linspace(0, 6.28, 20)], ros, 0.14)
    m.conci(0, 0.8, 8.0, h - 2.2, ros, 0.45)
    m.conci(w - 0.8, w, 8.0, h - 2.2, ros, 0.45, -1)
    for p in range(4):
        y = 8.0 + p * f
        for i, x in enumerate(ax):
            m.finestra(x, y, 1.25, f - (1.55 if p == 0 else 1.2), bordo=b, cappello="timpano" if p == 0 else None, infisso="#e9e6de",
                       persiane="chiuse" if p == 0 and i in (5, 6) else None, legno="#6a3a2c")
            if p > 0:
                tondo = p == 2 and i in (3, 4, 5)
                m.balcone(x - 1.2, x + 1.2, y, 0.85 if tondo else 0.7, 0.95, pietra="#efe9dc")
    m.balcone(0.9, 4.4, 8.0, 0.95, 0.95, "pietra", "#f0ebe0")
    m.balcone(5.5, w - 0.6, 8.0, 0.95, 0.95, "pietra", "#f0ebe0")
    m.box(0, h - 2.2, w, h - 0.8, ros, 0.06)
    m.cornice(h - 0.8, h, "#7b382f", 0.7, dentelli=0.5)
    return m


def giallo28_lato(w, h):
    return taglia(giallo28(36.85, h), 24.0, w)


def civico38_lato(w, h):
    return unisci([civico38(w / 2, h), civico38(w / 2, h)])


def cieco(w, h):
    """Muro senza finestre, intonaco chiaro."""
    return Muro(w, h, "#dcd8ce", 31, 1.4, sole=False)


def edicola(w, h):
    m = Muro(w, h, "#2f4a3c", 32, 0.6, sole=False)
    m.box(0, h - 0.6, w, h, "#a3262a", 0.1, 0.2)
    if w > 4:
        m.scritta("EDICOLA   GIORNALI", w / 2, h - 0.3, 0.26, "#f5efe0")
    m.box(0.1, 0.35, w - 0.1, h - 0.7, "#1e2422", -0.1, 0.0)
    tinte = ("#d9b23c", "#c6443a", "#e9e4d6", "#3f77a8", "#4d8f63", "#d98a9c", "#f0ece2", "#26364f")
    x = 0.18
    while x < w - 0.35:
        for y in np.arange(0.45, h - 1.0, 0.38):
            f = m.box(x, y, x + 0.24, y + 0.32, tinte[m.r.integers(0, 8)], 0.0, 0.0)
            m.box(x + 0.03, y + 0.23, x + 0.21, y + 0.29, tinte[m.r.integers(0, 8)], 0.0, 0.0)
        x += 0.28
    return m


def civico38(w, h):
    """Civico 38: mattoncini chiari, balconi lunghi a destra e a sinistra, finestre piccole nel mezzo."""
    m = Muro(w, h, "#e6dfcd", 21, sole=False)
    m.pietre(0, 7.6, w, h, 0.17, 0.6, 0.022, 0.93)
    m.box(0, 0, w, 7.6, "#cbbfa8")
    m.pietre(0, 0, w, 7.6, 0.6, 1.3, 0.05, 0.88)
    for i, (a, b) in enumerate(((1.0, 4.4), (5.6, 8.4), (10.0, 13.4), (14.2, 17.8), (18.8, 22.2))):
        m.negozio(a, b, 0, 3.7, "#4b4238", fascia=("#1f2428", None, "#5b4636", "#5b4636", "#c9c2b0")[i], insegna=("EDICOLA", None, "BAR", "PANE E DOLCI", None)[i], testo="#f4efe2")
        m.finestra((a + b) / 2, 4.9, 2.6, 1.6, infisso="#e9e6df", ante=3, traverso=False)
    m.box(0, 7.3, w, 7.6, "#ddd5c2", 0.2)
    f = (h - 8.0 - 1.2) / 8
    for p in range(8):
        y = 8.0 + p * f
        for a, b in ((0.9, 9.0), (12.8, w - 0.8)):
            for x in (a + 1.6, a + 4.1, b - 1.4):
                m.finestra(x, y, 1.35, f - 0.75, infisso="#f0eee8", persiane="tapparella", legno="#e4e0d6")
            m.balcone(a, b, y, 1.15, 0.95, "ferro", "#ebe5d6", mensole=False)
        m.finestra(10.9, y + 0.8, 1.7, 1.05, infisso="#efece5", persiane="tapparella", legno=("#e4e0d6", "#8a5a3c", "#c9c2b2")[p % 3], ante=2, traverso=False)
    m.box(0, h - 1.0, w, h, "#ddd5c2", 0.25)
    return m


def civico48(w, h):
    """Civico 48: cemento, due file di logge scure coi parapetti verde petrolio, fasce di vetri e pannelli bordeaux."""
    m = Muro(w, h, "#b3a898", 22, 1.3, sole=False)
    A, B = (0.9, 7.5), (10.3, w - 0.9)
    m.negozio(1.0, 7.4, 0, 4.0, "#cfd4d6", fascia="#2f9aa3", insegna="OGGETTI PER LA CASA", luce=1.4)
    m.negozio(7.9, 9.9, 0, 3.4, "#2b2b2d", luce=0.5)
    m.negozio(10.4, w - 1.0, 0, 4.0, "#6f6a64", fascia="#8f8a80", insegna="PELLETTERIA", luce=1.2)
    m.box(0, 4.0, w, 4.7, "#8d8478", 0.12)
    for y in (4.9, 8.0):                                           # due piani di uffici
        for a, b in (A, B, (7.9, 9.9)):
            m.box(a, y, b, y + 1.9, "#6d2328", -0.12, 0.3)
            n = 3 if b - a > 3 else 1
            for i in range(n):
                x = a + (i + 0.5) * (b - a) / n
                m.finestra(x, y + 0.08, (b - a) / n * 0.72, 1.74, infisso="#7a2a30", rientro=0.2, traverso=False, scuro=1.15, tenda=False)
            m.pietre(a, y + 1.95, b, y + 3.0, 1.05, 0.75, 0.04, 0.9)
    for a, b in (A, B):                                            # parapetto pieno crema
        m.box(a - 0.15, 11.0, b + 0.15, 12.7, "#ded5c4", 0.5)
        for i in range(4):
            x = a + (i + 0.6) * (b - a) / 4.4
            m.box(x, 11.9, x + 0.32, 12.7, "#4d6468", 0.42, 0.2)
    f = (h - 12.7 - 1.4) / 7
    for p in range(7):
        y = 12.7 + p * f
        for a, b in (A, B):
            m.box(a, y + 0.1, b, y + f - 0.35, "#3a3735", -0.45, 0.3)
            for i in range(3):
                m.finestra(a + (i + 0.5) * (b - a) / 3, y + 0.1, (b - a) / 3 - 0.35, f - 0.7, infisso="#565350", rientro=0.5, traverso=False, scuro=0.85)
            m.box(a, y + f - 0.5, b, y + f - 0.12, "#262a2e", 0.1, 0.3)
            if p:
                m.balcone(a - 0.1, b + 0.1, y + 0.12, 0.9, 0.95, "petrolio", "#b9ad9b", mensole=False)
        m.finestra(8.9, y + 0.5, 1.5, 1.5, infisso="#c9c4ba", bordo="#7b4038", largo=0.1, traverso=False)
        m.box(7.75, y, 10.05, y + 0.28, "#cfc3ae", 0.35)
    for x in (7.55, 9.95):
        m.box(x, 4.7, x + 0.28, h, "#c2b6a3", 0.3)
    m.box(0, h - 1.3, w, h, "#e2cfa6", 0.35)
    return m


def _griglia54(m, x0, x1, y0, h, seme, passo=2.15):
    """Telaio nero, vetri e pannelli rossi del civico 54."""
    r = np.random.default_rng(seme)
    n = int(round((x1 - x0) / passo))
    l = (x1 - x0) / n
    f = (h - y0 - 0.5) / 10
    for p in range(10):
        y = y0 + p * f
        for i in range(n):
            a, b = x0 + i * l, x0 + (i + 1) * l
            if i < n / 2 and m.w < 25 or m.w > 25 and i % 6 in (4, 5):        # loggia bianca col parapetto di vetro
                m.box(a, y, b, y + f, "#d5d2ca", -0.4, 0.5)
                m.finestra((a + b) / 2, y + 0.1, l * 0.72, f - 0.65, infisso="#e8e6e0", rientro=0.5, traverso=False)
                m.box(a, y, b, y + 0.9, "#7f94a3", -0.02, 0.1)
                m.box(a, y + 0.86, b, y + 0.95, "#dfe3e4", 0.02, 0.0)
            else:
                m.finestra((a + b) / 2, y + 0.95, l - 0.1, f - 1.0, infisso="#d9dcdc", rientro=0.08, traverso=False, scuro=1.2)
                rossa = r.random() < 0.72 if p > 2 else r.random() < 0.3
                m.box(a, y + 0.1, b, y + 0.9, "#c0302b" if rossa else "#aab4b8", -0.04, 0.2)
            if p == 1 and i % 3 == 1 or p < 2 and r.random() < 0.15:
                m.box(a, y + 0.1, a + 0.45, y + f - 0.1, "#c0302b", 0.0, 0.2)
        m.box(x0, y - 0.06, x1, y + 0.08, "#2b2d30", 0.1, 0.1)
    for i in range(n + 1):
        x = x0 + i * l
        m.box(x - 0.09, y0, x + 0.09, h - 0.4, "#26282b", 0.22, 0.1)


def civico54(w, h):
    m = Muro(w, h, "#d2cec4", 23, 0.8, sole=False)
    m.box(0, 4.3, 1.7, h, "#4b4d50", 0.05)
    m.pietre(0, 4.3, 1.7, h, 1.2, 1.7, 0.03, 0.85)
    m.box(1.7, 4.3, 2.1, h, "#e6e3dc", 0.1)
    _griglia54(m, 2.2, w - 0.1, 4.6, h, 5)
    m.box(0, 3.9, w, 4.6, "#1f1f21", 0.2, 0.2)
    m.box(0, 0, 2.0, 3.9, "#b9b2a4")
    m.portone(1.05, 1.3, 2.6, arco=False, legno="#a5642e", bordo="#cfc8ba", largo=0.15)
    for i in range(3):
        a = 2.3 + i * (w - 2.5) / 3
        m.negozio(a, a + (w - 2.5) / 3 - 0.3, 0, 3.8, "#2a2a2c", luce=1.5)
        m.scritta(("CAFFETTIERE", "CASALINGHI", "REGALI")[i], a + (w - 2.5) / 6, 4.25, 0.34, "#e6ddcc")
    m.box(0, h - 0.5, w, h, "#3a3c3f", 0.4)
    return m


def civico54_lato(w, h):
    m = Muro(w, h, "#d2cec4", 24, 0.8, sole=False)
    _griglia54(m, 0.1, w - 0.1, 4.6, h, 9)
    m.box(0, 3.9, w, 4.6, "#1f1f21", 0.2, 0.2)
    n = 7
    for i in range(n):
        a = 0.2 + i * (w - 0.3) / n
        m.negozio(a, a + (w - 0.3) / n - 0.35, 0, 3.8, "#2a2a2c", luce=1.4)
        m.scritta(("SCARPE", "PROFUMERIA", "MODA", "BORSE", "OTTICA", "INTIMO", "LIBRI")[i], a + (w - 0.3) / n / 2, 4.25, 0.32, "#e6ddcc")
    m.box(0, h - 0.5, w, h, "#3a3c3f", 0.4)
    return m


def torre89(w, h, assi=5, seme=25):
    """La torre all'angolo con Via Sparano: pietra grigia, costole nere, finestre coi telai blu."""
    m = Muro(w, h, "#a3a196", seme, sole=False)
    base = 5.0
    m.pietre(0, base, w, h, 0.32, 0.55, 0.06, 0.88)
    f = (h - base - 0.9) / 9
    l = w / assi
    for p in range(9):
        y = base + 0.15 + p * f
        for i in range(assi):
            x = (i + 0.5) * l
            m.box(x - 1.2, y, x + 1.2, y + f - 0.4, "#3f62a6", 0.06, 0.1)
            m.finestra(x, y + 0.85, 2.22, f - 1.35, infisso="#d5dae0", rientro=0.1, traverso=False, tenda=True)
            m.box(x - 1.1, y + 0.08, x + 1.1, y + 0.78, "#34404f", -0.02, 0.1)
            m.box(x - 1.1, y + 0.4, x + 1.1, y + 0.44, "#7d8da6", 0.0, 0.1)
    for i in range(assi + 1):
        x = min(max(0.0, i * l - 0.16), w - 0.32)
        m.box(x, base - 0.1, x + 0.32, h - 0.5, "#1f2123", 0.38, 0.1)
    m.box(0, 0, w, base - 0.1, "#cdc6b8", 0.1)
    for i in range(assi):
        a = i * l + 0.45
        m.negozio(a, a + l - 0.9, 0, base - 0.5, "#8d9190", fascia="#4b5a57" if i != assi // 2 else None, luce=1.5 if i != assi // 2 else 0.6,
                  insegna={0: "MODA", 1: "INTIMO", 3: "CASA", 4: "UOMO"}.get(i))
    m.box(0, h - 0.6, w, h, "#8a8880", 0.3)
    return m


def torre89_lato(w, h):
    return torre89(w, h, 5, 26)


def rosa(w, h, seme=27):
    """Palazzo rosa di due piani: bugnato color salmone, cornici crema, persiane scure."""
    m = Muro(w, h, "#c98a70", seme, sole=False)
    b = "#e3cfa8"
    n = 5 if w < 33 else 6
    ax = [3.4 + i * (w - 6.8) / (n - 1) for i in range(n)]
    m.bugnato(0, 0, w, 9.6, 0.42, "#d28d68", scuro=0.8)
    m.box(0, 0, w, 1.1, "#d6cdbd", 0.05)
    m.pietre(0, 0, w, 1.1, 0.55, 1.0, 0.05, 0.86)
    for i, x in enumerate(ax):
        if i == 2:
            m.portone(x, 2.2, 3.7, legno="#6b3222", bordo="#f0ebe0", largo=0.26)
        else:
            m.negozio(x - 1.15, x + 1.15, 0, 3.6, "#2a2624", arco=i % 2 == 0, fascia=None if i % 2 == 0 else "#1f1f22", insegna=None if i % 2 == 0 else "BAR")
        m.finestra(x, 5.35, 1.15, 2.75, bordo=b, largo=0.14, infisso="#f2f0ea")
        m.balcone(x - 1.05, x + 1.05, 5.35, 0.55, 0.95, pietra=b)
        m.finestra(x, 10.2, 1.25, 2.7, bordo=b, largo=0.14, persiane="aperte", legno="#3d2222")
        m.balcone(x - 1.45, x + 1.45, 10.2, 0.85, 1.0, pietra=b, fiori=i in (3, 4))
        for s in (-1, 1):
            m.conci(x + s * 1.75 - 0.25, x + s * 1.75 + 0.25, 10.1, h - 2.0, b, 0.36, s)
    for x in (0, w * 0.5 + 2.2, w - 0.9):
        m.box(x, 0, x + 0.9, h - 1.6, "#dcc8a2", 0.08)
    m.cornice(9.45, 10.05, b, 0.22)
    m.cornice(h - 1.7, h, b, 0.75, dentelli=0.42)
    return m


def rosa_lato(w, h):
    return rosa(w, h, 28)


def pietra_antica(w, h, seme=29, portone=2, ax=None):
    """Il palazzo vecchio di pietra grigia col portone ad arco e gli occhi di bue."""
    m = Muro(w, h, "#ab9e86", seme, 1.7, sole=False)
    chiara = "#c9beaa"
    ax = ax or [4.9, 12.1, 19.4, 27.0, 33.4]
    m.pietre(0, 5.0, w, h - 1.2, 0.32, 0.75, 0.075, 0.84)
    m.box(0, 0, w, 4.8, "#d3cabb", 0.03)
    m.pietre(0, 0, w, 4.8, 1.15, 2.3, 0.03, 0.88)
    if portone is not None:
        c = ax[portone]
        m.bugnato(c - 3.4, 0, c + 3.4, h - 1.3, 0.46, "#a2947c", giunti=1.1, scuro=0.78)
        m.portone(c, 2.9, 4.6, legno="#33302e", bordo="#b8ab95", largo=0.42)
        for x in (c - 4.3, c + 4.3):
            p = [(x + 0.42 * np.cos(t), 6.6 + 0.32 * np.sin(t)) for t in np.linspace(0, 6.28, 28)]
            m.forma([(x + 0.55 * np.cos(t), 6.6 + 0.45 * np.sin(t)) for t in np.linspace(0, 6.28, 28)], chiara, 0.05)
            m.forma(p, "#26221e", -0.3, 0.1)
    for i, x in enumerate(ax):
        blu = i >= 2
        if i != portone:
            m.negozio(x - 1.15, x + 1.15, 0, 3.4, "#5a3626", fascia="#26343c" if i in (3, 4) else None, insegna="CAFFE'" if i == 3 else "PUB" if i == 4 else None)
            m.finestra(x, 5.4, 1.35, 2.75, bordo="#9a8d76", largo=0.18, cappello="piano", persiane="aperte" if blu else "chiuse", legno="#2e2f38" if blu else "#5c4630")
        else:
            m.finestra(x, 5.75, 1.15, 2.1, bordo="#9a8d76", largo=0.12, infisso="#e6e8ea")
            m.balcone(x - 1.4, x + 1.4, 5.75, 0.6, 1.0, pietra="#a69a85")
        m.finestra(x, 10.1, 1.35, 2.6, bordo=chiara, largo=0.2, cappello="timpano" if i == portone else "piano", persiane="aperte" if blu else "chiuse", legno="#2e2f38" if blu else "#6d4a35")
        m.balcone(x - (3.0 if i == portone else 1.6), x + (3.0 if i == portone else 1.6), 10.1, 0.9, 1.0, pietra="#a69a85", fiori=blu)
    if len(ax) == 5:
        m.balcone(ax[0] - 1.7, ax[1] + 1.7, 5.4, 0.9, 1.0, pietra="#a69a85")
        m.balcone(ax[3] - 1.6, ax[4] + 1.6, 5.4, 0.9, 1.0, pietra="#a69a85")
    m.cornice(9.3, 9.75, "#b3a78f", 0.16)
    m.conci(0, 1.5, 4.9, h - 1.3, "#a89b83", 0.46, 1, 0.75)
    m.conci(w - 1.5, w, 4.9, h - 1.3, "#a89b83", 0.46, -1, 0.75)
    m.cornice(h - 1.3, h, "#8f846f", 0.75, dentelli=0.4)
    return m


def pietra_lato(w, h):
    return pietra_antica(w, h, 30, None, [3.6, 10.0, 16.6, 23.0])


# nome: (funzione, titolo, a = spigolo sinistro guardando il muro, b = destro, quote z, altro)
MURI = {
    "economia": (economia, "97, Palazzo dell'Economia", (-687.03, 322.43), (-646.84, 323.30), (2.40, 19.24)),
    "crema": (crema, "casa crema", (-646.84, 323.41), (-630.07, 322.65), (2.38, 16.56)),
    "arancio_moderno": (arancio_moderno, "palazzo arancione moderno", (-630.07, 322.73), (-616.76, 322.10), (2.34, 20.34)),
    "liberty": (liberty_bianco, "palazzo avorio con la balaustra", (-616.76, 322.15), (-600.36, 321.88), (2.31, 22.82)),
    "crema_verde": (crema_verde, "angolo Via Petrone", (-600.36, 321.88), (-585.61, 322.19), (2.18, 22.20)),
    "bianco_angolo": (bianco_angolo, "palazzo bianco", (-571.95, 322.54), (-552.60, 324.72), (1.77, 19.30)),
    "bianco_lungo": (bianco_lungo, "palazzo bianco lungo", (-552.57, 324.62), (-527.47, 329.72), (1.38, 19.30)),
    "rosso": (rosso, "palazzo rosso", (-527.47, 329.72), (-519.98, 331.27), (1.26, 20.86)),
    "portici": (crema_portici, "crema con le porte ad arco", (-519.98, 331.27), (-496.50, 335.46), (0.86, 18.59)),
    "beige": (beige_scuri, "beige con le persiane scure", (-496.50, 335.46), (-487.12, 336.11), (0.74, 18.20)),
    "fiori": (beige_fiori, "balconi coi fiori", (-487.11, 336.00), (-476.06, 337.14), (0.56, 16.82)),
    "bianco_archi": (bianco_archi, "bianco", (-476.06, 337.14), (-463.31, 337.98), (0.36, 19.62)),
    "arancio": (arancio, "arancione", (-463.32, 338.09), (-449.22, 338.89), (0.15, 16.41)),
    "pesca": (pesca, "angolo Strada San Benedetto", (-449.23, 339.00), (-435.71, 340.52), (0.11, 19.88)),
    "dietro": (crema_dietro, "crema dietro ai negozi", (-430.50, 339.95), (-412.46, 338.58), (0.02, 19.51)),
    "magazzino": (magazzino, "negozi bassi", (-428.45, 315.47), (-388.62, 318.85), (-0.24, 7.42)),
    "bianco_angolo_lato": (bianco_angolo_lato, "palazzo bianco, Via Petrone", (-571.26, 335.52), (-571.95, 322.54), (1.90, 19.30)),
    "pesca_lato": (pesca_lato, "angolo, lato di Strada San Benedetto", (-435.61, 340.62), (-434.31, 353.37), (0.11, 19.88)),
    "dietro_est": (crema_dietro, "palazzo dietro ai negozi, verso il Ferrarese", (-415.14, 333.62), (-389.05, 330.85), (-0.2, 19.45)),
    "dietro_lato": (crema_dietro, "crema dietro ai negozi, fianco", (-428.58, 350.47), (-430.50, 339.95), (0.02, 19.51)),
    "magazzino_lato": (magazzino, "negozi bassi, Strada San Benedetto", (-430.55, 334.78), (-428.45, 315.47), (-0.09, 7.08)),
    "civico22": (civico22, "22-24-26 (foto vera)", (-436.26, 289.12), (-456.84, 287.58), (0.08, 24.80)),
    "civico22_lato": (civico22_lato, "22, lato di Via Melo (foto vera)", (-435.18, 276.52), (-436.26, 289.12), (0.08, 24.80)),
    "giallo28": (giallo28, "28", (-456.86, 287.60), (-493.65, 284.82), (0.14, 28.07)),
    "civico38": (civico38, "38", (-508.45, 283.76), (-531.38, 282.02), (0.56, 32.86)),
    "civico48": (civico48, "48", (-531.38, 281.24), (-549.13, 280.01), (1.04, 34.83)),
    "civico54": (civico54, "54", (-549.13, 280.01), (-566.34, 278.84), (1.30, 35.31)),
    "civico54_lato": (civico54_lato, "54, lato di Via Sparano", (-566.34, 278.84), (-564.20, 247.58), (1.30, 35.31)),
    "torre89": (torre89, "torre dell'angolo Via Sparano", (-582.54, 277.71), (-601.31, 276.40), (1.89, 35.03)),
    "torre89_lato": (torre89_lato, "torre, lato di Via Sparano", (-581.24, 260.56), (-582.65, 277.70), (1.89, 35.03)),
    "giallo28_lato": (giallo28_lato, "28, lato di Via Argiro", (-493.66, 284.82), (-491.90, 258.59), (0.14, 28.07)),
    "civico38_lato": (civico38_lato, "38, lato di Via Argiro", (-505.04, 240.33), (-508.45, 283.76), (0.56, 32.86)),
    "cieco": (cieco, "torre, fianco cieco", (-601.31, 276.29), (-600.75, 269.58), (17.9, 35.03)),
    "cieco2": (cieco, "torre, fianco cieco dietro", (-608.84, 269.03), (-608.16, 258.41), (17.9, 35.03)),
    "cieco3": (cieco, "torre, dietro verso il Corso", (-600.75, 269.58), (-608.84, 269.03), (17.9, 35.03)),
    "edicola": (edicola, "edicola", (-529.74, 287.38), (-535.18, 286.92), (1.10, 4.0)),
    "edicola_dietro": (edicola, "edicola, dietro", (-535.06, 284.40), (-529.62, 284.80), (1.10, 4.0)),
    "edicola_est": (edicola, "edicola, fianco", (-529.62, 284.80), (-529.74, 287.38), (1.10, 4.0)),
    "edicola_ovest": (edicola, "edicola, fianco", (-535.18, 286.92), (-535.06, 284.40), (1.10, 4.0)),
    "pietra_ovest": (pietra_lato, "palazzo antico, verso il Piccinni", (-682.67, 270.65), (-680.63, 244.50), (2.07, 17.76)),
    "rosa": (rosa, "66, palazzo rosa", (-601.32, 276.40), (-632.51, 274.05), (2.00, 18.10)),
    "rosa_lato": (rosa_lato, "palazzo rosa, Via Andrea da Bari", (-632.50, 273.94), (-629.98, 239.63), (2.00, 18.10)),
    "pietra": (pietra_antica, "76, palazzo antico di pietra", (-644.78, 273.57), (-682.67, 270.65), (2.07, 17.76)),
    "pietra_lato": (pietra_lato, "palazzo antico, Via Andrea da Bari", (-642.70, 247.03), (-644.66, 273.57), (2.07, 17.76)),
}


# spigoli liberi: il pannello sta 14 cm davanti al muro, li' si allunga di altrettanto per toccare quello del fianco
SPIGOLI = {"a": ("pietra", "pietra_ovest", "rosa_lato", "torre89", "civico54_lato", "civico38", "giallo28_lato", "civico22", "bianco_angolo", "pesca_lato",
                 "magazzino", "dietro", "economia", "edicola", "edicola_dietro", "edicola_est", "edicola_ovest"),
           "b": ("pietra", "pietra_lato", "rosa", "torre89_lato", "civico54", "civico38_lato", "giallo28", "civico22_lato", "bianco_angolo_lato", "pesca",
                 "magazzino_lato", "dietro_lato", "crema_verde", "edicola", "edicola_dietro", "edicola_est", "edicola_ovest")}


def fai(nome):
    fn, titolo, a, b, z = MURI[nome]
    l = float(np.hypot(a[0] - b[0], a[1] - b[1]))
    ux, uy = (b[0] - a[0]) / l * 0.14, (b[1] - a[1]) / l * 0.14
    if nome in SPIGOLI["a"]:
        a = (round(a[0] - ux, 2), round(a[1] - uy, 2))
    if nome in SPIGOLI["b"]:
        b = (round(b[0] + ux, 2), round(b[1] + uy, 2))
    m = fn(float(np.hypot(a[0] - b[0], a[1] - b[1])), z[1] - z[0])
    foto = isinstance(m, Image.Image)
    img = m if foto else m.finisci()
    if foto:
        img = img.resize((img.width // 4 * 4, img.height // 4 * 4), Image.LANCZOS)
    img.save(USCITA / ("corso_%s.webp" % nome), quality=88)
    riga = {"nome": "Corso VE, " + titolo, "foto": "corso_" + nome, "a": list(a), "b": list(b), "z": list(z), "stacco": 0.14,
            "togli": 1.9, "giu": 0.5, "su": 0.9}
    if foto:
        return nome, img.size, riga
    for c in m.balconi:
        c["z"] = round(c["z"] + z[0], 2)
    if m.balconi:
        riga["balconate"] = m.balconi
    if m.luci and "edicola" not in nome:
        riga["luci"] = [[l[0], round(l[1] + z[0], 2), l[2], l[3]] for l in m.luci]   # le legge citta_viva.py
    return nome, img.size, riga


def ringhiere():
    """Le ringhiere dei balconi in una sola immagine: 5 fasce, ognuna un metro di parapetto che si ripete."""
    from PIL import ImageDraw
    n = 256
    o = Image.new("RGBA", (n, n * 5), (0, 0, 0, 0))
    d = ImageDraw.Draw(o)
    for k, col in enumerate(((34, 32, 31), (240, 235, 224), (74, 100, 106), (122, 92, 58), (150, 178, 190))):
        y = k * n
        d.rectangle([0, y, n, y + n], fill=col + (0,))
        if k == 1:                                                 # balaustra di pietra
            for i in range(4):
                x = 32 + i * 64
                p = [(x - 13, 205), (x - 9, 190), (x - 20, 160), (x - 20, 130), (x - 9, 90), (x - 13, 60)]
                d.polygon([(a, y + b) for a, b in p] + [(2 * x - a, y + b) for a, b in reversed(p)], fill=col + (255,))
                d.line([(x + 9, y + 75), (x + 14, y + 150)], fill=(190, 184, 172, 255), width=7)
            d.rectangle([0, y + 8, n, y + 58], fill=col + (255,))
            d.rectangle([0, y + 44, n, y + 58], fill=(196, 190, 178, 255))
            d.rectangle([0, y + 204, n, y + 248], fill=(226, 220, 208, 255))
            continue
        if k == 4:
            d.rectangle([0, y + 20, n, y + 236], fill=col + (120,))
        passo, l = {0: (32, 6), 2: (22, 7), 3: (22, 7), 4: (128, 6)}[k]
        for x in range(passo // 2, n, passo):
            d.rectangle([x - l // 2, y + 10, x + l // 2, y + 246], fill=col + (255,))
        if k == 0:
            for x in range(32, n, 64):                             # riccioli
                d.ellipse([x - 13, y + 120, x + 13, y + 146], outline=col + (255,), width=5)
        for a in (8, 226):
            d.rectangle([0, y + a, n, y + a + 10], fill=col + (255,))
    o.save(USCITA / "corso_ringhiere.webp", lossless=True, exact=True)


def pianta(n):
    """Contorno del palazzo n della mappa (mappe/largo_adua/mappa.json)."""
    d = json.loads((QUI.parent / "mappe" / "largo_adua" / "mappa.json").read_text(encoding="utf-8"))
    return d["poligoni"][n]["p"]


# palazzi che nella mappa sono piu' alti o piu' bassi del vero
ABBASSA = [
    {"nome": "Corso VE, bianco lungo: il cornicione vero e' a 18 m", "da": 23.64, "a": 19.2, "pulisci": 17.5, "margine": 1.3, "filo": 0.35, "pianta": pianta(409)},
    {"nome": "Corso VE, beige: 17 m", "da": 23.64, "a": 18.1, "pulisci": 16.5, "margine": 1.3, "filo": 0.35, "pianta": pianta(399)},
    {"nome": "Corso VE, palazzo rosa: due piani, 16 m", "da": 25.13, "a": 18.0, "pulisci": 16.5, "margine": 1.3, "filo": 0.35, "pianta": pianta(198)},
]
ABBASSA.append({"nome": "Corso VE, edicola: era alta come un palazzo", "da": 7.16, "a": 3.9, "pulisci": 3.0, "margine": 0.8, "filo": 0.35, "pianta": pianta(774)})
VOLUMI = [
    {"nome": "Corso VE, bianco d'angolo", "pianta": pianta(114), "z": [11.6, 19.2], "muro": [0.9, 0.88, 0.83], "tetto": [0.72, 0.68, 0.62]},
    {"nome": "Corso VE, civico 22", "pianta": pianta(83), "z": [15.7, 24.7], "muro": [0.74, 0.68, 0.61], "tetto": [0.6, 0.57, 0.53]},
]


# i chioschi inventati della mappa automatica diventano i dehors veri: ombrelloni bianchi, tavolini e siepi in vaso
CHIOSCHI = [(-567.38, 319.45, 2.30), (-555.46, 320.90, 2.11), (-543.54, 322.35, 1.92), (-531.70, 324.80, 1.74), (-519.85, 327.25, 1.55),
            (-508.01, 329.70, 1.36), (-496.13, 331.65, 1.18), (-484.21, 333.10, 0.99), (-472.24, 334.06, 0.79), (-460.28, 335.01, 0.60),
            (-448.28, 335.47, 0.44)]


def ombrelloni():
    ux, uy = np.cos(np.radians(5.1)), np.sin(np.radians(5.1))
    o = []
    for x, y, z in CHIOSCHI:
        p = [(round(float(x + s * 3.3 * ux - 2.5 * uy), 2), round(float(y + s * 3.3 * uy + 2.5 * ux), 2)) for s in (-1, 1)]
        o.append({"nome": "Corso VE, dehors", "a": list(p[0]), "b": list(p[1]), "z": [z, z + 3.6], "togli": 5.2})
    return o


def scrivi_json(righe):
    """Cambia solo le righe "Corso VE" (e il vecchio lato di Via Sparano del civico 54) lasciando il resto com'e'."""
    p = USCITA / "facciate.json"
    t = p.read_bytes().decode("utf-8")
    fine = "\r\n" if "\r\n" in t else "\n"
    j = json.loads(t)
    vecchie = {m["foto"]: m for m in j["muri"] if m["nome"].startswith("Corso VE")}
    vecchie.update({r["foto"]: r for r in righe})
    j["muri"] = [m for m in j["muri"] if not m["nome"].startswith("Corso VE") and not (m["foto"] == "corso22" and m["a"] == [-566.34, 278.84])]
    j["muri"] += [vecchie["corso_" + n] for n in MURI if "corso_" + n in vecchie] + [m for k, m in vecchie.items() if not k.startswith("corso_")]
    for chiave, nuove in (("abbassa", ABBASSA), ("volumi", VOLUMI), ("ombrelloni", ombrelloni())):
        j[chiave] = [d for d in j.get(chiave, []) if not d["nome"].startswith("Corso VE")] + nuove
    righe_ = []
    for k, v in j.items():                                         # stesso formato di prima: un muro per riga
        if isinstance(v, list) and v and isinstance(v[0], dict):
            righe_.append(' "%s": [%s' % (k, fine) + ("," + fine).join("  " + json.dumps(d, ensure_ascii=False) for d in v) + fine + " ]")
        else:
            righe_.append(' "%s": %s' % (k, json.dumps(v, ensure_ascii=False)))
    p.write_bytes(("{" + fine + ("," + fine).join(righe_) + fine + "}" + fine).encode("utf-8"))


if __name__ == "__main__":
    solo = next((a.split("=")[1].split(",") for a in sys.argv if a.startswith("--solo=")), None)
    nomi = [n for n in MURI if not solo or n in solo]
    ringhiere()
    righe = []
    with ProcessPoolExecutor(4) as e:
        for nome, dim, riga in e.map(fai, nomi):
            print("%-18s %4d x %4d  balconi %d" % (nome, *dim, len(riga.get("balconate", []))))
            righe.append(riga)
    if "--niente_json" not in sys.argv:
        scrivi_json(righe)
