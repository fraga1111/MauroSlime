# PALAZZO SPECIALE: CASTELLO NORMANNO-SVEVO (Bari Vecchia; Google Earth 3D, /dettagli Bari Vecchia).
# La pianta OSM è la cinta esterna coi bastioni angioini: mura in pietra con la scarpa e il cordone, il fossato
# (già verde in OSM) e il ponte d'ingresso a sud-est verso la città. Dentro, il castello svevo: quattro ali
# intorno al cortile, due torri alte sul lato nord (verso il mare) e due più basse a sud, bifore e finestrelle,
# il portale ad arco verso il cortile. Pietra grigio-beige. Niente numeri casuali.
# QUOTE (Google Earth 3D, 26/11/2026): il FOSSATO (verde OSM fuori dalla cinta, lati ovest, sud, est) è SCAVATO ~4,5 m
# sotto la strada, coi muri di contenimento e una rampa per scendere; i bastioni salgono dal fondo del fossato fino
# a ~5,5 m sopra la strada e dentro sono PIENI: una terrazza lastricata alla quota dei bastioni, dove sta il castello.
# Dalla porta (ponte sul fossato, a livello della strada) una rampa sale alla terrazza.
from mappa.base import *
from mappa.speciali.romanico import blocco, bifora, archetti, torre, unione_pietra, pianta_nome, ax_nx, muri

NOME = "Castello Normanno-Svevo di Bari"
PIETRA = (0.56, 0.56, 0.54)          # grigio (Earth 3D)
H_MURA = 5.5                         # cima dei bastioni sopra la strada
FONDO = -4.5                         # fondo del fossato sotto la strada
TERRAZZA = 4.3                       # piano dentro i bastioni (il castello parte da qui)
NUCLEO = ((-810.0, 570.0), 54.0)      # centro e lato del castello svevo dentro la cinta
AX = (0.978, 0.208)                   # lato nord della cinta (verso il mare)
H_ALI, SP_ALI = 14.0, 9.0
PORTA = ((-785.5, 534.5), 4.5)        # varco nelle mura (verso Piazza Federico II) e larghezza


def pianta():
    return pianta_nome(NOME)


def fossato():
    """Il verde di OSM che tocca la cinta da fuori (il fossato)."""
    p = pianta()
    if not p: return None
    for q in D["poligoni"]:
        if q["tipo"] != "verde": continue
        comuni = sum(1 for v in q["p"] if min(dist_seg(v, p[i - 1], p[i]) for i in range(len(p))) < 0.5)
        if comuni >= 6: return [tuple(v) for v in q["p"]]
    return None


def _sposta(prima, dz):
    """Alza di dz tutti i vertici fatti dopo 'prima' (conteggi delle Unioni)."""
    for k, u in U.items():
        vs = u.bm.verts; n0 = prima.get(k, 0)
        if len(vs) <= n0: continue
        vs.ensure_lookup_table()
        for i in range(n0, len(vs)): vs[i].co.z += dz


def _fossato(p, u, cor):
    f = fossato()
    if not f: return
    BUCHI_SUOLO.append(f)                            # il terreno qui si buca (base.py, Unione.fine)
    if area(f) < 0: f = f[::-1]
    U["verde"].poli(f, FONDO + 0.05)                   # prato sul fondo
    lunghi = []
    for i in range(len(f)):
        a, b = Vector(f[i - 1]), Vector(f[i]); d = b - a; L = d.length
        if L < 0.4: continue
        m = (a + b) / 2
        if min(dist_seg(tuple(m), p[k - 1], p[k]) for k in range(len(p))) < 1.0: continue   # lato dei bastioni
        d.normalize(); fu = Vector((d.y, -d.x)); rot = math.atan2(d.y, d.x)        # fu = fuori dal fossato (strada)
        q = m + fu * 0.4
        U[u].pezzo((q.x, q.y, FONDO / 2 - 0.1), (L + 0.8, 0.8, -FONDO + 0.2), rot)      # muro di contenimento
        q = m + fu * 0.25
        U[cor].pezzo((q.x, q.y, 0.45), (L + 0.5, 0.5, 0.9), rot)                      # parapetto sulla strada
        lunghi.append((L, a, d, fu, rot))
    # rampa per scendere nel fossato lungo il muro più lungo (sennò chi ci cade non esce)
    if lunghi:
        L, a, d, fu, rot = max(lunghi, key=lambda t: t[0])
        lr = min(L - 2.0, 16.0)
        a0 = a + d * 1.0 - fu * 1.6; a1 = a0 + d * lr
        w = fu * 1.3
        top = [(a0 + w).to_3d(), (a1 + w).to_3d(), (a1 - w).to_3d(), (a0 - w).to_3d()]
        zz = [0.0, FONDO, FONDO, 0.0]
        bm = U["pietra"].bm
        vs = [bm.verts.new((v.x, v.y, z)) for v, z in zip(top, zz)]
        if (top[1] - top[0]).cross(top[3] - top[0]).z < 0: vs = vs[::-1]
        try: bm.faces.new(vs)
        except ValueError: pass
        for t in range(0, int(lr), 2):                 # sotto la rampa: pieno (si vede dal fondo)
            c = a0 + d * (t + 1); z = FONDO * (t + 1) / lr
            U["pietra"].pezzo((c.x, c.y, (FONDO + z) / 2), (2.0, 2.6, max(0.05, z - FONDO)), rot)


