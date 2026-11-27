# PALAZZO SPECIALE: il CHIOSCO-BAR in testa al pergolato del Molo San Nicola ("El Chiringuito" in OSM;
# mappe/dettagli/1 foto 4 + Google Earth 3D, viste 91 92). È la testata del pergolato di legno del mercato del pesce
# (speciali/molo_san_nicola.py), largo uguale (6,5 m) e lungo 13,4 m:
#   - verso il pergolato una parte APERTA coperta: pedana di legno, pali e travi come il pergolato, tavolini con le
#     sedie e le fioriere con la siepe verso il mare; l'INSEGNA verde dipinta a mano sopra la trave (generica);
#   - in mezzo l'INGRESSO col vano scuro e lo stipite rosso;
#   - verso nord-est il BLOCCO CHIUSO di tavole orizzontali marroni, col rampicante verde accanto alla porta,
#     la finestra-bancone verso il mare e il bancone verso la parte aperta;
#   - le lampade sulla trave, davanti le due campane verdi del vetro, dietro sulla banchina gli ombrelloni bianchi.
# Insegna e locandine sono generiche (niente nomi veri). Numeri casuali: un suo generatore (rd).
from mappa.base import *

A = Vector((-166.1, 269.8))          # spigolo sud (verso il pergolato e il parcheggio)
D = Vector((0.740, 0.673))           # lungo il molo, verso nord-est
N = Vector((-0.673, 0.740))          # verso il mare (nord-ovest)
L, W = 13.4, 6.45
ALTO = 3.7                           # come il pergolato (molo_san_nicola.ALTO)
PEDANA = 0.12
S_CHIUSO = 6.3                       # da qui in poi il blocco chiuso
S_PORTA = 6.95                       # centro della porta (sul lato del parcheggio)


def P(s, t):
    return A + D * s + N * t


def pianta():
    return [tuple(P(0, 0)), tuple(P(L, 0)), tuple(P(L, W)), tuple(P(0, W))]


def _muro(u, s0, s1, t, z0, z1, spess=0.14):
    """Parete lungo il molo (da s0 a s1, alla distanza t dal lato del parcheggio)."""
    c = P((s0 + s1) / 2, t)
    U[u].pezzo((c.x, c.y, (z0 + z1) / 2), (s1 - s0, spess, z1 - z0), ROT)


def _muro_t(u, s, t0, t1, z0, z1, spess=0.14):
    """Parete di traverso (alla distanza s lungo il molo, da t0 a t1)."""
    c = P(s, (t0 + t1) / 2)
    U[u].pezzo((c.x, c.y, (z0 + z1) / 2), (spess, t1 - t0, z1 - z0), ROT)


ROT = math.atan2(D.y, D.x)


