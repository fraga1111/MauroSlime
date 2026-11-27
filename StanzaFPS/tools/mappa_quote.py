# QUOTE DEL TERRENO dalla Carta Tecnica Regionale della Puglia: poche quote a campione su una griglia, il resto
# triangolato (lo fa mappa/terreno.py dentro Blender).
#   python tools/mappa_quote.py ../mappe/largo_adua [--passo=150]
# Per ogni nodo della griglia (ogni PASSO metri) prende la mediana dei punti "quota al suolo" e "quota piede
# fabbricato" entro RAGGIO metri. Le quote sono RELATIVE a Piazza Mercantile (= 0 nel gioco, ~1,3 m s.l.m.).
# I nodi senza punti (mare, fuori dai riquadri scaricati) prendono la media dei nodi misurati più vicini.
# Scrive ../mappe/<zona>/quote_suolo.json. Bari è piatta: la città va da ~-1 a ~+3 m rispetto alla piazza.
import json, os, sys
import numpy as np
from ctr_puglia import punti_quotati

cart = sys.argv[1]
ARGS = dict(a.lstrip("-").split("=", 1) for a in sys.argv[2:] if "=" in a)
PASSO = float(ARGS.get("passo", 150))
RAGGIO = PASSO * 0.45
RIFERIMENTO = (-345.0, 505.0)          # Piazza Mercantile: qui la quota del gioco è 0

D = json.load(open(os.path.join(cart, "mappa.json"), encoding="utf-8"))
Q, nzip = punti_quotati(cart)
P = np.array(Q.get("quota al suolo", []) + Q.get("quota piede fabbricato", []))
print("riquadri:", nzip, "- punti a terra:", len(P))

d = np.hypot(P[:, 0] - RIFERIMENTO[0], P[:, 1] - RIFERIMENTO[1])
zero = float(np.median(P[d < 40, 2]))
print(f"Piazza Mercantile: {zero:.2f} m s.l.m. ({int((d < 40).sum())} punti) = quota 0 del gioco")

xs = [v[0] for q in D["poligoni"] for v in q["p"]]; ys = [v[1] for q in D["poligoni"] for v in q["p"]]
x0 = np.floor((min(xs) - 50) / PASSO) * PASSO; y0 = np.floor((min(ys) - 50) / PASSO) * PASSO
nx = int(np.ceil((max(xs) + 50 - x0) / PASSO)) + 1; ny = int(np.ceil((max(ys) + 50 - y0) / PASSO)) + 1
Zg = np.full((ny, nx), np.nan); conta = np.zeros((ny, nx), int)
for j in range(ny):
    for i in range(nx):
        x, y = x0 + i * PASSO, y0 + j * PASSO
        v = P[np.hypot(P[:, 0] - x, P[:, 1] - y) < RAGGIO, 2]
        if len(v) >= 5: Zg[j, i] = float(np.median(v)) - zero; conta[j, i] = len(v)
mis = ~np.isnan(Zg)
jj, ii = np.nonzero(mis)
for j, i in zip(*np.nonzero(~mis)):                    # nodi vuoti: media dei 3 misurati più vicini
    dd = np.hypot(jj - j, ii - i); k = np.argsort(dd)[:3]
    Zg[j, i] = float(np.average(Zg[jj[k], ii[k]], weights=1 / dd[k]))

out = {"passo": PASSO, "x0": float(x0), "y0": float(y0), "nx": nx, "ny": ny, "zero_slm": round(zero, 2),
       "z": [[round(float(v), 2) for v in r] for r in Zg], "misurato": mis.astype(int).tolist()}
json.dump(out, open(os.path.join(cart, "quote_suolo.json"), "w", encoding="utf-8"), indent=0)
print(f"griglia {nx} x {ny} ogni {PASSO:.0f} m: {int(mis.sum())} quote misurate, {int((~mis).sum())} riempite")
print("quote (m rispetto alla piazza, nord in alto, * = misurata):")
for j in range(ny - 1, -1, -1):
    print(f"  y={y0 + j * PASSO:6.0f} " + " ".join(f"{Zg[j, i]:5.1f}{'*' if mis[j, i] else ' '}" for i in range(nx)))
print("          " + " ".join(f"{x0 + i * PASSO:6.0f}" for i in range(nx)))
