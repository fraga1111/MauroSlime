"""LA STRADA VERA: texture dell'asfalto, mappa dell'usura e difetti (crepe, rattoppi, buche, tombini, macchie).

Scrive in gioco/pista/ (li usa scripts/pista/strada.gd):
- strada_grana.png    grana dell'asfalto che si ripete: R,G = rilievo, B = chiaro/scuro (dalla texture della mappa)
- strada_macchie.png  macchie larghe che si ripetono, tre grandezze in R,G,B: tolgono l'effetto "piastrella"
- strada_usura.webp   la città dall'alto (USURA_PASSO metri a pixel): R = dove passano le ruote, G = sporco ai
                      bordi della carreggiata, B = usura (incroci, semafori, fermate dell'autobus, curve strette)
- difetti.png / difetti_rilievo.png   tavola 4 x 4 dei difetti: colore + trasparenza / rilievo + ruvidità
- strada.json         rettangolo della mappa dell'usura, incroci e fermate vicino alla pista

Uso (cartella "mauro cars"):  python tools/strada_texture.py [--solo=difetti|usura|grana]     (numpy, scipy, Pillow)
Rifarlo se cambia la pista o la mappa grande; poi --import (vedi CLAUDE.md, "Asfalto e difetti").
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

QUI = Path(__file__).resolve().parent.parent
FUORI = QUI / "gioco" / "pista"
GLB = QUI / "gioco" / "mappa" / "bari_pista.glb"
ASFALTO = QUI.parent / "mappe" / "largo_adua" / "texture" / "asfalto.png"
CITTA = QUI.parent / "mappe" / "largo_adua" / "mappa.json"
USURA_PASSO = 0.25                     # metri a pixel
CORSIA = 4.6                           # larghezza di una corsia: decide quante coppie di scie ci stanno
RUOTE = 0.76                           # metri dal centro della corsia alla ruota
CELLA = 512
rnd = np.random.default_rng(18)


def rumore(n, scala, ottave=4):
    """Rumore morbido n x n che si ripete ai bordi, media 0 e scarto 1. scala = grandezza delle macchie in pixel."""
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None, :])
    s = np.zeros((n, n))
    for o in range(ottave):
        g = np.fft.ifft2(np.fft.fft2(rnd.standard_normal((n, n))) * np.exp(-2 * (np.pi * scala / 2 ** o * f) ** 2)).real
        s += g / g.std() * 0.55 ** o
    return (s - s.mean()) / s.std()


def morbida(a, da, a_):
    t = np.clip((a - da) / (a_ - da), 0, 1)
    return t * t * (3 - 2 * t)


def rilievo(h, forza):
    """Altezze (in pixel) -> R,G del rilievo (OpenGL: verde in su)."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * forza / 2
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * forza / 2
    l = np.sqrt(gx ** 2 + gy ** 2 + 1)
    return -gx / l * 0.5 + 0.5, gy / l * 0.5 + 0.5


def otto(a):
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


def fa_grana():
    a = np.asarray(Image.open(ASFALTO).convert("L").resize((512, 512), Image.LANCZOS), float) / 255
    a -= nd.gaussian_filter(a, 24, mode="wrap") - a.mean()                    # via le macchie: quelle le fa il gioco
    r, g = rilievo(nd.gaussian_filter(a, 0.7, mode="wrap") * 14, 1.0)
    Image.fromarray(np.dstack([otto(r), otto(g), otto(0.5 + (a - a.mean()) / a.std() * 0.16)])).save(FUORI / "strada_grana.png")
    m = [rumore(256, s) for s in (34, 16, 7)]
    Image.fromarray(np.dstack([otto(0.5 + x * 0.17) for x in m])).save(FUORI / "strada_macchie.png")


# ---------------------------------------------------------------- mappa dell'usura

