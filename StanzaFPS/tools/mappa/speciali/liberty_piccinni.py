# PALAZZO SPECIALE: PALAZZO LIBERTY all'angolo Corso Cavour / Via Piccinni (P145; viste di Google Earth 3D,
# "/dettagli P145"). Bianco crema con i RIQUADRI OCRA intorno alle finestre dei piani alti, piano terra di pietra
# a bugne con le vetrine AD ARCO, fascia marcapiano, balconi con la ringhiera di ferro al primo piano (e a campate
# alterne al secondo), ultimo piano con le finestre ad arco dentro un riquadro ocra, CORNICIONE su mensole e
# parapetto; sul tetto un'altana bianca con le arcate. Niente numeri casuali.
from mappa.base import *
from mappa.palazzi import ringhiera

PUNTO = (-370.4, 211.8)
H = 18.6
PT = 4.6                                   # piano terra di pietra
PIANI = (5.3, 9.1, 12.9)                   # quota dei tre piani (finestre)
PASSO = 3.5
CREMA = (0.90, 0.87, 0.80)
OCRA = (0.66, 0.30, 0.08)                  # riquadri (scurito e saturo: il render slava)
PIETRA = (0.76, 0.72, 0.64)


def pianta():
    return [tuple(v) for v in next(q for q in EDIFICI if dentro(PUNTO, q["p"]))["p"]]


def _muri(p):
    for i in range(len(p)):
        a, b = Vector(p[i]), Vector(p[(i + 1) % len(p)])
        d = b - a; L = d.length
        if L < 0.5: continue
        d.normalize()
        yield a, d, Vector((d.y, -d.x)), L


def _arco(c0, d, fu, zc, r, prof, u, n=6, spess=0.3):
    """Archetto di conci sopra un'apertura (centro c0, imposta a zc, raggio r)."""
    rot = math.atan2(d.y, d.x)
    for j in range(n):
        an = (j + 0.5) * math.pi / n
        q = c0 + d * (r * math.cos(an)) + fu * prof
        U[u].pezzo((q.x, q.y, zc + r * math.sin(an)), (r * 3.2 / n + 0.05, 0.2, spess), rot, 0)


def _lunetta(c0, d, fu, zc, r, prof, u):
    """Vetro (o riquadro) a mezzo cerchio, a strisce orizzontali."""
    rot = math.atan2(d.y, d.x); q = c0 + fu * prof
    for j in range(4):
        w = 2 * r * math.cos((j + 0.5) * math.pi / 8)
        U[u].pezzo((q.x, q.y, zc + (j + 0.5) * r / 4), (w, 0.05, r / 4 + 0.02), rot)


def _finestra(c0, d, fu, z, rot, arco=False):
    q = c0 + fu * 0.06
    U["finestra"].pezzo((q.x, q.y, z + 1.2), (1.2, 0.05, 2.4), rot)
    for s in (-1, 1):                                                  # stipiti bianchi
        q = c0 + d * (s * 0.68) + fu * 0.07
        U["cornice_liberty_p"].pezzo((q.x, q.y, z + 1.2), (0.16, 0.12, 2.5), rot)
    q = c0 + fu * 0.12
    U["cornice_liberty_p"].pezzo((q.x, q.y, z - 0.05), (1.6, 0.26, 0.12), rot)          # davanzale
    if arco:
        _lunetta(c0, d, fu, z + 2.4, 0.6, 0.06, "finestra")
        _arco(c0, d, fu, z + 2.4, 0.72, 0.1, "cornice_liberty_p", 7, 0.22)
    else:
        q = c0 + fu * 0.12
        U["cornice_liberty_p"].pezzo((q.x, q.y, z + 2.55), (1.7, 0.24, 0.22), rot)      # architrave
        q = c0 + fu * 0.1                                               # fregio floreale sopra
        U["cornice_liberty_p"].palla((q.x, q.y, z + 2.95), 0.22, sq=0.8)


