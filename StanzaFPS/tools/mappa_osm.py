# Converte i dati di OpenStreetMap (+ edifici Overture, se ci sono) di una zona reale
# in un file semplice in METRI LOCALI, da usare per l'anteprima in Blender e poi nel gioco.
#
#   python tools/mappa_osm.py ../mappe/largo_adua
#
# Nella cartella servono: osm.json (API OSM, formato json) e, facoltativo, overture_edifici.json.
# osm.json si scarica da Overpass con un riquadro (sud, ovest, nord, est) un po' più grande di BOX, es.:
#   Q='[out:json][timeout:180];(node(41.1195,16.8640,41.1305,16.8840);way(41.1195,16.8640,41.1305,16.8840);
#      relation["type"="multipolygon"](41.1195,16.8640,41.1305,16.8840););(._;>;);out body;'
#   curl -s --data-urlencode "data=$Q" https://overpass-api.de/api/interpreter -o osm.json
# (se risponde "at capacity" riprova dopo un po'). La TERRA (mappa.json "terra") si ricava dalla costa di OSM.
# Scrive: mappa.json  con  {"origine":[lat,lon], "poligoni":[...], "linee":[...], "punti":[...]}
# Assi: x = est, y = nord, metri reali (1 = 1 m). Origine = punto dato in ORIGINE.

import json, math, os, sys

ORIGINE = (41.12339, 16.87617)          # punto mandato da Google Maps (Largo Adua, Bari)
# riquadro dei dati da tenere (metri: x0, y0, x1, y1): l'area giocabile (BORDO in tools/mappa/zone/<zona>.py)
# più ~150 m di città intorno, che si vede ma non si raggiunge. osm.json deve coprirlo tutto.
BOX = (-960, -270, 430, 830)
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
    return any(BOX[0] < a[0] < BOX[2] and BOX[1] < a[1] < BOX[3] for a in p)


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
    if t.get("man_made") in ("breakwater", "groyne"): return "scogli"
    if t.get("man_made") == "pier": return "molo"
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
    elif t.get("barrier") == "city_wall":                   # mura della città vecchia (la Muraglia di Bari)
        linee.append({"tipo": "mura", "p": p, "larg": 3.0, "nome": t.get("name")})
    elif t.get("barrier") == "hedge":
        linee.append({"tipo": "siepe", "p": p, "larg": 0.8})
    elif t.get("barrier") in ("wall", "fence", "retaining_wall"):
        linee.append({"tipo": "muretto", "p": p, "larg": 0.3})
    elif t.get("man_made") in ("breakwater", "groyne") and not chiusa:
        linee.append({"tipo": "scogli", "p": p, "larg": 8.0})
    elif t.get("man_made") == "pier" and not chiusa:
        try: larg = float(t.get("width", 3.0))
        except ValueError: larg = 3.0
        linee.append({"tipo": "molo", "p": p, "larg": larg})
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

# --- TERRA: la linea di costa di OSM (terra a sinistra) chiusa lungo il bordo di BOX ---
def taglia(p):
    """Pezzi della linea p dentro BOX; ogni pezzo che entra o esce ha il punto esatto sul bordo."""
    x0, y0, x1, y1 = BOX
    ins = lambda a: x0 <= a[0] <= x1 and y0 <= a[1] <= y1
    pezzi, cur = [], None
    for a, b in zip(p, p[1:]):
        # Liang-Barsky: parte del segmento a-b dentro BOX
        t0, t1 = 0.0, 1.0; dx, dy = b[0] - a[0], b[1] - a[1]; ok = True
        for pp, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
            if pp == 0:
                if q < 0: ok = False; break
            else:
                r = q / pp
                if pp < 0: t0 = max(t0, r)
                else: t1 = min(t1, r)
        if not ok or t0 > t1:
            if cur: pezzi.append(cur); cur = None
            continue
        A = [a[0] + dx * t0, a[1] + dy * t0]; B = [a[0] + dx * t1, a[1] + dy * t1]
        if cur is None: cur = [A]
        cur.append(B)
        if t1 < 1.0: pezzi.append(cur); cur = None
    if cur: pezzi.append(cur)
    return [c for c in pezzi if len(c) > 1]


