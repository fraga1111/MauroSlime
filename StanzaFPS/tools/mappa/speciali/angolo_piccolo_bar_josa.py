# PALAZZO SPECIALE: angolo Via Cognetti / Via Abbrescia (foto 18, 19, 20 in mappe/largo_adua/streetview/).
# Palazzo anni '60-'70, paramano color sabbia, piano terra in lastre di pietra, balconi continui con
# ringhiera nera che girano l'angolo. PICCOLO BAR su Via Cognetti, JOSA su Via Abbrescia, serrande coi graffiti.
#
# MODELLO per un palazzo nuovo rifatto dalle foto (palazzo d'angolo con due lati su strada):
#   1. copia questo file in speciali/<nome>.py e aggiungi "<nome>" a SPECIALI nel file della zona
#   2. angolo e direzioni dei due muri:  python tools/mappa_cerca.py --vicino=X,Y  (stampa gli spigoli
#      dei palazzi OSM lì vicino con la direzione e la lunghezza di ogni muro)
#   3. negozi: (da metri, a metri dallo spigolo, texture della serranda, insegna sopra o None);
#      texture = png in mappe/<zona>/insegne/ (disegnate da tools/mappa_insegne.py), "vetrina" = vetro scuro
#   4. ogni modulo speciale ha: DATI, pianta() (dove palazzi.py NON mette finestre) e costruisci()
from mappa.base import *

DATI = {
    "angolo": Vector((-28.9, -10.5)),                  # spigolo del blocco nei dati OSM
    "lato_a": (Vector((-60.9, -5.6)).normalized(), 22.0),   # lungo Via Cognetti (verso ovest), lunghezza
    "lato_b": (Vector((3.3, -40.4)).normalized(), 20.0),    # lungo Via Abbrescia (verso sud), lunghezza
    "h": 24.2,                                         # altezza del palazzo
    "negozi_a": [(0.6, 4.0, "graffiti0", None), (5.0, 8.4, "serranda_scura", "insegna_piccolo_bar"),
                 (9.2, 11.4, "serranda", None), (11.9, 13.4, "vetrina", None),
                 (14.0, 17.0, "graffiti1", None), (17.6, 21.2, "serranda", None)],
    "negozi_b": [(0.6, 3.6, "graffiti2", None), (4.0, 7.2, "graffiti3", None), (7.8, 9.6, "vetrina", None),
                 (10.2, 12.8, "serranda", "insegna_josa"), (13.4, 18.6, "serranda", "insegna_josa")],
}


def pianta(sp=DATI, gonfia=0.4):
    """Pianta del palazzo, spinta un po' fuori dal blocco OSM (così lo copre)."""
    C = sp["angolo"]; da, la = sp["lato_a"]; db, lb = sp["lato_b"]
    na, nb = -db, -da                                  # fuori dal lato A = verso nord, dal lato B = verso est
    C2 = C + na * gonfia + nb * gonfia
    p = [C2, C2 + da * (la + gonfia), C2 + da * (la + gonfia) + db * (lb + gonfia), C2 + db * (lb + gonfia)]
    return [tuple(v) for v in (p if area([tuple(v) for v in p]) > 0 else p[::-1])]


def _portone(c, d, fuori, w):
    rot = math.atan2(d.y, d.x)
    quadro("portone_vetri", c, d, fuori, w, 3.00, 0.09, sporg=0.062)
    for u in (-w / 2 + 0.035, 0, w / 2 - 0.035):
        p = c + d * u + fuori * 0.085
        U["infisso"].pezzo((p.x, p.y, 1.59), (0.065, 0.10, 3.00), rot)
    p = c + fuori * 0.098
    for z, h in ((0.22, 0.20), (1.02, 0.075), (2.54, 0.09), (3.06, 0.075)):
        U["infisso"].pezzo((p.x, p.y, z), (w, 0.10, h), rot)
    for u in (-0.11, 0.11):
        p = c + d * u + fuori * 0.17
        U["ottone_ingresso"].pezzo((p.x, p.y, 1.18), (0.032, 0.055, 0.31), rot)


def _vaso(p):
    for r, z0, z1 in ((0.31, 0.08, 0.45), (0.35, 0.45, 0.53)):
        bordo = [(p.x + r * math.cos(i * math.pi / 4), p.y + r * math.sin(i * math.pi / 4))
                 for i in range(8)]
        U["vaso_bar"].prisma(bordo, z0, z1)
    for dx, dy, z, r in ((0, 0, 0.95, 0.22), (-0.14, 0.07, 0.76, 0.18), (0.13, -0.07, 0.82, 0.17)):
        U["chioma"].palla((p.x + dx, p.y + dy, z), r, sq=2.1)
    OSTACOLI.append((p.x, p.y, 0.52))


