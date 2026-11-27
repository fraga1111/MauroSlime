# PALAZZO SPECIALE: PALAZZO MINCUZZI (Via Sparano angolo Via Putignani; Google Earth 3D).
# Il grande magazzino Liberty degli anni '20: color crema, piano terra alto con le vetrine ad arco, lesene a tutta
# altezza tra le campate, finestre con le cornici e i balconcini a balaustra, cornicione forte e balaustra in cima.
# Sull'ANGOLO arrotondato verso la via la rotonda con le colonne e sopra il tetto il TAMBURO con le finestre e la
# CUPOLA con la lanterna (OSM: cilindro alto 20.8 m). Si fanno solo le facciate sulle due vie (il dietro liscio,
# come il resto di Via Sparano). Niente numeri casuali.
from mappa.base import *
from mappa.speciali.romanico import unione_pietra, muri, cilindro

CREMA = (0.80, 0.76, 0.66)
H = 17.5
PT = 5.2                                   # piano terra (vetrine) + mezzanino
PIANO = 3.1
ANGOLO_C, ANGOLO_R = Vector((-562.0, -14.6)), 4.4       # spigolo arrotondato (Sparano / traversa)
TAMBURO_C, TAMBURO_R = Vector((-564.1, -17.2)), 4.3     # cilindro OSM della cupola


def pianta():
    arco = [tuple(ANGOLO_C + Vector((math.cos(an), math.sin(an))) * ANGOLO_R)
            for an in [math.radians(-5 + k * 100 / 8) for k in range(9)]]
    return [(-584.3, -12.2), (-583.2, -29.0), (-573.6, -29.8), (-557.0, -28.9)] + arco