def pos_bordo(a):
    """Posizione (0..4) di un punto sul bordo di BOX, girando in senso antiorario da (x0, y0)."""
    x0, y0, x1, y1 = BOX; e = 0.01
    if abs(a[1] - y0) < e: return (a[0] - x0) / (x1 - x0)
    if abs(a[0] - x1) < e: return 1 + (a[1] - y0) / (y1 - y0)
    if abs(a[1] - y1) < e: return 2 + (x1 - a[0]) / (x1 - x0)
    return 3 + (y1 - a[1]) / (y1 - y0)


def terra_da_costa():
    vie = [w for w in W.values() if w.get("tags", {}).get("natural") == "coastline"]
    catene = [w["nodes"][:] for w in vie]
    uniti = True
    while uniti:                                   # unisce le way che si toccano (stessa direzione)
        uniti = False
        for i, a in enumerate(catene):
            for j, b in enumerate(catene):
                if i != j and a[-1] == b[0] and a[0] != a[-1]:
                    catene[i] = a + b[1:]; catene.pop(j); uniti = True; break
            if uniti: break
    isole, pezzi = [], []
    for c in catene:
        p = [xy(N[i]["lat"], N[i]["lon"]) for i in c if i in N]
        if c[0] == c[-1] and all(BOX[0] < a[0] < BOX[2] and BOX[1] < a[1] < BOX[3] for a in p):
            if area(p[:-1]) > 0: isole.append(p[:-1])
            continue
        pezzi += taglia(p)
    angoli = [(0, [BOX[0], BOX[1]]), (1, [BOX[2], BOX[1]]), (2, [BOX[2], BOX[3]]), (3, [BOX[0], BOX[3]])]
    liberi = pezzi[:]; terre = []
    while liberi:
        anello = []; pz = liberi.pop(0); inizio = pos_bordo(pz[0])
        while True:
            anello += pz
            s = pos_bordo(pz[-1])
            # prossimo pezzo che entra girando in senso antiorario lungo il bordo
            dist = lambda q: (pos_bordo(q[0]) - s) % 4
            cand = liberi + [None]
            nxt = min(cand, key=lambda q: dist(q) if q else (inizio - s) % 4)
            fine = (pos_bordo(nxt[0]) if nxt else inizio)
            for k in range(1, 9):                  # angoli di BOX tra uscita e prossima entrata
                v = (int(s) + k) % 4
                if (v - s) % 4 >= (fine - s) % 4: break
                anello.append(angoli[v][1])
            if nxt is None: break
            liberi.remove(nxt); pz = nxt
        terre.append(anello)
    if not pezzi and not isole:
        terre.append([[BOX[0], BOX[1]], [BOX[2], BOX[1]], [BOX[2], BOX[3]], [BOX[0], BOX[3]]])
    return [[[round(a[0], 2), round(a[1], 2)] for a in t] for t in terre + isole]


terra = terra_da_costa()
print("terra:", len(terra), "poligoni,", [len(t) for t in terra], "punti")
json.dump({"origine": ORIGINE, "box": BOX, "terra": terra, "poligoni": poligoni, "linee": linee, "punti": punti},
          open(os.path.join(cart, "mappa.json"), "w", encoding="utf-8"), ensure_ascii=False)
from collections import Counter
print("poligoni", Counter(q["tipo"] for q in poligoni))
print("linee", Counter(q["tipo"] for q in linee))
print("punti", Counter(q["tipo"] for q in punti))
print("edifici aggiunti da Overture:", aggiunti, "- con altezza stimata:", senza_h)