def _facciata(a, d, fu, L):
    rot = math.atan2(d.y, d.x); mid = a + d * (L / 2)
    if in_edificio(tuple(mid + fu * 1.5)): return
    # piano terra: pietra a bugne, vetrine ad arco
    q = mid + fu * 0.05
    U["pietra_liberty"].pezzo((q.x, q.y, PT / 2), (L, 0.1, PT), rot)
    for z in [0.8 + 0.55 * k for k in range(7)]:
        q = mid + fu * 0.11
        U["pietra_liberty_bugne"].pezzo((q.x, q.y, z), (L, 0.04, 0.06), rot)
    for z, hh, sp in ((PT, 0.4, 0.35), (PT + 0.4, 0.15, 0.2), (H - 1.25, 0.25, 0.45), (H - 1.0, 0.35, 0.8)):
        q = mid + fu * (sp / 2)
        U["cornice_liberty_p"].pezzo((q.x, q.y, z + hh / 2), (L + sp, sp, hh), rot)
    # mensole sotto il cornicione
    t = 0.5
    while t < L - 0.3:
        q = a + d * t + fu * 0.25
        U["cornice_liberty_p"].pezzo((q.x, q.y, H - 1.55), (0.18, 0.5, 0.5), rot)
        t += 0.85
    # parapetto con i riquadri ocra
    q = mid + fu * 0.04
    U["facciata_liberty"].pezzo((q.x, q.y, H + 0.0), (L, 0.08, 1.3), rot)
    if L < 3.0: return
    n = max(1, int(L // PASSO)); passo = L / n
    for k in range(n):
        c0 = a + d * (passo * (k + 0.5))
        # vetrina ad arco con la cornice di pietra
        q = c0 + fu * 0.12
        U["vetrina_liberty"].pezzo((q.x, q.y, 1.6), (2.0, 0.05, 3.0), rot)
        _lunetta(c0, d, fu, 3.1, 1.0, 0.12, "vetrina_liberty")
        _arco(c0, d, fu, 3.1, 1.2, 0.16, "pietra_liberty", 7, 0.35)
        if k > 0:                                                       # lesene ocra tra le campate dei piani alti
            q = a + d * (passo * k) + fu * 0.05
            U["ocra_liberty"].pezzo((q.x, q.y, (PT + 0.6 + H - 1.3) / 2), (0.5, 0.1, H - 1.3 - PT - 0.6), rot)
        for f, z in enumerate(PIANI):
            if f >= 1:                                                  # riquadro ocra intorno alla finestra
                q = c0 + fu * 0.03
                alto = 3.4 if f == 2 else 2.95
                U["ocra_liberty"].pezzo((q.x, q.y, z - 0.2 + alto / 2), (2.1, 0.06, alto), rot)
            _finestra(c0, d, fu, z, rot, arco=(f == 2))
            if f == 0 or (f == 1 and k % 2 == 0):
                cb = c0 + fu * 0.45
                U["cornice_liberty_p"].pezzo((cb.x, cb.y, z - 0.1), (2.0, 0.95, 0.16), rot)
                for s in (-0.7, 0.7):                                   # mensoline del balcone
                    qm = c0 + d * s + fu * 0.3
                    U["cornice_liberty_p"].pezzo((qm.x, qm.y, z - 0.45), (0.16, 0.5, 0.5), rot)
                ringhiera(c0, d, fu, rot, z)


def _altana(p):
    """Altana bianca sul tetto con tre archi per lato, verso l'angolo su Corso Cavour."""
    a, d, fu, L = max(_muri(p), key=lambda m: m[3])
    c = a + d * (L * 0.72) - fu * 4.0
    rot = math.atan2(d.y, d.x)
    U["facciata_liberty"].cubo((c.x, c.y, H), (6.0, 4.2, 0.4), rot)
    for s in (-1, 1):
        for t in (-1, 1):
            q = c + d * (s * 2.8) + fu * (t * 1.9)
            U["facciata_liberty"].cubo((q.x, q.y, H + 0.4), (0.4, 0.4, 2.6), rot)
    for s in (-1, 1):
        q = c + fu * (s * 1.9)
        _arco(q, d, fu * s, H + 2.0, 0.9, 0.0, "facciata_liberty", 6, 0.3)
        _arco(q + d * 1.85, d, fu * s, H + 2.2, 0.75, 0.0, "facciata_liberty", 6, 0.25)
        _arco(q - d * 1.85, d, fu * s, H + 2.2, 0.75, 0.0, "facciata_liberty", 6, 0.25)
    U["facciata_liberty"].cubo((c.x, c.y, H + 3.0), (6.3, 4.5, 0.35), rot)
    U["coppi_liberty"].pezzo((c.x, c.y, H + 3.55), (6.0, 4.2, 0.6), rot)


def costruisci():
    p = pianta()
    if area(p) < 0: p = p[::-1]
    for k, col in (("facciata_liberty", CREMA), ("cornice_liberty_p", (0.95, 0.93, 0.88)), ("ocra_liberty", OCRA),
                   ("pietra_liberty", PIETRA), ("pietra_liberty_bugne", (0.55, 0.52, 0.46)),
                   ("coppi_liberty", (0.55, 0.22, 0.10))):
        U[k] = Unione(k if not k.startswith("coppi") else "tetto_coppi_liberty", col)
    U["vetrina_liberty"] = Unione("vetrina_liberty", (0.07, 0.09, 0.10), rough=0.15)
    U["facciata_liberty"].prisma(p, 0.0, H, tetto=U["tetto"])
    for a, d, fu, L in _muri(p):
        _facciata(a, d, fu, L)
    for i in range(len(p)):
        A, B = p[i - 1], p[i]
        if (Vector(A) - Vector(B)).length > 0.5:
            U["cornice_liberty_p"].nastro([tuple(A), tuple(B)], 0.25, H + 0.65, H + 0.8)
    _altana(p)
