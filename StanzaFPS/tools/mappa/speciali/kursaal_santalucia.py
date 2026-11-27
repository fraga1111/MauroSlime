# PALAZZO SPECIALE: TEATRO KURSAAL SANTALUCIA e il suo isolato (P34 + P6/P162, Largo Giordano Bruno / lungomare /
# Via de Nicolò; viste di Google Earth 3D, "/dettagli a scelta"). Il grande palazzo LIBERTY BIANCO sui lati nord
# ed est: piano terra a bugne con le aperture ad arco, finestre con le cornici e i timpani, balconi con le
# balaustre al piano nobile, la grande TRIFORA ad arco al centro del fronte sul mare, cornicione su mensole e sul
# tetto i PADIGLIONI con il tetto a punta di zinco e il LUCERNARIO di vetro sopra la sala. Su Via de Nicolò la
# facciata ROSSO BORDEAUX a lesene bianche e, più a ovest, quella ROSA. Niente numeri casuali.
from mappa.base import *
from mappa.palazzi import ringhiera

PUNTO_K = (-48.0, 36.0)                    # sala del Kursaal (pianta OSM col nome)
PUNTO_B = (-80.0, 40.0)                    # resto dell'isolato (OSM lo ha due volte, uguale)
PUNTI = [PUNTO_K, PUNTO_B]                 # per PALAZZI_RITOCCHI (salta)
H_K, H_B = 20.0, 19.0
PT = 5.0                                   # piano terra a bugne
PIANO_K = 3.6
PASSO = 3.4
BIANCO = (0.88, 0.86, 0.80)
STUCCO = (0.96, 0.95, 0.91)
ROSSO = (0.40, 0.07, 0.07)
ROSA = (0.90, 0.70, 0.62)
ZINCO = (0.50, 0.53, 0.55)


def _pol(pt):
    q = next((q for q in EDIFICI if dentro(pt, q["p"])), None)
    if not q: return None
    p = [tuple(v) for v in q["p"]]
    return p if area(p) > 0 else p[::-1]


def pianta():
    return _pol(PUNTO_K)


def _muri(p):
    for i in range(len(p)):
        a, b = Vector(p[i]), Vector(p[(i + 1) % len(p)])
        d = b - a; L = d.length
        if L < 0.5: continue
        d.normalize()
        yield a, d, Vector((d.y, -d.x)), L


def _stile(c):
    """Quale palazzo dell'isolato: il liberty bianco sul mare e sul largo, il rosso e il rosa su Via de Nicolò."""
    if c.x > -49 or c.y > 49: return "bianco"
    return "rosso" if c.x > -67 else "rosa"


def _arco(c0, d, fu, zc, r, prof, u, n=7, spess=0.3):
    rot = math.atan2(d.y, d.x)
    for j in range(n):
        an = (j + 0.5) * math.pi / n
        q = c0 + d * (r * math.cos(an)) + fu * prof
        U[u].pezzo((q.x, q.y, zc + r * math.sin(an)), (r * 3.2 / n + 0.05, 0.2, spess), rot, 0)


def _lunetta(c0, fu, zc, r, prof, u, rot):
    q = c0 + fu * prof
    for j in range(4):
        w = 2 * r * math.cos((j + 0.5) * math.pi / 8)
        U[u].pezzo((q.x, q.y, zc + (j + 0.5) * r / 4), (w, 0.05, r / 4 + 0.02), rot)


def _piramide(u, c, ax, L, W, z, alto):
    """Tetto a punta (quattro falde) su un rettangolo L x W centrato in c, lato lungo lungo ax."""
    nx = Vector((-ax.y, ax.x))
    P = lambda s, t, zz: tuple(c + ax * s + nx * t) + (zz,)
    A, B, C, D = P(-L / 2, -W / 2, z), P(L / 2, -W / 2, z), P(L / 2, W / 2, z), P(-L / 2, W / 2, z)
    V = P(0, 0, z + alto)
    bm = U[u].bm
    for f in ([A, B, V], [B, C, V], [C, D, V], [D, A, V]):
        try: bm.faces.new([bm.verts.new(v) for v in f])
        except ValueError: pass


