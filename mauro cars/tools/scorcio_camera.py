"""CAMERA DI UNO SCORCIO: disegna la mappa del gioco (bari_pista.glb + dettagli) SOPRA una foto di map/, senza
aprire Godot, per trovare in pochi secondi da dove è stata scattata (posizione, bussola, inclinazione, campo visivo).

    python tools/scorcio_camera.py map/6.png --cam=-400.5,368,2.3,0,8,80 [--box=-460,-340,330,540]
        -> map/calibra/6_camera.png (foto + muri colorati per direzione + spigoli bianchi) e 6_solo.png

cam = x est, y nord, quota sopra il suolo, bussola (0 = nord, 90 = est), inclinazione (+ = in su), campo
visivo ORIZZONTALE in gradi. I triangoli della zona si leggono una volta sola (cache in map/calibra/).
Lo usa anche scorcio_texture.py (proietta, Camera).
"""
from pathlib import Path
import json
import math
import sys

import numpy as np

QUI = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QUI / "tools"))
CALIBRA = QUI / "map" / "calibra"


class Camera:
    def __init__(self, x, y, alto, bussola, incl, fov, w, h, suolo=None):
        self.w, self.h = w, h
        z = alto + (suolo if suolo is not None else 0.0)
        self.c = np.array((x, y, z), float)
        b, p = math.radians(bussola), math.radians(incl)
        self.avanti = np.array((math.sin(b) * math.cos(p), math.cos(b) * math.cos(p), math.sin(p)))
        self.destra = np.array((math.cos(b), -math.sin(b), 0.0))
        self.su = np.cross(self.destra, self.avanti)
        self.f = (w / 2) / math.tan(math.radians(fov) / 2)

    def proietta(self, pts):
        """pts (..., 3) metri della mappa -> (u, v, profondità) pixel della foto."""
        d = np.asarray(pts, float) - self.c
        pz = d @ self.avanti
        px = d @ self.destra
        py = d @ self.su
        zz = np.maximum(pz, 0.05)
        return self.w / 2 + self.f * px / zz, self.h / 2 - self.f * py / zz, pz


def triangoli(box):
    """Triangoli di facciate, suolo e ferri dentro box (x0, x1, y0, y1): dict tipo -> array (n, 3, 3) x, y, z."""
    CALIBRA.mkdir(parents=True, exist_ok=True)
    cache = CALIBRA / ("tri_%d_%d_%d_%d.npz" % tuple(box))
    from ritaglia_mappa import leggi_glb, leggi_accessor, matrice, USCITA
    if cache.exists() and cache.stat().st_mtime > USCITA.stat().st_mtime:
        d = np.load(cache)
        return {k: d[k] for k in d.files}
    j, binario = leggi_glb(USCITA)
    gruppi = {"muro": [], "suolo": [], "ferro": [], "altro": []}

    def visita(i, padre):
        n = j["nodes"][i]
        m = padre @ matrice(n)
        nome = n.get("name", "")
        tipo = ("muro" if nome.startswith(("facciata", "pietra", "zoccolo")) else "ferro" if nome.startswith("ferro_")
                else "suolo" if nome.startswith(("strada", "piazza", "marciapiede", "terreno", "verde")) else "altro")
        if "mesh" in n:
            for p in j["meshes"][n["mesh"]]["primitives"]:
                pos = leggi_accessor(j, binario, p["attributes"]["POSITION"]) @ m[:3, :3].T + m[:3, 3]
                xyz = np.column_stack((pos[:, 0], -pos[:, 2], pos[:, 1]))
                idx = leggi_accessor(j, binario, p["indices"]).reshape(-1, 3)
                t = xyz[idx]
                ok = ((t[:, :, 0].max(1) > box[0]) & (t[:, :, 0].min(1) < box[1]) &
                      (t[:, :, 1].max(1) > box[2]) & (t[:, :, 1].min(1) < box[3]))
                if ok.any():
                    gruppi[tipo].append(t[ok])
        for c in n.get("children", []):
            visita(c, m)

    for i in j["scenes"][j.get("scene", 0)]["nodes"]:
        visita(i, np.eye(4))
    out = {k: (np.concatenate(v) if v else np.zeros((0, 3, 3))) for k, v in gruppi.items()}
    np.savez_compressed(cache, **out)
    return out


def quota_suolo(tri, x, y):
    """Quota del suolo sotto (x, y): il triangolo di suolo più vicino in pianta."""
    s = tri["suolo"]
    c = s.mean(1)
    k = np.argmin((c[:, 0] - x) ** 2 + (c[:, 1] - y) ** 2)
    return float(c[k, 2])


