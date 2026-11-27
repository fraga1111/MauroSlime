# PALAZZO SPECIALE: PALAZZO COLONNA (isolato tra Largo Adua, Piazza Diaz e lungomare; mappe/dettagli/3 foto 1, 2, 4).
# Liberty grande color avorio: base di due piani in pietra grigio-verde a bugnato con lesene, portoni e vetrine;
# fascia con balcone continuo e balaustra al piano nobile; finestre con cornice e timpano, balconi su mensole con
# balaustra a tutti i piani; ultimo piano più basso; cornicione con dentelli; attico decorato al centro del fronte
# su Largo Adua; angolo smussato verso il mare con i balconi sovrapposti.
# Pianta da OSM (nome "Palazzo Colonna"); PALAZZI_RITOCCHI la toglie a palazzi.py. Niente numeri casuali.
from mappa.base import *

NOME = "Palazzo Colonna"
H = 23.5             # cornicione
BASE = 7.8           # piano terra + mezzanino (pietra)
PIANO = 3.45
CAMPATA = 3.8
AVORIO = (0.93, 0.91, 0.83)
PIETRA_BASE = (0.60, 0.63, 0.58)
STUCCO = (0.97, 0.96, 0.90)


def _poli():
    return [tuple(v) for v in next(q for q in EDIFICI if q.get("nome") == NOME)["p"]]


def pianta():
    return _poli()


def _muri(p):
    """Muri sulla strada (non quelli attaccati ad altri palazzi né quelli del cortile corti)."""
    for i in range(len(p)):
        a, b = Vector(p[i]), Vector(p[(i + 1) % len(p)])
        d = b - a; L = d.length
        if L < 5.5: continue
        d.normalize(); fu = Vector((d.y, -d.x))
        if in_edificio((a + b) / 2 + fu * 1.5): continue
        yield a, d, fu, L, math.atan2(d.y, d.x)


def _balaustra(c, d, rot, larg, z, passo=0.32):
    """Balaustra di pietra: zoccolo, colonnine, corrimano."""
    U["stucco_colonna"].pezzo((c.x, c.y, z + 0.06), (larg, 0.22, 0.12), rot)
    U["stucco_colonna"].pezzo((c.x, c.y, z + 0.92), (larg + 0.08, 0.26, 0.12), rot)
    n = max(2, int(larg / passo))
    for k in range(n):
        cb = c + d * (-larg / 2 + (k + 0.5) * larg / n)
        U["stucco_colonna"].pezzo((cb.x, cb.y, z + 0.49), (0.11, 0.11, 0.74), rot)


def _finestra(c0, d, fu, rot, z, w, hh, timpano):
    c = c0 + fu * 0.04
    U["finestra"].pezzo((c.x, c.y, z + hh / 2), (w, 0.06, hh), rot)
    cf = c0 + fu * 0.1
    for s in (-1, 1):                                  # stipiti
        cs = cf + d * s * (w / 2 + 0.11)
        U["stucco_colonna"].pezzo((cs.x, cs.y, z + hh / 2), (0.2, 0.14, hh + 0.1), rot)
    U["stucco_colonna"].pezzo((cf.x, cf.y, z + hh + 0.14), (w + 0.6, 0.16, 0.24), rot)
    if timpano:                                        # timpano a gradini
        for j, ww in enumerate((w + 0.5, w * 0.75, w * 0.4)):
            ct = c0 + fu * 0.16
            U["stucco_colonna"].pezzo((ct.x, ct.y, z + hh + 0.34 + j * 0.14), (ww, 0.2, 0.14), rot)


