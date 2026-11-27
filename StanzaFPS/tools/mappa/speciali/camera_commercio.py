# PALAZZO SPECIALE: CAMERA DI COMMERCIO DI BARI (Corso Cavour / Piazza Eroi del Mare, P112; Google Earth 3D).
# Quadrato a cortile color avorio con lesene, piano terra a bugne con finestre ad arco, piano nobile con timpani
# curvi e TRIFORA ad arco sopra il portale; cornicione con la FASCIA ARANCIO in cima; TORRETTA DELL'OROLOGIO al
# centro del fronte con timpano e pinnacolo; cortile coperto da una PIRAMIDE DI VETRO; sul tetto pannelli solari
# a file e due lucernari. Usa speciali/cortile.py. Niente numeri casuali.
from mappa.base import *
from mappa.speciali.cortile import Palazzo

NOME = "Camera di Commercio di Bari"
CFG = {
    "prefisso": "camera", "H": 18.0, "base": 6.0,
    "muro": (0.86, 0.70, 0.46), "pietra": (0.86, 0.76, 0.58), "cornici": (0.93, 0.91, 0.85),
    "cornicione": (0.62, 0.22, 0.08),     # fascia arancio-terracotta in cima (viste dall'alto)
    "cortile": (17.0, 42.0, -11.0, 11.0), "cortile_fondo": 4.0, "sala": "piramide",
    "cortile_muro": (0.84, 0.80, 0.68),
    "piani": [(1.3, 2.4, 1.2, "arco"), (7.2, 2.8, 1.3, "curvo"), (12.6, 2.2, 1.2, "rett")],
    "fasce": [12.1], "passo": 3.9, "lesene": True, "trifora": True, "scritta": "scritta_camera_commercio",
}
P = None


def pianta():
    return [tuple(v) for v in next(q for q in EDIFICI if q.get("nome") == NOME)["p"]]


def costruisci():
    global P
    P = Palazzo(NOME, CFG); P.costruisci()
    H = CFG["H"]; F, B = P.F, P.B
    # torretta dell'orologio sul fronte: corpo, cornice, quadrante, timpano e pinnacolo
    U[F].prisma(P.rett(0.5, 3.7, -2.1, 2.1), H, H + 4.4, tetto=U["tetto"])
    U[B].pezzo(P.W(2.1, 0.0, H + 4.5), (3.7, 4.7, 0.25), P.rot)
    U[B].pezzo(P.W(2.1, 0.0, H + 0.4), (3.6, 4.6, 0.3), P.rot)
    quadro("orologio", Vector(P.W(0.5, 0.0)), P.e_n, -P.e_in, 2.0, 2.0, H + 1.4)
    zt = H + 4.6
    for u in (0.4, 3.8):                                      # timpani davanti e dietro
        f = [(u, -2.3, zt), (u, 2.3, zt), (u, 0.0, zt + 1.5)]
        P.faccia(B, f if u > 1 else f[::-1])
        P.faccia(F, f[::-1] if u > 1 else f)
    for s in (-1, 1):                                         # falde del tettino
        f = [(0.4, s * 2.3, zt), (3.8, s * 2.3, zt), (3.8, 0.0, zt + 1.5), (0.4, 0.0, zt + 1.5)]
        P.faccia("tetto", f if s < 0 else [f[1], f[0], f[3], f[2]])
    for j, (w, h) in enumerate(((0.7, 0.4), (0.45, 0.5), (0.25, 0.6))):   # pinnacolo
        U[B].cubo(P.W(2.1, 0.0, zt + 1.4 + j * 0.45), (w, w, h), P.rot)
    # pannelli solari a file sulle ali e due lucernari
    for u0, u1, v0, v1 in ((20.0, 40.0, 14.5, 24.0), (20.0, 40.0, -24.0, -14.5), (46.0, 55.0, -9.0, 9.0)):
        u = u0
        while u < u1:
            U["pannello"].pezzo(P.W(u, (v0 + v1) / 2, H + 0.55), (v1 - v0, 1.3, 0.06), P.rot + math.pi / 2, 0.45)
            u += 2.0
    for u0, v0 in ((6.0, 12.0), (6.0, -17.0)):
        P.lucernario(u0, u0 + 7.0, v0, v0 + 5.0, H, 1.4)