def spezza(t, lato=1.5):
    """Triangoli grandi spezzati finché il lato più lungo è sotto `lato` metri (così l'ordine dal lontano al
    vicino funziona anche per le facciate lunghe 20 m)."""
    out = []
    t = np.asarray(t)
    for _ in range(8):
        l = np.stack([np.linalg.norm(t[:, (k + 1) % 3] - t[:, k], axis=1) for k in range(3)], 1)
        grandi = l.max(1) > lato
        out.append(t[~grandi])
        g = t[grandi]
        if not len(g):
            break
        k = l[grandi].argmax(1)
        a = g[np.arange(len(g)), k]
        b = g[np.arange(len(g)), (k + 1) % 3]
        c = g[np.arange(len(g)), (k + 2) % 3]
        m = (a + b) / 2
        t = np.concatenate([np.stack([a, m, c], 1), np.stack([m, b, c], 1)])
    else:
        out.append(t)
    return np.concatenate(out)


def disegna(foto, cam, tri, uscita):
    """Pittore (dal lontano al vicino): muri colorati per direzione (N rosso, E verde, S blu, O giallo), suolo
    grigio, ferri bianchi; poi metà foto e metà modello, e i bordi del modello sopra."""
    from PIL import Image, ImageDraw
    w, h = cam.w, cam.h
    tutti = []
    for tipo, t in tri.items():
        if not len(t):
            continue
        if tipo in ("muro", "suolo"):
            vicini = np.linalg.norm(t.mean(1) - cam.c, axis=1) < 60
            t = spezza(t[vicini])
        u, v, z = cam.proietta(t)
        ok = (z > 0.3).all(1) & (u.max(1) > -50) & (u.min(1) < w + 50) & (v.max(1) > -50) & (v.min(1) < h + 50)
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        for k in np.flatnonzero(ok):
            tutti.append((z[k].mean(), tipo, u[k], v[k], n[k]))
    tutti.sort(key=lambda e: -e[0])
    img = Image.new("RGB", (w, h), (40, 40, 60))
    bordi = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    db = ImageDraw.Draw(bordi)
    for z, tipo, u, v, n in tutti:
        pts = list(zip(u.tolist(), v.tolist()))
        luce = 0.55 + 0.45 * abs(n[2])
        if tipo == "muro":
            a = math.degrees(math.atan2(n[0], n[1])) % 360
            base = [(220, 60, 60), (60, 200, 80), (70, 90, 230), (230, 210, 60)][int(((a + 45) % 360) // 90)]
        elif tipo == "suolo":
            base = (120, 120, 120)
        elif tipo == "ferro":
            base = (250, 250, 250)
        else:
            base = (170, 120, 200)
        col = tuple(int(c * luce) for c in base)
        if tipo == "altro":                      # dettagli piccoli: solo il contorno (non coprono i muri)
            if z < 25:
                db.line(pts + [pts[0]], fill=(200, 140, 255, 45), width=1)
            continue
        d.polygon(pts, fill=col)
    img.save(Path(str(uscita).replace("_camera", "_solo")))
    with Image.open(foto) as f:
        f = f.convert("RGB").resize((w, h))
    mix = Image.blend(f, img, 0.45)
    mix.paste(bordi, (0, 0), bordi)
    mix.save(uscita)


def main():
    from PIL import Image
    args = dict(a.lstrip("-").split("=", 1) for a in sys.argv[2:] if "=" in a)
    foto = QUI / sys.argv[1]
    with Image.open(foto) as f:
        w, h = f.size
    x, y, alto, bussola, incl, fov = (float(v) for v in args["cam"].split(","))
    box = [int(v) for v in args.get("box", "%d,%d,%d,%d" % (x - 90, x + 90, y - 90, y + 160)).split(",")]
    tri = triangoli(box)
    cam = Camera(x, y, alto, bussola, incl, fov, w, h, quota_suolo(tri, x, y))
    nome = foto.stem
    uscita = CALIBRA / ("%s_camera.png" % nome)
    disegna(foto, cam, tri, uscita)
    (CALIBRA / ("%s_camera.json" % nome)).write_text(json.dumps({"cam": [x, y, alto, bussola, incl, fov],
            "suolo": float(cam.c[2] - alto)}), encoding="utf-8")
    print("->", uscita.relative_to(QUI), "| triangoli:", {k: len(v) for k, v in tri.items()})


if __name__ == "__main__":
    main()
