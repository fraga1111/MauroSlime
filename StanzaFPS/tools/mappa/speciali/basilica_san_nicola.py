# PALAZZO SPECIALE: BASILICA DI SAN NICOLA (Bari Vecchia; Google Earth 3D, /dettagli Bari Vecchia).
# Romanica, pietra chiara. Facciata a ovest divisa in tre da due lesene: in mezzo la navata alta col timpano,
# il portale centrale col protiro su due colonne, la bifora e l'oculo; ai lati le navatelle più basse coi
# portali minori. Due torri tronche ai lati della facciata (quella a sud più alta), tetti di coppi, transetto a
# est, sul fianco sud le grandi arcate cieche. Pianta da OSM. Niente numeri casuali.
from mappa.base import *
from mappa.speciali.romanico import (blocco, capanna, falda, archetti, rosone, portale, bifora, arcate, torre,
                                     unione_pietra, pianta_nome, ax_nx)

NOME = "Basilica di San Nicola"
PIETRA = (0.80, 0.79, 0.76)          # bianco-grigio (Earth 3D)
AX = (0.998, -0.066)                 # da ovest (facciata) a est
X_FAC = -531.7                       # facciata ovest
X_EST = -473.0
Y_N, Y_S = 783.0, 747.5              # fianchi nord e sud (circa, la pianta è un po' storta)
H_NAV, H_LAT = 24.0, 14.5            # navata centrale e navatelle
W_NAV = 14.0
TORRI = [((-531.5, 784.5), 9.0, 27.0), ((-529.0, 749.5), 9.5, 31.0)]   # (centro, lato, altezza): nord, sud


def pianta():
    return pianta_nome(NOME)


def costruisci():
    if not pianta(): return
    u = unione_pietra("facciata_san_nicola", PIETRA)
    U["cornice_san_nicola"] = Unione("cornice_san_nicola", (0.84, 0.84, 0.82))
    if "vetro_chiesa" not in U: U["vetro_chiesa"] = Unione("vetro_chiesa", (0.10, 0.12, 0.14), rough=0.2)
    if "tetto_coppi" not in U: U["tetto_coppi"] = Unione("tetto_coppi", (0.50, 0.19, 0.09))
    U["colonna_san_nicola"] = Unione("colonna_san_nicola", (0.86, 0.80, 0.70))
    cor = "cornice_san_nicola"
    ax, nx = ax_nx(AX)
    L = X_EST - X_FAC; W = Y_N - Y_S
    c = Vector(((X_FAC + X_EST) / 2, (Y_N + Y_S) / 2))
    c_fac = c - ax * (L / 2)                          # centro della facciata a terra
    # corpo: navatelle (tutto il rettangolo) + navata alta + transetto
    blocco(u, c, ax, L, W, 0.0, H_LAT)
    blocco(u, c - ax * 8, ax, L - 16, W_NAV, H_LAT, H_NAV)
    capanna("tetto_coppi", u, c - ax * 8, ax, L - 16, W_NAV, H_NAV, 4.5)
    for s in (-1, 1):                                 # tetti delle navatelle a una falda
        falda("tetto_coppi", c - ax * 8 + nx * (s * (W_NAV / 2 + (W - W_NAV) / 4)), ax * (-s), L - 16,
              (W - W_NAV) / 2, H_LAT, H_LAT + 2.5)
    ct = c + ax * (L / 2 - 8)                         # transetto (a est, alto quanto la navata)
    blocco(u, ct, ax, 16, W + 2, 0.0, H_NAV)
    capanna("tetto_coppi", u, ct, nx, W + 2, 16, H_NAV, 4.5)
    # facciata: lesene, timpano con archetti, portali, bifore, oculo
    d = -nx; fu = -ax                                 # sulla facciata: d va verso sud, fuori = ovest
    rot = math.atan2(d.y, d.x)
    for s in (-1, 1):
        q = c_fac + nx * (s * W_NAV / 2) + fu * 0.3
        U[cor].pezzo((q.x, q.y, H_NAV / 2), (1.0, 0.6, H_NAV), rot)
    for s in (-1, 1):                                 # archetti lungo i due spioventi del timpano
        for j in range(9):
            t = (j + 0.5) / 9
            q = c_fac + nx * (s * W_NAV / 2 * (1 - t)) + fu * 0.25
            U[cor].pezzo((q.x, q.y, H_NAV + 4.5 * t - 0.3), (W_NAV / 18 + 0.1, 0.4, 0.35), rot)
    archetti(cor, c_fac + nx * (W_NAV / 2), d, fu, W_NAV, H_NAV - 1.0)
    portale(cor, c_fac + fu * 0.0, d, fu, 3.2, 5.5, 3)
    for s in (-1, 1):                                 # protiro: due colonne su basi (i buoi) e tettuccio
        q = c_fac + nx * (s * 2.6) + fu * 1.8
        U[cor].cubo((q.x, q.y, 0.0), (1.0, 1.0, 1.0), rot)
        U["colonna_san_nicola"].prisma([(q.x + 0.28 * math.cos(k * math.pi / 4), q.y + 0.28 * math.sin(k * math.pi / 4))
                                        for k in range(8)], 1.0, 6.0)
        U[cor].cubo((q.x, q.y, 6.0), (0.8, 0.8, 0.4), rot)
    q = c_fac + fu * 1.6
    blocco(cor, q, nx, 6.4, 3.4, 6.4, 7.2)
    capanna("tetto_coppi", cor, q, fu, 3.4, 6.4, 7.2, 1.4, 0.2)
    bifora(cor, "vetro_chiesa", c_fac + fu * 0.0, d, fu, 11.0, 3.0, 2.2)
    rosone(cor, "vetro_chiesa", c_fac, d, fu, 18.5, 1.6)
    for s in (-1, 1):                                 # navatelle: portali minori e finestre
        q = c_fac + nx * (s * (W_NAV / 2 + (W - W_NAV) / 4))
        portale(cor, q, d, fu, 2.0, 3.8, 2)
        bifora(cor, "vetro_chiesa", q, d, fu, 8.5, 2.2, 1.6)
        archetti(cor, c_fac + nx * (-W_NAV / 2 if s < 0 else W / 2), d, fu, (W - W_NAV) / 2, H_LAT - 0.9)
    # fianco sud (verso il sagrato del Priorato): grandi arcate cieche; fianco nord: archetti e finestre
    a_s = c - ax * (L / 2) - nx * (W / 2)
    arcate(cor, a_s + ax * 9.5, ax, -nx, L - 9.5, 0.0, 9.0, 5.6, 0.9)
    archetti(cor, a_s + ax * 9.5, ax, -nx, L - 9.5, H_LAT - 1.0)
    a_n = c + ax * (L / 2) + nx * (W / 2)
    archetti(cor, a_n, -ax, nx, L - 9.0, H_LAT - 1.0)
    for k in range(6):                                # finestre alte della navata (cleristorio)
        for s in (-1, 1):
            q = c - ax * (L / 2 - 6 - k * 5.2) + nx * (s * W_NAV / 2)
            dd = ax if s < 0 else -ax
            bifora(cor, "vetro_chiesa", q, dd, nx * s, H_LAT + 3.5, 2.6, 1.4)
    for k in range(3):
        q = a_n - ax * (6 + k * 12)
        bifora(cor, "vetro_chiesa", q, -ax, nx, 6.0, 3.0, 1.6)
    # torri ai lati della facciata (tronche, con bifore)
    for (tc, lato, alto) in TORRI:
        torre(u, cor, "vetro_chiesa", tc, ax, lato, 0.0, alto, (alto - 9, alto - 4.5))   # tronche, piatte
