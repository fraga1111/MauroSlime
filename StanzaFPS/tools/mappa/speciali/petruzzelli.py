# PALAZZO SPECIALE: TEATRO PETRUZZELLI (Corso Cavour; mappe/dettagli/4 + viste Google Earth 3D).
# Rosso mattone con cornici bianche. Fronte su Corso Cavour (ovest): corpo centrale col piano terra di pietra chiara
# e tre portali con le lunette a ventaglio, balcone con balaustra, tre finestroni, coronamento mistilineo con la
# scritta e il fregio in cima; ali con finestre e balconcini; padiglioni d'angolo col cappello grigio.
# Fianchi: portoni grigi al piano terra, due file di finestre ad arco, fasce e cornicione bianchi, lesene.
# Dietro il fronte: tetto di coppi arancio e due lucernari di vetro; al centro il TAMBURO con gli oblò e la grande
# CUPOLA grigia a spicchi con la lanterna; a est la TORRE SCENICA con i timpani (oculo sul fronte est) e il tetto
# a rombi (texture tegole_rombi). Gazebo del bar sul lato sud e palme agli angoli.
# Pianta da OSM (nome "Teatro Petruzzelli"); PALAZZI_RITOCCHI la toglie a palazzi.py. Niente numeri casuali.
from mappa.base import *

NOME = "Teatro Petruzzelli"
H = 16.5                              # cornicione dei fianchi
ROSSO = (0.46, 0.10, 0.08)            # rosso mattone (il render schiarisce: vedi Sala Murat)
BIANCO = (0.92, 0.90, 0.84)           # cornici, fasce, contorni
PIETRA = (0.80, 0.79, 0.75)           # piano terra del fronte
GRIGIO = (0.40, 0.43, 0.45)           # cupola di zinco (opaca: lucida veniva quasi bianca)
PORTE = (0.34, 0.40, 0.43)            # portoni grigio-azzurri
ARDESIA = (0.30, 0.32, 0.34)          # cappelli dei padiglioni
COPPI = (0.62, 0.24, 0.10)            # tetto di coppi sul fronte
# Misure "del teatro": u = metri dal fronte verso l'interno (est), v = metri dal centro del fronte verso nord.
# Il teatro è girato di ~4° rispetto al nord: W(u, v) le porta nella mappa (impostato da costruisci()).
CUPOLA_UV = (37.5, 0.0); CUPOLA_R = 15.0            # tamburo e cupola (viste dall'alto)
SCENA = (52.0, 71.0, -15.0, 15.0)                   # torre scenica: u0, u1, v0, v1
SCENA_H = 24.0                                       # gronda della torre scenica
PASSO = 4.6                                          # campate dei fianchi


def _poli():
    return [tuple(v) for v in next(q for q in EDIFICI if q.get("nome") == NOME)["p"]]


def pianta():
    return _poli()


FR = {}      # sistema del teatro: "O" centro del fronte, "e_in" verso l'interno, "e_n" verso nord, "rot"


def W(u, v, z=None):
    """Punto del teatro (u, v) -> mappa (x, y[, z])."""
    p = FR["O"] + FR["e_in"] * u + FR["e_n"] * v
    return (p.x, p.y) if z is None else (p.x, p.y, z)


def _faccia(u, pts):
    """Faccia piana da punti 3D (falde dei tetti, timpani) dati in coordinate del teatro (u, v, z)."""
    try: u.bm.faces.new([u.bm.verts.new(W(*p)) for p in pts])
    except ValueError: pass