def _timpano(c0, fu, z, rot, larg=1.7):
    """Timpano a gradoni sopra la finestra (tre fasce che si stringono)."""
    q = c0 + fu * 0.14
    for j, w in enumerate((larg, larg * 0.66, larg * 0.32)):
        U["cornice_kursaal"].pezzo((q.x, q.y, z + 0.1 + j * 0.16), (w, 0.2 - j * 0.03, 0.16), rot)


def _balaustra(c0, d, fu, rot, z, larg=1.9):
    cb = c0 + fu * 0.45
    U["cornice_kursaal"].pezzo((cb.x, cb.y, z - 0.08), (larg + 0.2, 0.95, 0.18), rot)          # lastra
    cr = c0 + fu * 0.85
    U["cornice_kursaal"].pezzo((cr.x, cr.y, z + 0.92), (larg + 0.1, 0.16, 0.12), rot)          # corrimano
    for t in (-0.75, -0.25, 0.25, 0.75):
        q = cr + d * (t * larg / 2 * 1.9 / 1.9)
        U["cornice_kursaal"].pezzo((q.x, q.y, z + 0.45), (0.14, 0.14, 0.8), rot)               # balaustrini
    for s in (-1, 1):
        q = c0 + d * (s * larg / 2) + fu * 0.45
        U["cornice_kursaal"].pezzo((q.x, q.y, z + 0.45), (0.16, 0.85, 0.85), rot)              # fianchi


def _campata_bianca(c0, d, fu, rot, H, k, centrale):
    # piano terra: apertura ad arco nel bugnato
    q = c0 + fu * 0.12
    U["vetrina_kursaal"].pezzo((q.x, q.y, 1.65), (1.8, 0.05, 3.3), rot)
    _lunetta(c0, fu, 3.3, 0.9, 0.12, "vetrina_kursaal", rot)
    _arco(c0, d, fu, 3.3, 1.08, 0.17, "cornice_kursaal", 7, 0.32)
    q = c0 + fu * 0.2
    U["cornice_kursaal"].pezzo((q.x, q.y, 4.38), (0.35, 0.25, 0.5), rot)                    # chiave dell'arco
    z = PT + 0.8; f = 0
    while z + 2.4 < H - 1.7:
        if centrale and f < 2:                                         # trifora alta due piani sul mare
            if f == 0:
                q = c0 + fu * 0.1
                U["vetrina_kursaal"].pezzo((q.x, q.y, z + 2.4), (2.3, 0.05, 4.8), rot)
                _lunetta(c0, fu, z + 4.8, 1.15, 0.1, "vetrina_kursaal", rot)
                _arco(c0, d, fu, z + 4.8, 1.35, 0.16, "cornice_kursaal", 9, 0.35)
                for s in (-1, 1):                                      # colonne ai lati
                    q = c0 + d * (s * 1.45) + fu * 0.25
                    U["cornice_kursaal"].pezzo((q.x, q.y, z + 2.4), (0.38, 0.38, 4.8), rot)
                _balaustra(c0, d, fu, rot, z, 2.6)
            z += PIANO_K; f += 1
            continue
        q = c0 + fu * 0.06
        U["finestra"].pezzo((q.x, q.y, z + 1.15), (1.2, 0.05, 2.3), rot)
        for s in (-1, 1):                                              # stipiti
            q = c0 + d * (s * 0.7) + fu * 0.09
            U["cornice_kursaal"].pezzo((q.x, q.y, z + 1.15), (0.2, 0.16, 2.5), rot)
        q = c0 + fu * 0.12
        U["cornice_kursaal"].pezzo((q.x, q.y, z + 2.45), (1.65, 0.22, 0.2), rot)          # architrave
        if f == 0:
            _timpano(c0, fu, z + 2.55, rot)
            if k % 2 == 0: _balaustra(c0, d, fu, rot, z)
            else:
                q = c0 + fu * 0.13
                U["cornice_kursaal"].pezzo((q.x, q.y, z - 0.05), (1.6, 0.26, 0.12), rot)
        elif f == 1 and k % 2 == 1:
            ringhiera(c0, d, fu, rot, z)
            cb = c0 + fu * 0.45
            U["cornice_kursaal"].pezzo((cb.x, cb.y, z - 0.05), (1.9, 0.9, 0.15), rot)
        else:
            q = c0 + fu * 0.13
            U["cornice_kursaal"].pezzo((q.x, q.y, z - 0.05), (1.6, 0.26, 0.12), rot)          # davanzale
            q = c0 + fu * 0.12
            U["cornice_kursaal"].pezzo((q.x, q.y, z + 2.7), (0.4, 0.2, 0.3), rot)             # chiave
        z += PIANO_K; f += 1


