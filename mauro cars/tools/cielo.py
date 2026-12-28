"""IL CIELO del gioco: due foto a 360 gradi (HDRI di Poly Haven, licenza CC0, in cielo_hdr/, non vanno su GitHub)
diventano gioco/pista/cielo_sole.webp e cielo_pioggia.webp, che legge scripts/pista/atmosfera.gd.

    python tools/cielo.py          (poi --import; i .hdr: https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/<nome>_4k.hdr)

- la foto è girata in modo che il sole stia dove sta la luce del gioco (sole_gradi in pista/atmosfera_sole.json);
- colori in radice quadrata, da 0 a MASSIMO (lo shader li rimette a posto): così basta un .webp piccolo;
- sotto l'orizzonte c'è il colore della strada: è quello che si riflette sulle fiancate delle macchine.
"""
import json, math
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


for nome, (file, sole_foto, atm, terra) in CIELI.items():
    a = leggi_hdr(QUI / "cielo_hdr" / f"{file}.hdr")
    H, W = a.shape[:2]
    a /= np.median(a[:H // 2].mean(2)) * 2.0                     # cielo medio = 0,5
    g = json.loads((QUI / "gioco/pista" / atm).read_text(encoding="utf8")).get("sole_gradi", [-48, -40, 0])
    r = math.radians(g[1])
    vuole = math.degrees(math.atan2(math.sin(r), -math.cos(r))) % 360   # 0 = nord (-Z), 90 = est
    a = np.roll(a, int(round((vuole - sole_foto) / 360 * W)), 1)
    y = (np.arange(H) + 0.5) / H
    k = np.clip((y - 0.5) / 0.03, 0, 1)[:, None, None]
    a = a * (1 - k) + np.array(terra, np.float32) * k
    e = np.sqrt(np.clip(a / MASSIMO, 0, 1)) * 255
    e += np.random.default_rng(1).random(e.shape) - 0.5              # niente gradini nelle sfumature
    Image.fromarray(np.clip(e + 0.5, 0, 255).astype(np.uint8)).save(QUI / "gioco/pista" / f"cielo_{nome}.webp", quality=93, method=6)
    print(nome, "orizzonte", (a[int(H * 0.485)].mean(0)).round(2))