def _pilastri(C, d, n, negozi, lung):
    # Si usano gli intervalli liberi reali fra le serrande, compresi i due stipiti estremi.
    rot = math.atan2(d.y, d.x)
    bordi = [0.0] + [s for a, b, _, _ in negozi for s in (a, b)] + [lung]
    for i, (a, b) in enumerate(zip(bordi[::2], bordi[1::2])):
        w = b - a
        p = C + d * ((a + b) / 2 + 0.4)
        q = p + n * 0.075
        U["pietra"].pezzo((q.x, q.y, 2.12), (w, 0.16, 4.24), rot)
        quadro(f"pilastro_tag{i % 3}", p, d, n, w, 4.24, 0.0, sporg=0.165)
        if i in (2, 4):
            q = p + n * 0.23
            U["cassetta_bar"].pezzo((q.x, q.y, 0.91), (min(0.46, w * 0.78), 0.14, 0.67), rot)
            quadro("sportello_contatore", p, d, n, min(0.43, w * 0.74), 0.63, 0.60, sporg=0.31)


def _sospensione(a, b, quota):
    # Tre campate per lato approssimano la freccia del cavo fra le due facciate.
    delta = b - a
    rot = math.atan2(delta.y, delta.x) - math.pi / 2
    for i in range(6):
        t, u = i / 6, (i + 1) / 6
        z0, z1 = (quota - 0.8 * 4 * v * (1 - v) for v in (t, u))
        p = a + delta * ((t + u) / 2)
        tratto = delta.length / 6
        U["cavo_bar"].pezzo((p.x, p.y, (z0 + z1) / 2), (0.032, math.hypot(tratto, z1 - z0), 0.032),
                            rot, math.atan2(z1 - z0, tratto))
    p = (a + b) / 2
    U["cavo_bar"].cubo((p.x, p.y, quota - 1.04), (0.045, 0.045, 0.25))
    U["cavo_bar"].palla((p.x, p.y, quota - 1.07), 0.27, sq=0.38, sub=2)
    U["luce"].palla((p.x, p.y, quota - 1.13), 0.225, sq=0.26)