def _padiglione(u, x0, x1, y0, y1, z0, alto):
    """Tetto a padiglione su un rettangolo (colmo lungo il lato più lungo)."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if x1 - x0 >= y1 - y0:
        r = (y1 - y0) / 2; a, b = (x0 + r, cy, z0 + alto), (x1 - r, cy, z0 + alto)
        _faccia(u, [(x0, y0, z0), (x1, y0, z0), b, a]); _faccia(u, [(x1, y1, z0), (x0, y1, z0), a, b])
        _faccia(u, [(x0, y1, z0), (x0, y0, z0), a]); _faccia(u, [(x1, y0, z0), (x1, y1, z0), b])
    else:
        r = (x1 - x0) / 2; a, b = (cx, y0 + r, z0 + alto), (cx, y1 - r, z0 + alto)
        _faccia(u, [(x1, y0, z0), (x1, y1, z0), b, a]); _faccia(u, [(x0, y1, z0), (x0, y0, z0), a, b])
        _faccia(u, [(x0, y0, z0), (x1, y0, z0), a]); _faccia(u, [(x1, y1, z0), (x0, y1, z0), b])


def _arco(u, c, d, fu, zc, r, spess, prof, n=6):
    """Cornice ad arco (semicerchio di pezzi) centrata in c a quota zc, raggio r."""
    rot = math.atan2(d.y, d.x)
    for t in range(n):
        a0, a1 = t * math.pi / n, (t + 1) * math.pi / n
        am = (a0 + a1) / 2
        q = c + d * (r * math.cos(am)) + fu * prof
        lung = 2 * r * math.sin(math.pi / (2 * n)) + 0.08
        U[u].pezzo((q.x, q.y, zc + r * math.sin(am)), (lung, spess, spess), rot, 0)


def _finestra_arco(c0, d, fu, z, w, hh, lunetta=True):
    """Finestra rettangolare con lunetta in cima, contorno bianco, davanzale."""
    rot = math.atan2(d.y, d.x)
    c = c0 + fu * 0.04
    U["finestra"].pezzo((c.x, c.y, z + hh / 2), (w, 0.06, hh), rot)
    zc = z + hh
    if lunetta:
        for k in range(4):                                     # lunetta a gradini
            ww = w * math.cos((k + 0.5) * math.pi / 8)
            U["finestra"].pezzo((c.x, c.y, zc + (k + 0.5) * w / 8), (ww, 0.06, w / 8 + 0.02), rot)
        _arco("cornice_petruzzelli", c0, d, fu, zc, w / 2 + 0.12, 0.2, 0.1)
    else:
        cl = c0 + fu * 0.1
        U["cornice_petruzzelli"].pezzo((cl.x, cl.y, zc + 0.12), (w + 0.4, 0.2, 0.24), rot)
    for s in (-1, 1):
        cs = c0 + d * s * (w / 2 + 0.1) + fu * 0.1
        U["cornice_petruzzelli"].pezzo((cs.x, cs.y, z + hh / 2), (0.2, 0.2, hh), rot)
    cd = c0 + fu * 0.15
    U["cornice_petruzzelli"].pezzo((cd.x, cd.y, z - 0.08), (w + 0.4, 0.3, 0.16), rot)


def _balaustra(c, d, larg, z):
    rot = math.atan2(d.y, d.x)
    U["cornice_petruzzelli"].pezzo((c.x, c.y, z + 0.08), (larg, 0.24, 0.16), rot)
    U["cornice_petruzzelli"].pezzo((c.x, c.y, z + 0.95), (larg + 0.1, 0.28, 0.12), rot)
    n = max(2, int(larg / 0.34))
    for k in range(n):
        cb = c + d * (-larg / 2 + (k + 0.5) * larg / n)
        U["cornice_petruzzelli"].pezzo((cb.x, cb.y, z + 0.52), (0.12, 0.12, 0.74), rot)


def _muri(p):
    for i in range(len(p)):
        a, b = Vector(p[i]), Vector(p[(i + 1) % len(p)])
        d = b - a; L = d.length
        if L < 0.5: continue
        d.normalize()
        yield a, d, Vector((d.y, -d.x)), L


def _fianco(a, d, fu, L):
    """Muro normale: zoccolo, fasce, cornicione, lesene, portoni al piano terra e due file di finestre ad arco."""
    rot = math.atan2(d.y, d.x)
    mid = a + d * (L / 2)
    for z, hh, sp in ((0.0, 0.7, 0.12), (5.9, 0.4, 0.18), (11.3, 0.3, 0.14), (H - 0.55, 0.55, 0.55)):
        c = mid + fu * (sp / 2)
        U["cornice_petruzzelli"].pezzo((c.x, c.y, z + hh / 2), (L + sp, sp, hh), rot)
    if L >= 1.5:                                          # dentelli sotto il cornicione
        for k in range(int(L / 0.6)):
            cd = a + d * (0.3 + k * 0.6) + fu * 0.18
            U["cornice_petruzzelli"].pezzo((cd.x, cd.y, H - 0.75), (0.22, 0.36, 0.22), rot)
    if L < 3.2: return
    n = max(1, int(L // PASSO)); passo = L / n
    ovest = fu.x < -0.7
    for k in range(n):
        c0 = a + d * (passo * (k + 0.5))
        if k > 0:                                         # lesena tra le campate
            cl = a + d * (passo * k) + fu * 0.1
            U["facciata_petruzzelli"].pezzo((cl.x, cl.y, (0.7 + H - 0.6) / 2), (0.6, 0.2, H - 1.3), rot)
        # piano terra: portone grigio con contorno bianco (fianchi), finestra sul fronte
        cp = c0 + fu * 0.05
        if ovest:
            _finestra_arco(c0, d, fu, 1.4, 1.2, 2.4)
        else:
            U["portone_petruzzelli"].pezzo((cp.x, cp.y, 1.75), (min(2.2, passo * 0.5), 0.06, 3.3), rot)
            for s in (-1, 1):
                cs = c0 + d * s * (min(2.2, passo * 0.5) / 2 + 0.12) + fu * 0.1
                U["cornice_petruzzelli"].pezzo((cs.x, cs.y, 1.75), (0.24, 0.2, 3.5), rot)
            cl = c0 + fu * 0.1
            U["cornice_petruzzelli"].pezzo((cl.x, cl.y, 3.55), (min(2.2, passo * 0.5) + 0.6, 0.22, 0.3), rot)
        _finestra_arco(c0, d, fu, 6.9, 1.3, 2.3)
        _finestra_arco(c0, d, fu, 12.0, 1.1, 1.7)
        if ovest:                                         # balconcini sulle ali del fronte (foto 1)
            cb = c0 + fu * 0.55
            U["cornice_petruzzelli"].pezzo((cb.x, cb.y, 6.7), (2.0, 1.0, 0.22), rot)
            _balaustra(c0 + fu * 0.95, d, 1.9, 6.8)


def _fronte(a, d, fu, L):
    """Corpo centrale del fronte su Corso Cavour (foto dettagli/4: 1 e viste da terra)."""
    rot = math.atan2(d.y, d.x)
    mid = a + d * (L / 2)
    # piano terra di pietra chiara a bugne
    c = mid + fu * 0.18
    U["pietra_petruzzelli"].pezzo((c.x, c.y, 3.0), (L, 0.36, 6.0), rot)
    for z in [0.6 + 0.55 * k for k in range(10)]:
        c = mid + fu * 0.37
        U["bugna_petruzzelli"].pezzo((c.x, c.y, z), (L, 0.04, 0.06), rot)
    # tre portali con lunetta a ventaglio + porticine tra un portale e l'altro
    for s in (-6.0, 0.0, 6.0):
        c0 = mid + d * s
        cp = c0 + fu * 0.38
        U["portone_petruzzelli"].pezzo((cp.x, cp.y, 1.75), (2.4, 0.06, 3.5), rot)
        zc = 3.6; r = 1.35
        for k in range(5):
            ww = 2 * r * math.cos((k + 0.5) * math.pi / 10)
            U["finestra"].pezzo((cp.x, cp.y, zc + (k + 0.5) * r / 5), (ww, 0.06, r / 5 + 0.02), rot)
        for k in range(1, 6):                              # raggi bianchi del ventaglio
            an = k * math.pi / 6
            for j in (0.45, 0.85):
                q = cp + d * (r * j * math.cos(an)) + fu * 0.03
                U["cornice_petruzzelli"].pezzo((q.x, q.y, zc + r * j * math.sin(an)), (0.08, 0.06, 0.32), rot)
        _arco("cornice_petruzzelli", c0, d, fu, zc, r + 0.25, 0.4, 0.45, n=8)
        for t in (-1, 1):                                  # stipiti in rilievo
            cs = c0 + d * t * (1.45) + fu * 0.45
            U["cornice_petruzzelli"].pezzo((cs.x, cs.y, 1.8), (0.45, 0.3, 3.6), rot)
    for s in (-8.8, -3.0, 3.0, 8.8):
        c0 = mid + d * s
        cp = c0 + fu * 0.38
        U["finestra"].pezzo((cp.x, cp.y, 2.8), (0.8, 0.06, 1.8), rot)
        cf = c0 + fu * 0.42
        U["cornice_petruzzelli"].pezzo((cf.x, cf.y, 3.85), (1.1, 0.12, 0.3), rot)
    # balcone continuo con balaustra
    cb = mid + fu * 0.75
    U["cornice_petruzzelli"].pezzo((cb.x, cb.y, 6.05), (L + 0.4, 1.5, 0.32), rot)
    for k in range(9):                                     # mensole sotto il balcone
        cm = mid + d * (-L / 2 + 1 + k * (L - 2) / 8) + fu * 0.6
        U["cornice_petruzzelli"].pezzo((cm.x, cm.y, 5.65), (0.3, 1.0, 0.5), rot)
    _balaustra(mid + fu * 1.35, d, L - 0.2, 6.2)
    # lesene rosse con capitelli bianchi, tre finestroni con timpano, finestrelle sopra
    for s in (-9.3, -3.0, 3.0, 9.3):
        cl = mid + d * s + fu * 0.2
        U["facciata_petruzzelli"].pezzo((cl.x, cl.y, 11.1), (0.9, 0.4, 9.6), rot)
        U["cornice_petruzzelli"].pezzo((cl.x, cl.y, 15.9), (1.2, 0.5, 0.4), rot)
    for s in (-6.0, 0.0, 6.0):
        c0 = mid + d * s
        _finestra_arco(c0, d, fu, 7.2, 1.7, 3.2)
        ct = c0 + fu * 0.18
        for j, ww in enumerate((2.5, 1.8, 1.0)):            # timpano a gradini
            U["cornice_petruzzelli"].pezzo((ct.x, ct.y, 11.6 + j * 0.2), (ww, 0.3, 0.2), rot)
        _finestra_arco(c0, d, fu, 13.0, 1.0, 1.3)
    c = mid + fu * 0.3
    U["cornice_petruzzelli"].pezzo((c.x, c.y, H - 0.3), (L + 0.6, 0.6, 0.6), rot)     # cornicione
    # coronamento mistilineo: muro rosso con la cima curva, cornice bianca, scritta, fregio e pinnacoli
    n = 16
    for k in range(n):
        u0 = -1 + 2 * k / n; u1 = u0 + 2 / n; um = (u0 + u1) / 2
        zt = H + 1.8 + 2.6 * (1 - um * um) ** 1.5
        q = mid + d * (um * L / 2) - fu * 0.3
        U["facciata_petruzzelli"].pezzo((q.x, q.y, (H + zt) / 2), (L / n + 0.02, 0.9, zt - H), rot)
        qc = mid + d * (um * L / 2) + fu * 0.05
        U["cornice_petruzzelli"].pezzo((qc.x, qc.y, zt + 0.1), (L / n + 0.08, 1.1, 0.3), rot)
    quadro("scritta_petruzzelli", mid + fu * 0.2, d, fu, 11.0, 1.1, H + 0.75)
    cr = mid + fu * 0.1
    for j, (w, hh) in enumerate(((3.0, 0.7), (2.2, 0.7), (1.4, 0.6), (0.7, 0.6))):      # fregio in cima
        U["cornice_petruzzelli"].pezzo((cr.x, cr.y, H + 4.5 + j * 0.65), (w, 0.6, hh), rot)
    U["cornice_petruzzelli"].palla((cr.x, cr.y, H + 7.3), 0.35)
    for s in (-1, 1):                                      # pinnacoli ai lati del coronamento
        cp = mid + d * s * (L / 2 - 0.3) + fu * 0.1
        U["cornice_petruzzelli"].cubo((cp.x, cp.y, H), (0.9, 0.9, 2.6), rot)
        U["cornice_petruzzelli"].cubo((cp.x, cp.y, H + 2.6), (0.5, 0.5, 0.9), rot)
        U["cornice_petruzzelli"].palla((cp.x, cp.y, H + 3.8), 0.3)


def _cupola():
    cx, cy = W(*CUPOLA_UV); R = CUPOLA_R
    giro = lambda r, n=32: [(cx + r * math.cos(i * math.tau / n), cy + r * math.sin(i * math.tau / n)) for i in range(n)]
    U["facciata_petruzzelli"].prisma(giro(R), H - 0.5, H + 3.4, tetto=U["tetto"])               # tamburo
    U["cornice_petruzzelli"].prisma(giro(R + 0.35), H + 3.4, H + 3.85, tetto=U["cornice_petruzzelli"])
    U["cornice_petruzzelli"].prisma(giro(R + 0.25), H - 0.5, H - 0.1, tetto=U["cornice_petruzzelli"])
    for i in range(28):                                    # oblò bianchi del tamburo
        th = i * math.tau / 28
        q = Vector((cx, cy)) + Vector((math.cos(th), math.sin(th))) * (R + 0.04)
        U["cornice_petruzzelli"].pezzo((q.x, q.y, H + 1.55), (0.22, 1.0, 1.0), th)
        U["finestra"].pezzo((q.x, q.y, H + 1.55), (0.26, 0.55, 0.55), th)
    z0 = H + 3.85; SQ = 0.46
    U["cupola_petruzzelli"].palla((cx, cy, z0), R, sq=SQ, sub=3)
    for k in range(32):                                    # spicchi: nervature chiare lungo i meridiani
        th = k * math.tau / 32
        dph = math.pi / 2 / 10
        for j in range(10):
            ph = (j + 0.5) * dph
            tr, tz = -R * math.sin(ph), R * SQ * math.cos(ph)       # tangente al meridiano (radiale, su)
            U["nervatura_petruzzelli"].pezzo((cx + R * 1.004 * math.cos(ph) * math.cos(th),
                                              cy + R * 1.004 * math.cos(ph) * math.sin(th),
                                              z0 + R * SQ * 1.004 * math.sin(ph)),
                                             (0.2, math.hypot(tr, tz) * dph + 0.05, 0.1),
                                             th - math.pi / 2, math.atan2(tz, tr))
    top = z0 + R * SQ
    U["cupola_petruzzelli"].prisma(giro(3.4, 16), top - 0.6, top + 0.9, tetto=U["cupola_petruzzelli"])   # lanterna
    U["cornice_petruzzelli"].prisma(giro(3.6, 16), top + 0.9, top + 1.15, tetto=U["cornice_petruzzelli"])
    U["cupola_petruzzelli"].palla((cx, cy, top + 1.15), 3.3, sq=0.35, sub=2)
    U["cornice_petruzzelli"].cubo((cx, cy, top + 2.2), (0.15, 0.15, 1.0))


def _scena():
    x0, x1, y0, y1 = SCENA
    zc = SCENA_H; cy = (y0 + y1) / 2; colmo = zc + (y1 - y0) / 2 * math.tan(math.radians(24))
    p = [W(x0, y0), W(x1, y0), W(x1, y1), W(x0, y1)]
    U["facciata_petruzzelli"].prisma(p, H - 0.5, zc, tetto=U["tetto"])
    for a, d, fu, L in _muri(p):                           # cornicione, fascia e finestre della torre
        rot = math.atan2(d.y, d.x); mid = a + d * (L / 2)
        for z, hh, sp in ((zc - 0.5, 0.5, 0.5), (H + 0.2, 0.3, 0.15)):
            c = mid + fu * (sp / 2)
            U["cornice_petruzzelli"].pezzo((c.x, c.y, z + hh / 2), (L + sp, sp, hh), rot)
        n = int(L // 3.6)
        for k in range(n):
            c0 = a + d * (L / n * (k + 0.5))
            _finestra_arco(c0, d, fu, H + 1.6, 1.0, 2.4)
    # timpani (est e ovest) con le cornici inclinate; oculo sul fronte est
    for x, s in ((x1, 1), (x0, -1)):
        _faccia(U["facciata_petruzzelli"], [(x, y0, zc), (x, y1, zc), (x, cy, colmo)] if s > 0
                else [(x, y1, zc), (x, y0, zc), (x, cy, colmo)])
        for (ya, za), (yb, zb) in (((y0, zc), (cy, colmo)), ((y1, zc), (cy, colmo))):
            L = math.hypot(yb - ya, zb - za)
            U["cornice_petruzzelli"].pezzo(W(x + s * 0.25, (ya + yb) / 2, (za + zb) / 2 + 0.2), (0.6, L + 0.4, 0.45),
                                           FR["rot"], math.atan2(zb - za, yb - ya))
    zo = zc + (colmo - zc) * 0.42
    for k in range(12):
        th = k * math.tau / 12
        U["cornice_petruzzelli"].pezzo(W(x1 + 0.2, cy + 1.3 * math.cos(th), zo + 1.3 * math.sin(th)), (0.3, 0.75, 0.45),
                                       FR["rot"], th + math.pi / 2)
    U["finestra"].pezzo(W(x1 + 0.1, cy, zo), (0.06, 1.8, 1.8), FR["rot"])
    # tetto a rombi (due falde, sporgono un po')
    for ya, yb in ((y0 - 0.6, cy), (y1 + 0.6, cy)):
        za = zc - 0.25 if ya < cy else zc - 0.25
        f = [(x0 - 0.5, ya, za), (x1 + 0.5, ya, za), (x1 + 0.5, yb, colmo + 0.1), (x0 - 0.5, yb, colmo + 0.1)]
        _faccia(U["tetto_rombi"], f if ya < cy else f[::-1])
    U["cornice_petruzzelli"].pezzo(W((x0 + x1) / 2, cy, colmo + 0.2), (x1 - x0 + 1.2, 0.35, 0.3), FR["rot"])


def costruisci():
    U["facciata_petruzzelli"] = Unione("facciata_petruzzelli", ROSSO)
    U["cornice_petruzzelli"] = Unione("cornice_petruzzelli", BIANCO)       # "cornice...": solido nel gioco
    U["pietra_petruzzelli"] = Unione("pietra_petruzzelli", PIETRA)
    U["bugna_petruzzelli"] = Unione("cornice_bugne_petruzzelli", (0.55, 0.54, 0.50))
    U["portone_petruzzelli"] = Unione("portone_petruzzelli", PORTE, rough=0.5)
    U["cupola_petruzzelli"] = Unione("cupola_petruzzelli", GRIGIO, rough=0.65)
    U["nervatura_petruzzelli"] = Unione("nervatura_petruzzelli", (0.62, 0.64, 0.65), rough=0.6)
    U["tetto_rombi"] = Unione("tetto_rombi", (0.6, 0.3, 0.2))
    con_texture(U["tetto_rombi"], "tegole_rombi", 16.0)          # rombi di ~2 m
    U["coppi_petruzzelli"] = Unione("tetto_coppi_petruzzelli", COPPI)
    U["ardesia_petruzzelli"] = Unione("tetto_ardesia_petruzzelli", ARDESIA)
    if "vetro_lucernario" not in U: U["vetro_lucernario"] = Unione("vetro_lucernario", (0.50, 0.60, 0.64), rough=0.1)
    p = _poli()
    fa, fd, ffu, fL = max((m for m in _muri(p) if m[2].x < -0.7), key=lambda m: m[3])     # muro del fronte
    FR.update(O=fa + fd * (fL / 2), e_in=-ffu, e_n=-fd, rot=math.atan2(-ffu.y, -ffu.x))
    U["facciata_petruzzelli"].prisma(p, 0.0, H, tetto=U["tetto"])
    for a, d, fu, L in _muri(p):
        if fu.x < -0.7 and L > 15: _fronte(a, d, fu, L)
        else: _fianco(a, d, fu, L)
        # balaustrina sul bordo del tetto
        mid = a + d * (L / 2) - fu * 0.3
        if L > 1: U["cornice_petruzzelli"].pezzo((mid.x, mid.y, H + 0.35), (L, 0.3, 0.7), math.atan2(d.y, d.x))
    # tetto di coppi dietro il coronamento, lucernari di vetro ai lati, padiglioni d'angolo col cappello grigio
    _padiglione(U["coppi_petruzzelli"], 0.8, 18.0, -9.3, 9.2, H, 3.2)
    for v0 in (-16.8, 10.7):
        _padiglione(U["vetro_lucernario"], 12.0, 20.5, v0, v0 + 7.5, H, 1.8)
    for v0, v1 in ((-20.3, -13.6), (14.1, 20.8)):
        q = [W(1.3, v0), W(8.3, v0), W(8.3, v1), W(1.3, v1)]
        U["facciata_petruzzelli"].prisma(q, H, H + 1.6, tetto=U["tetto"])
        U["cornice_petruzzelli"].pezzo(W(4.8, (v0 + v1) / 2, H + 1.75), (7.6, v1 - v0 + 0.5, 0.3), FR["rot"])
        _padiglione(U["ardesia_petruzzelli"], 1.3, 8.3, v0, v1, H + 1.9, 1.8)
    xf = min(v[0] for v in p); ys = [v[1] for v in p if v[0] < xf + 3]
    _cupola()
    _scena()
    # gazebo bianchi del bar sul lato sud (vista da sud-est) e palme agli angoli del fronte
    if "telo_gazebo" not in U: U["telo_gazebo"] = Unione("telo_gazebo", (0.93, 0.92, 0.88))
    for gx in (-279.0, -273.0, -267.0):
        gy = -9.6
        for sx in (-1, 1):
            for sy in (-1, 1):
                U["palo"].cubo((gx + sx * 1.9, gy + sy * 1.9, 0), (0.1, 0.1, 2.5))
        _padiglione(U["telo_gazebo"], gx - 2.2, gx + 2.2, gy - 2.2, gy + 2.2, 2.5, 1.0)
        for tx in (-1, 1):                                  # tavolini
            U["ferro"].cubo((gx + tx * 0.9, gy, 0), (0.08, 0.08, 0.72))
            U["telo_gazebo"].cubo((gx + tx * 0.9, gy, 0.72), (0.7, 0.7, 0.04))
        OSTACOLI.append((gx, gy, 3.0))
    from mappa.lungomare import palma
    stato = random.getstate(); random.seed(77)            # altezze delle palme fisse, senza toccare il resto
    for x, y in ((xf + 2.5, max(ys) + 4.0), (xf + 2.5, min(ys) - 3.5), (xf + 7.5, min(ys) - 4.2)):
        palma(x, y); OSTACOLI.append((x, y, 1.0))
    random.setstate(stato)
