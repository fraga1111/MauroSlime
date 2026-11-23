# Converte i dati di OpenStreetMap (+ edifici Overture, se ci sono) di una zona reale
# in un file semplice in METRI LOCALI, da usare per l'anteprima in Blender e poi nel gioco.
#
#   python tools/mappa_osm.py ../mappe/largo_adua
#
# Nella cartella servono: osm.json (API OSM, formato json) e, facoltativo, overture_edifici.json.
# Scrive: mappa.json  con  {"origine":[lat,lon], "poligoni":[...], "linee":[...], "punti":[...]}
# Assi: x = est, y = nord, metri reali (1 = 1 m). Origine = punto dato in ORIGINE.

import json, math, os, sys

ORIGINE = (41.12339, 16.87617)          # punto mandato da Google Maps (Largo Adua, Bari)
RAGGIO = 260                             # metri: oltre non serve niente
ALTEZZA_PIANO = 3.3
ALTEZZA_DEFAULT = 19.0                   # palazzi del Murattiano: 5-6 piani

cart = sys.argv[1]
lat0, lon0 = ORIGINE
KX = 111320 * math.cos(math.radians(lat0))
KY = 110540


def xy(lat, lon):
    return [round((lon - lon0) * KX, 2), round((lat - lat0) * KY, 2)]


def area(p):
    return 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))


def ccw(p):
    return p if area(p) > 0 else p[::-1]


def dentro(pt, poly):
    x, y = pt; ok = False
    for i in range(len(poly)):
        x1, y1 = poly[i - 1]; x2, y2 = poly[i]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            ok = not ok
    return ok


def centro(p):
    return [sum(a[0] for a in p) / len(p), sum(a[1] for a in p) / len(p)]


def vicino(p):
    return any(abs(a[0]) < RAGGIO and abs(a[1]) < RAGGIO for a in p)


d = json.load(open(os.path.join(cart, "osm.json"), encoding="utf-8"))
N = {e["id"]: e for e in d["elements"] if e["type"] == "node"}
W = {e["id"]: e for e in d["elements"] if e["type"] == "way"}


def pts_way(w):
    return [xy(N[i]["lat"], N[i]["lon"]) for i in w["nodes"] if i in N]


def anelli(ways):
    """Unisce i pezzi di contorno (way) di un multipoligono in anelli chiusi."""
    pezzi = [w["nodes"][:] for w in ways if w]
    out = []
    while pezzi:
        r = pezzi.pop(0)
        cambiato = True
        while r[0] != r[-1] and cambiato:
            cambiato = False
            for k, p in enumerate(pezzi):
                if p[0] == r[-1]: r += p[1:]
                elif p[-1] == r[-1]: r += p[::-1][1:]
                elif p[-1] == r[0]: r = p + r[1:]
                elif p[0] == r[0]: r = p[::-1] + r[1:]
                else: continue
                pezzi.pop(k); cambiato = True; break
        if r[0] == r[-1] and len(r) > 3:
            out.append([xy(N[i]["lat"], N[i]["lon"]) for i in r if i in N])
    return out


def tipo(t):
    if "building" in t or "building:part" in t: return "edificio"
    if t.get("leisure") == "playground": return "giochi"
    if t.get("leisure") in ("garden", "park") or t.get("landuse") in ("grass", "flowerbed") or t.get("natural") in ("scrub", "grassland"):
        return "verde"
    if t.get("amenity") in ("parking", "motorcycle_parking"): return "parcheggio"
    if t.get("place") == "square" or t.get("highway") == "pedestrian" or t.get("area:highway"): return "piazza"
    if t.get("man_made") == "breakwater": return "scogli"
    return None


poligoni, linee, punti = [], [], []


def altezza(t):
    try:
        if "height" in t: return float(str(t["height"]).split()[0])
        if "building:levels" in t: return float(t["building:levels"]) * ALTEZZA_PIANO + 1.0
    except ValueError:
        pass
    return None


# --- poligoni (way chiuse e multipoligoni) ---
usate = set()
for r in d["elements"]:
    if r["type"] == "relation" and r.get("tags", {}).get("type") == "multipolygon":
        t = r["tags"]; k = tipo(t)
        if not k: continue
        out = [W.get(m["ref"]) for m in r["members"] if m["type"] == "way" and m.get("role") in ("outer", "")]
        for a in anelli(out):
            if vicino(a):
                poligoni.append({"tipo": k, "p": ccw(a[:-1]), "h": altezza(t), "nome": t.get("name")})
        usate.update(m["ref"] for m in r["members"] if m["type"] == "way")

