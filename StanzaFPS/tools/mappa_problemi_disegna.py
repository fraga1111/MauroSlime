# Disegna i PROBLEMI 3D trovati da tools/mappa_problemi.py (Blender) sulla mappa vista dall'alto:
#   sfondo = quota del suolo camminabile (più chiaro = più alto), palazzi in grigio, pallini colorati per tipo,
#   e i PUNTI PEGGIORI numerati (riquadri da 40 m col punteggio più alto) con l'elenco in punti_peggiori.json:
#   per ognuno anche la riga --vista=... per fotografarlo nel gioco.
# Uso (da StanzaFPS/):  python tools/mappa_problemi_disegna.py ../mappe/largo_adua
import json, os, sys, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

CART = sys.argv[1] if len(sys.argv) > 1 else "../mappe/largo_adua"
OUT = os.path.join(CART, "problemi")
P = json.load(open(os.path.join(OUT, "problemi.json"), encoding="utf-8"))
D = json.load(open(os.path.join(CART, "mappa.json"), encoding="utf-8"))
H = np.load(os.path.join(OUT, "suolo.npy")); G = json.load(open(os.path.join(OUT, "suolo.json")))
H = np.where(H < -50, np.nan, H)

STILE = {  # tipo: (colore, peso nel punteggio, etichetta)
    "affogato": ("#e0302a", 3.0, "palazzo AFFOGATO (suolo sopra il piede del muro)"),
    "sospeso": ("#2a7de0", 2.0, "palazzo SOSPESO (fessura sotto il muro)"),
    "gradino": ("#f59a23", 0.4, "GRADINO nel suolo > 0,6 m (non si sale)"),
    "buco": ("#111111", 0.25, "BUCO (sotto non c'è niente)"),
    "pendenza": ("#a040c0", 1.0, "terreno troppo RIPIDO"),
    "quota_sospetta": ("#ff00ff", 5.0, "QUOTA sospetta (campione della Carta Tecnica)"),
}

ny, nx = H.shape; x0, y0, ps = G["x0"], G["y0"], G["passo"]
ext = (x0, x0 + nx * ps, y0, y0 + ny * ps)
fig, ax = plt.subplots(figsize=(18, 16), dpi=110)
ax.set_facecolor("#9fc3d8")
im = ax.imshow(H, origin="lower", extent=ext, cmap="Greens_r", vmin=-1, vmax=9, alpha=0.85)
plt.colorbar(im, ax=ax, fraction=0.025, pad=0.01, label="quota del suolo nel gioco (m)")
for q in D["poligoni"]:
    if q["tipo"] != "edificio": continue
    xs = [v[0] for v in q["p"]]; ys = [v[1] for v in q["p"]]
    if max(xs) < ext[0] or min(xs) > ext[1] or max(ys) < ext[2] or min(ys) > ext[3]: continue
    ax.add_patch(Polygon(q["p"], closed=True, fc="#cfcac2", ec="#8a857d", lw=0.4))
for tipo, (col, _, lab) in STILE.items():
    L = [p for p in P if p["tipo"] == tipo]
    if not L: continue
    s = {"buco": 2, "gradino": 3}.get(tipo, 14)
    if tipo == "quota_sospetta": s = 260
    ax.scatter([p["x"] for p in L], [p["y"] for p in L], s=s, c=col, label=f"{lab}: {len(L)}",
               marker="*" if tipo == "quota_sospetta" else "o", lw=0, zorder=3)

# punti peggiori: riquadri da 40 m, punteggio = somma di peso * gravità
CELLA = 40.0
punt = {}
for p in P:
    w = STILE[p["tipo"]][1] * (min(p["val"], 6.0) if p["tipo"] in ("affogato", "sospeso", "gradino") else 1.0)
    k = (math.floor(p["x"] / CELLA), math.floor(p["y"] / CELLA))
    punt.setdefault(k, [0.0, {}, []]); punt[k][0] += w
    punt[k][1][p["tipo"]] = punt[k][1].get(p["tipo"], 0) + 1; punt[k][2].append(p)
scelti = []
for k, (s, conta, L) in sorted(punt.items(), key=lambda kv: -kv[1][0]):
    if any(abs(k[0] - a[0]) <= 1 and abs(k[1] - a[1]) <= 1 for a, *_ in scelti): continue   # niente vicini doppi
    scelti.append((k, s, conta, L))
    if len(scelti) == 14: break
peggiori = []
for n, (k, s, conta, L) in enumerate(scelti, 1):
    cx = sum(p["x"] for p in L) / len(L); cy = sum(p["y"] for p in L) / len(L)
    z = np.nanmedian([H[int((p["y"] - y0) / ps), int((p["x"] - x0) / ps)] for p in L
                      if 0 <= int((p["y"] - y0) / ps) < ny and 0 <= int((p["x"] - x0) / ps) < nx] or [0.0])
    z = 0.0 if np.isnan(z) else float(z)
    # telecamera a 35 m da sud-est, alta 22 m sul suolo, che guarda il centro
    cam = (cx + 25, cy - 25, z + 22)
    vista = f"--vista={cam[0]:.0f},{cam[1]:.0f},{cam[2]:.0f},315,-32"
    nomi = sorted({p.get("nome") for p in L if p.get("nome")})
    peggiori.append(dict(n=n, x=round(cx, 1), y=round(cy, 1), suolo=round(z, 2), punteggio=round(s, 1),
                         conta=conta, palazzi=nomi, vista=vista))
    ax.add_patch(plt.Rectangle((k[0] * CELLA, k[1] * CELLA), CELLA, CELLA, fill=False, ec="#d4007a", lw=2, zorder=4))
    ax.text(k[0] * CELLA + 2, k[1] * CELLA + CELLA - 2, str(n), color="white", fontsize=13, weight="bold", va="top",
            zorder=5, bbox=dict(fc="#d4007a", ec="none", pad=1.5))
json.dump(peggiori, open(os.path.join(OUT, "punti_peggiori.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)

ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.set_aspect("equal")
ax.set_xlabel("x (m, est)"); ax.set_ylabel("y (m, nord)")
ax.set_title("Mauro of Duty - Largo Adua: problemi 3D nell'area giocabile (numeri = punti peggiori)")
ax.legend(loc="lower left", fontsize=10, markerscale=2.5, framealpha=0.9)
ax.grid(alpha=0.25)
plt.tight_layout(); plt.savefig(os.path.join(OUT, "mappa_problemi.png")); print("scritto", os.path.join(OUT, "mappa_problemi.png"))
for q in peggiori: print(q["n"], q["x"], q["y"], q["conta"], q["palazzi"][:3], q["vista"])
