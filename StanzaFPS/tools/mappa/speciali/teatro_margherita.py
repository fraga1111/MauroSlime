# PALAZZO SPECIALE: TEATRO MARGHERITA (porticciolo, mappe/dettagli/1 foto 1, 2, 4).
# Liberty rosa salmone sull'acqua: cornici color crema, finestroni ad arco al piano terra, finestre al primo
# piano, cupola grigia sul corpo ottagonale; sul fronte ovest il grande arco vetrato tra due torrette (dettagli/2).
# Le piante sono quelle di OSM (il corpo basso + i corpi alti dentro): PALAZZI_RITOCCHI le toglie a palazzi.py.
# Niente numeri casuali.
from mappa.base import *

TINTA = (0.84, 0.54, 0.52)          # x tufo beige = rosa salmone (Earth 3D 26/11/2026: nel gioco al tramonto il
                                    # vecchio (0.78, 0.43, 0.44) usciva rosso mattone)
CREMA = (0.95, 0.84, 0.70)          # cornici, lesene, contorni delle finestre
CUPOLA = (0.60, 0.63, 0.62)         # piombo / zinco grigio
PT = 5.2                            # quota della fascia tra i due ordini di finestre
# fronte OVEST (verso Piazza IV Novembre, dettagli/2 foto 2): due torrette uguali ai lati del grande arco vetrato,
# la cupola dietro. Il muro ovest qui è a x = -291.5 circa, il centro dell'arco a y = 315 (davanti alla cupola).
TORRI = [(-290.2, 307.0), (-290.6, 323.0)]
ARCO = (-291.7, 315.0, 9.0)         # x del muro, y del centro, larghezza dell'arco


def _corpi():
    """Le piante OSM del teatro: [(pianta, altezza)], la prima è il corpo basso che contiene le altre."""
    tutti = [q for q in EDIFICI if q.get("nome") == "Teatro Margherita"]
    corpo = tutti[0]
    def centro(q): return (sum(v[0] for v in q["p"]) / len(q["p"]), sum(v[1] for v in q["p"]) / len(q["p"]))
    altri = [q for q in EDIFICI if q is not corpo and dentro(centro(q), corpo["p"])]
    # altezze di OSM, non della Carta Tecnica: Earth 3D (26/11/2026) mostra un teatro BASSO, due ordini (~11 m) e i corpi
    # dietro la cupola poco più alti; le gronde della Carta Tecnica (17-23 m) sono cupola e lanterne
    def h(q): return q.get("h_osm") or q["h"]
    return [([tuple(v) for v in corpo["p"]], h(corpo))] + [([tuple(v) for v in q["p"]], h(q)) for q in altri]


def pianta():
    return _corpi()[0][0]


def _muri(p):
    """(a, d, fuori, L) per ogni muro del poligono (antiorario: fuori a destra)."""
    for i in range(len(p)):
        a, b = Vector(p[i]), Vector(p[(i + 1) % len(p)])
        d = b - a; L = d.length
        if L < 0.5: continue
        d.normalize()
        yield a, d, Vector((d.y, -d.x)), L