def triangoli(nome):
    """Triangoli (x est, y nord) dei pezzi di mappa che cominciano per nome."""
    b = GLB.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + n])
    base = 20 + n + 8

    def leggi(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        tipo = {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]
        k = {"SCALAR": 1, "VEC3": 3}[a["type"]]
        return np.frombuffer(b, tipo, a["count"] * k, base + v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)
    for nd_ in j["nodes"]:
        if "mesh" in nd_ and nd_["name"].startswith(nome):
            t = np.array(nd_.get("translation", [0, 0, 0]))
            assert "rotation" not in nd_ and "scale" not in nd_ and "matrix" not in nd_, nd_["name"]
            for p in j["meshes"][nd_["mesh"]]["primitives"]:
                q = leggi(p["attributes"]["POSITION"]) + t
                yield from q[leggi(p["indices"])[:, 0]].reshape(-1, 3, 3)[:, :, [0, 2]] * (1, -1)


def fa_usura():
    P = np.array([p[:4] for p in json.loads((FUORI / "percorso.json").read_text(encoding="utf-8"))["punti"]])
    citta = json.loads(CITTA.read_text(encoding="utf-8"))
    x0, y0 = np.floor(P[:, :2].min(0) - 45)
    x1, y1 = np.ceil(P[:, :2].max(0) + 45)
    L, H = int((x1 - x0) / USURA_PASSO), int((y1 - y0) / USURA_PASSO)
    px = lambda q: [((x - x0) / USURA_PASSO, (y1 - y) / USURA_PASSO) for x, y in q]

    strada = Image.new("L", (L, H))
    d = ImageDraw.Draw(strada)
    for t in triangoli("strada"):
        d.polygon(px(t), fill=255)
    bordo = nd.distance_transform_edt(np.asarray(strada) > 0) * USURA_PASSO
    n = 1024
    disturbo = np.tile(rumore(n, 14), (H // n + 1, L // n + 1))[:H, :L]
    sporco = (1 - morbida(bordo + disturbo * 0.35, 0.1, 1.9)) * (np.asarray(strada) > 0)

    # la pista: tante corsie quante ci stanno, due scie di ruote per corsia
    t = np.roll(P[:, :2], -2, 0) - np.roll(P[:, :2], 2, 0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    sin_ = np.c_[-t[:, 1], t[:, 0]]
    ruote = Image.new("L", (L, H))
    d = ImageDraw.Draw(ruote)
    pista = Image.new("L", (L, H))
    dp = ImageDraw.Draw(pista)
    for i in range(len(P)):
        k = (i + 1) % len(P)
        dp.polygon(px([P[i, :2] + sin_[i] * P[i, 2], P[k, :2] + sin_[k] * P[k, 2],
                       P[k, :2] - sin_[k] * P[k, 3], P[i, :2] - sin_[i] * P[i, 3]]), fill=255)
    altre = Image.new("L", (L, H))
    da = ImageDraw.Draw(altre)
    nodi = {}
    for l in citta["linee"]:                                                  # le altre strade: una scia per verso
        if l["tipo"] != "strada":
            continue
        q = np.array(l["p"], float)
        for k, v in enumerate(l["p"]):
            nodi[tuple(np.round(v, 1))] = nodi.get(tuple(np.round(v, 1)), 0) + (1 if k in (0, len(l["p"]) - 1) else 2)
        for a, b in zip(q[:-1], q[1:]):
            u = (b - a) / max(np.linalg.norm(b - a), 0.01)
            s = np.array([-u[1], u[0]])
            for c in ((-1.7, 1.7) if l["larg"] >= 6 else (0,)):
                for r in (-RUOTE, RUOTE):
                    da.line(px([a + s * (c + r), b + s * (c + r)]), fill=150, width=2)
    ruote_a = np.asarray(altre) * (np.asarray(pista) == 0) / 255.0
    pezzi = np.maximum(1, np.round((P[:, 2] + P[:, 3]) / CORSIA)).astype(int)
    pezzi = nd.median_filter(pezzi, 25, mode="wrap")
    for i in range(len(P)):
        k = (i + 1) % len(P)
        for c in range(pezzi[i]):
            for r in (-RUOTE, RUOTE):
                q = []
                for j in (i, k):
                    larga = P[j, 2] + P[j, 3]
                    q.append(P[j, :2] + sin_[j] * (P[j, 2] - larga * (c + 0.5) / pezzi[i] + r))
                d.line(px(q), fill=255, width=2)
    ruote_t = nd.gaussian_filter(np.maximum(np.asarray(ruote) / 255.0, ruote_a), 0.30 / USURA_PASSO)
    ruote_t = np.clip(ruote_t / np.percentile(ruote_t[np.asarray(ruote) > 0], 60), 0, 1) * (0.86 + disturbo * 0.1)

    # usura: incroci (3 o più strade), fermate, curve strette
    incroci = [k for k, v in nodi.items() if v >= 3]
    fermate = [p["p"] for p in citta["punti"] if p["tipo"] == "fermata"]
    usura = np.zeros((H // 8, L // 8))
    yy, xx = np.mgrid[0:H // 8, 0:L // 8]
    X, Y = x0 + (xx + 0.5) * 8 * USURA_PASSO, y1 - (yy + 0.5) * 8 * USURA_PASSO
    curve = [P[i, :2] for i in range(0, len(P), 4)
             if np.degrees(np.arccos(np.clip(t[i - 3] @ t[(i + 3) % len(P)], -1, 1))) > 18]
    for gruppo, raggio, forza in ((incroci, 9, 1.0), (fermate, 9, 1.0), (curve, 7, 0.7)):
        for p in gruppo:
            if x0 < p[0] < x1 and y0 < p[1] < y1:
                usura = np.maximum(usura, forza * np.exp(-((X - p[0]) ** 2 + (Y - p[1]) ** 2) / (2 * raggio ** 2)))
    usura = nd.zoom(usura, (H / usura.shape[0], L / usura.shape[1]), order=1)
    fuori = np.dstack([otto(ruote_t), otto(sporco), otto(usura)])
    Image.fromarray(fuori).save(FUORI / "strada_usura.webp", quality=88, method=6)

    vicino = lambda p, m: np.hypot(*(P[:, :2] - p).T).min() < m
    dati = {"_note": "Fatto da tools/strada_texture.py: non modificare a mano. Metri: x est, y nord.",
            "rett": [float(x0), float(y0), float(x1), float(y1)],
            "incroci": [[float(a), float(b)] for a, b in incroci if vicino((a, b), 14)],
            "fermate": [p for p in fermate if vicino(p, 14)]}
    (FUORI / "strada.json").write_text(json.dumps(dati, ensure_ascii=False), encoding="utf-8")
    print("usura %d x %d, incroci %d, fermate %d, curve %d, corsie da %d a %d" % (
        L, H, len(dati["incroci"]), len(dati["fermate"]), len(curve), pezzi.min(), pezzi.max()))


# ---------------------------------------------------------------- difetti

def linea_crepa(d, p, ang, lunga, largo, rami):
    """Una crepa che va a zig-zag e si dirama."""
    verso = ang
    while lunga > 0 and 20 < p[0] < CELLA - 20 and 20 < p[1] < CELLA - 20:
        ang += rnd.normal(0, 0.42) + (verso - ang) * 0.22                    # va a zig-zag ma tiene la direzione
        passo = rnd.uniform(7, 16)
        q = (p[0] + np.cos(ang) * passo, p[1] + np.sin(ang) * passo)
        d.line([p, q], fill=255, width=max(1, int(round(largo * rnd.uniform(0.6, 1.3)))))
        if rami and rnd.random() < 0.16:
            linea_crepa(d, q, ang + rnd.choice([-1, 1]) * rnd.uniform(0.5, 1.2), lunga * rnd.uniform(0.25, 0.6),
                        largo * 0.65, rami - 1)
        p, lunga = q, lunga - passo


def sfumata():
    """1 in mezzo alla cella, 0 sul bordo."""
    a = np.abs(np.linspace(-1, 1, CELLA))
    return morbida(-np.maximum(a[:, None], a[None, :]), -0.97, -0.80)


def fa_difetti():
    n = CELLA
    y, x = np.mgrid[0:n, 0:n] / (n / 2) - 1 + 1 / n                         # -1..1
    grana = np.asarray(Image.open(ASFALTO).convert("L").resize((n, n), Image.LANCZOS), float) / 255
    grana = (grana - grana.mean()) / grana.std()
    fini, medie, larghe = rumore(n, 5), rumore(n, 18), rumore(n, 60)
    orlo = sfumata()
    tavola = np.zeros((4 * n, 4 * n, 4))
    ril = np.zeros((4 * n, 4 * n, 3))

    def metti(k, colore, alfa, altezza, ruvido, forza=1.0):
        r, g = rilievo(altezza, forza)
        c, q = (k % 4) * n, (k // 4) * n
        colore = colore if np.ndim(colore) else np.full((n, n), colore)
        col = colore if np.ndim(colore) == 3 else np.dstack([colore, colore, colore])
        tavola[q:q + n, c:c + n] = np.dstack([col, np.clip(alfa, 0, 1) * orlo])
        ril[q:q + n, c:c + n] = np.dstack([r, g, np.broadcast_to(ruvido, (n, n))])

    # 0-2 crepe ramificate, 3 "pelle di coccodrillo"
    for k in range(4):
        im = Image.new("L", (n, n))
        d = ImageDraw.Draw(im)
        if k < 3:
            linea_crepa(d, (n * (0.42, 0.55, 0.5)[k], 30), np.pi / 2, n * 1.5, 3.2, 2 if k < 2 else 1)
            if k == 2:
                linea_crepa(d, (30, n * 0.62), -0.25, n * 1.5, 2.8, 1)
            zona = np.ones((n, n))
        else:
            semi = rnd.uniform(0, n, (150, 2))
            dist = np.sort(np.stack([np.hypot(x * n / 2 + n / 2 + medie * 5 - a, y * n / 2 + n / 2 + fini * 3 - b) for a, b in semi]), 0)[:2]
            im = Image.fromarray(otto(1 - (dist[1] - dist[0]) / 6))
            zona = morbida(-np.hypot(x, y) + larghe * 0.12, -0.85, -0.45)
        c = nd.gaussian_filter(np.asarray(im, float) / 255, 0.9)
        c = np.clip(c * 1.5, 0, 1) * zona
        alone = nd.gaussian_filter(c, 7)
        metti(k, 0.055 + 0.05 * grana * (1 - c), np.maximum(c * 0.95, np.clip(alone * 1.0, 0, 0.35)), -c * 5, 0.95)

    # 4-6 rattoppi di bitume (rettangoli tagliati male, col bordo sigillato), 7 sigillatura lunga
    for k, (lx, ly) in zip((4, 5, 6), ((0.80, 0.62), (0.58, 0.84), (0.82, 0.82))):
        bx = lx - np.abs(x + 0.010 * medie) + 0.004 * fini
        by = ly - np.abs(y + 0.012 * larghe) + 0.004 * fini
        dentro = np.minimum(bx, by) if k < 6 else 0.74 - np.hypot(x * 1.02, y) + 0.07 * larghe + 0.006 * fini
        a = morbida(dentro, 0, 0.03)
        catrame = np.exp(-((dentro - 0.02) / 0.035) ** 2)
        tono = (0.205 if k == 4 else 0.235 if k == 5 else 0.185) + 0.022 * grana + 0.016 * medie
        metti(k, tono * (1 - catrame * 0.65), a * 0.96, a * 4 + grana * 0.5 + larghe, 0.88 - 0.4 * catrame)
    centro = nd.gaussian_filter1d(rnd.standard_normal(n), 45)[:, None]
    centro *= 0.10 / centro.std()
    s = np.abs(x - centro) + 0.012 * fini
    a = (1 - morbida(s, 0.05, 0.09)) * morbida(-np.abs(y) + 0.05 * medie, -0.95, -0.7)
    metti(7, 0.045 + 0.01 * medie, a * 0.94, a * 3, 0.45)

    # 8-9 buche: orlo sbriciolato chiaro, fondo scuro con la ghiaia
    for k, (sx, sy) in zip((8, 9), ((1.0, 1.25), (1.35, 1.0))):
        r = np.hypot(x * sx, y * sy) + 0.085 * larghe + 0.045 * medie + 0.018 * fini
        fondo = 1 - morbida(r, 0.42, 0.62)
        orlo_b = np.exp(-((r - 0.64) / 0.06) ** 2)
        sassi = nd.gaussian_filter(rnd.random((n, n)), 2.2)
        sassi = (sassi - sassi.mean()) / sassi.std()
        ombra = morbida(-(y + 0.0), -0.1, 0.5) * fondo                        # il lato alto resta in ombra
        tono = 0.235 + 0.03 * grana + orlo_b * 0.10
        tono = tono * (1 - fondo) + fondo * (0.150 + 0.045 * np.clip(sassi, -1, 2.5) - 0.05 * ombra)
        col = np.dstack([tono * 1.04, tono, tono * 0.93])
        metti(k, col, 1 - morbida(r, 0.70, 0.90), -fondo * 34 + orlo_b * 3 + sassi * fondo * 2.0 + grana * 0.5, 0.95)

    # 10 tombino tondo, 11 chiusino quadrato
    for k in (10, 11):
        q = np.hypot(x, y) if k == 10 else np.maximum(np.abs(x), np.abs(y))
        ferro = 1 - morbida(q, 0.60, 0.61)
        telaio = morbida(q, 0.62, 0.63) * (1 - morbida(q, 0.70, 0.71))
        fessura = morbida(q, 0.595, 0.605) * (1 - morbida(q, 0.62, 0.63))
        cemento = 1 - morbida(q + 0.006 * fini + 0.01 * medie, 0.76, 0.80)
        if k == 10:
            rombi = np.maximum(np.cos((x + y) * 34), np.cos((x - y) * 34))
            buchi = np.zeros((n, n))
            for ang in np.arange(0, 2 * np.pi, np.pi / 3):
                buchi = np.maximum(buchi, 1 - morbida(np.hypot(x - 0.44 * np.cos(ang), y - 0.44 * np.sin(ang)), 0.028, 0.045))
        else:
            rombi = np.where((np.floor(x * 7) + np.floor(y * 7)) % 2 == 0, np.cos(x * 60), np.cos(y * 60))
            buchi = np.maximum(*(1 - morbida(np.hypot(x - c, y), 0.03, 0.05) for c in (-0.45, 0.45)))
        rialzo = morbida(rombi, 0.55, 0.85) * ferro
        tono = 0.20 + 0.02 * grana
        tono = tono * (1 - ferro - telaio) + (ferro + telaio) * (0.215 + 0.07 * rialzo + 0.015 * medie)
        tono = tono * (1 - np.maximum(fessura, buchi) * 0.85)
        ruggine = np.clip(larghe * 0.12, 0, 0.2) * (ferro + telaio)
        col = np.dstack([tono * (1 + ruggine), tono, tono * (0.97 - ruggine)])
        metti(k, col, cemento, rialzo * 2.2 - np.maximum(fessura, buchi) * 5 + telaio * 1.5, 0.92 - 0.42 * (ferro + telaio))

    # 12-13 olio: macchia con gocce
    for k in (12, 13):
        r = np.hypot(x * (1 if k == 12 else 1.5), y) + 0.16 * larghe + 0.05 * medie
        m = 1 - morbida(r, 0.22, 0.62)
        for _ in range(26):
            a, b, g = rnd.uniform(-0.75, 0.75), rnd.uniform(-0.75, 0.75), rnd.uniform(0.012, 0.05)
            m = np.maximum(m, 0.8 * (1 - morbida(np.hypot(x - a, y - b), g * 0.5, g)))
        metti(k, 0.035 + 0.004 * medie, m * (0.62 + 0.12 * medie), np.zeros((n, n)), 0.30)

    # 14 frenata (due scie), 15 polvere e sabbia
    scia = sum(np.exp(-(np.abs(x - c) / 0.105) ** 4) for c in (-0.62, 0.62))
    righe = 0.75 + 0.25 * np.sin(x * 190) + 0.12 * fini
    metti(14, 0.035, scia * righe * 0.62 * morbida(y + 1, 0.0, 0.55) * (0.85 + 0.15 * medie), np.zeros((n, n)), 0.7)
    m = np.clip(0.42 + 0.33 * larghe + 0.22 * medie + 0.12 * fini - np.hypot(x, y) * 0.62, 0, 1)
    tono = 0.40 + 0.05 * fini + 0.03 * grana
    metti(15, np.dstack([tono * 1.06, tono * 0.98, tono * 0.84]), m * 0.75, m * 1.5 + fini * 0.3, 1.0)

    # sotto le parti trasparenti il colore del pezzo più vicino: niente aloni quando la texture si rimpicciolisce
    a = tavola[..., 3]
    vicini = nd.distance_transform_edt(a < 0.02, return_distances=False, return_indices=True)
    tavola[..., :3] = tavola[..., :3][tuple(vicini)]
    Image.fromarray(otto(tavola)).save(FUORI / "difetti.png")
    Image.fromarray(otto(ril)).save(FUORI / "difetti_rilievo.png")


if __name__ == "__main__":
    solo = next((a.split("=")[1] for a in sys.argv if a.startswith("--solo=")), "")
    for nome, fa in (("grana", fa_grana), ("usura", fa_usura), ("difetti", fa_difetti)):
        if solo in ("", nome):
            fa()
            print("fatto:", nome)
