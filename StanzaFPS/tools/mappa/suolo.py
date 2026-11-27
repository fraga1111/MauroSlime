# SUOLO: strade, marciapiedi, piazze, parcheggi, scogli, aiuole con siepe e i GIARDINI grandi
# (che in realtà sono piazze lastricate con aiuole inventate e alberi nelle buche, foto 05, 06).
# Altezze da terra (z) scelte perché le cose non si coprano a vicenda: piazza 0.012 < marciapiede 0.018
# < parcheggio 0.025 < strada 0.035 < ciclabile 0.045 < strisce 0.05 < lastricato 0.09 < verde 0.10.
from mappa.base import *


def basolato(p):
    """Il pezzo è nella zona col basolato (Bari Vecchia, Z.BASOLATO_ZONA)."""
    zona = getattr(Z, "BASOLATO_ZONA", None)
    return bool(zona) and dentro(tuple(p[len(p) // 2]), zona)


def costruisci():
    """Ritorna (aiuole, alberi_bordo): dove alberi.py mette gli alberi in più."""
    giardini = [q for q in D["poligoni"] if q["tipo"] == "verde" and abs(area(q["p"])) > Z.GIARDINO_MIN_AREA]
    for q in D["poligoni"]:
        p = [tuple(v) for v in q["p"]]
        t = q["tipo"]
        if t in ("edificio",): continue
        if q in giardini:
            # giardino grande "parco" (Z.GIARDINI_STILE): lo fa giardini.py coi vialetti e gli alberi
            parco = any(v == "parco" and k in (q.get("nome") or "") for k, v in getattr(Z, "GIARDINI_STILE", {}).items())
            if not (parco and (Vector(q["p"][0]) - PIAZZA).length > 200):
                U["pietra"].poli(p, 0.09)
            continue
        if t == "scogli":
            U["scogli"].prisma(p, -1.5, 0.8)
        elif t == "molo":                                   # pontili del porto (OSM man_made=pier)
            U["pietra"].prisma(p, -1.2, 0.15)
        else:
            z = {"verde": 0.10, "giochi": 0.05, "parcheggio": 0.025, "piazza": 0.012}.get(t, 0.02)
            U[t + "_basolato" if t == "piazza" and basolato(p) else t].poli(p, z)

    for l in D["linee"]:
        t = l["tipo"]; p = l["p"]
        if t == "strada": U["strada_basolato" if l["larg"] <= 7 and basolato(p) else "strada"].nastro(p, l["larg"], 0.035)
        elif t == "marciapiede": U["piazza_basolato" if basolato(p) else "piazza"].nastro(p, l["larg"], 0.018)
        elif t == "siepe": U["siepe"].nastro(p, l["larg"], 0.0, 1.1)
        elif t == "scogli": U["scogli"].nastro(p, l["larg"], -1.5, 0.6)
        elif t == "molo": U["pietra"].nastro(p, l["larg"], -1.2, 0.15)

    # aiuole di Largo Adua: bordo di pietra + siepe bassa tutto intorno (foto 01, 04, 05, 06)
    verdi = [q for q in D["poligoni"] if q["tipo"] == "verde" and q not in giardini
             and (Vector(q["p"][0]) - PIAZZA).length < 120]
    for q in verdi:
        p = q["p"] + [q["p"][0]]
        U["pietra"].nastro(p, 0.35, 0.0, 0.3)
        U["siepe"].nastro(p, 0.9, 0.0, 1.0)

    aiuole = []          # centri delle aiuole inventate nei giardini lastricati
    alberi_bordo = []    # buche con albero lungo il bordo dei giardini
    passo = Z.AIUOLE_PASSO
    for q in giardini:
        if (Vector(q["p"][0]) - PIAZZA).length > 200: continue
        xs = [v[0] for v in q["p"]]; ys = [v[1] for v in q["p"]]
        for gx in range(int(min(xs)), int(max(xs)) + 1, passo):
            for gy in range(int(min(ys)), int(max(ys)) + 1, passo):
                c = Vector((gx, gy)) + Vector((random.uniform(-2, 2), random.uniform(-2, 2)))
                lx, ly = random.uniform(7, 10), random.uniform(4.5, 6)
                ang_c = [c + dirv * sx * lx / 2 + mare_n * sy * ly / 2 for sx in (-1, 1) for sy in (-1, 1)]
                if not all(dentro(tuple(v), q["p"]) for v in ang_c + [c]): continue
                rett = [c - dirv * lx / 2 - mare_n * ly / 2, c + dirv * lx / 2 - mare_n * ly / 2,
                        c + dirv * lx / 2 + mare_n * ly / 2, c - dirv * lx / 2 + mare_n * ly / 2]
                U["verde"].poli([tuple(v) for v in rett], 0.35)
                chiuso = [tuple(v) for v in rett + [rett[0]]]
                U["pietra"].nastro(chiuso, 0.35, 0.0, 0.35)
                U["siepe"].nastro(chiuso, 0.9, 0.0, 1.0)
                aiuole.append(c)
                OSTACOLI.append((c.x, c.y, 5.5))
        # alberi nelle buche lungo il bordo del giardino, verso l'interno (foto 05, 06)
        p = q["p"]
        for i in range(len(p)):
            a, b = Vector(p[i - 1]), Vector(p[i])
            d = b - a; L = d.length
            if L < 6: continue
            d.normalize(); dentro_n = Vector((-d.y, d.x))
            s = 4.0
            while s < L - 3:
                pt = a + d * s + dentro_n * 2.5
                if dentro(tuple(pt), q["p"]):
                    U["terreno"].poli([tuple(pt + d * u + dentro_n * v) for u, v in
                                       ((-1, -1), (1, -1), (1, 1), (-1, 1))], 0.1)
                    alberi_bordo.append(pt)
                s += random.uniform(10, 14)
    return aiuole, alberi_bordo