def costruisci():
    rd = random.Random(2424)
    for k, col in (("legno_pergola", (0.20, 0.13, 0.08)), ("legno_pedana", (0.42, 0.30, 0.19)),
                   ("legno_chiosco", (0.36, 0.24, 0.15)), ("legno_rosso", (0.55, 0.09, 0.06)),
                   ("legno_verde", (0.10, 0.38, 0.17)), ("legno_tavoli", (0.62, 0.46, 0.28)),
                   ("ferro_campana", (0.30, 0.50, 0.24)), ("tetto_chiosco", (0.27, 0.19, 0.13))):
        if k not in U: U[k] = Unione(k, col, rough=0.9)
    hz = ALTO                                              # sotto la trave
    # --- pedana di legno su tutta la pianta (si sale di un gradino)
    U["legno_pedana"].prisma(pianta(), 0.0, PEDANA)
    for j in range(int(L / 0.6)):                          # fughe tra le assi della pedana
        c = P(0.3 + j * 0.6, W / 2)
        U["legno_pergola"].pezzo((c.x, c.y, PEDANA + 0.004), (0.03, W - 0.1, 0.01), ROT)
    # --- pali, travi, fascia alta e tetto (come il pergolato, che finisce in s = 0)
    for s in (3.15, S_CHIUSO, L - 0.2):
        for t in (0.35, W - 0.35):
            c = P(s, t)
            U["legno_pergola"].cubo((c.x, c.y, PEDANA), (0.42, 0.42, hz - PEDANA), ROT)
            OSTACOLI.append((c.x, c.y, 0.5))
    for t in (0.35, W - 0.35):
        c = P(L / 2, t)
        U["legno_pergola"].pezzo((c.x, c.y, hz + 0.2), (L + 0.3, 0.35, 0.4), ROT)          # trave
        c = P(L / 2, t - 0.25 if t < 1 else t + 0.25)
        U["legno_pergola"].pezzo((c.x, c.y, hz + 0.75), (L + 0.3, 0.12, 0.7), ROT)         # fascia
    c = P(L + 0.1, W / 2)
    U["legno_pergola"].pezzo((c.x, c.y, hz + 0.45), (0.14, W + 0.6, 0.9), ROT)             # testata
    for j in range(int(S_CHIUSO / 1.2) + 1):                                                # travetti
        c = P(0.3 + j * 1.2, W / 2)
        U["legno_pergola"].pezzo((c.x, c.y, hz + 0.5), (0.14, W + 0.4, 0.2), ROT)
    c = P(L / 2, W / 2)
    U["tetto_chiosco"].pezzo((c.x, c.y, hz + 0.70), (L + 0.6, W + 0.6, 0.08), ROT)          # tetto scuro
    for j in range(int(L // 2.2)):                                                          # coprigiunti
        c = P(1.1 + j * 2.2, W / 2)
        U["legno_pergola"].pezzo((c.x, c.y, hz + 0.76), (0.08, W + 0.5, 0.05), ROT)

    # --- blocco chiuso di tavole (pareti) con le tavole disegnate fuori
    z0, z1 = PEDANA, hz
    _muro("legno_chiosco", S_CHIUSO, L - 0.05, 0.1, z0, z1)                 # lato parcheggio
    _muro("legno_chiosco", S_CHIUSO, L - 0.05, W - 0.1, z0, z1)             # lato mare
    _muro_t("legno_chiosco", L - 0.12, 0.1, W - 0.1, z0, z1)                # testata nord-est
    _muro_t("legno_chiosco", S_CHIUSO, 0.1, 1.4, z0, z1)                    # verso la parte aperta: bancone
    _muro_t("legno_chiosco", S_CHIUSO, 5.0, W - 0.1, z0, z1)
    _muro_t("legno_chiosco", S_CHIUSO, 1.4, 5.0, z0, 1.05)
    _muro_t("legno_chiosco", S_CHIUSO, 1.4, 5.0, 2.35, z1)
    alt = z1 - z0; rip = lambda lung: (lung / 1.5, alt / 1.5)
    lp = L - S_CHIUSO
    quadro("tavole_legno", P(S_CHIUSO + lp / 2, 0.1 - 0.07), D, -N, lp, alt, z0, rip(lp))
    quadro("tavole_legno", P(S_CHIUSO + lp / 2, W - 0.1 + 0.07), D, N, lp, alt, z0, rip(lp))
    quadro("tavole_legno", P(L - 0.12 + 0.07, W / 2), N, D, W - 0.2, alt, z0, rip(W - 0.2))
    for t0, t1 in ((0.1, 1.4), (5.0, W - 0.1)):
        quadro("tavole_legno", P(S_CHIUSO - 0.07, (t0 + t1) / 2), N, -D, t1 - t0, alt, z0, rip(t1 - t0))
    for za, zb in ((z0, 1.05), (2.35, z1)):                 # sopra e sotto la finestra del bancone
        quadro("tavole_legno", P(S_CHIUSO - 0.07, 3.2), N, -D, 3.6, zb - za, za, (3.6 / 1.5, (zb - za) / 1.5))
    # ingresso sul lato del parcheggio: vano scuro con lo stipite rosso, gradino
    quadro("porta_chiringuito", P(S_PORTA, 0.1 - 0.07), D, -N, 1.05, 2.3, z0, sporg=0.06)
    for ds in (-0.58, 0.58):
        c = P(S_PORTA + ds, -0.02)
        U["legno_rosso"].pezzo((c.x, c.y, z0 + 1.2), (0.12, 0.12, 2.4), ROT)
    c = P(S_PORTA, -0.02)
    U["legno_rosso"].pezzo((c.x, c.y, z0 + 2.42), (1.3, 0.12, 0.12), ROT)
    c = P(S_PORTA, -0.35)
    U["pietra"].pezzo((c.x, c.y, 0.06), (1.4, 0.5, 0.12), ROT)
    # rampicante verde fitto accanto alla porta (fino sopra la trave)
    if "siepe_rampicante" not in U: U["siepe_rampicante"] = Unione("siepe_rampicante", (0.20, 0.42, 0.13))
    for _ in range(70):                                    # massa fitta, larga in alto e stretta in basso
        z = rd.uniform(0.3, 4.0)
        larg = 0.55 + 0.55 * min(1.0, z / 2.5)
        s = 8.45 + rd.uniform(-larg, larg); r = rd.uniform(0.28, 0.45)
        c = P(s, -0.12 - r * 0.45 - rd.uniform(0, 0.15))
        U["siepe_rampicante"].palla((c.x, c.y, z), r, 0.9)
    for _ in range(12):                                    # rami che scavalcano la trave
        s = rd.uniform(7.6, 9.8); c = P(s, rd.uniform(-0.2, 0.6))
        U["siepe_rampicante"].palla((c.x, c.y, ALTO + rd.uniform(0.5, 1.0)), rd.uniform(0.25, 0.4), 0.8)
    # finestra-bancone verso il mare (vetro scuro, mensola, tendina) e bancone verso la parte aperta
    c = P((S_CHIUSO + L) / 2 + 0.3, W - 0.1 + 0.09)
    U["finestra"].pezzo((c.x, c.y, 1.75), (4.2, 0.05, 1.1), ROT)
    c = P((S_CHIUSO + L) / 2 + 0.3, W - 0.1 + 0.3)
    U["legno_tavoli"].pezzo((c.x, c.y, 1.12), (4.4, 0.45, 0.06), ROT)
    c = P((S_CHIUSO + L) / 2 + 0.3, W + 0.55)
    U["legno_verde"].pezzo((c.x, c.y, 2.65), (4.6, 1.0, 0.05), ROT, 0.35)
    c = P(S_CHIUSO - 0.45, 3.2)
    U["legno_chiosco"].pezzo((c.x, c.y, z0 + 0.5), (0.5, 3.6, 1.0), ROT)          # bancone
    U["legno_tavoli"].pezzo((c.x, c.y, z0 + 1.04), (0.7, 3.8, 0.06), ROT)
    c = P(S_CHIUSO + 0.05, 3.2)
    U["finestra"].pezzo((c.x, c.y, 1.7), (0.05, 3.6, 1.3), ROT)                   # dentro scuro

    # --- insegna verde sopra la trave, verso il parcheggio
    cs = P(4.6, -0.05)
    U["legno_verde"].pezzo((cs.x, cs.y, hz + 0.95), (3.6, 0.07, 0.8), ROT)
    quadro("insegna_molo", P(4.6, -0.09), D, -N, 3.4, 0.7, hz + 0.6)
    for ds in (-1.3, 1.3):                                                          # staffe
        c = P(4.6 + ds, 0.2)
        U["legno_pergola"].pezzo((c.x, c.y, hz + 0.9), (0.1, 0.3, 0.9), ROT)
    # lampade sulla trave (scatoline bianche)
    if "lampada" not in U: U["lampada"] = Unione("lampada", (0.92, 0.92, 0.90))
    for s in (S_CHIUSO, L - 0.2):
        c = P(s, -0.05)
        U["lampada"].pezzo((c.x, c.y, hz + 1.25), (0.3, 0.3, 0.35), ROT)
        U["luce"].pezzo((c.x, c.y, hz + 1.03), (0.22, 0.22, 0.08), ROT)

    # --- parte aperta: tavolini con le sedie, fioriere con la siepe verso il mare
    n_tav = 0
    for s in (1.6, 4.6):
        for t in (2.0, 4.4):
            c = P(s + rd.uniform(-0.2, 0.2), t + rd.uniform(-0.2, 0.2))
            U["ferro"].cubo((c.x, c.y, PEDANA), (0.08, 0.08, 0.72))
            U["legno_tavoli"].pezzo((c.x, c.y, PEDANA + 0.75), (0.8, 0.8, 0.05), ROT + 0.1)
            for k in range(4):
                an = ROT + k * math.pi / 2 + rd.uniform(-0.25, 0.25)
                q = c + Vector((math.cos(an), math.sin(an))) * 0.72
                U["legno_pergola"].pezzo((q.x, q.y, PEDANA + 0.45), (0.42, 0.42, 0.05), an)
                qb = c + Vector((math.cos(an), math.sin(an))) * 0.92
                U["legno_pergola"].pezzo((qb.x, qb.y, PEDANA + 0.72), (0.42, 0.05, 0.5), an + math.pi / 2)
                for dx in (-0.17, 0.17):
                    for dy in (-0.17, 0.17):
                        U["ferro"].pezzo((q.x + dx, q.y + dy, PEDANA + 0.22), (0.03, 0.03, 0.44))
            OSTACOLI.append((c.x, c.y, 1.3)); n_tav += 1
    for s0, s1, t in ((0.3, S_CHIUSO - 0.3, W - 0.55),):
        c = P((s0 + s1) / 2, t)
        U["legno_chiosco"].pezzo((c.x, c.y, PEDANA + 0.3), (s1 - s0, 0.55, 0.6), ROT)     # fioriera lunga
        s = s0 + 0.3
        while s < s1 - 0.2:
            q = P(s, t + rd.uniform(-0.05, 0.05)); r = rd.uniform(0.38, 0.5)
            U["siepe"].palla((q.x, q.y, PEDANA + 0.6 + r * 0.6), r, 0.9)
            s += rd.uniform(0.45, 0.65)
    c = P(0.6, 0.6)                                                                         # vaso all'angolo
    U["legno_chiosco"].cubo((c.x, c.y, PEDANA), (0.6, 0.6, 0.6), ROT)
    U["siepe"].palla((c.x, c.y, PEDANA + 1.1), 0.55, 1.1)

    # --- davanti: due campane verdi del vetro
    for s in (10.2, 11.8):
        c = P(s, -1.3)
        U["ferro_campana"].cubo((c.x, c.y, 0.0), (1.1, 1.1, 0.25), ROT)
        U["ferro_campana"].palla((c.x, c.y, 0.78), 0.68, 1.2, 3)
        U["ferro_campana"].cubo((c.x, c.y, 1.5), (0.25, 0.25, 0.25), ROT)
        OSTACOLI.append((c.x, c.y, 1.0))
    # --- dietro, sulla banchina verso il mare: ombrelloni bianchi coi tavolini
    from mappa.banchine import suolo
    from mappa.giardini import ombrellone
    n_omb = 0
    for s in (1.5, 4.8, 8.5, 11.8):
        c = P(s, W + 2.4)
        if not (suolo(tuple(c)) and suolo(tuple(c + N * 1.6))): continue
        ombrellone(c.x, c.y, 1.4)
        U["legno_tavoli"].pezzo((c.x + 0.2, c.y, 0.75), (0.75, 0.75, 0.05), ROT)
        U["ferro"].cubo((c.x + 0.2, c.y, 0.0), (0.07, 0.07, 0.72))
        OSTACOLI.append((c.x, c.y, 1.6)); n_omb += 1
    print("chiosco del molo: tavolini", n_tav, "- ombrelloni", n_omb)
