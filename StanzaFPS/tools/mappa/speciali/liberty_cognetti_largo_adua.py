# Via Cognetti / Largo Adua, foto 21. Coordinate OSM in metri.
import math
from mappa.base import OSTACOLI, U, Unione, Vector, area, quadro


DATI = {
    "angolo": Vector((-30.0, 2.9)),
    "lato_a": (Vector((-0.997, -0.083)).normalized(), 43.3),
    "lato_b": (Vector((-0.078, 0.997)).normalized(), 24.0),
    "foto": (-16.0, -5.0, 318, 100),
    "inizio_kursaal": (-31.9, 26.8),
    "marciapiede": 6.0,
    "h_osm": 17.8,
    "h": 24.0,                # sommità dell'attico, esclusa la corona della torretta
    "terra": 4.25, "interpiano": 2.92, "piani": 6,
    "raggio": 1.9, "rivestimento": 0.92,
}


def _xy(sp, u, v):
    return sp["angolo"] + sp["lato_a"][0] * u + sp["lato_b"][0] * v


def _arco(sp, aggetto=0.0):
    # Nove corde fra le due tangenti. Il centro resta fisso anche per le modanature.
    r = sp["raggio"]
    k = r - sp["rivestimento"]
    return [_xy(sp, k - (r + aggetto) * math.sin(i * math.pi / 18),
                k - (r + aggetto) * math.cos(i * math.pi / 18)) for i in range(10)]


def _contorno(sp, aggetto=0.0):
    # Si allargano solo i fronti strada. I due muri di confine restano fermi.
    a = sp["lato_a"][1]
    b = sp["lato_b"][1] - 0.18
    bordo = -sp["rivestimento"] - aggetto
    return _arco(sp, aggetto) + [_xy(sp, bordo, b), _xy(sp, a, b), _xy(sp, a, bordo)]


def _ccw(punti):
    p = [tuple(v) for v in punti]
    return p if area(p) > 0 else p[::-1]


def pianta(sp=DATI):
    return _ccw(_contorno(sp))


def _listello(mat, c, d, z, larg, prof, alt):
    U[mat].pezzo((c.x, c.y, z), (larg, prof, alt), math.atan2(d.y, d.x))


def _tondo(mat, c, r, z0, z1, lati=12):
    p = [(c.x + r * math.cos(i * math.tau / lati),
          c.y + r * math.sin(i * math.tau / lati)) for i in range(lati)]
    U[mat].prisma(p, z0, z1)


def _balaustra(a, b, z, passo=0.31):
    d = (b - a).normalized()
    lung = (b - a).length
    c = (a + b) / 2
    for dz, prof, alt in ((0.09, 0.18, 0.18), (0.75, 0.22, 0.12)):
        _listello("cornice_liberty", c, d, z + dz, lung + 0.025, prof, alt)
    n = max(1, int(lung / passo))
    for i in range(n):
        p = a + d * ((i + 0.5) * lung / n)
        _tondo("cornice_liberty", p, 0.058, z + 0.17, z + 0.71, lati=6)
        U["cornice_liberty"].palla((p.x, p.y, z + 0.34), 0.098, sq=1.65)
        _listello("cornice_liberty", p, d, z + 0.65, 0.15, 0.15, 0.08)


def _balcone(c, d, n, z):
    m = "cornice_liberty"
    for segno in (-1, 1):
        p = c + d * (segno * 0.72) + n * 0.30
        _listello(m, p, d, z - 0.25, 0.21, 0.60, 0.32)
    _listello(m, c + n * 0.44, d, z - 0.07, 2.12, 0.99, 0.20)
    a, b = (c + n * 0.87 + d * s for s in (-0.96, 0.96))
    _balaustra(a, b, z)
    for p in (a, b):
        _balaustra(p, p - n * 0.81, z, 0.38)


def _balcone_angolo(sp, z, estensione):
    # Il balcone gira fino alla prima portafinestra di entrambe le vie.
    da, db = sp["lato_a"][0], sp["lato_b"][0]
    interno = _arco(sp, -0.04)
    esterno = _arco(sp, 0.94)
    interno = [interno[0] + da * estensione] + interno + [interno[-1] + db * estensione]
    esterno = [esterno[0] + da * estensione] + esterno + [esterno[-1] + db * estensione]
    piano = _ccw(interno + esterno[::-1])
    U["cornice_liberty"].prisma(piano, z - 0.22, z + 0.02)
    U["cornice_liberty"].poli(piano[::-1], z - 0.22)
    bordo = [interno[0]] + esterno + [interno[-1]]
    for a, b in zip(bordo, bordo[1:]):
        _balaustra(a, b, z)
    for i in (1, 4, 7, 10):
        d = (esterno[i] - interno[i]).normalized()
        _listello("cornice_liberty", (esterno[i] + interno[i]) / 2, d,
                  z - 0.31, 0.82, 0.25, 0.25)