for w in W.values():
    t = w.get("tags", {})
    p = pts_way(w)
    if len(p) < 2 or not vicino(p): continue
    chiusa = w["nodes"][0] == w["nodes"][-1] and len(p) > 3
    k = tipo(t)
    if k and chiusa and w["id"] not in usate and not (k == "piazza" and "highway" in t and t.get("area") != "yes" and t.get("highway") != "pedestrian"):
        poligoni.append({"tipo": k, "p": ccw(p[:-1]), "h": altezza(t), "nome": t.get("name")})
    elif "highway" in t:
        h = t["highway"]
        larg = {"secondary": 15.0, "primary": 15.0, "tertiary": 9.0, "residential": 7.0, "unclassified": 7.0,
                "service": 4.0, "living_street": 6.0, "pedestrian": 6.0, "footway": 2.5, "cycleway": 2.0,
                "steps": 2.5, "path": 1.5}.get(h)
        if larg:
            if "width" in t:
                try: larg = float(t["width"])
                except ValueError: pass
            k2 = "strada" if h in ("secondary", "primary", "tertiary", "residential", "unclassified", "service", "living_street") else "marciapiede"
            linee.append({"tipo": k2, "p": p, "larg": larg, "nome": t.get("name")})
    elif t.get("barrier") == "hedge":
        linee.append({"tipo": "siepe", "p": p, "larg": 0.8})
    elif t.get("barrier") in ("wall", "fence", "retaining_wall"):
        linee.append({"tipo": "muretto", "p": p, "larg": 0.3})
    elif t.get("man_made") == "breakwater" and not chiusa:
        linee.append({"tipo": "scogli", "p": p, "larg": 8.0})
    elif t.get("natural") == "coastline":
        linee.append({"tipo": "costa", "p": p, "larg": 0})

for n in N.values():
    t = n.get("tags", {})
    k = None
    if t.get("amenity") == "bench": k = "panchina"
    elif t.get("highway") == "street_lamp": k = "lampione"
    elif t.get("natural") == "tree": k = "albero"
    elif t.get("highway") == "bus_stop": k = "fermata"
    elif t.get("tourism") == "artwork" or t.get("historic") in ("memorial", "monument"): k = "monumento"
    elif t.get("amenity") in ("restaurant", "bar", "cafe", "fast_food"): k = "locale"
    if k:
        p = xy(n["lat"], n["lon"])
        if vicino([p]):
            punti.append({"tipo": k, "p": p, "nome": t.get("name")})

# --- Overture: altezze per gli edifici OSM + edifici che mancano in OSM ---
ov_file = os.path.join(cart, "overture_edifici.json")
aggiunti = 0
if os.path.exists(ov_file):
    osm_ed = [q for q in poligoni if q["tipo"] == "edificio"]
    for o in json.load(open(ov_file, encoding="utf-8")):
        g = o["geom"]
        rings = [g["coordinates"][0]] if g["type"] == "Polygon" else [pp[0] for pp in g["coordinates"]]
        h = o.get("height") or (o["floors"] * ALTEZZA_PIANO + 1.0 if o.get("floors") else None)
        for ring in rings:
            p = [xy(la, lo) for lo, la in ring][:-1]
            if len(p) < 3 or not vicino(p): continue
            c = centro(p)
            gemello = next((q for q in osm_ed if dentro(c, q["p"])), None)
            if gemello:
                if gemello["h"] is None and h: gemello["h"] = h
            elif abs(area(p)) > 15:
                poligoni.append({"tipo": "edificio", "p": ccw(p), "h": h, "nome": o.get("name"), "fonte": o.get("src")})
                aggiunti += 1

senza_h = 0
for q in poligoni:
    if q["tipo"] == "edificio" and not q["h"]:
        q["h"] = ALTEZZA_DEFAULT; q["h_stimata"] = True; senza_h += 1

json.dump({"origine": ORIGINE, "poligoni": poligoni, "linee": linee, "punti": punti},
          open(os.path.join(cart, "mappa.json"), "w", encoding="utf-8"), ensure_ascii=False)
from collections import Counter
print("poligoni", Counter(q["tipo"] for q in poligoni))
print("linee", Counter(q["tipo"] for q in linee))
print("punti", Counter(q["tipo"] for q in punti))
print("edifici aggiunti da Overture:", aggiunti, "- con altezza stimata:", senza_h)
