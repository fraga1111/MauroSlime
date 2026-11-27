# ALTEZZE VERE dei palazzi dalla Carta Tecnica Regionale 1:5000 della Regione Puglia (SIT Puglia, shapefile).
#   python tools/mappa_altezze.py ../mappe/largo_adua
# Legge (con ctr_puglia.py) ../mappe/<zona>/ctr_puglia/*_ctr.zip (punti "quota gronda edificio" e "quota piede fabbricato" / "quota al
# suolo", coordinate UTM 33 WGS84) e scrive ../mappe/<zona>/altezze_ctr.json: per ogni palazzo di mappa.json un punto
# dentro e l'altezza = gronda - piede (mediane). La usa mappa/base.py (sopra la stima, sotto PALAZZI_RITOCCHI).
# I riquadri si scaricano senza login da http://cartografia.sit.puglia.it/download/CTR/SHP/438/438NNN_ctr.zip
# (438 = foglio di Bari; quali NNN servono lo dice questo script se mancano pezzi).
import json, os, statistics, sys
import numpy as np
from ctr_puglia import punti_quotati

cart = sys.argv[1]
D = json.load(open(os.path.join(cart, "mappa.json"), encoding="utf-8"))
Q, nzip = punti_quotati(cart)
G = np.array(Q.get("quota gronda edificio", []))
P = np.array(Q.get("quota piede fabbricato", []) + Q.get("quota al suolo", []))
print("riquadri:", nzip, "- punti gronda", len(G), "- punti a terra", len(P))


def dentro(pts, poly):
    x, y = pts[:, 0], pts[:, 1]; c = np.zeros(len(pts), bool)
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i - 1], poly[i]
        m = (y1 > y) != (y2 > y)
        c ^= m & (x < (x2 - x1) * (y - y1) / np.where(y2 == y1, 1e-9, y2 - y1) + x1)
    return c


def dist_bordo(pts, poly):
    d = np.full(len(pts), 1e9)
    for i in range(len(poly)):
        a = np.array(poly[i - 1]); b = np.array(poly[i]); v = b - a; L2 = max(v @ v, 1e-9)
        t = np.clip(((pts[:, :2] - a) @ v) / L2, 0, 1)
        d = np.minimum(d, np.hypot(*(pts[:, :2] - (a + t[:, None] * v)).T))
    return d


out = []; fuori = 0
for q in D["poligoni"]:
    if q["tipo"] != "edificio": continue
    p = q["p"]; xs = [v[0] for v in p]; ys = [v[1] for v in p]
    box = lambda A, m: A[(A[:, 0] > min(xs) - m) & (A[:, 0] < max(xs) + m) & (A[:, 1] > min(ys) - m) & (A[:, 1] < max(ys) + m)]
    g = box(G, 0.5)
    g = g[dentro(g, p) | (dist_bordo(g, p) < 0.5)] if len(g) else g
    if not len(g): fuori += 1; continue
    t = box(P, 25)
    if not len(t): continue
    db = dist_bordo(t, p); vic = t[db < 3.0]
    if len(vic) < 1: vic = t[np.argsort(db)[:3]]
    suolo = float(np.median(vic[:, 2])); h = float(np.median(g[:, 2])) - suolo
    if not 2.5 <= h <= 70: continue
    k = int(np.argmin(dist_bordo(g, p) * 0 + np.hypot(g[:, 0] - g[:, 0].mean(), g[:, 1] - g[:, 1].mean())))
    pt = g[k, :2] if dentro(g[k:k + 1], p)[0] else np.array([sum(xs) / len(xs), sum(ys) / len(ys)])
    out.append({"punto": [round(float(pt[0]), 2), round(float(pt[1]), 2)], "h": round(h, 1),
                "suolo": round(suolo, 2), "gronde": int(len(g)), "h_osm": q["h"], "stimata": bool(q.get("h_stimata"))})
json.dump(out, open(os.path.join(cart, "altezze_ctr.json"), "w", encoding="utf-8"), indent=0)
n_ed = sum(1 for q in D["poligoni"] if q["tipo"] == "edificio")
print(f"palazzi con altezza vera: {len(out)} su {n_ed} ({fuori} senza punti di gronda: fuori dai riquadri o nuovi)")
st = [o for o in out if o["stimata"]]
if st: print(f"  di cui prima stimati: {len(st)} - altezza media vera {statistics.mean(o['h'] for o in st):.1f} m")
