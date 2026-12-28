"""IL CIELO del gioco: due foto a 360 gradi (HDRI di Poly Haven, licenza CC0, in cielo_hdr/, non vanno su GitHub)
diventano gioco/pista/cielo_sole.webp e cielo_pioggia.webp, che legge scripts/pista/atmosfera.gd. Il cielo della NOTTE
(cielo_notte.webp: blu, stelle, luna, nuvole appena visibili, chiarore della città all'orizzonte) è disegnato qui, senza foto.

    python tools/cielo.py [--solo=notte]         (poi --import; i .hdr: https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/<nome>_4k.hdr)

- la foto è girata in modo che il sole stia dove sta la luce del gioco (sole_gradi in pista/atmosfera_sole.json);
- colori in radice quadrata, da 0 a MASSIMO (lo shader li rimette a posto): così basta un .webp piccolo;
- sotto l'orizzonte c'è il colore della strada: è quello che si riflette sulle fiancate delle macchine.
"""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image

QUI = Path(__file__).resolve().parent.parent
MASSIMO = 4.0
CIELI = {"sole": ("kloofendal_48d_partly_cloudy_puresky", 214.2, "atmosfera_sole.json", (0.20, 0.19, 0.18)),
         "pioggia": ("kloofendal_overcast_puresky", 209.4, "atmosfera_pioggia.json", (0.22, 0.23, 0.24))}


def leggi_hdr(p):
    b = Path(p).read_bytes()
    i = b.index(b"\n\n") + 2
    j = b.index(b"\n", i)
    t = b[i:j].split()
    H, W, k = int(t[1]), int(t[3]), 0
    m = np.frombuffer(b, np.uint8, offset=j + 1)
    o = np.zeros((H, W, 4), np.uint8)
    for y in range(H):
        k += 4
        for c in range(4):
            x = 0
            while x < W:
                n = int(m[k]); k += 1
                if n > 128:
                    o[y, x:x + n - 128, c] = m[k]; k += 1; x += n - 128
                else:
                    o[y, x:x + n, c] = m[k:k + n]; k += n; x += n
    return o[..., :3] * np.exp2(o[..., 3:].astype(np.float32) - 136)


def verso(atm):
    """Dove sta il sole (o la luna): gradi dal nord verso est, e altezza."""
    g = json.loads((QUI / "gioco/pista" / atm).read_text(encoding="utf8")).get("sole_gradi", [-48, -40, 0])
    r = math.radians(g[1])
    return math.degrees(math.atan2(math.sin(r), -math.cos(r))) % 360, -g[0]          # 0 = nord (-Z), 90 = est


def salva(nome, a, terra):
    H = a.shape[0]
    y = (np.arange(H) + 0.5) / H
    k = np.clip((y - 0.5) / 0.03, 0, 1)[:, None, None]
    a = a * (1 - k) + np.array(terra, np.float32) * k
    e = np.sqrt(np.clip(a / MASSIMO, 0, 1)) * 255
    e += np.random.default_rng(1).random(e.shape) - 0.5              # niente gradini nelle sfumature
    Image.fromarray(np.clip(e + 0.5, 0, 255).astype(np.uint8)).save(QUI / "gioco/pista" / f"cielo_{nome}.webp", quality=93, method=6)
    print(nome, "orizzonte", (a[int(H * 0.485)].mean(0)).round(3))


