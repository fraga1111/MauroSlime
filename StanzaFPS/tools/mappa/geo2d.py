# Geometria 2D della zona SENZA Blender (per gli strumenti in Python normale: planimetria, mappa delle foto).
# Stessi calcoli di base.py: costa (retta del lungomare) e poligono dell'area giocabile.
# Metri: x = est, y = nord.
import importlib, json, math, os

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def carica(zona):
    """(Z impostazioni della zona, D mappa.json, cartella dati mappe/<zona>/)."""
    Z = importlib.import_module(f"mappa.zone.{zona}")
    cart = os.path.normpath(os.path.join(TOOLS, "..", "..", "mappe", zona))
    D = json.load(open(os.path.join(cart, "mappa.json"), encoding="utf-8"))
    return Z, D, cart


def _dist_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy or 1e-9
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(a[0] + dx * t - p[0], a[1] + dy * t - p[1])


def costa(Z, D):
    """(asse, riva, dirv, mare_n): centro strada del lungomare, muretto sul mare, direzione costa, verso il mare."""
    lung = [pt for l in D["linee"] if l["tipo"] == "strada" and (l.get("nome") or "").startswith(Z.LUNGOMARE["nome_strada"])
            for pt in l["p"] if _dist_seg(pt, *Z.LUNGOMARE["tratto"]) < 40]
    cx = sum(p[0] for p in lung) / len(lung); cy = sum(p[1] for p in lung) / len(lung)
    sxx = sum((p[0] - cx) ** 2 for p in lung); sxy = sum((p[0] - cx) * (p[1] - cy) for p in lung)
    syy = sum((p[1] - cy) ** 2 for p in lung)
    ang = 0.5 * math.atan2(2 * sxy, sxx - syy)
    dv = (math.cos(ang), math.sin(ang))
    mn = (-dv[1], dv[0])
    if mn[0] * -cx + mn[1] * -cy > 0: mn = (-mn[0], -mn[1])
    r = Z.LUNGOMARE["riva"]
    return (cx, cy), (cx + mn[0] * r, cy + mn[1] * r), dv, mn, ang


def bordo(Z, D):
    """(centro, angoli) dell'area giocabile, come base.bordo(): centro del riquadro che la contiene e poligono."""
    xs = [v[0] for v in Z.BORDO]; ys = [v[1] for v in Z.BORDO]
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2), [tuple(v) for v in Z.BORDO]


def tratto(Z, D):
    """(T0, T1): il lungomare dritto va da T0 a T1 metri lungo la costa (come base.T0, base.T1)."""
    _, riva, dv, _, _ = costa(Z, D)
    return tuple(sorted((p[0] - riva[0]) * dv[0] + (p[1] - riva[1]) * dv[1] for p in Z.LUNGOMARE["tratto"]))
