# PALAZZO SPECIALE: CATTEDRALE DI SAN SABINO (Bari Vecchia; Google Earth 3D, /dettagli Bari Vecchia).
# Romanica, pietra chiara. Facciata a ovest su Piazza dell'Odegitria coi tre portali e il grande rosone, navata
# alta col tetto di coppi e navatelle basse, transetto a est col TIBURIO ottagonale (il "trullo" grigio) sopra
# l'incrocio, il CAMPANILE alto a nord-est e la TRULLA, la sacrestia rotonda a cupola sul fianco nord.
# Pianta da OSM. Niente numeri casuali.
from mappa.base import *
from mappa.speciali.romanico import (blocco, capanna, falda, archetti, rosone, portale, bifora, arcate, torre,
                                     cilindro, unione_pietra, pianta_nome, ax_nx)

NOME = "Cattedrale di San Sabino"
PIETRA = (0.80, 0.79, 0.76)          # bianco-grigio (Earth 3D)
AX = (1.0, 0.0)
X_FAC, X_EST = -622.5, -568.0
Y_S, Y_N = 552.0, 582.5
H_NAV, H_LAT, W_NAV = 22.0, 12.5, 12.0
X_TRANS = (-590.0, -569.0)            # transetto
TIBURIO = 6.4                         # raggio del tiburio ottagonale
CAMPANILE = ((-573.0, 587.5), 7.0, 50.0)
TRULLA = ((-594.0, 589.0), 7.4, 12.5)


def pianta():
    return pianta_nome(NOME)


