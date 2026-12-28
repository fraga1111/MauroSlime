"""LA CITTÀ VIVA: legge gioco/mappa/bari_pista.glb e scrive in gioco/pista/ quello che serve a luci e sporco:

- citta.json   lampioni [x, y, z] (la lampada), finestre da accendere [x, y, z, larga, alta, giro] entro VICINO metri dalla pista
- citta_suolo.png  la città dall'alto, 0,5 m a pixel (stesso rettangolo di strada.json): R = ombra ai piedi dei palazzi,
               G e B = quota del suolo (da -10 a 40 m, G parte grossa, B parte fine): serve allo sporco dei muri

    python tools/citta_viva.py     (dopo ogni ritaglia_mappa.py o se cambia la pista; poi --import)
"""
import json, re, struct
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

QUI = Path(__file__).resolve().parent.parent / "gioco"
VICINO = 75.0
ACCESE = 0.34          # parte delle finestre salvate (quante si accendono lo decide Config.FINESTRE_ACCESE)
PASSO = 0.5
TIPI = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}
SUOLO = ("terreno", "strada", "ciclabile", "marciapiede", "piazza", "verde", "parcheggio", "banchina", "molo")

b = (QUI / "mappa/bari_pista.glb").read_bytes()
lung = struct.unpack("<I", b[12:16])[0]
j = json.loads(b[20:20 + lung])
bin_ = memoryview(b)[28 + lung:]


def acc(i):
    a = j["accessors"][i]
    v = j["bufferViews"][a["bufferView"]]
    k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
    return np.frombuffer(bin_, TIPI[a["componentType"]], a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)


def pezzi(inizi):
    for nd in j["nodes"]:
        if "mesh" in nd and nd["name"].startswith(inizi):
            for p in j["meshes"][nd["mesh"]]["primitives"]:
                yield (acc(p["attributes"]["POSITION"]) + np.array(nd.get("translation", [0, 0, 0])),
                       acc(p["indices"]).reshape(-1, 3).astype(int))


def isole(v, f):
    """I pezzi staccati di una mesh: indice del pezzo per ogni vertice."""
    q, inv = np.unique(np.round(v * 100).astype(int), axis=0, return_inverse=True)
    g = inv.ravel()[f]
    m = coo_matrix((np.ones(len(g) * 2), (np.r_[g[:, 0], g[:, 1]], np.r_[g[:, 1], g[:, 2]])), (len(q), len(q)))
    return connected_components(m, False)[1][inv.ravel()]


pista = np.array(json.loads((QUI / "pista/percorso.json").read_text(encoding="utf8"))["punti"])[:, :2]
albero = cKDTree(pista * [1, -1])                                 # x, z del gioco

# ---------------- quota del suolo e ombra ai piedi dei palazzi
r = json.loads((QUI / "pista/strada.json").read_text())["rett"]    # x0, y0, x1, y1 (est, nord)
W, H = int((r[2] - r[0]) / PASSO), int((r[3] - r[1]) / PASSO)
su = lambda p: ((p[:, 0] - r[0]) / PASSO, (p[:, 2] + r[3]) / PASSO)
quota = np.full((H, W), np.nan, np.float32)
for v, f in pezzi(SUOLO):
    X, Y = su(v)
    for t in f:                                                    # triangoli grandi: riempiti; quota dal piano
        x, y, z = X[t], Y[t], v[t, 1]
        x0, x1, y0, y1 = int(max(x.min(), 0)), int(min(x.max() + 1, W)), int(max(y.min(), 0)), int(min(y.max() + 1, H))
        d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if x1 <= x0 or y1 <= y0 or abs(d) < 1e-9:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d
        c = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d
        dentro = (a >= -0.01) & (c >= -0.01) & (a + c <= 1.01)
        q = a * z[0] + c * z[1] + (1 - a - c) * z[2]
        s = quota[y0:y1, x0:x1]
        s[dentro] = np.fmax(s[dentro], q[dentro])
vuoti = np.isnan(quota)
vicino = distance_transform_edt(vuoti, return_distances=False, return_indices=True)
quota = quota[tuple(vicino)]
muri = Image.new("1", (W * 2, H * 2))
dis = ImageDraw.Draw(muri)
for v, f in pezzi(("facciata", "pietra_", "zoccolo", "mattoni_fondo")):
    X, Y = su(v)
    ix = np.clip(X.astype(int), 0, W - 1); iy = np.clip(Y.astype(int), 0, H - 1)
    basso = v[:, 1] - quota[iy, ix] < 1.2
    no = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    dritto = np.abs(no[:, 1]) < 0.4 * np.linalg.norm(no, axis=1)      # solo i muri, non i piani
    for t in f[basso[f].any(1) & dritto]:
        dis.line([(X[k] * 2, Y[k] * 2) for k in (*t, t[0])], fill=1)
dist = distance_transform_edt(~np.array(muri)) * PASSO / 2
ombra = (0.75 * np.exp(-dist / 0.9) + 0.25 * np.exp(-dist / 3.5)).reshape(H, 2, W, 2).mean((1, 3))
ombra = gaussian_filter(ombra, 0.6)
q = np.clip((gaussian_filter(quota, 1.0) + 10) / 50, 0, 0.9999) * 255
Image.fromarray(np.dstack([ombra * 255, np.floor(q), (q % 1) * 255]).astype(np.uint8)).save(QUI / "pista/citta_suolo.png", optimize=True)