def costruisci():
    p = pianta()
    u = unione_pietra("facciata_mincuzzi", CREMA)
    U["cornice_mincuzzi"] = Unione("cornice_mincuzzi", (0.90, 0.87, 0.78))
    U["cupola_mincuzzi"] = Unione("cupola_mincuzzi", (0.62, 0.62, 0.58), rough=0.6)
    cor = "cornice_mincuzzi"
    U[u].prisma(p, 0.0, H, tetto=U["tetto"])
    n_arco = 0
    for a, d, fu, L in muri(p):
        rot = math.atan2(d.y, d.x); mid = a + d * (L / 2)
        sul_arco = (mid - ANGOLO_C).length < ANGOLO_R + 0.3
        if not sul_arco and L < 8: continue           # spezzoni sul retro
        if not sul_arco and fu.dot(Vector((1, 0))) < 0.5 and fu.dot(Vector((0, 1))) < 0.5:
            continue                                   # retro (guarda a ovest o a sud): liscio
        # fasce: zoccolo, sopra le vetrine, marcapiano, cornicione e balaustra
        for z, hh, sp in ((0.0, 0.8, 0.15), (PT - 0.5, 0.5, 0.35), (PT + 2 * PIANO, 0.25, 0.2),
                          (H - 0.9, 0.9, 0.6)):
            c = mid + fu * (sp / 2)
            U[cor].pezzo((c.x, c.y, z + hh / 2), (L + sp, sp, hh), rot)
        c = mid - fu * 0.1
        U[cor].pezzo((c.x, c.y, H + 0.05), (L, 0.35, 0.1), rot)        # balaustra in cima
        U[cor].pezzo((c.x, c.y, H + 1.0), (L, 0.4, 0.15), rot)
        if sul_arco:                                   # rotonda: una colonna per spezzone
            n_arco += 1
            q = a + fu * 0.35
            U[cor].pezzo((q.x, q.y, (PT + H - 0.9) / 2), (0.55, 0.55, H - 0.9 - PT), rot)
            q = mid + fu * 0.03
            for f in range(4):
                z = PT + 0.4 + f * PIANO
                U["finestra"].pezzo((q.x, q.y, z + 1.1), (L * 0.6, 0.06, 2.2), rot)
            U["finestra"].pezzo((q.x, q.y, PT / 2), (L * 0.85, 0.06, PT - 1.2), rot)
            continue
        n = max(1, int(L // 4.2)); passo = L / n
        for k in range(n + 1):                          # lesene a tutta altezza
            q = a + d * (passo * k) + fu * 0.18
            U[cor].pezzo((q.x, q.y, (PT + H - 0.9) / 2), (0.7, 0.36, H - 0.9 - PT), rot)
            t = 0.0
            while t < 1.0:                              # colonnine della balaustra
                qb = a + d * (passo * (k + t)) - fu * 0.1
                if t > 0 and k < n: U[cor].pezzo((qb.x, qb.y, H + 0.5), (0.16, 0.16, 0.85), rot)
                t += 0.125
        for k in range(n):
            c0 = a + d * (passo * (k + 0.5))
            # vetrina ad arco al piano terra con la cornice
            q = c0 + fu * 0.04
            w = passo * 0.72
            U["finestra"].pezzo((q.x, q.y, 0.8 + (PT - 2.0) / 2), (w, 0.06, PT - 2.0), rot)
            for j in range(9):
                an = j * math.pi / 8
                qa = c0 + d * (w / 2 * math.cos(an)) + fu * 0.1
                U[cor].pezzo((qa.x, qa.y, PT - 1.6 + w / 2 * 0.5 * math.sin(an)), (0.4, 0.2, 0.3), rot)
            # piani alti: finestra con cornice e timpanino, balconcino a balaustra al primo piano
            for f in range(4):
                z = PT + 0.35 + f * PIANO
                if z + 2.2 > H - 1.0: break
                q = c0 + fu * 0.04
                U["finestra"].pezzo((q.x, q.y, z + 1.05), (1.3, 0.06, 2.1), rot)
                q = c0 + fu * 0.1
                for s in (-1, 1):
                    qs = q + d * (s * 0.78)
                    U[cor].pezzo((qs.x, qs.y, z + 1.05), (0.18, 0.12, 2.3), rot)
                U[cor].pezzo((q.x, q.y, z + 2.3), (1.9, 0.22, 0.22), rot)
                if f == 0:
                    qb = c0 + fu * 0.45
                    U[cor].pezzo((qb.x, qb.y, z - 0.1), (2.2, 0.9, 0.18), rot)
                    qr = c0 + fu * 0.85
                    U[cor].pezzo((qr.x, qr.y, z + 0.45), (2.2, 0.12, 0.9), rot)
                else:
                    U[cor].pezzo((q.x, q.y, z - 0.05), (1.6, 0.25, 0.12), rot)
    # tamburo, cupola e lanterna sopra l'angolo
    tc = TAMBURO_C
    cilindro(u, tc, TAMBURO_R, H, H + 7.0, 16)
    cilindro(cor, tc, TAMBURO_R + 0.3, H + 6.8, H + 7.4, 16)
    for k in range(8):
        an = k * math.tau / 8
        dv = Vector((math.cos(an), math.sin(an)))
        q = tc + dv * (TAMBURO_R + 0.02)
        rotw = an + math.pi / 2
        U["finestra"].pezzo((q.x, q.y, H + 3.6), (1.0, 0.06, 3.2), rotw)
        q = tc + dv * (TAMBURO_R + 0.15)
        an2 = an + math.tau / 16
        q2 = tc + Vector((math.cos(an2), math.sin(an2))) * (TAMBURO_R + 0.15)
        U[cor].pezzo((q2.x, q2.y, H + 3.5), (0.45, 0.3, 6.6), an2 + math.pi / 2)    # lesene del tamburo
    RC = TAMBURO_R - 0.05
    U["cupola_mincuzzi"].palla((tc.x, tc.y, H + 7.3), RC, sq=0.85, sub=3)
    for k in range(8):                                  # costoloni della cupola
        an = k * math.tau / 8 + math.tau / 16
        for j in range(5):
            e = (j + 0.5) / 5 * math.pi / 2
            rr = (RC + 0.08) * math.cos(e)
            q = tc + Vector((math.cos(an), math.sin(an))) * rr
            U[cor].pezzo((q.x, q.y, H + 7.3 + RC * 0.85 * math.sin(e)), (0.3, 0.3, 0.9), an)
    zt = H + 7.3 + RC * 0.85
    cilindro(cor, tc, 0.8, zt - 0.2, zt + 1.6, 8)
    U["cupola_mincuzzi"].palla((tc.x, tc.y, zt + 1.6), 0.9, sq=0.8, sub=2)
    U[cor].cubo((tc.x, tc.y, zt + 2.2), (0.12, 0.12, 1.2))
    print("Palazzo Mincuzzi: colonne sulla rotonda", n_arco)
