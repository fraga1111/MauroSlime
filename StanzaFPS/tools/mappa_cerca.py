# TROVA LE COORDINATE nella mappa reale (mappe/<zona>/mappa.json), senza aprire Blender né leggere il json.
# Metri locali: x = est, y = nord (gli stessi di tools/mappa/zone/<zona>.py e dei palazzi speciali).
#
#   python tools/mappa_cerca.py Abbrescia            strade, locali, piazze col nome che contiene "Abbrescia"
#   python tools/mappa_cerca.py "piccolo bar"
#   python tools/mappa_cerca.py --vicino=-28.9,-10.5 [--raggio=25]
#        palazzi e cose vicino al punto: per ogni palazzo gli SPIGOLI e i MURI (direzione, lunghezza,
#        verso la strada) = quello che serve per un palazzo speciale (speciali/angolo_piccolo_bar_josa.py)
#   --zona=largo_adua (default)
import json, math, os, sys

sys.stdout.reconfigure(encoding="utf-8")
args = dict(a.lstrip("-").split("=", 1) if "=" in a else (a.lstrip("-"), "1") for a in sys.argv[1:] if a.startswith("--"))
parole = [a for a in sys.argv[1:] if not a.startswith("--")]
zona = args.get("zona", "largo_adua")
D = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "mappe", zona, "mappa.json"), encoding="utf-8"))


def f(v): return f"({v[0]:.1f}, {v[1]:.1f})"


def centro(p): return (sum(v[0] for v in p) / len(p), sum(v[1] for v in p) / len(p))


def bussola(dx, dy):
    """Direzione (dx, dy) -> gradi bussola (0 = nord, 90 = est) e nome."""
    g = math.degrees(math.atan2(dx, dy)) % 360
    return g, ["nord", "nord-est", "est", "sud-est", "sud", "sud-ovest", "ovest", "nord-ovest"][int((g + 22.5) // 45) % 8]


def dist_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    t = 0 if L2 < 1e-9 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(a[0] + dx * t - p[0], a[1] + dy * t - p[1])


def strada_vicina(pt):
    best = (1e9, "")
    for l in D["linee"]:
        if l["tipo"] != "strada" or not l.get("nome"): continue
        for i in range(len(l["p"]) - 1):
            best = min(best, (dist_seg(pt, l["p"][i], l["p"][i + 1]), l["nome"]))
    return best[1] if best[0] < 15 else ""


def palazzo(q):
    p = q["p"]
    a = 0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
    print(f"  EDIFICIO {q.get('nome') or ''} alto {q['h']:.1f} m{' (stimata)' if q.get('h_stimata') else ''}, centro {f(centro(p))}")
    for i in range(len(p)):
        A, B = p[i], p[(i + 1) % len(p)]
        dx, dy = B[0] - A[0], B[1] - A[1]; L = math.hypot(dx, dy)
        if L < 0.5: continue
        fx, fy = (dy, -dx) if a > 0 else (-dy, dx)        # verso fuori dal palazzo
        mid = ((A[0] + B[0]) / 2 + fx / L * 3, (A[1] + B[1]) / 2 + fy / L * 3)
        g, nome = bussola(dx, dy); gf, nf = bussola(fx, fy)
        s = strada_vicina(mid)
        print(f"    spigolo {f(A)} -> muro lungo {L:5.1f} m verso {nome:<10} (dir {dx / L:+.3f},{dy / L:+.3f})"
              f"  guarda a {nf}{'  su ' + s if s else ''}")


if "vicino" in args:
    x, y = (float(v) for v in args["vicino"].split(","))
    r = float(args.get("raggio", 25))
    print(f"vicino a ({x}, {y}), raggio {r} m")
    for q in D["poligoni"]:
        if min(math.hypot(v[0] - x, v[1] - y) for v in q["p"]) > r: continue
        if q["tipo"] == "edificio": palazzo(q)
        else: print(f"  {q['tipo'].upper()} {q.get('nome') or ''} centro {f(centro(q['p']))}")
    for o in D["punti"]:
        if math.hypot(o["p"][0] - x, o["p"][1] - y) <= r:
            print(f"  {o['tipo']} {o.get('nome') or ''} {f(o['p'])}")
    for l in D["linee"]:
        if l.get("nome") and any(dist_seg((x, y), l["p"][i], l["p"][i + 1]) <= r for i in range(len(l["p"]) - 1)):
            print(f"  {l['tipo']} {l['nome']} (larga {l['larg']} m)")

if parole:
    cerca = " ".join(parole).lower()
    trovati = 0
    for gruppo in ("punti", "linee", "poligoni"):
        for o in D[gruppo]:
            if cerca not in (o.get("nome") or "").lower(): continue
            trovati += 1
            if gruppo == "punti":
                print(f"{o['tipo']:<10} {o['nome']}  {f(o['p'])}  {strada_vicina(o['p'])}")
            elif gruppo == "linee":
                p = o["p"]; L = sum(math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]) for i in range(len(p) - 1))
                print(f"{o['tipo']:<10} {o['nome']}  da {f(p[0])} a {f(p[-1])}, lunga {L:.0f} m, larga {o['larg']} m")
            else:
                print(f"{o['tipo']:<10} {o['nome']}  centro {f(centro(o['p']))}")
    if not trovati: print("niente col nome", repr(cerca), "(OSM non ha tutti i locali: usa --vicino=x,y)")

if not parole and "vicino" not in args:
    print(open(__file__, encoding="utf-8").read().split("import")[0])