def _finestre(p, h, base, cor="cornice_teatro", piano_terra=None, passo_min=4.2):
    """Cornici, lesene e finestre lungo i muri del corpo p alto h (base = dove spunta sopra il corpo basso).
    Serve anche ad altri palazzi classici (sala_murat.py): cor = Unione delle cornici."""
    PIANO_TERRA = piano_terra or PT
    for a, d, fuori, L in _muri(p):
        rot = math.atan2(d.y, d.x)
        mid = a + d * (L / 2)
        fasce = ((h - 0.7, 0.7, 0.45), (PIANO_TERRA, 0.45, 0.25), (0.0, 0.6, 0.15)) if base == 0 else ((h - 0.7, 0.7, 0.45),)
        for z, hh, sp in fasce:
            c = mid + fuori * (sp / 2)
            U[cor].pezzo((c.x, c.y, z + hh / 2), (L + sp, sp, hh), rot)
        if L < 3.0: continue
        n = int(L // passo_min)
        if n < 1: continue
        passo = L / n
        for k in range(n):
            c0 = a + d * (passo * (k + 0.5))
            if in_altro_corpo(c0 + fuori * 0.6, p): continue
            # lesena tra una finestra e l'altra
            if k > 0:
                cl = a + d * (passo * k) + fuori * 0.12
                U[cor].pezzo((cl.x, cl.y, (base + h) / 2), (0.55, 0.24, h - base - 0.4), rot)
            w = min(2.2, passo * 0.55)
            c = c0 + fuori * 0.05
            if base > 0:                               # corpo alto: solo una fila di finestre sopra il tetto basso
                if h - base > 3.5:
                    zf = base + 1.0; hf = min(2.2, h - zf - 1.2)
                    U["finestra"].pezzo((c.x, c.y, zf + hf / 2), (1.2, 0.06, hf), rot)
                continue
            # piano terra: finestrone ad arco (rettangolo + lunetta) con contorno crema
            U["finestra"].pezzo((c.x, c.y, 0.9 + 1.6), (w, 0.06, 3.2), rot)
            arco = [(c0 + d * (w / 2 * math.cos(t * math.pi / 8)) + fuori * 0.05, 4.1 + w / 2 * math.sin(t * math.pi / 8))
                    for t in range(9)]
            for (q0, z0), (q1, z1) in zip(arco, arco[1:]):
                qm = (q0 + q1) / 2
                U["finestra"].pezzo((qm.x, qm.y, (z0 + z1) / 2 - 0.2), ((q1 - q0).length + 0.05, 0.06, 0.5), rot)
                qc = (q0 + q1) / 2 + fuori * 0.06
                U[cor].pezzo((qc.x, qc.y, (z0 + z1) / 2 + 0.12), ((q1 - q0).length + 0.12, 0.12, 0.22), rot)
            for s in (-1, 1):
                cs = c0 + d * (s * (w / 2 + 0.12)) + fuori * 0.08
                U[cor].pezzo((cs.x, cs.y, 0.9 + 1.6), (0.24, 0.14, 3.2), rot)
            # piano alto: finestra rettangolare con timpano
            if h - PIANO_TERRA > 3.0:
                zf = PIANO_TERRA + 1.0
                hf = min(2.4, h - zf - 1.2)
                U["finestra"].pezzo((c.x, c.y, zf + hf / 2), (1.3, 0.06, hf), rot)
                ct = c0 + fuori * 0.1
                U[cor].pezzo((ct.x, ct.y, zf + hf + 0.15), (1.8, 0.2, 0.3), rot)
                U[cor].pezzo((ct.x, ct.y, zf - 0.1), (1.6, 0.2, 0.18), rot)


ALTRI = []


def in_altro_corpo(pt, p):
    return any(dentro(tuple(pt), q) for q in ALTRI if q is not p)


def _torre(c, base, alto, lato):
    """Torretta quadrata con cornici, finestrelle e lanterna con cupolino (foto 2, 4)."""
    x, y = c
    U["facciata_teatro"].cubo((x, y, base), (lato, lato, alto - base))
    U["cornice_teatro"].cubo((x, y, alto), (lato + 0.5, lato + 0.5, 0.45))
    U["cornice_teatro"].cubo((x, y, base + (alto - base) * 0.55), (lato + 0.3, lato + 0.3, 0.3))
    for ang in range(4):
        d = Vector((math.cos(ang * math.pi / 2), math.sin(ang * math.pi / 2)))
        f = Vector((x, y)) + d * (lato / 2 + 0.03)
        U["finestra"].pezzo((f.x, f.y, alto - 1.6), (0.06 if abs(d.x) > 0.5 else 0.9, 0.9 if abs(d.x) > 0.5 else 0.06, 1.6))
    # lesene crema sugli spigoli e pinnacoli agli angoli del terrazzino (Google Earth 3D, /dettagli P153)
    for sx in (-1, 1):
        for sy in (-1, 1):
            U["cornice_teatro"].cubo((x + sx * lato / 2, y + sy * lato / 2, base), (0.45, 0.45, alto - base))
            U["cornice_teatro"].cubo((x + sx * (lato / 2 + 0.05), y + sy * (lato / 2 + 0.05), alto + 0.45), (0.35, 0.35, 0.9))
            U["cupola_teatro"].palla((x + sx * (lato / 2 + 0.05), y + sy * (lato / 2 + 0.05), alto + 1.5), 0.24, sq=1.6)
    for ang in range(4):                               # bifore ad arco della cella campanaria
        d = Vector((math.cos(ang * math.pi / 2), math.sin(ang * math.pi / 2)))
        f = Vector((x, y)) + d * (lato / 2 + 0.06)
        r_ = math.atan2(d.x, -d.y)
        U["cornice_teatro"].pezzo((f.x, f.y, alto - 0.65), (lato * 0.75, 0.12, 0.25), r_)
        U["cornice_teatro"].pezzo((f.x, f.y, alto - 1.6), (0.14, 0.14, 1.6), r_)
    # lanterna: due tamburi che si stringono + cupolino + pinnacolo
    U["facciata_teatro"].cubo((x, y, alto + 0.45), (lato * 0.7, lato * 0.7, 1.6))
    U["cornice_teatro"].cubo((x, y, alto + 2.05), (lato * 0.8, lato * 0.8, 0.25))
    U["cupola_teatro"].palla((x, y, alto + 2.3), lato * 0.38, sq=1.4)
    U["cornice_teatro"].cubo((x, y, alto + 2.3 + lato * 0.5), (0.12, 0.12, 1.0))


def costruisci():
    U["facciata_teatro"] = Unione("facciata_teatro", TINTA)
    con_texture(U["facciata_teatro"], "tufo", 3.0, True)
    U["cornice_teatro"] = Unione("cornice_teatro", CREMA)
    U["cupola_teatro"] = Unione("cupola_teatro", CUPOLA, rough=0.45)
    corpi = _corpi()
    ALTRI.extend(p for p, _ in corpi[1:])
    for k, (p, h) in enumerate(corpi):
        U["facciata_teatro"].prisma(p, 0.0, h, tetto=U["tetto"])
        _finestre(p, h, 0 if k == 0 else corpi[0][1])
    # cupola sul corpo ottagonale (quello più vicino al centro del fronte sud)
    otto = min(corpi[1:], key=lambda c: (Vector(c[0][0]) - Vector((-277.0, 315.0))).length)
    p, h = otto
    cx = sum(v[0] for v in p) / len(p); cy = sum(v[1] for v in p) / len(p)
    r = min((Vector(v) - Vector((cx, cy))).length for v in p) * 0.92
    U["cornice_teatro"].prisma([(cx + r * math.cos(i * math.tau / 16), cy + r * math.sin(i * math.tau / 16))
                                for i in range(16)], h, h + 1.3)
    R = r * 1.02; SQ = 0.42                             # cupola bassa e larga (foto dettagli/1: 2)
    U["cupola_teatro"].palla((cx, cy, h + 1.3), R, sq=SQ, sub=3)
    for k in range(12):                                # nervature chiare
        th = k * math.tau / 12
        for j in range(1, 9):
            ph = j * math.pi / 2 / 9
            U["cornice_teatro"].pezzo((cx + R * 1.01 * math.cos(ph) * math.cos(th), cy + R * 1.01 * math.cos(ph) * math.sin(th),
                                       h + 1.3 + R * SQ * 1.01 * math.sin(ph)), (0.28, 0.28, 0.28 + 0.5 * (1 - math.cos(ph))), th)
    top = h + 1.3 + R * SQ
    U["cornice_teatro"].prisma([(cx + 1.1 * math.cos(i * math.tau / 8), cy + 1.1 * math.sin(i * math.tau / 8))
                                for i in range(8)], top - 0.2, top + 1.2)      # lanternino in cima
    U["cupola_teatro"].palla((cx, cy, top + 1.2), 0.9, sq=0.8)
    U["cornice_teatro"].cubo((cx, cy, top + 1.8), (0.1, 0.1, 1.2))
    # siepe sulla terrazza verso il porticciolo e balaustra sul tetto (foto dettagli/1: 2)
    p0, h0_ = corpi[0]
    for i in range(len(p0)):
        a, b = Vector(p0[i]), Vector(p0[(i + 1) % len(p0)])
        d = b - a
        if d.length < 1.0: continue
        fu = Vector((d.y, -d.x)).normalized()
        if fu.x < -0.7: continue                       # il fronte ovest è sulla strada
        U["pietra"].nastro([tuple(a + fu * 1.6), tuple(b + fu * 1.6)], 3.2, -0.05, 0.12)
        U["siepe"].nastro([tuple(a + fu * 2.6), tuple(b + fu * 2.6)], 0.9, 0.12, 1.25)
    # pedana di legno sull'acqua coi gazebo bianchi del ristorante e la ringhiera (Google Earth 3D, /dettagli P153 P155)
    from mappa.giardini import gazebo
    U["pietra_pedana"] = Unione("pietra_pedana_legno", (0.42, 0.31, 0.21))
    for i in range(len(p0)):
        a, b = Vector(p0[i]), Vector(p0[(i + 1) % len(p0)])
        d = b - a; L = d.length
        if L < 6.0: continue
        dn = d.normalized(); fu = Vector((dn.y, -dn.x)); mid = (a + b) / 2
        if fu.x < 0.5: continue          # gazebo e pedana solo sul lato est: a ovest la strada, a nord l'acqua (Earth 3D)
        if not a_terra(tuple(mid + fu * 6.0)):                         # davanti c'è l'acqua: la pedana
            U["pietra_pedana"].nastro([tuple(a + fu * 6.0 - dn * 3.0), tuple(b + fu * 6.0 + dn * 3.0)], 5.6, -0.35, 0.1)
            U["ferro"].nastro([tuple(a + fu * 8.75 - dn * 3.0), tuple(b + fu * 8.75 + dn * 3.0)], 0.05, 0.1, 1.05)
        n = int(L // 4.6)
        for k in range(n):                                             # due file di gazebo (sulla pedana o sulla banchina)
            for off in (5.5, 9.6):
                q = a + dn * (L / n * (k + 0.5)) + fu * off
                if off > 6 and not a_terra(tuple(q)): continue
                if su_strada(tuple(q), 1.5): continue
                gazebo(q.x, q.y, 3.8, math.atan2(dn.y, dn.x))
    for i in range(len(p0)):
        a, b = Vector(p0[i]), Vector(p0[(i + 1) % len(p0)])
        d = b - a
        if d.length < 1.0: continue
        fu = Vector((d.y, -d.x)).normalized()
        U["cornice_teatro"].nastro([tuple(a - fu * 0.3), tuple(b - fu * 0.3)], 0.2, h0_, h0_ + 0.9)
    # fronte ovest: attico tra le torrette, grande arco vetrato con cornice, due torrette con lanterna
    h0 = corpi[0][1]
    x, yc, w = ARCO
    rot = math.pi / 2                                  # muro lungo y (fuori = ovest)
    U["facciata_teatro"].pezzo((x + 0.9, yc, h0 + 1.6), (1.8, w + 7.0, 3.2))
    U["cornice_teatro"].pezzo((x - 0.05, yc, h0 + 3.3), (0.5, w + 7.6, 0.45))
    r = w / 2; zc = h0 + 0.6 - r * 0.15
    U["finestra"].pezzo((x - 0.08, yc, (1.0 + zc) / 2), (w, 0.06, zc - 1.0), rot)
    for t in range(12):                                # lunetta vetrata + cornice dell'arco (a gradini)
        a0, a1 = t * math.pi / 12, (t + 1) * math.pi / 12
        y0, y1 = yc + r * math.cos(a0), yc + r * math.cos(a1)
        z0, z1 = zc + r * math.sin(a0), zc + r * math.sin(a1)
        ym, zm = (y0 + y1) / 2, (z0 + z1) / 2
        U["finestra"].pezzo((x - 0.08, ym, (zc + zm) / 2), (abs(y1 - y0) + 0.05, 0.06, zm - zc), rot)
        U["cornice_teatro"].pezzo((x - 0.15, ym, zm + 0.2), (abs(y1 - y0) + 0.15, 0.2, 0.45), rot)
    for s_ in (-1, 1):
        U["cornice_teatro"].pezzo((x - 0.15, yc + s_ * (r + 0.25), (1.0 + zc) / 2), (0.5, 0.2, zc - 1.0), rot)
    for k in range(1, 6):                              # raggiera della vetrata
        a_ = k * math.pi / 6
        for j in range(1, 8):
            rr = r * j / 8
            U["cornice_teatro"].pezzo((x - 0.12, yc + rr * math.cos(a_), zc + rr * math.sin(a_)), (0.1, 0.16, 0.16))
    for j in range(1, 4):                              # montanti della parte bassa
        U["cornice_teatro"].pezzo((x - 0.12, yc - r + j * w / 4, (1.0 + zc) / 2), (0.1, 0.16, zc - 1.0))
    U["cornice_teatro"].pezzo((x - 0.12, yc, zc), (0.12, w, 0.18))
    for c in TORRI:
        _torre(c, h0, h0 + 10.5, 2.8)                  # slanciate (foto dettagli/2: 2)