def costruisci():
    p = pianta()
    if not p: return
    u = unione_pietra("facciata_castello", PIETRA)
    U["cornice_castello"] = Unione("cornice_castello", (0.74, 0.73, 0.70))
    if "vetro_chiesa" not in U: U["vetro_chiesa"] = Unione("vetro_chiesa", (0.10, 0.12, 0.14), rough=0.2)
    cor = "cornice_castello"
    porta, larg_p = Vector(PORTA[0]), PORTA[1]
    # cinta esterna: muro con la scarpa, cordone, parapetto; il varco della porta
    for a, d, fu, L in muri(p):
        if L < 1.0: continue
        rot = math.atan2(d.y, d.x)
        pezzi = [(0.0, L)]
        t_p = (porta - a).dot(d)
        if 0 < t_p < L and abs((porta - a).dot(fu)) < 4:
            pezzi = [(0.0, t_p - larg_p / 2), (t_p + larg_p / 2, L)]
        for t0, t1 in pezzi:
            if t1 - t0 < 0.3: continue
            m = a + d * ((t0 + t1) / 2)
            Lp = t1 - t0 + 0.6
            q = m - fu * 3.0
            U[u].pezzo((q.x, q.y, FONDO + 2.5), (Lp, 7.0, 5.0), rot)         # scarpa (più larga in basso)
            q = m - fu * 2.4
            U[u].pezzo((q.x, q.y, (FONDO + H_MURA) / 2), (Lp, 4.8, H_MURA - FONDO), rot)
            q = m + fu * 0.25
            U[cor].pezzo((q.x, q.y, FONDO + 5.6), (Lp, 0.5, 0.45), rot)    # cordone
            q = m - fu * 0.3
            U[u].pezzo((q.x, q.y, H_MURA + 0.6), (Lp, 0.6, 1.2), rot)      # parapetto
    # porta: arco sopra il varco e ponte sul fossato
    i = min(range(len(p)), key=lambda k: dist_seg(tuple(porta), p[k - 1], p[k]))
    a, b = Vector(p[i - 1]), Vector(p[i]); d = (b - a).normalized(); fu = Vector((d.y, -d.x))
    rot = math.atan2(d.y, d.x)
    # la porta è alla quota della terrazza: il ponte sale dalla strada (Piazza Federico II) fino alla porta
    q = porta - fu * 2.4
    U[u].pezzo((q.x, q.y, (FONDO + TERRAZZA) / 2), (larg_p + 0.6, 4.8, TERRAZZA - FONDO), rot)   # sotto la porta: pieno
    for s_ in (-1, 1):                                                       # portale: due pilastri e l'arco
        qq = porta + d * (s_ * (larg_p / 2 + 0.7)) - fu * 0.6
        U[u].pezzo((qq.x, qq.y, (H_MURA + TERRAZZA + 5.0) / 2), (1.4, 2.0, TERRAZZA + 5.0 - H_MURA), rot)
    qq = porta - fu * 0.6
    U[u].pezzo((qq.x, qq.y, TERRAZZA + 4.6), (larg_p + 2.8, 2.0, 0.8), rot)
    for j in range(9):
        an = j * math.pi / 8
        qq = porta + d * (larg_p / 2 * math.cos(an)) + fu * 0.45
        U[cor].pezzo((qq.x, qq.y, TERRAZZA + 2.0 + larg_p / 2 * math.sin(an) * 0.8), (0.5, 0.4, 0.5), rot)
    LP = 14.0
    r0 = porta + fu * 0.1; r1 = porta + fu * LP; w = d * (larg_p / 2)
    bm = U["pietra"].bm                                                      # piano del ponte, in salita
    vs = [bm.verts.new((v.x, v.y, z)) for v, z in ((r0 - w, TERRAZZA), (r0 + w, TERRAZZA), (r1 + w, 0.03), (r1 - w, 0.03))]
    if (Vector(vs[1].co) - Vector(vs[0].co)).cross(Vector(vs[3].co) - Vector(vs[0].co)).z < 0: vs = vs[::-1]
    bm.faces.new(vs)
    for t in range(0, int(LP), 2):
        c = porta + fu * (t + 1.0); z = TERRAZZA * (1 - (t + 1.0) / LP)
        U["pietra"].pezzo((c.x, c.y, (FONDO + z) / 2 - 0.15), (larg_p, 2.05, z - FONDO - 0.3), rot)   # arcate del ponte
        for s_ in (-1, 1):
            cc = c + d * (s_ * (larg_p / 2 - 0.2))
            U["pietra"].pezzo((cc.x, cc.y, z + 0.45), (0.4, 2.05, 0.9), rot)                    # spallette
    # terrazza dentro i bastioni e fossato fuori
    U["piazza_basolato"].prisma([tuple(v) for v in p] if area(p) > 0 else [tuple(v) for v in p[::-1]], 0.0, TERRAZZA)
    _fossato(p, u, cor)
    prima = {k: len(uu.bm.verts) for k, uu in U.items()}
    # castello svevo: quattro ali intorno al cortile
    c, lato = Vector(NUCLEO[0]), NUCLEO[1]
    ax, nx = ax_nx(AX)
    for k in range(4):
        dd = [ax, nx, -ax, -nx][k]
        fu = Vector((dd.y, -dd.x))
        m = c + fu * (lato / 2 - SP_ALI / 2)
        rot = math.atan2(dd.y, dd.x)
        if k == 2:                                     # ala nord: tutta piena
            pass
        if k == 0:                                     # ala sud: col portale verso il cortile
            for s in (-1, 1):
                q = m + dd * (s * (lato / 4 + 1.25))
                U[u].pezzo((q.x, q.y, H_ALI / 2), (lato / 2 - 2.5, SP_ALI, H_ALI), rot)
            U[u].pezzo((m.x, m.y, (5.0 + H_ALI) / 2), (5.0, SP_ALI, H_ALI - 5.0), rot)
            q = m + fu * (SP_ALI / 2)
            for j in range(9):
                an = j * math.pi / 8
                qq = q + dd * (2.4 * math.cos(an)) + fu * 0.1
                U[cor].pezzo((qq.x, qq.y, 3.0 + 2.0 * math.sin(an)), (0.45, 0.4, 0.45), rot)
        else:
            U[u].pezzo((m.x, m.y, H_ALI / 2), (lato, SP_ALI, H_ALI), rot)
        # fuori: finestrelle in basso, bifore in alto, archetti sotto il coronamento
        a = c + fu * (lato / 2) - dd * (lato / 2)
        n = int(lato // 7)
        for j in range(1, n):
            qf = a + dd * (lato * j / n)
            if k == 0 and abs(j - n / 2) < 0.6: continue
            bifora(cor, "vetro_chiesa", qf, dd, fu, 8.5, 2.4, 1.6)
            qq = qf + fu * 0.04
            U["finestra"].pezzo((qq.x, qq.y, 4.0), (0.5, 0.06, 0.9), rot)
        archetti(cor, a, dd, fu, lato, H_ALI - 1.0, 0.3, 0.1)
        q = c + fu * (lato / 2 - 0.3)
        tt = -lato / 2 + 0.6
        while tt < lato / 2:                           # merli
            qq = q + dd * tt
            U[u].pezzo((qq.x, qq.y, H_ALI + 0.6), (0.8, 0.6, 1.2), rot)
            tt += 1.6
        # cortile: finestre sul lato interno
        ci = c + fu * (lato / 2 - SP_ALI)
        for j in range(1, 5):
            qf = ci + dd * (-(lato - 2 * SP_ALI) / 2 + (lato - 2 * SP_ALI) * j / 5)
            bifora(cor, "vetro_chiesa", qf, -dd, -fu, 7.5, 2.2, 1.4)
    # torri: due alte a nord (verso il mare), due più basse a sud
    for su, sv, alto, lt in ((1, 1, 26.0, 11.0), (-1, 1, 24.0, 11.0), (1, -1, 18.0, 10.0), (-1, -1, 18.0, 10.0)):
        tc = c + ax * (su * (lato / 2 - lt / 2 + 1.0)) + nx * (sv * (lato / 2 - lt / 2 + 1.0))
        torre(u, cor, "vetro_chiesa", tc, ax, lt, 0.0, alto, (alto - 6.5,), tetto="merli")
    _sposta(prima, TERRAZZA)                           # il castello sta sulla terrazza dei bastioni
    OSTACOLI.append((c.x, c.y, lato / 2 + 2))
