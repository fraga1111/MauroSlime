# PALAZZO SPECIALE: il PERGOLATO di legno del mercato del pesce sul Molo San Nicola ('N Ddèrr'a La Lanze,
# mappe/dettagli/1 foto 1 e 4). Lungo 64 m e largo 6,5 m: pali di legno scuro coi graffiti alla base,
# travi, tetto di tavole, fascia di legno in cima ai due lati lunghi. Sotto si cammina.
# Pianta presa da OSM; PALAZZI_RITOCCHI la toglie a palazzi.py. Niente numeri casuali.
from mappa.base import *

NOME = "La Lanze"     # (parte del) nome in OSM
ALTO = 3.7            # sotto la fascia in cima
PASSO_PALI = 4.6


def _rettangolo():
    q = next(q for q in EDIFICI if NOME in (q.get("nome") or ""))
    p = [Vector(v) for v in q["p"]]
    lati = sorted(((p[(i + 1) % len(p)] - p[i]).length, i) for i in range(len(p)))
    i = lati[-1][1]                                   # il lato più lungo
    a = p[i]; d = p[(i + 1) % len(p)] - a; L = d.length; d.normalize()
    larg = lati[0][0]
    dentro_v = Vector((-d.y, d.x))                    # antiorario: l'interno è a sinistra
    if not dentro(tuple(a + d * (L / 2) + dentro_v * (larg / 2)), q["p"]): dentro_v = -dentro_v
    return a, d, dentro_v, L, larg


def pianta():
    a, d, n, L, w = _rettangolo()
    return [tuple(a), tuple(a + d * L), tuple(a + d * L + n * w), tuple(a + n * w)]


def costruisci():
    U["legno_pergola"] = Unione("legno_pergola", (0.20, 0.13, 0.08), rough=0.9)
    U["tetto_pergola"] = Unione("tetto_pergola", (0.64, 0.66, 0.66), rough=0.9)   # lamiere grigio chiaro (Earth 105)
    U["tetto_pergola_scuro"] = Unione("tetto_pergola_scuro", (0.50, 0.53, 0.55), rough=0.9)
    U["grata_pergola"] = Unione("grata_pergola", (0.12, 0.12, 0.13), rough=0.9)
    U["graffiti_base"] = Unione("legno_graffiti", (0.62, 0.58, 0.52))      # parte bassa dei pali, scarabocchiata
    a, d, n, L, w = _rettangolo()
    rot = math.atan2(d.y, d.x)
    k = int(L // PASSO_PALI)
    passo = L / k
    for s in (0.35, w - 0.35):                       # due file di pali
        for j in range(k + 1):
            c = a + d * (j * passo) + n * s
            U["legno_pergola"].cubo((c.x, c.y, 1.4), (0.42, 0.42, ALTO - 1.4), rot)
            U["graffiti_base"].cubo((c.x, c.y, 0.0), (0.44, 0.44, 1.4), rot)
            OSTACOLI.append((c.x, c.y, 0.5))
        m = a + d * (L / 2) + n * s                   # trave lunga + fascia alta (quella con le scritte)
        U["legno_pergola"].pezzo((m.x, m.y, ALTO + 0.2), (L + 0.6, 0.35, 0.4), rot)
        U["legno_pergola"].pezzo((m.x, m.y, ALTO + 0.75), (L + 0.6, 0.12, 0.7), rot)
    for j in range(int(L // 1.2) + 1):                # travetti di traverso
        c = a + d * (j * L / int(L // 1.2)) + n * (w / 2)
        U["legno_pergola"].pezzo((c.x, c.y, ALTO + 0.5), (0.14, w + 0.4, 0.2), rot)
    # tetto di LAMIERE (Google Earth 3D, viste 105 e 117): fasce da ~6 m di due grigi diversi, nervature di
    # traverso e qua e là le grate scure di aerazione
    nf = max(1, int(round(L / 6.0))); lf = (L + 0.6) / nf
    for j in range(nf):
        cj = a + d * (-0.3 + lf * (j + 0.5)) + n * (w / 2)
        U["tetto_pergola" if j % 3 != 1 else "tetto_pergola_scuro"].pezzo((cj.x, cj.y, ALTO + 0.68), (lf - 0.04, w + 0.6, 0.06), rot)
    for j in range(int(L // 0.9) + 1):                # nervature della lamiera
        cj = a + d * (j * 0.9) + n * (w / 2)
        U["tetto_pergola"].pezzo((cj.x, cj.y, ALTO + 0.73), (0.05, w + 0.6, 0.05), rot)
    for j in range(int(L // 9)):                      # grate scure
        cj = a + d * (4.0 + 9 * j + 1.5 * (j % 3)) + n * (w * (0.35 if j % 2 else 0.62))
        U["grata_pergola"].pezzo((cj.x, cj.y, ALTO + 0.74), (1.6, w * 0.3, 0.03), rot)
    # travi di testata con la scritta (verso terra) e graffiti sui pali (foto dettagli/1: 1)
    for t_, verso in ((0.0, -d), (L, d)):
        c = a + d * t_ + n * (w / 2) + verso * 0.3
        U["legno_pergola"].pezzo((c.x, c.y, ALTO + 0.45), (0.14, w + 0.6, 0.9), rot)
    c = a + n * (w / 2) - d * 0.37
    quadro("scritta_pergolato", c, n, -d, w + 0.4, 0.82, ALTO + 0.04)
    for s in (0.35, w - 0.35):
        for j in range(k + 1):
            c = a + d * (j * passo) + n * s
            for fu in (n, -n):
                quadro(f"pilastro_tag{(j + int(s)) % 3}", c + fu * 0.2, d, fu, 0.44, 1.4, 0.0)
    # il chiosco in testa al pergolato è speciali/chiringuito.py