def _campata_colore(c0, d, fu, rot, H, k, st, passo):
    u = "facciata_kursaal_rosso" if st == "rosso" else "facciata_kursaal_rosa"
    q = c0 + fu * 0.03
    U[u].pezzo((q.x, q.y, (4.4 + H - 0.9) / 2), (passo, 0.06, H - 0.9 - 4.4), rot)
    if st == "rosso":                                                  # lesena bianca tra le campate
        q = c0 + d * (passo / 2) + fu * 0.07
        U["cornice_kursaal"].pezzo((q.x, q.y, (4.4 + H - 0.9) / 2), (0.5, 0.1, H - 0.9 - 4.4), rot)
    # piano terra di stucco chiaro con il negozio o il portone
    q = c0 + fu * 0.05
    U["vetrina_kursaal"].pezzo((q.x, q.y, 1.6), (2.2, 0.05, 3.0), rot)
    q = c0 + fu * 0.1
    U["cornice_kursaal"].pezzo((q.x, q.y, 3.25), (2.6, 0.18, 0.3), rot)
    z = 4.9
    while z + 2.3 < H - 1.2:
        q = c0 + fu * 0.05
        U["cornice_kursaal"].pezzo((q.x, q.y, z + 1.15), (1.6, 0.06, 2.7), rot)            # riquadro bianco
        q = c0 + fu * 0.09
        U["finestra"].pezzo((q.x, q.y, z + 1.1), (1.1, 0.05, 2.2), rot)
        if st == "rosa":
            for s in (-0.9, 0.9):
                q = c0 + d * s + fu * 0.1
                U["persiana"].pezzo((q.x, q.y, z + 1.1), (0.55, 0.05, 2.2), rot)
        q = c0 + fu * 0.14
        U["cornice_kursaal"].pezzo((q.x, q.y, z + 2.55), (1.75, 0.2, 0.2), rot)
        if z < 5 or (k % 2 == 0 and z < 9):
            cb = c0 + fu * 0.45
            U["cornice_kursaal"].pezzo((cb.x, cb.y, z - 0.05), (1.9, 0.9, 0.15), rot)
            ringhiera(c0, d, fu, rot, z)
        z += 3.5


