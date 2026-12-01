# DETTAGLI DELLE STRADE (solo vicino all'area giocabile, dettagli()): mezzeria tratteggiata, strisce pedonali
# agli incroci, tombini, cordoli dei marciapiedi, cestini, cassonetti, segnali stradali.
# Usa un suo generatore di numeri casuali (RNG): non sposta niente del resto della mappa.
from mappa.base import *

RNG = random.Random(1234)
CELLA = 20.0


# ---------------------------------------------------------------- indice a griglia dei pezzi di strada
GRIGLIA = {}
for _l in STRADE:
    _p = _l["p"]
    for _i in range(len(_p) - 1):
        _a, _b = _p[_i], _p[_i + 1]
        _r = _l["larg"] / 2 + 2
        for gx in range(int((min(_a[0], _b[0]) - _r) // CELLA), int((max(_a[0], _b[0]) + _r) // CELLA) + 1):
            for gy in range(int((min(_a[1], _b[1]) - _r) // CELLA), int((max(_a[1], _b[1]) + _r) // CELLA) + 1):
                GRIGLIA.setdefault((gx, gy), []).append((_a, _b, _l["larg"] / 2, id(_l), _l.get("nome")))

# indice a griglia dei palazzi (in_edificio di base.py li prova tutti: troppo lento per migliaia di punti)
GRIGLIA_E = {}
for _q in EDIFICI:
    _xs = [v[0] for v in _q["p"]]; _ys = [v[1] for v in _q["p"]]
    for gx in range(int(min(_xs) // CELLA), int(max(_xs) // CELLA) + 1):
        for gy in range(int(min(_ys) // CELLA), int(max(_ys) // CELLA) + 1):
            GRIGLIA_E.setdefault((gx, gy), []).append(_q["p"])


def in_ed(pt):
    return any(dentro(tuple(pt[:2]), p) for p in GRIGLIA_E.get((int(pt[0] // CELLA), int(pt[1] // CELLA)), ()))


def strada_vicina(pt, margine=0.0, salta=None, nome=False):
    """La strada (id, o il nome se nome=True) sotto il punto (entro mezza larghezza + margine), saltando 'salta'."""
    for a, b, w, i, nm in GRIGLIA.get((int(pt[0] // CELLA), int(pt[1] // CELLA)), ()):
        if i != salta and dist_seg(pt, a, b) < w + margine: return (nm or "?") if nome else i
    return None


def _zona_basolato(pt):
    z = getattr(Z, "BASOLATO_ZONA", None)
    return bool(z) and dentro(tuple(pt[:2]), z)


def _run(u, punti, larg, z0, z1=None):
    if len(punti) >= 2: u.nastro([tuple(v) for v in punti], larg, z0, z1)


# ---------------------------------------------------------------- incroci
def _incroci():
    """Vertici delle strade dove si tocca un'altra strada: (punto, id strada)."""
    out = []
    for l in STRADE:
        for v in l["p"]:
            if not dettagli(v): continue
            altra = strada_vicina(v, 0.0, salta=id(l), nome=True)
            if altra is not None and altra != (l.get("nome") or "?"): out.append((Vector(v), id(l)))
    return out


def costruisci():
    for k, col in (("strisce", (0.90, 0.90, 0.87)), ("ghisa", (0.13, 0.13, 0.13)), ("cordolo", (0.62, 0.60, 0.57)),
                   ("cestino", (0.20, 0.24, 0.20)), ("cassonetto_grigio", (0.45, 0.47, 0.47)),
                   ("cassonetto_verde", (0.18, 0.38, 0.22)), ("cassonetto_giallo", (0.85, 0.70, 0.15)),
                   ("segnale_blu", (0.08, 0.25, 0.62)), ("segnale_rosso", (0.75, 0.10, 0.10))):
        if k not in U: U[k] = Unione(k, col)          # la fermata (arredo.py) può averne già creati
    incroci = _incroci()
    n_strisce = n_tomb = 0
    for l in STRADE:
        if (l.get("nome") or "").startswith(Z.LUNGOMARE["nome_strada"]): continue     # ha già le sue strisce
        p = [Vector(v) for v in l["p"]]; w = l["larg"]
        mio = id(l)
        vicini = [v for v, i in incroci if i == mio]
        for i in range(len(p) - 1):
            a, b = p[i], p[i + 1]; d = b - a; L = d.length
            if L < 2 or not (dettagli(a) or dettagli(b)): continue
            u = d / L; n = Vector((-u.y, u.x)); rot = math.atan2(u.y, u.x)
            bas = _zona_basolato(a)
            # --- mezzeria tratteggiata (strade larghe, non in Bari Vecchia)
            if w >= 8 and not bas:
                s = 2.0
                while s + 3.0 < L - 2.0:
                    c0, c1 = a + u * s, a + u * (s + 3.0)
                    if strada_vicina(c0, -1.0, salta=mio) is None and strada_vicina(c1, -1.0, salta=mio) is None:
                        _run(U["strisce"], [c0, c1], 0.15, 0.04)
                    s += 6.0
            # --- tombini ogni ~20 m, a destra e sinistra
            s = 6.0 + RNG.uniform(0, 8)
            while s < L - 3:
                c = a + u * s + n * (w / 4) * (1 if int(s) % 2 else -1)
                if strada_vicina(c, -1.0, salta=mio) is None:
                    U["ghisa"].poli([(c.x + 0.35 * math.cos(k * math.pi / 4), c.y + 0.35 * math.sin(k * math.pi / 4))
                                     for k in range(8)], 0.041); n_tomb += 1
                s += 18 + RNG.uniform(0, 8)
            # --- cordoli sui due lati: pezzi di 2 m, interrotti dove c'è un'altra strada
            for lato in (-1, 1):
                off = n * lato * (w / 2 + 0.12)
                run = []
                k = 0.0
                while k <= L:
                    c = a + u * min(k, L) + off
                    ok = strada_vicina(c + n * lato * 0.4, 0.0, salta=mio) is None and not in_ed(c) \
                        and a_terra(tuple(c))
                    if ok: run.append(c)
                    else:
                        _run(U["cordolo"], run, 0.25, 0.0, 0.15); run = []
                    k += 2.0
                _run(U["cordolo"], run, 0.25, 0.0, 0.15)
            # --- arredo del marciapiede: cestini, cassonetti, ogni tanto
            for lato in (-1, 1):
                s = 8 + RNG.uniform(0, 20)
                while s < L - 4:
                    c = a + u * s + n * lato * (w / 2 + 0.9)
                    libero = not in_ed(c) and strada_vicina(c, 0.2) is None and a_terra(tuple(c), 0.5) \
                        and all((Vector((ox, oy)) - c).length > r + 1.0 for ox, oy, r in OSTACOLI[-400:])
                    if libero:
                        if RNG.random() < 0.6:                       # cestino su palo
                            U["ferro"].cubo((c.x, c.y, 0), (0.08, 0.08, 0.9))
                            U["cestino"].cubo((c.x, c.y, 0.55), (0.42, 0.42, 0.55), rot)
                            OSTACOLI.append((c.x, c.y, 0.4))
                        else:                                        # tre cassonetti della differenziata
                            for j, col in enumerate(("cassonetto_grigio", "cassonetto_verde", "cassonetto_giallo")):
                                cc = c + u * (j - 1) * 1.5 - n * lato * 0.4
                                U[col].cubo((cc.x, cc.y, 0.05), (1.35, 1.1, 1.25), rot)
                                U[col].cubo((cc.x, cc.y, 1.3), (1.4, 1.15, 0.12), rot)
                                U["gomma"].cubo((cc.x, cc.y, 0.0), (1.2, 0.9, 0.08), rot)
                            OSTACOLI.append((c.x, c.y, 2.6))
                    s += 30 + RNG.uniform(0, 30)
        # --- strisce pedonali vicino agli incroci (non in Bari Vecchia) + segnale
        if w < 6: continue
        for v in vicini:
            if not dettagli(v) or _zona_basolato(v): continue
            j = min(range(len(p)), key=lambda j: (p[j] - v).length)
            for k2 in (j - 1, j + 1):
                if not 0 <= k2 < len(p): continue
                d = p[k2] - v; L = d.length
                altra = 9.0                                         # metri dall'incrocio (mezza strada che incrocia + 3)
                if L < altra + 5: continue
                u = d / L; n = Vector((-u.y, u.x))
                c = v + u * altra
                if strada_vicina(c, 0.5, salta=mio) is not None: continue
                m = int(w // 1.0)
                for t in range(m):
                    q = c + n * (-w / 2 + 0.5 + t * (w - 1.0) / max(1, m - 1))
                    if t % 2 == 0:
                        _run(U["strisce"], [q - u * 1.5, q + u * 1.5], 0.5, 0.042)
                n_strisce += 1
                cs = c + n * (w / 2 + 0.7)                          # segnale "attraversamento" sul marciapiede
                if not in_ed(cs) and a_terra(tuple(cs)):
                    U["palo"].cubo((cs.x, cs.y, 0), (0.08, 0.08, 2.6))
                    U["segnale_blu"].pezzo((cs.x, cs.y, 2.75), (0.6, 0.6, 0.04), math.atan2(u.y, u.x), math.pi / 2)
                    OSTACOLI.append((cs.x, cs.y, 0.3))
    print("strade: strisce pedonali", n_strisce, "- tombini", n_tomb)
    extra()
    motorini(incroci)
    pali_e_cartelli(incroci)


def pensilina(x, y, ang):
    """Fermata del bus: tetto, vetro dietro, montanti, panchina, palina (dettagli/3 foto 3)."""
    rot = math.radians(ang); d = Vector((math.cos(rot), math.sin(rot))); n = Vector((-d.y, d.x))
    U["vetro_pensilina"].pezzo((x - n.x * 0.6, y - n.y * 0.6, 1.3), (3.6, 0.04, 2.0), rot)
    U["ferro"].pezzo((x, y, 2.55), (4.0, 1.6, 0.1), rot)
    for s in (-1.8, 1.8):
        for t in (-0.65, 0.65):
            c = Vector((x, y)) + d * s + n * t
            U["ferro"].cubo((c.x, c.y, 0), (0.08, 0.08, 2.5))
    cb = Vector((x, y)) - n * 0.35
    U["ferro"].pezzo((cb.x, cb.y, 0.45), (2.0, 0.4, 0.06), rot)
    U["cassonetto_grigio"].pezzo((x - n.x * 0.62, y - n.y * 0.62, 1.4), (1.2, 0.1, 1.8), rot)   # pannello orari
    OSTACOLI.append((x, y, 2.2))


def extra():
    """Arredo messo a mano dalle foto (Z.ARREDO_EXTRA) e texture sui muri (Z.QUADRI_EXTRA)."""
    if "vetro_pensilina" not in U: U["vetro_pensilina"] = Unione("vetro_pensilina", (0.55, 0.65, 0.70), rough=0.1)
    U["schermo"] = Unione("schermo", (0.25, 0.45, 0.75), emis=0.6)
    for k, col in COLORI_MOTORINO + COLORI_DEHORS:
        if k not in U: U[k] = Unione(k, col)
    if "vetro_veranda" not in U: U["vetro_veranda"] = Unione("vetro_veranda", (0.42, 0.50, 0.52), rough=0.08)
    rm = random.Random(5151)                           # arredo a mano: un generatore suo
    for v in getattr(Z, "ARREDO_EXTRA", []):
        t, x, y = v[:3]; ang = v[3] if len(v) > 3 else 0.0
        rot = math.radians(ang)
        if t in DEHORS:                                # dehors, fioriere, motorini...: messi a mano dalle foto
            DEHORS[t](x, y, rot, v[4:], rm)
            continue
        if t != "pensilina" and strada_vicina((x, y), 0.3) is not None: continue
        if t == "lampione_alto":                       # palo moderno alto con due fari (foto 3)
            U["palo"].cubo((x, y, 0), (0.22, 0.22, 10.0))
            for s in (-1, 1):
                U["palo"].pezzo((x + s * 0.5, y, 10.0), (1.0, 0.12, 0.1))
                U["luce"].pezzo((x + s * 0.95, y, 9.9), (0.5, 0.25, 0.12))
            OSTACOLI.append((x, y, 0.4))
        elif t == "totem":                             # cartellone digitale su palo curvo
            d = Vector((math.cos(rot), math.sin(rot)))
            U["ferro"].pezzo((x, y, 1.9), (1.3, 0.25, 2.0), rot)
            U["schermo"].pezzo((x, y, 1.95), (1.1, 0.27, 1.75), rot)
            for k in range(8):
                c = Vector((x, y)) + d * (0.9 + 0.03 * k * k)
                U["palo"].pezzo((c.x, c.y, 0.4 + k * 0.5), (0.18, 0.12, 0.55), rot)
            OSTACOLI.append((x, y, 1.0))
        elif t == "cassonetti":                        # fila di cassonetti della differenziata
            d = Vector((math.cos(rot), math.sin(rot)))
            for k, col in enumerate(("cassonetto_verde", "cassonetto_grigio", "segnale_blu", "segnale_blu",
                                     "cassonetto_giallo")):
                c = Vector((x, y)) + d * (k - 2) * 1.45
                U[col].cubo((c.x, c.y, 0.05), (1.35, 1.1, 1.25), rot)
                U[col].cubo((c.x, c.y, 1.3), (1.4, 1.15, 0.12), rot)
            OSTACOLI.append((x, y, 4.0))
        elif t == "campana_vetro":                     # campana verde del vetro (foto 4)
            U["cassonetto_verde"].palla((x, y, 1.0), 0.85, sq=1.35, sub=2)
            U["cassonetto_verde"].prisma([(x + 0.6 * math.cos(k * math.pi / 4), y + 0.6 * math.sin(k * math.pi / 4))
                                          for k in range(8)], 0.0, 0.25)
            OSTACOLI.append((x, y, 1.0))
        elif t == "pensilina":
            pensilina(x, y, ang)
        elif t == "scavo":                             # scavo archeologico: basoli romani dentro un muretto con ringhiera
            L, W = v[4], v[5]
            d = Vector((math.cos(rot), math.sin(rot))); n = Vector((-d.y, d.x)); c0 = Vector((x, y))
            if "pietra_basoli_romani" not in U:
                U["pietra_basoli_romani"] = Unione("pietra_basoli_romani", (0.30, 0.29, 0.27))
            for i in range(int(L // 0.9)):                 # lastroni scuri a file sfalsate
                for j in range(int(W // 0.7)):
                    q = c0 + d * (-L / 2 + 0.45 + i * 0.9 + (0.3 if j % 2 else 0)) + n * (-W / 2 + 0.35 + j * 0.7)
                    if (q - c0).dot(d) > L / 2 - 0.3: continue
                    U["pietra_basoli_romani"].pezzo((q.x, q.y, 0.03), (0.84, 0.64, 0.08), rot)
            for s, lato, lung in ((1, n, L), (-1, n, L), (1, d, W), (-1, d, W)):
                q = c0 + lato * s * ((W if lato is n else L) / 2)
                r_ = rot if lato is n else rot + math.pi / 2
                U["pietra"].pezzo((q.x, q.y, 0.3), (lung + 0.4, 0.4, 0.6), r_)
                U["ferro"].pezzo((q.x, q.y, 1.55), (lung + 0.4, 0.06, 0.06), r_)
                dd = d if lato is n else n
                for k in range(int(lung // 1.2) + 1):
                    pp = q + dd * (-lung / 2 - 0.2 + k * 1.2)
                    U["ferro"].pezzo((pp.x, pp.y, 1.08), (0.04, 0.04, 0.95))
            for f in (-0.3, 0.15):                         # due rocchi di colonna
                q = c0 + d * (L * f) + n * (W * 0.2)
                U["pietra"].prisma([(q.x + 0.28 * math.cos(k * math.pi / 4), q.y + 0.28 * math.sin(k * math.pi / 4))
                                    for k in range(8)], 0.0, 0.9 if f < 0 else 0.55)
            OSTACOLI.append((x, y, max(L, W) / 2 + 0.5))
    for nome, a, b, z0, alt in getattr(Z, "QUADRI_EXTRA", []):
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); fu = Vector((d.y, -d.x))
        if in_ed((a + b) / 2 + fu * 0.5): fu = -fu
        quadro(nome, (a + b) / 2, d, fu, (b - a).length, alt, z0)


# ---------------------------------------------------------------- dehors e arredo dei locali (dettagli/5, 01/12/2026)
# Tipi di Z.ARREDO_EXTRA: ("dehors", x, y, gradi, n) = fila di n ombrelloni quadrati grandi con tavolini e sedie
# (foto 5, 5.2); ("veranda", x, y, gradi, lungo, largo) = dehors chiuso a vetri col tetto di tela (foto 1);
# ("fioriera_quadra" | "fioriera_pietra", x, y[, gradi, n, passo]) = fioriere (bianche quadrate o di pietra
# ovali) con l'arbusto, n in fila; ("motorini", x, y, gradi, n) = fila di scooter; ("panchina_pietra", x, y,
# gradi); ("lampione_ghisa", x, y) = lampione nero a lanterna dei giardini (foto 7).
# Nomi solidi nel gioco (SOLIDI di mappa_reale.gd): fioriera*, dehors*, veranda, motorino*.
COLORI_DEHORS = [("fioriera_bianca", (0.90, 0.90, 0.88)), ("fioriera_pietra", (0.80, 0.70, 0.60)),
                 ("dehors_tavolo", (0.16, 0.17, 0.18)), ("dehors_sedia", (0.34, 0.35, 0.36)),
                 ("telo_ombrellone", (0.90, 0.86, 0.76)), ("veranda_telo", (0.52, 0.50, 0.46))]


def _assi(rot):
    d = Vector((math.cos(rot), math.sin(rot)))
    return d, Vector((-d.y, d.x))


def _arbusto(c, z, r, rm):
    U["siepe"].palla((c.x, c.y, z + r * 0.7), r * rm.uniform(0.9, 1.1), 0.85)


def fioriera_quadra(x, y, rot, a, rm):
    d, n = _assi(rot)
    quante, passo = (int(a[0]), a[1]) if len(a) > 1 else (1, 0)
    for k in range(quante):
        c = Vector((x, y)) + d * (k * passo)
        U["fioriera_bianca"].cubo((c.x, c.y, 0), (0.9, 0.9, 0.85), rot)
        _arbusto(c, 0.85, 0.55, rm)
        OSTACOLI.append((c.x, c.y, 0.7))


def fioriera_pietra(x, y, rot, a, rm):
    d, n = _assi(rot)
    quante, passo = (int(a[0]), a[1]) if len(a) > 1 else (1, 0)
    for k in range(quante):
        c = Vector((x, y)) + d * (k * passo)
        ov = [tuple(c + d * (0.75 * math.cos(j * math.pi / 5)) + n * (0.5 * math.sin(j * math.pi / 5))) for j in range(10)]
        U["fioriera_pietra"].prisma(ov, 0.0, 0.6)
        U["terreno"].poli([tuple(c + (Vector(v) - c) * 0.85) for v in ov], 0.58)
        _arbusto(c, 0.55, 0.45, rm)
        OSTACOLI.append((c.x, c.y, 0.9))


def _tavolino(c, rot, rm):
    U["dehors_tavolo"].cubo((c.x, c.y, 0), (0.45, 0.45, 0.05), rot)              # piede
    U["dehors_tavolo"].cubo((c.x, c.y, 0.05), (0.07, 0.07, 0.68), rot)
    U["dehors_tavolo"].cubo((c.x, c.y, 0.73), (0.75, 0.75, 0.04), rot)           # piano
    d, n = _assi(rot)
    for s in (-1, 1):                                                            # due sedie
        q = c + d * (s * 0.62)
        U["dehors_sedia"].pezzo((q.x, q.y, 0.45), (0.42, 0.44, 0.05), rot)
        qb = c + d * (s * 0.84)
        U["dehors_sedia"].pezzo((qb.x, qb.y, 0.7), (0.05, 0.44, 0.5), rot)
        for u in (-0.17, 0.17):
            for w in (-0.18, 0.18):
                ql = q + d * u + n * w
                U["dehors_sedia"].cubo((ql.x, ql.y, 0), (0.03, 0.03, 0.43))


def dehors(x, y, rot, a, rm):
    d, n = _assi(rot)
    quante = int(a[0]) if a else 1
    for k in range(quante):
        c = Vector((x, y)) + d * (k * 4.2)
        U["palo"].cubo((c.x, c.y, 0), (0.09, 0.09, 2.7), rot)
        r = 1.9; top = (c.x, c.y, 3.05)
        ang = [c + d * (sx * r) + n * (sy * r) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        bm = U["telo_ombrellone"].bm
        for i in range(4):
            p0, p1 = ang[i], ang[(i + 1) % 4]
            try: bm.faces.new([bm.verts.new((p0.x, p0.y, 2.55)), bm.verts.new((p1.x, p1.y, 2.55)), bm.verts.new(top)])
            except ValueError: pass
            m = (p0 + p1) / 2; dd = p1 - p0
            U["telo_ombrellone"].pezzo((m.x, m.y, 2.47), (2 * r, 0.02, 0.18), math.atan2(dd.y, dd.x))   # balza
        for sx, sy in ((-0.9, -0.9), (0.9, 0.9), (0.9, -0.9), (-0.9, 0.9)):
            if rm.random() < 0.8:
                _tavolino(c + d * sx + n * sy, rot + rm.choice((0, math.pi / 2)), rm)
        OSTACOLI.append((c.x, c.y, 2.2))


def veranda(x, y, rot, a, rm):
    """Dehors chiuso: telaio di ferro scuro, pareti di vetro, tetto di tela a due falde basse (foto 1)."""
    d, n = _assi(rot); L, W = a[0], a[1]; c = Vector((x, y))
    for sx in (-1, 1):
        q = c + n * (sx * W / 2)
        U["vetro_veranda"].pezzo((q.x, q.y, 1.2), (L, 0.04, 2.3), rot)
        q = c + d * (sx * L / 2)
        U["vetro_veranda"].pezzo((q.x, q.y, 1.2), (0.04, W, 2.3), rot)
    nm = max(2, int(L / 2.0))
    for i in range(nm + 1):                                                     # montanti
        for sy in (-1, 1):
            q = c + d * (-L / 2 + i * L / nm) + n * (sy * W / 2)
            U["ferro"].cubo((q.x, q.y, 0), (0.08, 0.08, 2.4), rot)
    for sy in (-1, 1):
        q = c + n * (sy * W / 4)
        U["veranda_telo"].pezzo((q.x, q.y, 2.62), (L + 0.4, W / 2 + 0.3, 0.06), rot, -sy * 0.22)
        q = c + n * (sy * (W / 2 + 0.15))
        U["veranda_telo"].pezzo((q.x, q.y, 2.35), (L + 0.4, 0.03, 0.3), rot)    # balza
    for i in range(1, int(L / 2.2)):                                            # tavoli apparecchiati dentro
        _tavolino(c + d * (-L / 2 + i * 2.2), rot, rm)
    OSTACOLI.append((x, y, max(L, W) / 2 + 0.5))


def motorini_fila(x, y, rot, a, rm):
    d, n = _assi(rot)
    for k in range(int(a[0]) if a else 3):
        motorino(Vector((x, y)) + d * (k * 0.85), d, n, rm)


def panchina_pietra(x, y, rot, a, rm):
    U["pietra"].cubo((x, y, 0), (1.9, 0.6, 0.45), rot)
    OSTACOLI.append((x, y, 1.2))


def lampione_ghisa(x, y, rot, a, rm):
    U["ferro"].cubo((x, y, 0), (0.34, 0.34, 0.6))
    U["ferro"].cubo((x, y, 0.6), (0.13, 0.13, 3.5))
    U["ferro"].cubo((x, y, 4.1), (0.3, 0.3, 0.1))
    U["luce"].cubo((x, y, 4.2), (0.36, 0.36, 0.55))
    U["ferro"].cubo((x, y, 4.75), (0.48, 0.48, 0.08))
    U["ferro"].cubo((x, y, 4.83), (0.2, 0.2, 0.18))
    OSTACOLI.append((x, y, 0.4))


DEHORS = {"dehors": dehors, "veranda": veranda, "fioriera_quadra": fioriera_quadra,
          "fioriera_pietra": fioriera_pietra, "motorini": motorini_fila, "panchina_pietra": panchina_pietra,
          "lampione_ghisa": lampione_ghisa}


# ---------------------------------------------------------------- motorini parcheggiati (Earth 114)
COLORI_MOTORINO = [("motorino_bianco", (0.88, 0.88, 0.86)), ("motorino_nero", (0.07, 0.07, 0.08)),
                   ("motorino_grigio", (0.45, 0.46, 0.48)), ("motorino_rosso", (0.62, 0.08, 0.07)),
                   ("motorino_blu", (0.10, 0.18, 0.42))]
MOTORINI_PROB = 0.3          # probabilità che un tratto di strada lungo almeno 25 m abbia una fila di motorini


def motorino(c, u, n, rm):
    """Scooter parcheggiato col muso verso il marciapiede (u = lungo la strada, n = verso il marciapiede)."""
    rot = math.atan2(n.y, n.x)
    k = COLORI_MOTORINO[rm.randrange(len(COLORI_MOTORINO))][0]
    U[k].pezzo((c.x, c.y, 0.55), (1.35, 0.42, 0.45), rot)                       # carrozzeria
    q = c + n * 0.55
    U[k].pezzo((q.x, q.y, 0.85), (0.18, 0.46, 0.75), rot, 0.0)                  # scudo davanti
    U["ghisa"].pezzo((q.x, q.y, 1.22), (0.08, 0.62, 0.06), rot)                 # manubrio
    q = c - n * 0.2
    U["ghisa"].pezzo((q.x, q.y, 0.82), (0.62, 0.34, 0.12), rot)                 # sella
    for s_ in (-0.58, 0.58):                                                    # ruote
        q = c + n * s_
        U["ghisa"].pezzo((q.x, q.y, 0.22), (0.42, 0.12, 0.42), rot)


def motorini(incroci):
    """File di motorini lungo il bordo delle strade (vicino all'area giocabile). Un generatore suo."""
    for k, col in COLORI_MOTORINO:
        if k not in U: U[k] = Unione(k, col)
    rm = random.Random(9191); n_ = 0
    for l in STRADE:
        if (l.get("nome") or "").startswith(Z.LUNGOMARE["nome_strada"]): continue
        p = [Vector(v) for v in l["p"]]; w = l["larg"]; mio = id(l)
        vicini = [v for v, i in incroci if i == mio]
        for i in range(len(p) - 1):
            a, b = p[i], p[i + 1]; d = b - a; L = d.length
            if L < 25 or not (dettagli(a) and dettagli(b)) or _zona_basolato(a): continue
            if rm.random() > MOTORINI_PROB: continue
            u = d / L; lato = rm.choice((-1, 1)); nn = Vector((-u.y, u.x)) * lato
            t0 = rm.uniform(6, L - 12); quanti = rm.randint(3, 8)
            for j in range(quanti):
                c = a + u * (t0 + j * 0.85) + nn * (w / 2 - 0.9)
                if any((c - v).length < 9 for v in vicini) or in_ed(c) or not a_terra(tuple(c)): continue
                if strada_vicina(tuple(c), 0.0, salta=mio) is not None: continue
                motorino(c, u, nn, rm); n_ += 1
    print("motorini parcheggiati:", n_)


# ---------------------------------------------------------------- lampioni stradali e cartelli (dettagli/5, 01/12/2026)
# Foto 1, 2, 5: lungo le vie del Murattiano ci sono i LAMPIONI ALTI grigi col braccio curvo sulla strada (OSM ne ha
# pochissimi), i cartelli blu del PARCHEGGIO A PAGAMENTO con il parchimetro accanto, e all'imbocco delle vie a senso
# unico il DIVIETO D'ACCESSO (foto 3). Un generatore suo (le altre estrazioni non cambiano).
LAMPIONI_PASSO = (24, 30)        # metri tra un lampione e l'altro (lati alterni)
CARTELLI_PASSO = (40, 60)        # metri tra un cartello P e l'altro
DIVIETO_PROB = 0.35              # probabilità del divieto d'accesso all'imbocco di una via (vicino a un incrocio)


def _libero(c, r=1.2):
    return (not in_ed(c) and strada_vicina(c, 0.2) is None and a_terra(tuple(c), 0.4)
            and all((Vector((ox, oy)) - c).length > rr + r for ox, oy, rr in OSTACOLI[-600:]))


def lampione_stradale(c, verso):
    """Palo grigio alto 8,5 m, braccio sottile verso la strada (verso = Vector), testa piatta con la luce."""
    rot = math.atan2(verso.y, verso.x)
    U["palo"].cubo((c.x, c.y, 0), (0.3, 0.3, 0.9))
    U["palo"].cubo((c.x, c.y, 0.9), (0.18, 0.18, 7.6))
    q = c + verso * 1.05
    U["palo"].pezzo((q.x, q.y, 8.95), (2.2, 0.12, 0.12), rot)                       # braccio sulla strada
    q = c + verso * 0.35
    U["palo"].pezzo((q.x, q.y, 8.55), (0.7, 0.08, 0.08), rot)                       # rinforzo
    q = c + verso * 2.1
    U["palo"].pezzo((q.x, q.y, 8.92), (0.75, 0.32, 0.14), rot)
    U["luce"].pezzo((q.x, q.y, 8.83), (0.6, 0.24, 0.05), rot)
    OSTACOLI.append((c.x, c.y, 0.4))


def cartello(c, u, nome, z=2.2, lato=0.6, tondo=False):
    """Cartello su palo: lastra colorata + disegno sulle due facce (quadro), rivolto lungo la strada (u)."""
    U["palo"].cubo((c.x, c.y, 0), (0.07, 0.07, z + lato))
    n = Vector((-u.y, u.x)); rot = math.atan2(n.y, n.x)
    if tondo:
        bm = U["segnale_rosso"].bm
        for f in (1, -1):
            pts = [c + n * (lato / 2 * math.cos(a)) + u * (0.02 * f) for a in [k * math.tau / 12 for k in range(12)]]
            zz = [z + lato / 2 + lato / 2 * math.sin(k * math.tau / 12) for k in range(12)]
            vs = [bm.verts.new((p.x, p.y, h)) for p, h in zip(pts, zz)]
            try: bm.faces.new(vs if f > 0 else vs[::-1])
            except ValueError: pass
        for f in (1, -1):                                    # barra bianca
            q = c + u * (0.035 * f)
            U["strisce"].pezzo((q.x, q.y, z + lato / 2), (lato * 0.7, 0.01, lato * 0.16), rot)
    else:
        U["segnale_blu"].pezzo((c.x, c.y, z + lato / 2), (lato, 0.04, lato), rot)
        for f in (1, -1):
            quadro(nome, c, n, u * f, lato * 0.94, lato * 0.94, z + lato * 0.03, sporg=0.025)
    OSTACOLI.append((c.x, c.y, 0.3))


def parchimetro(c, u):
    rot = math.atan2(u.y, u.x)
    U["cassonetto_grigio"].cubo((c.x, c.y, 0), (0.16, 0.16, 1.0), rot)
    U["cassonetto_grigio"].cubo((c.x, c.y, 1.0), (0.38, 0.3, 0.62), rot)
    U["segnale_blu"].cubo((c.x, c.y, 1.62), (0.4, 0.32, 0.08), rot)
    OSTACOLI.append((c.x, c.y, 0.4))


def pali_e_cartelli(incroci):
    rp = random.Random(4242)
    n_l = n_c = n_d = 0
    for l in STRADE:
        if (l.get("nome") or "").startswith(Z.LUNGOMARE["nome_strada"]): continue     # ha i lampioni classici
        p = [Vector(v) for v in l["p"]]; w = l["larg"]; mio = id(l)
        if w < 6: continue
        vicini = [v for v, i in incroci if i == mio]
        lato = rp.choice((-1, 1))
        for i in range(len(p) - 1):
            a, b = p[i], p[i + 1]; d = b - a; L = d.length
            if L < 10 or not (dettagli(a) and dettagli(b)) or _zona_basolato(a): continue
            u = d / L; n = Vector((-u.y, u.x))
            s = rp.uniform(4, 12)
            while s < L - 3:                                                   # lampioni a lati alterni
                lato = -lato
                c = a + u * s + n * lato * (w / 2 + 0.55)
                if _libero(c, 1.0) and all((c - v).length > 6 for v in vicini):
                    lampione_stradale(c, -n * lato); n_l += 1
                s += rp.uniform(*LAMPIONI_PASSO)
            s = rp.uniform(8, 25)
            while s < L - 6:                                                   # cartello P + parchimetro
                lp = rp.choice((-1, 1))
                c = a + u * s + n * lp * (w / 2 + 0.45)
                c2 = c + u * 1.6
                if _libero(c, 0.8) and _libero(c2, 0.8):
                    cartello(c, u, "segnale_p"); parchimetro(c2, u); n_c += 1
                s += rp.uniform(*CARTELLI_PASSO)
        for v in vicini:                                                       # divieto d'accesso all'imbocco
            if not dettagli(v) or _zona_basolato(v) or rp.random() > DIVIETO_PROB: continue
            j = min(range(len(p)), key=lambda j: (p[j] - v).length)
            k2 = j + 1 if j + 1 < len(p) else j - 1
            if k2 < 0: continue
            d = p[k2] - v
            if d.length < 14: continue
            u = d.normalized(); n = Vector((-u.y, u.x))
            c = v + u * 9.5 + n * rp.choice((-1, 1)) * (w / 2 + 0.45)
            if _libero(c, 0.8):
                cartello(c, -u, None, tondo=True); n_d += 1
    print("lampioni stradali", n_l, "- cartelli P", n_c, "- divieti", n_d)