def costruisci(sp=DATI):
    for nome, col in {
        "cornice_bar_bianca": (0.93, 0.90, 0.84), "cavo_bar": (0.065, 0.066, 0.062),
        "cassone_insegna": (0.006, 0.005, 0.005), "cassetta_bar": (0.32, 0.31, 0.27),
        "ottone_ingresso": (0.60, 0.43, 0.18), "vaso_bar": (0.28, 0.20, 0.15),
    }.items():
        if nome not in U:
            U[nome] = Unione(nome, col)
    C = sp["angolo"]; H = sp["h"]
    da, la = sp["lato_a"]; db, lb = sp["lato_b"]
    U["mattoni_fondo"].prisma(pianta(sp), 0.0, H, tetto=U["tetto"])
    C = C + (-db) * 0.4 + (-da) * 0.4
    for dl, L, fuori, chiave in ((da, la, -db, "negozi_a"), (db, lb, -da, "negozi_b")):
        L = L + 0.4
        mid = C + dl * (L / 2)
        # piano terra in pietra, piani alti in mattoni
        quadro("pietra", mid, dl, fuori, L, 4.4, 0.0, (L / 3.0, 4.4 / 2.4))
        quadro("mattoni", mid, dl, fuori, L, H - 4.4, 4.4, (L / 2.0, (H - 4.4) / 2.4))
        rot = math.atan2(dl.y, dl.x)
        _pilastri(C, dl, fuori, sp[chiave], L - 0.4)
        for s0, s1, tex, ins in sp[chiave]:
            c = C + dl * ((s0 + s1) / 2 + 0.4)
            w = s1 - s0
            if tex == "vetrina":
                _portone(c, dl, fuori, w)
                _vaso(c + fuori * 0.69 + dl * (w / 2 + 0.40))
            else:
                quadro(tex, c, dl, fuori, w, 3.05, 0.08, sporg=0.06)
            if ins:
                bar = ins == "insegna_piccolo_bar"
                larg, alt = (w + 0.68, 0.67) if bar else (w + 0.08, 0.80)
                q = c + fuori * 0.13
                U["cassone_insegna"].pezzo((q.x, q.y, 3.15 + alt / 2), (larg, 0.22, alt), rot)
                quadro(ins, c, dl, fuori, larg - 0.05 if bar else 1.55, alt - 0.04, 3.17, sporg=0.25)
        # piani alti: portefinestre con persiane scure, lesene chiare, balconi continui con ringhiera
        n = int(L // 3.4)
        marg = (L - n * 3.4) / 2
        for f in range(6):
            z = 4.5 + f * 3.1
            for k in range(n):
                c = C + dl * (marg + 1.7 + k * 3.4) + fuori * 0.05
                U["infisso"].pezzo((c.x, c.y, z + 0.25 + 1.2), (1.5, 0.06, 2.4), rot)
                quadro("portafinestra_bar", c, dl, fuori, 1.43, 2.32, z + 0.29, sporg=0.043)
                if f == 0:
                    cl = C + dl * (marg + k * 3.4) + fuori * 0.04
                    U["cornice"].pezzo((cl.x, cl.y, 4.4 + (H - 4.4) / 2), (0.35, 0.06, H - 4.4), rot)
            # soletta del balcone: sul lato A sporge oltre l'angolo così i balconi girano lo spigolo
            ext = 1.4 if chiave == "negozi_a" else 0.0
            cs = C + dl * (L / 2 - ext / 2) + fuori * 0.65
            U["cornice_bar_bianca"].pezzo((cs.x, cs.y, z + 0.07), (L + ext, 1.34, 0.34), rot)
            # Corrimano e bacchette distanziate per contenere il costo dei sei piani.
            cr = C + dl * (L / 2 - ext / 2) + fuori * 1.27
            for zz in (z + 0.3, z + 1.18):
                U["ferro"].pezzo((cr.x, cr.y, zz), (L + ext, 0.05, 0.05), rot)
            s = -ext
            while s < L:
                cb = C + dl * s + fuori * 1.27
                U["ferro"].pezzo((cb.x, cb.y, z + 0.74), (0.025, 0.025, 0.9), rot)
                s += 0.17
        # cornicione bianco in cima
        cc = C + dl * (L / 2) + fuori * 0.2
        U["cornice"].pezzo((cc.x, cc.y, H - 0.3), (L + 0.4, 0.4, 0.6), rot)
    # dettagli di strada visti nelle foto: condizionatore, cartello P, cassonetto BAR, paletti
    fa, fb = -db, -da
    ac = C + da * 5.0 + fa * 0.25
    U["cassetta_bar"].pezzo((ac.x, ac.y, 3.29), (0.74, 0.35, 1.10), math.atan2(da.y, da.x))
    for z in (2.77, 3.29):
        quadro("griglia_clima", ac, da, fa, 0.70, 0.50, z, sporg=0.19)
    for pp, d, n in ((C + fa * 2.30 + fb * 0.48, da, fa), (C + db * 15.7 + fb * 2.1, db, fb)):
        U["palo"].cubo((pp.x, pp.y, 0), (0.07, 0.07, 3.0))
        for segno in (-1, 1):
            quadro("segnale_p", pp, d, n * segno, 0.52, 0.56, 2.44, sporg=0.05)
    # Cassonetto bifacciale con testata leggibile anche da davanti al bar.
    cb = C + da * 9.13 + fa * 0.61
    U["cassone_insegna"].pezzo((cb.x, cb.y, 3.51), (0.27, 1.12, 0.76), math.atan2(da.y, da.x))
    for segno in (-1, 1):
        quadro("cassonetto_bar", cb, fa, da * segno, 1.04, 0.70, 3.16, sporg=0.15)
    quadro("testata_bar", cb, da, fa, 0.25, 0.67, 3.175, sporg=0.58)
    _vaso(C + da * 19.0 + fa * 0.68)
    _sospensione(C + da * 13, C + da * 14 + fa * 12.9, 7.8)
    _sospensione(C + db * 8, C + db * 11 + fb * 13.2, 7.5)
    for s in (-3.0, -1.5, 1.5, 3.0):                      # paletti sul marciapiede dell'angolo
        q = C + (fa + fb).normalized() * 3.2 + (da - db).normalized() * s * 0.7
        U["ferro"].cubo((q.x, q.y, 0), (0.12, 0.12, 0.9))