def _facciata(a, d, fu, L, H):
    rot = math.atan2(d.y, d.x)
    mid = a + d * (L / 2)
    if in_edificio(tuple(mid + fu * 1.5)): return False
    bianco = _stile(mid) == "bianco"
    # fasce su tutto il muro: zoccolo, marcapiano, cornicione
    for z, hh, sp in ((0.0, 0.9, 0.2), (PT - 0.5 if bianco else 4.0, 0.4, 0.3), (H - 0.9, 0.55, 0.6),
                      (H - 0.35, 0.35, 0.3)):
        q = mid + fu * (sp / 2)
        U["cornice_kursaal"].pezzo((q.x, q.y, z + hh / 2), (L + sp, sp, hh), rot)
    if bianco:
        for z in [1.1 + 0.55 * j for j in range(7)]:                  # bugnato del piano terra
            q = mid + fu * 0.08
            U["pietra_kursaal"].pezzo((q.x, q.y, z), (L, 0.05, 0.07), rot)
        t = 0.4
        while t < L - 0.3:                                             # mensole sotto il cornicione
            q = a + d * t + fu * 0.3
            U["cornice_kursaal"].pezzo((q.x, q.y, H - 1.2), (0.2, 0.5, 0.45), rot)
            t += 1.0
    q = mid + fu * 0.05                                                # parapetto sul tetto
    U["facciata_kursaal"].pezzo((q.x, q.y, H + 0.45), (L, 0.1, 0.9), rot)
    if L < 3.0: return bianco
    n = max(1, int(L // PASSO)); passo = L / n
    for k in range(n):
        c0 = a + d * (passo * (k + 0.5))
        st = _stile(c0)
        if st == "bianco":
            centrale = L > 18 and fu.x > 0.7 and abs(k - (n - 1) / 2) <= 1
            _campata_bianca(c0, d, fu, rot, H, k, centrale)
        else:
            _campata_colore(c0, d, fu, rot, H, k, st, passo)
    return bianco


def _padiglioni(p, H):
    """Padiglioni sul tetto lungo i muri liberty più lunghi: casetta bianca col timpano e il tetto a punta."""
    for a, d, fu, L in _muri(p):
        mid = a + d * (L / 2)
        if L < 9 or in_edificio(tuple(mid + fu * 1.5)) or _stile(mid) != "bianco": continue
        rot = math.atan2(d.y, d.x)
        n = max(1, int(L // 14))
        for j in range(n):
            c = a + d * (L / n * (j + 0.5)) - fu * 2.4
            if not dentro(tuple(c), p): continue
            U["facciata_kursaal"].cubo((c.x, c.y, H), (3.2, 3.2, 2.5), rot)
            q = c + fu * 1.62
            U["finestra"].pezzo((q.x, q.y, H + 1.2), (1.0, 0.05, 1.5), rot)
            _timpano(c + fu * 1.5, fu, H + 2.4, rot, 3.4)
            _piramide("tetto_kursaal_zinco", c, d, 3.5, 3.5, H + 2.5, 2.0)


def costruisci():
    for k, col in (("facciata_kursaal", BIANCO), ("cornice_kursaal", STUCCO), ("pietra_kursaal", (0.66, 0.64, 0.58)),
                   ("facciata_kursaal_rosso", ROSSO), ("facciata_kursaal_rosa", ROSA)):
        U[k] = Unione(k, col)
    U["vetrina_kursaal"] = Unione("vetrina_kursaal", (0.09, 0.11, 0.13), rough=0.15)
    U["tetto_kursaal_zinco"] = Unione("tetto_kursaal_zinco", ZINCO, rough=0.45)
    U["vetro_lucernario"] = Unione("vetro_lucernario", (0.55, 0.66, 0.70), rough=0.1)
    for pt, H in ((PUNTO_K, H_K), (PUNTO_B, H_B)):
        p = _pol(pt)
        if not p: continue
        U["facciata_kursaal"].prisma(p, 0.0, H, tetto=U["tetto"])
        for a, d, fu, L in _muri(p):
            _facciata(a, d, fu, L, H)
        _padiglioni(p, H)
    # lucernario di vetro sopra la sala del teatro
    p = _pol(PUNTO_K)
    if p:
        c = Vector((-46.0, 37.0))
        ax = Vector((0.996, 0.085))
        U["cornice_kursaal"].cubo((c.x, c.y, H_K), (11.0, 9.0, 0.5), math.atan2(ax.y, ax.x))
        _piramide("vetro_lucernario", c, ax, 10.4, 8.4, H_K + 0.5, 2.4)
