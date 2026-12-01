# ARREDO: alberi (OSM + quelli in più nelle aiuole), panchine, lampioni, fermate, monumenti,
# auto parcheggiate lungo le strade (quante: Z.AUTO_PROB e Z.AUTO_PASSO nel file della zona).
from mappa.base import *


def albero(x, y, grande=True):
    h = random.uniform(9, 13) if grande else random.uniform(5, 7)
    U["tronco"].cubo((x, y, 0), (0.5, 0.5, h * 0.55))
    r = h * 0.28
    for _ in range(3):
        U["chioma"].palla((x + random.uniform(-1.5, 1.5), y + random.uniform(-1.5, 1.5),
                           h * 0.7 + random.uniform(-0.8, 1.2)), r * random.uniform(0.8, 1.1), 0.8)


def alberi(aiuole, alberi_bordo):
    lista = [o["p"] for o in D["punti"] if o["tipo"] == "albero"]
    # OSM ha pochi alberi: nelle foto Largo Adua ne ha di grandi dentro le aiuole e nelle buche lungo i bordi
    for pt in [a + dirv * random.uniform(-2, 2) for a in aiuole] + alberi_bordo:
        if all((pt - Vector(b)).length > 5 for b in lista):
            lista.append((pt.x, pt.y))
    for x, y in lista:
        OSTACOLI.append((x, y, 1.0))
        if (Vector((x, y)) - PIAZZA).length < 250:
            albero(x, y)


def punti_osm():
    """Panchine, lampioni, fermate e monumenti presi da OSM (D["punti"])."""
    for o in D["punti"]:
        x, y = o["p"]; t = o["tipo"]
        dm = dal_mare((x, y))
        if t in ("panchina", "fermata", "monumento"):
            OSTACOLI.append((x, y, 1.6))
        if t == "panchina":
            if dm < 9:                                         # panchine di legno della passeggiata
                U["legno"].cubo((x, y, 0.42), (1.8, 0.55, 0.06), ang)
                U["legno"].pezzo(Vector((x, y, 0.75)) + Vector((*(mare_n * -0.25), 0)), (1.8, 0.06, 0.5), ang)
                U["ferro"].cubo((x, y, 0.0), (1.6, 0.45, 0.42), ang)
            else:                                              # panchine di pietra della piazza
                U["pietra"].cubo((x, y, 0.0), (1.9, 0.55, 0.45), ang + random.choice((0, math.pi / 2)))
        elif t == "lampione":
            if dm < 9: continue                                # sulla passeggiata ci sono già quelli classici
            if (Vector((x, y)) - PIAZZA).length < 70:          # piazza: lanterna nera (foto 05)
                U["ferro"].cubo((x, y, 0.0), (0.16, 0.16, 3.8))
                U["ferro"].cubo((x, y, 3.8), (0.45, 0.45, 0.7))
                U["luce"].cubo((x, y, 3.9), (0.35, 0.35, 0.45))
            else:                                              # strada: palo grigio col braccio
                U["palo"].cubo((x, y, 0.0), (0.2, 0.2, 8.0))
                U["palo"].pezzo((x + 0.9, y, 8.0), (1.8, 0.15, 0.12))
                U["luce"].pezzo((x + 1.7, y, 7.9), (0.6, 0.3, 0.1))
        elif t == "fermata":                                   # pensilina vera (strade_dettagli.py)
            from mappa.strade_dettagli import pensilina
            if "vetro_pensilina" not in U:
                U["vetro_pensilina"] = Unione("vetro_pensilina", (0.55, 0.65, 0.70), rough=0.1)
                U["cassonetto_grigio"] = Unione("cassonetto_grigio", (0.45, 0.47, 0.47))
            pensilina(x, y, math.degrees(ang))
        elif t == "monumento":
            U["pietra"].cubo((x, y, 0), (1.2, 1.2, 2.8))


_TENUTE = random.Random(808)


def auto(c, rot):
    """Un'auto parcheggiata: c = centro (Vector x, y), rot = direzione in radianti."""
    k = random.randrange(len(Z.AUTO))
    # se ne tiene solo una parte (Z.AUTO_TENUTE): un generatore suo, così le estrazioni di random restano quelle
    # di prima e palazzi, alberi e finestre non si spostano
    tenute = next((k for zona, k in getattr(Z, "AUTO_ZONE", []) if dentro((c.x, c.y), zona)),
                  getattr(Z, "AUTO_TENUTE", 1.0))       # zone del deathmatch: più auto (ripari)
    if _TENUTE.random() >= tenute: return
    OSTACOLI.append((c.x, c.y, 2.6))
    U[f"auto{k}"].pezzo((c.x, c.y, 0.65), (4.1, 1.75, 0.75), rot)
    U["vetro_auto"].pezzo(Vector((c.x, c.y, 1.3)), (2.2, 1.6, 0.6), rot)
    d = Vector((math.cos(rot), math.sin(rot))); n = Vector((-d.y, d.x))
    for s in (-1.35, 1.35):
        for w in (-0.85, 0.85):
            r = c + d * s + n * w
            U["gomma"].pezzo((r.x, r.y, 0.33), (0.66, 0.25, 0.66), rot)


def auto_parcheggiate():
    for l in STRADE:
        if (l.get("nome") or "").startswith(Z.LUNGOMARE["nome_strada"]): continue
        p = l["p"]
        for i in range(len(p) - 1):
            a, b = Vector(p[i]), Vector(p[i + 1])
            d = b - a; L = d.length
            if L < 14 or not dettagli(a): continue
            if l["larg"] <= 7 and getattr(Z, "BARI_VECCHIA", None) and dentro(tuple(a), Z.BARI_VECCHIA): continue  # vicoli
            d.normalize(); n = Vector((-d.y, d.x)); rot = math.atan2(d.y, d.x)
            for lato in (-1, 1):
                off = n * lato * (l["larg"] / 2 - 1.1)
                s = 7.0
                while s < L - 7:
                    c = a + d * s + off
                    if random.random() < Z.AUTO_PROB and not in_edificio(c):
                        auto(c, rot)
                    s += Z.AUTO_PASSO + random.uniform(0, 1.2)