def costruisci():
    if not pianta(): return
    u = unione_pietra("facciata_san_sabino", PIETRA)
    U["cornice_san_sabino"] = Unione("cornice_san_sabino", (0.84, 0.84, 0.82))
    U["cupola_san_sabino"] = Unione("cupola_san_sabino", (0.58, 0.57, 0.54), rough=0.6)
    if "vetro_chiesa" not in U: U["vetro_chiesa"] = Unione("vetro_chiesa", (0.10, 0.12, 0.14), rough=0.2)
    if "tetto_coppi" not in U: U["tetto_coppi"] = Unione("tetto_coppi", (0.50, 0.19, 0.09))
    cor = "cornice_san_sabino"
    ax, nx = ax_nx(AX)
    yc = (Y_S + Y_N) / 2; W = Y_N - Y_S
    xt0, xt1 = X_TRANS
    L = xt0 - X_FAC                                    # navate fino al transetto
    c = Vector((X_FAC + L / 2, yc))
    blocco(u, c, ax, L, W, 0.0, H_LAT)                 # navatelle
    blocco(u, c, ax, L, W_NAV, H_LAT, H_NAV)           # navata alta
    capanna("tetto_coppi", u, c, ax, L, W_NAV, H_NAV, 4.0)
    for s in (-1, 1):
        falda("tetto_coppi", c + nx * (s * (W_NAV / 2 + (W - W_NAV) / 4)), ax * (-s), L, (W - W_NAV) / 2,
              H_LAT, H_LAT + 2.2)
    ct = Vector(((xt0 + xt1) / 2, yc))                 # transetto
    blocco(u, ct, ax, xt1 - xt0, W + 3, 0.0, H_NAV)
    capanna("tetto_coppi", u, ct, nx, W + 3, xt1 - xt0, H_NAV, 4.0)
    # tiburio ottagonale sopra l'incrocio, con le finestrelle e il tetto grigio basso
    cti = ct
    cilindro(u, cti, TIBURIO, H_NAV, H_NAV + 8.5, 8)
    cilindro(cor, cti, TIBURIO + 0.3, H_NAV + 8.3, H_NAV + 8.8, 8)
    U["cupola_san_sabino"].palla((cti.x, cti.y, H_NAV + 8.8), TIBURIO * 0.95, sq=0.32, sub=3)
    for k in range(8):
        an = (k + 0.5) * math.tau / 8
        d = Vector((-math.sin(an), math.cos(an))); fu = Vector((math.cos(an), math.sin(an)))
        q = cti + fu * (TIBURIO * math.cos(math.pi / 8))
        bifora(cor, "vetro_chiesa", q, d, fu, H_NAV + 3.5, 2.6, 1.6)
        archetti(cor, q - d * 2.2, d, fu, 4.4, H_NAV + 7.4, 0.3, 0.1)
    # facciata ovest: lesene, tre portali, bifora, grande rosone, archetti sul timpano
    c_fac = Vector((X_FAC, yc))
    d = -nx; fu = -ax
    rot = math.atan2(d.y, d.x)
    for s in (-1, 1):
        q = c_fac + nx * (s * W_NAV / 2) + fu * 0.3
        U[cor].pezzo((q.x, q.y, H_NAV / 2), (1.0, 0.6, H_NAV), rot)
        q = c_fac + nx * (s * W / 2) + fu * 0.3
        U[cor].pezzo((q.x, q.y, H_LAT / 2), (1.0, 0.6, H_LAT), rot)
    for s in (-1, 1):
        for j in range(8):
            t = (j + 0.5) / 8
            q = c_fac + nx * (s * W_NAV / 2 * (1 - t)) + fu * 0.25
            U[cor].pezzo((q.x, q.y, H_NAV + 4.0 * t - 0.3), (W_NAV / 16 + 0.1, 0.4, 0.35), rot)
    archetti(cor, c_fac + nx * (W_NAV / 2), d, fu, W_NAV, H_NAV - 1.0)
    portale(cor, c_fac, d, fu, 3.4, 6.0, 3)
    bifora(cor, "vetro_chiesa", c_fac, d, fu, 9.0, 2.6, 2.0)
    rosone(cor, "vetro_chiesa", c_fac, d, fu, 15.5, 3.0)
    for s in (-1, 1):
        q = c_fac + nx * (s * (W_NAV / 2 + (W - W_NAV) / 4))
        portale(cor, q, d, fu, 2.2, 4.2, 2)
        bifora(cor, "vetro_chiesa", q, d, fu, 7.5, 2.0, 1.4)
        archetti(cor, c_fac + nx * (-W_NAV / 2 if s < 0 else W / 2), d, fu, (W - W_NAV) / 2, H_LAT - 0.9)
    # fianchi: arcate cieche e archetti, finestre alte della navata
    a_s = c_fac - nx * (W / 2)
    arcate(cor, a_s, ax, -nx, L, 0.0, 7.5, 5.0, 0.7)
    archetti(cor, a_s, ax, -nx, L, H_LAT - 0.9)
    a_n = c_fac + ax * L + nx * (W / 2)
    archetti(cor, a_n, -ax, nx, L, H_LAT - 0.9)
    for k in range(5):
        for s in (-1, 1):
            q = c_fac + ax * (5 + k * 6.5) + nx * (s * W_NAV / 2)
            dd = ax if s < 0 else -ax
            bifora(cor, "vetro_chiesa", q, dd, nx * s, H_LAT + 3.0, 2.6, 1.3)
    # testate del transetto e muro est con la finestra
    for s in (-1, 1):
        q = ct + nx * (s * (W + 3) / 2)
        dd = ax if s < 0 else -ax
        rosone(cor, "vetro_chiesa", q, dd, nx * s, 15.0, 1.8)
        archetti(cor, q - dd * ((xt1 - xt0) / 2), dd, nx * s, xt1 - xt0, H_NAV - 1.0)
    q = Vector((xt1, yc))
    bifora(cor, "vetro_chiesa", q, nx, ax, 11.0, 4.0, 2.6)
    cilindro(u, q, 5.0, 0.0, 13.0, 12)                # abside (mezzo cilindro che esce a est)
    U["tetto_coppi"].palla((q.x, q.y, 13.0), 5.3, sq=0.45, sub=2)
    # campanile e trulla
    (cc, lato, alto) = CAMPANILE
    torre(u, cor, "vetro_chiesa", cc, ax, lato, 0.0, alto, (alto - 22, alto - 14, alto - 6.5), tetto="punta",
          u_tetto="cupola_san_sabino")
    (tc, r, h) = TRULLA
    cilindro(u, tc, r, 0.0, h, 20)
    cilindro(cor, tc, r + 0.25, h - 0.6, h, 20)
    U["cupola_san_sabino"].palla((tc[0], tc[1], h), r * 0.97, sq=0.55, sub=3)
    cilindro(cor, tc, 1.0, h + r * 0.5, h + r * 0.5 + 1.4, 8)
