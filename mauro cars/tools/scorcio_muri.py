"""Elenca i MURI (facciate piane) del gioco in una zona, raggruppati per piano: per scegliere su quali muri
mettere la foto di uno scorcio.    python tools/scorcio_muri.py -405,-360,360,376 [--verso=N|S|E|O]
Stampa: verso, punto A e B (x est, y nord) lungo il muro, quota bassa e alta."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from scorcio_camera import triangoli


def muri(box, verso=None):
    tri = triangoli([int(box[0]) - 40, int(box[1]) + 40, int(box[2]) - 40, int(box[3]) + 40])["muro"]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    c = tri.mean(1)
    k = (abs(n[:, 2]) < 0.2) & (c[:, 0] > box[0]) & (c[:, 0] < box[1]) & (c[:, 1] > box[2]) & (c[:, 1] < box[3])
    piani = {}
    for t, nn in zip(tri[k], n[k]):
        ang = np.degrees(np.arctan2(nn[0], nn[1])) % 360
        v = "NESO"[int(((ang + 45) % 360) // 90)]
        if verso and v != verso:
            continue
        d = nn[0] * t[0, 0] + nn[1] * t[0, 1]
        chiave = (round(ang / 3) * 3 % 360, round(d * 4) / 4)
        piani.setdefault(chiave, []).append(t)
    out = []
    for (ang, d), ts in piani.items():
        ts = np.array(ts)
        dirn = np.array((np.cos(np.radians(ang)), -np.sin(np.radians(ang))))   # lungo il muro
        p = ts.reshape(-1, 3)
        s = p[:, :2] @ dirn
        a, b = p[s.argmin()], p[s.argmax()]
        area = sum(np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) / 2 for t in ts)
        if area > 3:
            out.append(("NESO"[int(((ang + 45) % 360) // 90)], ang, a[:2], b[:2], p[:, 2].min(), p[:, 2].max(), area))
    return sorted(out, key=lambda e: -e[-1])


if __name__ == "__main__":
    box = [float(v) for v in sys.argv[1].split(",")]
    verso = next((a.split("=")[1] for a in sys.argv[2:] if a.startswith("--verso=")), None)
    for v, ang, a, b, z0, z1, area in muri(box, verso):
        print("%s %3d°  A (%.2f, %.2f)  B (%.2f, %.2f)  lungo %.1f m  quota %.2f..%.2f  area %.0f m²" % (
            v, ang, a[0], a[1], b[0], b[1], np.linalg.norm(b - a), z0, z1, area))