def costruisci():
    U["facciata_colonna"] = Unione("facciata_colonna", AVORIO)
    U["pietra_colonna"] = Unione("pietra_colonna", PIETRA_BASE)
    U["stucco_colonna"] = Unione("cornice_colonna", STUCCO)          # nome "cornice...": solido nel gioco
    U["bugna_colonna"] = Unione("cornice_bugne_colonna", (0.42, 0.45, 0.41))
    p = _poli()
    U["facciata_colonna"].prisma(p, BASE, H, tetto=U["tetto"])
    U["pietra_colonna"].prisma(p, 0.0, BASE, tetto=U["tetto"])
    piani = int((H - BASE - 0.8) // PIANO)
    muri = list(_muri(p))
    for a, d, fu, L, rot in muri:
        mid = a + d * (L / 2)
        # --- base: righe del bugnato, fascia marcapiano con balcone continuo e balaustra
        for z in [0.9 + 0.62 * k for k in range(int((BASE - 1.2) / 0.62))]:
            c = mid + fu * 0.02
            U["bugna_colonna"].pezzo((c.x, c.y, z), (L, 0.06, 0.07), rot)
        c = mid + fu * 0.06
        U["bugna_colonna"].pezzo((c.x, c.y, 0.45), (L, 0.14, 0.9), rot)           # zoccolo
        cb = mid + fu * 0.45
        U["stucco_colonna"].pezzo((cb.x, cb.y, BASE - 0.1), (L, 0.95, 0.35), rot)  # fascia + balcone continuo
        _balaustra(mid + fu * 0.85, d, rot, L - 0.4, BASE + 0.08, passo=0.34)
        # --- cornicione con dentelli e fregio sotto
        cc = mid + fu * 0.45
        U["stucco_colonna"].pezzo((cc.x, cc.y, H - 0.15), (L + 0.9, 0.95, 0.35), rot)
        cc = mid + fu * 0.2
        U["stucco_colonna"].pezzo((cc.x, cc.y, H - 0.6), (L + 0.3, 0.42, 0.35), rot)
        for k in range(int(L / 0.45)):
            cd = a + d * (0.25 + k * 0.45) + fu * 0.5
            U["stucco_colonna"].pezzo((cd.x, cd.y, H - 0.45), (0.2, 0.25, 0.22), rot)
        cf = mid + fu * 0.05
        U["stucco_colonna"].pezzo((cf.x, cf.y, H - 1.2), (L, 0.1, 0.5), rot)       # fregio
        # --- campate
        n = max(1, int(L // CAMPATA)); passo = L / n
        for k in range(n):
            c0 = a + d * (passo * (k + 0.5))
            # lesena tra le campate (base e piani)
            cl = a + d * (passo * k) + fu * 0.12
            if k > 0:
                U["pietra_colonna"].pezzo((cl.x, cl.y, BASE / 2), (0.6, 0.3, BASE - 0.2), rot)
                U["stucco_colonna"].pezzo((cl.x, cl.y, (BASE + H) / 2), (0.45, 0.16, H - BASE - 1.0), rot)
            # piano terra: portone ogni 5 campate, altrimenti vetrina col telaio scuro
            cg = c0 + fu * 0.05
            if k % 5 == 2:
                U["portone"].pezzo((cg.x, cg.y, 1.9), (1.9, 0.06, 3.8), rot)
                for s in (-1, 1):                      # colonne ai lati del portone (foto 1)
                    cs = c0 + d * s * 1.35 + fu * 0.25
                    U["stucco_colonna"].cubo((cs.x, cs.y, 0.0), (0.45, 0.45, 4.6), rot)
                    U["stucco_colonna"].cubo((cs.x, cs.y, 4.6), (0.65, 0.65, 0.3), rot)
            else:
                U["finestra"].pezzo((cg.x, cg.y, 1.75), (2.2, 0.06, 3.1), rot)
                ci = c0 + fu * 0.09
                U["infisso"].pezzo((ci.x, ci.y, 2.6), (2.3, 0.06, 0.06), rot)
                for s in (-1, 1):
                    cs = ci + d * s * 1.12
                    U["infisso"].pezzo((cs.x, cs.y, 1.75), (0.07, 0.06, 3.1), rot)
            # mezzanino
            _finestra(c0, d, fu, rot, 4.6, 1.15, 1.6, False)
            # piani alti: finestra con cornice (timpano al piano nobile), balcone su mensole con balaustra
            for f in range(piani):
                z = BASE + 0.45 + f * PIANO
                ultimo = f == piani - 1
                hh = 1.7 if ultimo else 2.3
                _finestra(c0, d, fu, rot, z, 1.15, hh, f == 0)
                for s in (-0.95, 0.95):                # persiane verdi-grigie
                    cs = c0 + d * s + fu * 0.06
                    U["persiana"].pezzo((cs.x, cs.y, z + hh / 2), (0.55, 0.05, hh), rot)
                if f > 0 and not ultimo:
                    cb = c0 + fu * 0.42
                    U["stucco_colonna"].pezzo((cb.x, cb.y, z - 0.12), (1.9, 0.85, 0.16), rot)
                    for s in (-0.7, 0.7):              # mensole sotto il balcone
                        cm = c0 + d * s + fu * 0.3
                        U["stucco_colonna"].pezzo((cm.x, cm.y, z - 0.45), (0.2, 0.6, 0.5), rot)
                    _balaustra(c0 + fu * 0.78, d, rot, 1.8, z - 0.04)
    # --- attico decorato al centro del fronte più lungo (Largo Adua, foto 4)
    a, d, fu, L, rot = max(muri, key=lambda m: m[3])
    c = a + d * (L / 2)
    U["facciata_colonna"].pezzo((c.x - fu.x * 0.6, c.y - fu.y * 0.6, H + 1.7), (13.0, 1.2, 3.4), rot)
    for j, (w, z) in enumerate(((13.6, H + 3.45), (9.0, H + 3.9), (5.0, H + 4.4), (2.0, H + 4.9))):
        U["stucco_colonna"].pezzo((c.x, c.y, z), (w, 0.5, 0.35), rot)
    for s in (-5.8, 5.8, -2.2, 2.2):                   # pinnacoli
        cp = c + d * s
        U["stucco_colonna"].cubo((cp.x, cp.y, H + 3.6), (0.5, 0.5, 1.3), rot)
        U["stucco_colonna"].palla((cp.x, cp.y, H + 5.1), 0.3)
    for k in range(4):                                 # finestrelle dell'attico
        cw = c + d * (-4.5 + k * 3.0) + fu * 0.02
        U["finestra"].pezzo((cw.x, cw.y, H + 1.6), (0.9, 0.06, 1.4), rot)
    # --- cima curva dell'attico con la cornice e l'oblò ovale (Google Earth 3D, /dettagli P32)
    n = 14
    for k in range(n):
        s0 = -6.5 + 13.0 * (k + 0.5) / n; t = s0 / 6.5
        zt = H + 3.4 + 2.4 * max(0.0, 1 - t * t) ** 0.5
        cs = c + d * s0 - fu * 0.3
        U["facciata_colonna"].pezzo((cs.x, cs.y, (H + 3.2 + zt) / 2), (13.0 / n + 0.02, 0.7, zt - H - 3.2), rot)
        cc = c + d * s0 + fu * 0.1
        U["stucco_colonna"].pezzo((cc.x, cc.y, zt + 0.12), (13.0 / n + 0.1, 0.8, 0.26), rot)
    co = c + fu * 0.1
    for k in range(12):                                # cornice dell'oblò
        th = k * math.tau / 12
        q = co + d * (1.0 * math.cos(th))
        U["stucco_colonna"].pezzo((q.x, q.y, H + 4.6 + 1.25 * math.sin(th)), (0.35, 0.3, 0.45), rot, 0)
    U["finestra"].pezzo((co.x, co.y, H + 4.6), (1.4, 0.06, 1.9), rot)
    U["stucco_colonna"].palla((co.x, co.y, H + 6.2), 0.4, sq=1.2)
    # tetto: terrazza verde (rame / guaina verde) e lucernari di vetro a padiglione
    if "vetro_lucernario" not in U: U["vetro_lucernario"] = Unione("vetro_lucernario", (0.50, 0.60, 0.64), rough=0.1)
    U["tetto_verde_colonna"] = Unione("tetto_verde_colonna", (0.22, 0.42, 0.32))
    for x0, y0, lx, ly in ((40.0, -26.0, 12.0, 9.0),):
        q = [(x0, y0), (x0 + lx, y0), (x0 + lx, y0 + ly), (x0, y0 + ly)]
        if all(dentro(v, p) for v in q): U["tetto_verde_colonna"].poli(q, H + 0.03)
    for x, y in ((8.0, -22.0), (24.0, -30.0), (57.0, -18.0)):
        if not dentro((x, y), p): continue
        for f in ([(x - 3, y - 2, H), (x + 3, y - 2, H), (x + 1, y, H + 1.3), (x - 1, y, H + 1.3)],
                  [(x + 3, y + 2, H), (x - 3, y + 2, H), (x - 1, y, H + 1.3), (x + 1, y, H + 1.3)],
                  [(x - 3, y + 2, H), (x - 3, y - 2, H), (x - 1, y, H + 1.3)],
                  [(x + 3, y - 2, H), (x + 3, y + 2, H), (x + 1, y, H + 1.3)]):
            try: U["vetro_lucernario"].bm.faces.new([U["vetro_lucernario"].bm.verts.new(v) for v in f])
            except ValueError: pass