def _fronte(sp, origine, fine, n, lato_a):
    d = (fine - origine).normalized()
    lung = (fine - origine).length
    campate = 10 if lato_a else 6
    passo = lung / campate
    terra = sp["terra"]
    sommo = terra + sp["piani"] * sp["interpiano"]
    # Dentelli sotto la gola del cornicione, leggibili dal marciapiede.
    for j in range(int(lung / 0.53)):
        q = origine + d * ((j + 0.5) * 0.53) + n * 0.13
        _listello("cornice_liberty", q, d, sommo - 0.49, 0.20, 0.31, 0.18)
    quadro("bugnato_liberty", (origine + fine) / 2, d, n, lung, terra, 0,
           rip=(lung / 3.2, 2), sporg=0.018)
    for k in range(campate):
        c = origine + d * ((k + 0.5) * passo)
        w = passo * 0.62
        tex = "serranda_ristorante" if lato_a and k == 3 else f"liberty_saracinesca{k % 3}"
        quadro(tex, c, d, n, w, 2.94, 0.16, sporg=0.05)
        for s in (-1, 1):
            _listello("cornice_liberty", c + d * s * (w / 2 + 0.065) + n * 0.07,
                      d, 1.74, 0.14, 0.16, 3.16)
        _listello("cornice_liberty", c + n * 0.10, d, 3.21, w + 0.36, 0.23, 0.18)
        if lato_a and k == 3:
            quadro("targa_ristorante", c, d, n, w + 0.1, 0.48, 3.34, sporg=0.13)
        if k in (0, campate // 2, campate - 1):
            p = origine + d * (k * passo + 0.14) + n * 0.055
            _listello("cornice_liberty", p, d, (terra + 21.8) / 2,
                      0.27, 0.14, 21.8 - terra)
            _listello("cornice_liberty", p, d, 21.55, 0.47, 0.23, 0.29)
        for f in range(sp["piani"]):
            z = terra + 0.13 + f * sp["interpiano"]
            # Le stecche delle persiane sono in texture, i davanzali proiettano ombra.
            quadro("finestra_liberty", c, d, n, 1.78, 2.18, z, sporg=0.047)
            _listello("cornice_liberty", c + n * 0.08, d, z + 2.22, 1.90, 0.20, 0.12)
            _listello("cornice_liberty", c + n * 0.10, d, z - 0.035, 1.87, 0.25, 0.12)
            if k == 0 and f in (1, 4):
                continue  # Qui arriva la balconata curva.
            if k == 0 or (k + f) % 3 == 0 or (f == 0 and k % 2 == 0):
                _balcone(c, d, n, z)


def _dehors(sp, origine, d, n, lung):
    # Lastre a correre: fughe complanari sostituite dal fondo continuo sotto i lastroni.
    rot = math.atan2(d.y, d.x)
    larg = sp["marciapiede"]
    c = origine + d * (lung / 2) + n * (larg / 2)
    _listello("marciapiede", c, d, 0.068, lung, larg, 0.116)
    for r in range(5):
        s = 0
        while s < lung - 0.001:
            fine = min(lung, s + (1.1 if r % 2 and s == 0 else 2.2))
            q = origine + d * ((s + fine) / 2) + n * ((r + 0.5) * larg / 5)
            _listello("pietra_lastrico", q, d, 0.135, fine - s - 0.018, larg / 5 - 0.018, 0.018)
            s = fine
    z = 0.144
    for s in (5.4, 8.6, 11.8, 15.0, 18.2, 21.4):
        c = origine + d * s + n * 3.25
        _tondo("arredo_dehors", c, 0.25, z, z + 0.05, 8)
        _tondo("arredo_dehors", c, 0.055, z + 0.05, z + 0.72, 8)
        _tondo("arredo_dehors", c, 0.42, z + 0.72, z + 0.77)
        OSTACOLI.append((c.x, c.y, 1.2))
        for asse in (-d, d):
            q = c + asse * 0.74
            _listello("arredo_dehors", q, d, z + 0.44, 0.44, 0.45, 0.065)
            _listello("arredo_dehors", q + asse * 0.20, d, z + 0.66, 0.05, 0.45, 0.43)
            for u in (-0.17, 0.17):
                for v in (-0.17, 0.17):
                    p = q + d * u + n * v
                    _listello("arredo_dehors", p, d, z + 0.22, 0.04, 0.04, 0.44)
    for s in (4.0, 10.2, 16.6):
        c = origine + d * s + n * 2.35
        _listello("arredo_dehors", c, d, z + 0.065, 0.62, 0.62, 0.13)
        _tondo("arredo_dehors", c, 0.045, z, z + 2.91, 8)
        for i in range(8):
            a = rot + i * math.tau / 8
            q = c + Vector((math.cos(a), math.sin(a))) * 0.14
            U["tela_ombrellone"].pezzo((q.x, q.y, z + 2.02), (0.14, 0.075, 1.70),
                                        a - math.pi / 2, 0.14)
        _tondo("arredo_dehors", c, 0.19, z + 1.73, z + 1.79, 8)
        OSTACOLI.append((c.x, c.y, 0.47))


def costruisci(sp=DATI):
    for nome, col in {
        "facciata_liberty": (0.72, 0.59, 0.42), "cornice_liberty": (0.83, 0.72, 0.54),
        "pietra_lastrico": (0.66, 0.59, 0.48), "arredo_dehors": (0.047, 0.054, 0.047),
        "tela_ombrellone": (0.69, 0.60, 0.45),
    }.items():
        if nome not in U:
            U[nome] = Unione(nome, col)
    sommo = sp["terra"] + sp["piani"] * sp["interpiano"]
    U["facciata_liberty"].prisma(pianta(sp), 0, sommo - 0.12, tetto=U["tetto"])
    for z, alt, aggetto in ((0.18, 0.18, 0.10), (3.84, 0.12, 0.11),
                             (4.10, 0.16, 0.19), (sommo - 0.44, 0.14, 0.20),
                             (sommo - 0.22, 0.22, 0.40)):
        sagoma = _ccw(_contorno(sp, aggetto))
        U["cornice_liberty"].prisma(sagoma, z, z + alt)
        U["cornice_liberty"].poli(sagoma[::-1], z)
    arco = _arco(sp)
    da, la = sp["lato_a"]
    db, lb = sp["lato_b"]
    na, nb = Vector((-da.y, da.x)), Vector((db.y, -db.x))
    contorno = _contorno(sp)
    _fronte(sp, arco[0], contorno[-1], na, True)
    _fronte(sp, arco[-1], contorno[-3], nb, False)
    for a, b in zip(arco, arco[1:]):
        d = (b - a).normalized()
        n = Vector((d.y, -d.x))
        quadro("cantonale_liberty", (a + b) / 2, d, n, (b - a).length + 0.008, sp["terra"],
               0, rip=(1, 2), sporg=0.014)
    for f in (1, 4):
        _balcone_angolo(sp, sp["terra"] + 0.13 + f * sp["interpiano"], 3.15)
    # Attico arretrato e torretta a sedici facce; i confini nord e ovest restano interni.
    attico = [_xy(sp, u, v) for u, v in ((1, 1), (la - 0.7, 1),
              (la - 0.7, lb - 0.8), (1, lb - 0.8))]
    U["facciata_liberty"].prisma(_ccw(attico), sommo, sp["h"], tetto=U["tetto"])
    for origine, d, n, lung in ((attico[0], da, na, la - 1.7), (attico[0], db, nb, lb - 1.8)):
        _listello("cornice_liberty", origine + d * (lung / 2), d, sp["h"] - 0.09, lung, 0.30, 0.18)
        for i in range(4, int(lung - 1), 4):
            quadro("finestra_liberty", origine + d * i, d, n, 1.15, 1.42, sommo + 0.29)
    c = _xy(sp, 1.0, 1.0)
    _tondo("facciata_liberty", c, 1.87, sommo, sp["h"] + 0.50, 16)
    for i in (11, 13, 15, 1):
        a = (i + 0.5) * math.tau / 16
        n = Vector((math.cos(a), math.sin(a)))
        d = Vector((-n.y, n.x))
        q = c + n * (1.87 * math.cos(math.pi / 16))
        quadro("finestra_liberty", q, d, n, 0.62, 1.63, sommo + 0.39, sporg=0.022)
    _tondo("cornice_liberty", c, 2.05, sp["h"] + 0.46, sp["h"] + 0.69, 16)
    _tondo("tetto", c, 1.79, sp["h"] + 0.69, sp["h"] + 0.86, 16)
    _dehors(sp, arco[-1], db, nb, (contorno[-3] - arco[-1]).length)
    for s in (1.9, 10.4):
        p = arco[0] + da * s + na * 1.0
        U["palo"].cubo((p.x, p.y, 0), (0.064, 0.064, 2.78))
        for segno in (-1, 1):
            quadro("segnale_p", p, da, na * segno, 0.49, 0.55, 2.21, sporg=0.04)