def quota_in(p):
    X, Y = su(p)
    return quota[np.clip(Y.astype(int), 0, H - 1), np.clip(X.astype(int), 0, W - 1)]


# ---------------- lampioni: le lampade alte più di 3,2 m vicino alla pista
lam = []
for v, f in pezzi(("luce",)):
    c = isole(v, f)
    for k in range(c.max() + 1):
        w = v[c == k]
        d = np.ptp(w, 0)
        if d.max() > 0.15 and max(d[0], d[2]) < 1.2:                # (1,8 x 0,1: insegne luminose, non lampioni)
            lam.append(np.r_[(w.min(0) + w.max(0)) / 2])
lam = np.array(lam)
alto = lam[:, 1] - quota_in(lam)
lam = lam[(alto > 2.6) & (alto < 14) & (albero.query(lam[:, [0, 2]])[0] < VICINO)]
scelti = []
for p in lam:                                                      # lampade doppie sullo stesso palo: una sola
    if all(np.linalg.norm(p - s) > 2.5 for s in scelti):
        scelti.append(p)
# ---------------- finestre
FACCIATE = json.loads((QUI / "facciate/facciate.json").read_text(encoding="utf8"))
foto = [(np.array(m["a"]), np.array(m["b"])) for m in FACCIATE["muri"]]


def in_aria(q, alto):
    """La finestra stava nei piani che facciate.gd toglie ("abbassa"): resterebbe accesa nel cielo."""
    for d in FACCIATE["abbassa"]:
        p = np.array(d["pianta"]) * [1, -1]
        r = np.roll(p, -1, 0)
        if alto < d.get("pulisci", d["a"]):
            continue
        t = np.clip(((q - p) * (r - p)).sum(1) / np.maximum(((r - p) ** 2).sum(1), 1e-6), 0, 1)
        vicino = np.linalg.norm(p + t[:, None] * (r - p) - q, axis=1).min() < d.get("margine", 0.45)
        taglia = (p[:, 1] > q[1]) != (r[:, 1] > q[1])
        x = p[:, 0] + (q[1] - p[:, 1]) / np.where(r[:, 1] == p[:, 1], 1e-9, r[:, 1] - p[:, 1]) * (r[:, 0] - p[:, 0])
        if vicino or (taglia & (q[0] < x)).sum() % 2:
            return True
    return False


rnd = np.random.default_rng(7)
fin = []
for v, f in pezzi(("finestra", "q_fin_")):
    c = isole(v, f)
    ordine = np.argsort(c)
    for w in np.split(v[ordine], np.unique(c[ordine], return_index=True)[1][1:]):
        if rnd.random() > ACCESE or len(w) < 4:
            continue
        m = (w.min(0) + w.max(0)) / 2
        alta = np.ptp(w[:, 1])
        dd, ii = albero.query(m[[0, 2]])
        if dd > VICINO or not 0.7 < alta < 3.2:
            continue
        p = w[:, [0, 2]] - w[:, [0, 2]].mean(0)
        u = np.linalg.svd(p, full_matrices=False)[2][0]
        s = p @ u
        largo = np.ptp(s)
        if not 0.5 < largo < 2.6:
            continue
        n = np.array([-u[1], u[0]])                                # verso la strada
        verso = albero.data[ii] - m[[0, 2]]
        n = n if n @ verso > 0 else -n
        spesso = (p @ n).max()
        q = m[[0, 2]]
        cieco = in_aria(q, m[1])
        for a, bb in foto:                                         # lì davanti ora c'è una facciata dalla foto
            a2, b2 = a * [1, -1], bb * [1, -1]
            t = np.clip((q - a2) @ (b2 - a2) / max((b2 - a2) @ (b2 - a2), 1e-6), 0, 1)
            if np.linalg.norm(q - a2 - t * (b2 - a2)) < 1.3:
                cieco = True
                break
        if cieco:
            continue
        q = q + n * (spesso + 0.02)
        fin.append([q[0], m[1], q[1], largo, alta, np.arctan2(n[0], n[1])])
rnd = np.random.default_rng(11)
for m in FACCIATE["muri"]:                                         # vetri delle facciate disegnate (facciate_corso.py)
    a, b = np.array(m["a"]) * [1, -1], np.array(m["b"]) * [1, -1]
    u = (b - a) / np.linalg.norm(b - a)
    n = np.array([-u[1], u[0]])
    for x, y, w, h in m.get("luci", []):
        q = a + u * x + n * (m["stacco"] + 0.02)
        if rnd.random() < ACCESE and albero.query(q)[0] < VICINO:
            fin.append([q[0], y, q[1], w, h, np.arctan2(n[0], n[1])])
tondo = lambda l, n: [[round(float(x), n) for x in t] for t in l]
(QUI / "pista/citta.json").write_text(json.dumps({"_note": "scritto da tools/citta_viva.py", "lampioni": tondo(scelti, 2),
        "finestre": tondo(fin, 2)}, separators=(",", ":")), encoding="utf8")
print("lampioni", len(scelti), "finestre", len(fin), "quota", quota.min().round(1), quota.max().round(1), (W, H))