def notte(W=4096, H=2048):
    rnd = np.random.default_rng(7)
    az = (np.arange(W) + 0.5) / W * 2 * np.pi
    el = (0.5 - (np.arange(H) + 0.5) / H) * np.pi
    d = np.stack([np.cos(el)[:, None] * np.sin(az)[None], np.repeat(np.sin(el)[:, None], W, 1), np.cos(el)[:, None] * np.cos(az)[None]], -1)
    su = np.clip(d[..., 1:2], 0, 1)
    a = np.array([0.012, 0.022, 0.060]) + np.array([0.060, 0.060, 0.085]) * np.exp(-su * 7) + np.array([0.050, 0.030, 0.012]) * np.exp(-su * 18)
    nuvole = np.zeros((H, W))                                                         # onde in 3D: niente giunta né poli storti
    for o in range(5):
        for _ in range(9):
            v = rnd.normal(size=3); v /= np.linalg.norm(v)
            nuvole += np.sin(d @ (v * np.array([1, 2.6, 1])) * 3.2 * 1.9 ** o + rnd.random() * 6.28) / 1.75 ** o
    nuvole = np.clip(nuvole / nuvole.std() * 0.5 - 0.15, 0, 1)[..., None]
    n = 3800                                                                          # stelle, sparse uguali su tutta la volta
    y = np.arcsin(rnd.uniform(0.03, 1, n)); x = rnd.uniform(0, W, n)
    forza = 0.10 + 2.6 * rnd.random(n) ** 9
    tinta = np.stack([rnd.uniform(0.75, 1, n), rnd.uniform(0.82, 0.95, n), rnd.uniform(0.8, 1.05, n)], 1)
    st = np.zeros((H, W, 3))
    for i in range(n):
        r = int((0.5 - y[i] / np.pi) * H); c = int(x[i]); largo = max(1, int(round(1 / max(math.cos(y[i]), 0.05))))
        for dy, dx, k in ((0, 0, 1), (0, 1, 0.45), (1, 0, 0.45), (1, 1, 0.25)):
            for q in range(largo):
                st[r + dy, (c + dx * largo + q) % W] += forza[i] * k * tinta[i] * min(1.0, math.sin(y[i]) * 4)
    a = a + st * (1 - nuvole) ** 2 + nuvole * np.array([0.030, 0.034, 0.050])
    g, h = verso("atmosfera_notte.json")
    g, h = math.radians(g), math.radians(h)
    l = np.array([math.cos(h) * math.sin(g), math.sin(h), math.cos(h) * math.cos(g)])
    ang = np.degrees(np.arccos(np.clip(d @ l, -1, 1)))[..., None]
    lato = np.cross(l, [0, 1, 0]); lato /= np.linalg.norm(lato); alto = np.cross(lato, l)
    R = 1.15                                                                          # raggio in gradi: il doppio del vero, da film
    u, v = np.degrees(d @ lato) / R, np.degrees(d @ alto) / R
    mari = sum(np.exp(-((u - p) ** 2 + (v - q) ** 2) / s) * f for p, q, s, f in
               ((-0.35, 0.35, 0.10, 0.5), (0.25, 0.4, 0.07, 0.45), (-0.45, -0.1, 0.12, 0.4), (0.45, 0.0, 0.05, 0.35), (0.1, -0.55, 0.05, 0.25)))
    disco = np.clip((R - ang) / 0.09, 0, 1)
    a = a * (1 - disco) + disco * np.array([2.7, 2.6, 2.35]) * (1 - np.clip(mari, 0, 0.6))[..., None]
    a += np.array([0.10, 0.115, 0.16]) * np.exp(-np.clip(ang - R, 0, None) / 4.5) * (1 - disco)
    return a


solo = [x.split("=")[1] for x in sys.argv if x.startswith("--solo=")]
if not solo or "notte" in solo:
    salva("notte", notte(), (0.045, 0.045, 0.055))
for nome, (file, sole_foto, atm, terra) in CIELI.items():
    if solo and nome not in solo:
        continue
    a = leggi_hdr(QUI / "cielo_hdr" / f"{file}.hdr")
    H, W = a.shape[:2]
    a /= np.median(a[:H // 2].mean(2)) * 2.0                     # cielo medio = 0,5
    vuole, _ = verso(atm)
    a = np.roll(a, int(round((vuole - sole_foto) / 360 * W)), 1)
    salva(nome, a, terra)
