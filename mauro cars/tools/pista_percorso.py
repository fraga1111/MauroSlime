"""PERCORSO DELLA PISTA di Mauro Cars, sulle strade vere della mappa di Bari (dati OpenStreetMap di Mauro of Duty).

Prende i PUNTI DI PASSAGGIO (PASSAGGI qui sotto, metri della mappa: x est, y nord), trova le strade che li
collegano (il percorso più corto sulle strade di OSM, oppure una linea dritta se il passaggio ha "dritto"),
arrotonda le curve e calcola quanto è larga la pista in ogni punto (fino alle transenne New Jersey):
mezza strada + marciapiede, ma mai più vicino di MARGINE_PALAZZI ai palazzi.

Scrive:
  gioco/pista/percorso.json   punti ogni PASSO metri: [x, y_nord, larghezza a sinistra, larghezza a destra,
                              muri (1 = a sinistra fa da bordo il muro di una casa, 2 = a destra, 3 = tutti e due)]
                              + punti per i TIFOSI (dove dietro le transenne c'è spazio e terra)
  tools/anteprima_pista.png   la pista disegnata sulla mappa (palazzi, strade, transenne, tifosi, partenza)

Uso (nella cartella "mauro cars"):  python tools/pista_percorso.py
Poi:                                 python tools/ritaglia_mappa.py   (la mappa del gioco segue la pista)

Correggere UN PEZZO SOLO:  python tools/pista_percorso.py --tratto=x0,x1,y0,y1
  rifà solo la pista dentro quel rettangolo (metri della mappa); tutto il resto resta com'è in percorso.json, punto
  per punto (se no il giro cambia lunghezza, i punti scorrono e cambiano di poco anche i vicoli con le facciate vere).
"""
import json
import math
import heapq
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent.parent                  # cartella "mauro cars"
DATI = QUI.parent / "mappe" / "largo_adua" / "mappa.json"     # dati OSM della mappa (da Mauro of Duty)
USCITA = QUI / "gioco" / "pista" / "percorso.json"
ANTEPRIMA = QUI / "tools" / "anteprima_pista.png"

PASSO = 2.0                 # distanza tra due punti della pista (metri)
MARCIAPIEDE = 2.0           # oltre la mezza strada di OSM, la pista prende anche un pezzo di marciapiede
LARGA_MIN = 4.0             # mezza larghezza voluta minima (metri dal centro alla transenna)...
STRETTA_MIN = 2.6           # ...ma nei vicoli di Bari vecchia (palazzi vicini) si scende fino a tanto
LARGA_MAX = 8.5             # mezza larghezza massima
MARGINE_PALAZZI = 1.2       # la transenna resta almeno così lontana dai muri dei palazzi
MURO_MIN = 1.0             # dove fa da bordo il MURO di una casa (niente transenna): almeno tanto dal centro
MURO_STACCO = 0.15         # ...e la collisione sta tanto davanti alla facciata (misurata ogni 10 cm)
VICOLO_MEZZA = 2.2         # nei vicoli da muro a muro almeno 2 x tanto (4,4 m: una macchina larga 2 m passa
                           # bene). Dove le case sono più vicine, ritaglia_mappa.py le SPOSTA un po' indietro
                           # ("allarga" in percorso.json): il vicolo resta, ma ci si guida senza incastrarsi
VICOLO = 9.0               # strada più stretta di così (da muro a muro): la pista sta nel mezzo
MONUMENTO = 1.0            # colonne e statue (punti "monumento" di OSM): ostacoli di questo raggio
## SALTI: una rampa che fa volare le macchine (la costruisce pista.gd, con la collisione). "muro" = la linea del muro
## da saltare (x, y): il bordo della rampa è parallelo al muro, "davanti" metri prima (dal lato da cui si arriva);
## "lunga" = metri di rampa, "alta" = quanto è alto il bordo sopra il suolo dove la rampa comincia. La pista lì va
## stretta (PASSAGGI con "larga"), così le transenne stanno sulla rampa.
SALTI = [
    # la Muraglia di Bari vecchia al Ferrarese (linea "mura" di OSM): sopra c'è il piano di Via Venezia (~1 m)
    {"nome": "Salto della Muraglia", "muro": ((-341.3, 398.1), (-321.7, 462.2)), "davanti": 2.4,
     "lunga": 20.0, "alta": 1.8},          # (parte dal lungomare, prima del prato rialzato ai piedi delle mura)
]
# ostacoli che OSM non ha (visti su Google Earth): (x, y, raggio)
OSTACOLI_EXTRA = [(-392.0, 519.0, 2.8),    # Fontana di Piazza Mercantile (vasca tonda, Earth 132 e 136)
                  (-319.6, 87.0, 5.4)]    # Fontana di Corso Cavour (vasca quadrata ~8,4 m, nello spartitraffico)
## Gli OSTACOLI_EXTRA sono anche SOLIDI nel gioco ("ostacoli" in percorso.json, pista.gd _ostacoli): ci si sbatte
## e la macchina si rompe (prima la Fontana di Corso Cavour si trapassava).
SALTO = 0.8                 # la transenna si ferma prima di un dislivello così (mura, banchina, mare)
SVASATURA = 0.6            # la transenna si avvicina al centro al massimo di tanto per metro (niente spigoli)
RAGGIO_CURVE = 10           # quante volte si arrotondano le curve (più alto = curve più larghe)

## Dove sta la linea del VIA (la pista parte dal punto più vicino): Lungomare Araldo di Crollalanza, zona Largo
## Adua, con ~40 m di rettilineo dietro per la griglia.
PARTENZA = (-82, 108)

## Il GIRO, in ordine (dal file di note percorso.txt). Tra un passaggio e il successivo la pista segue le strade
## di OSM (il percorso più corto), oppure:
##   "dritto": True  -> si ARRIVA a questo passaggio in linea dritta (piazze, lungomare pedonale, giri stretti)
##   "vicoli": True  -> da questo passaggio al prossimo valgono anche le strade pedonali (Bari vecchia)
##   "larga": (sx, dx) -> intorno a questo passaggio la pista è larga tanto (metri dal centro alla transenna, a
##                     sinistra e a destra guardando avanti) invece che quanto la strada di OSM (piazze)
## Il giro passa dentro la città vecchia (Ferrarese, Mercantile, Vallisa, San Benedetto), poi su Corso Vittorio
## Emanuele va a ovest sul lato nord, fa il giro dell'isolato verso Bari vecchia (Petrone, Intendenza, Vico
## Prefettura), inversione a U in fondo e torna a est sul lato sud; scende per Via Sparano e torna per Calefati e
## Cavour (disegno dell'utente sulla planimetria, dicembre 2026: niente più Castello, De Tullio e Montrone).
PASSAGGI = [
    {"p": (-37, 78), "nome": "Lungomare Araldo di Crollalanza"},
    {"p": (-114, 133), "nome": "Molo San Nicola"},
    {"p": (-141, 236), "nome": ""},
    {"p": (-146, 280), "nome": "El Chiringuito", "dritto": True},
    {"p": (-160, 294), "nome": "", "dritto": True},
    {"p": (-178, 277), "nome": "", "dritto": True},
    {"p": (-207, 251), "nome": "", "dritto": True},
    {"p": (-224, 236), "nome": "", "dritto": True},
    {"p": (-236, 233), "nome": "", "dritto": True},
    {"p": (-250, 240), "nome": "", "dritto": True},
    {"p": (-286, 274), "nome": "", "dritto": True},
    {"p": (-305, 318), "nome": "Lungomare Imperatore Augusto", "dritto": True},
    # Piazza del Ferrarese: la pista prende quasi tutta la piazza (dalle case al bordo verso il mare)
    {"p": (-312, 392), "nome": "", "larga": (10.0, 13.0)},
    # SALTO DELLA MURAGLIA: dal lungomare si sale su una rampa larga 14 m e si vola oltre le mura (SALTI)
    {"p": (-320, 395.5), "nome": "", "dritto": True, "larga": (7.0, 7.0)},
    {"p": (-336, 402.3), "nome": "Salto della Muraglia", "dritto": True, "larga": (7.0, 7.0)},
    {"p": (-340, 404), "nome": "Piazza del Ferrarese", "dritto": True, "larga": (11.0, 20.0)},
    {"p": (-355, 428), "nome": "", "dritto": True, "larga": (11.0, 17.0)},
    {"p": (-370, 450), "nome": "", "dritto": True, "larga": (8.5, 13.0)},
    {"p": (-377, 459), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-386, 468), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-381, 484), "nome": "", "dritto": True, "liscio": 0.3},
    # giro di Piazza Mercantile intorno alla Colonna Infame: si entra dalla metà est del passaggio dal
    # Ferrarese e si esce dalla metà ovest (le due metà divise dalle transenne)
    {"p": (-378, 500), "nome": "Piazza Mercantile", "dritto": True, "liscio": 0.3},
    {"p": (-372, 511), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-358, 514), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-348, 514), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-338, 511), "nome": "Colonna Infame", "dritto": True, "liscio": 0.3},
    {"p": (-331, 516), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-333, 523), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-345, 524), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-365, 523), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-379, 521), "nome": "", "dritto": True, "liscio": 0.3},      # a est della Fontana Mercantile
    {"p": (-385, 512), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-390, 501), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-393, 490), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-394, 470), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-399, 458), "nome": "", "dritto": True, "liscio": 0.3},
    # Strada de Gironda e degli Orefici sono larghe 2-3 m da muro a muro (la macchina non passa): si scende
    # per Strada Vallisa (3-5 m, una macchina alla volta, i muri delle case fanno da bordo)
    {"p": (-401, 449), "nome": "Strada Vallisa", "dritto": True},
    {"p": (-403, 437), "nome": "", "dritto": True},
    {"p": (-401, 415), "nome": "", "dritto": True},
    {"p": (-399, 390), "nome": "", "dritto": True},
    {"p": (-400, 372), "nome": "", "dritto": True},
    {"p": (-412, 366), "nome": "Via Roberto il Guiscardo", "dritto": True},
    {"p": (-427, 363), "nome": "", "dritto": True},
    {"p": (-433, 350), "nome": "Strada San Benedetto", "dritto": True},
    {"p": (-434, 337), "nome": "", "dritto": True},
    # Corso Vittorio Emanuele, ANDATA verso ovest sul lato NORD (la parte pedonale davanti a Bari vecchia, tra le
    # case e la fila di aiuole degli alberi, che resta fuori dalle transenne)...
    {"p": (-446, 329), "nome": "", "dritto": True},
    {"p": (-500, 324.5), "nome": "Corso Vittorio Emanuele", "dritto": True},
    {"p": (-540, 319), "nome": "", "dritto": True},
    {"p": (-564, 316), "nome": "", "dritto": True},
    # ...giro dell'isolato verso Bari vecchia: su per Via Petrone, Strada dell'Intendenza, giù per Vico Prefettura
    {"p": (-576, 320), "nome": "", "dritto": True},
    {"p": (-579.5, 330), "nome": "Via Benedetto Petrone", "dritto": True},
    {"p": (-579.5, 339), "nome": "", "dritto": True, "liscio": 0.3},
    # in cima a Via Petrone si entra nell'Intendenza da una strettoia di 5 m tra due case (una macchina alla volta)
    {"p": (-582, 345.3), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-590, 345), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-602, 344.2), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-623, 343), "nome": "Strada Palazzo dell'Intendenza", "dritto": True},
    {"p": (-660, 344.8), "nome": "", "dritto": True},
    {"p": (-680, 346.3), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-687, 345.5), "nome": "", "dritto": True, "liscio": 0.3},
    # Vico Prefettura: vicolo di 5-6 m
    {"p": (-689, 340), "nome": "", "dritto": True, "liscio": 0.3},
    {"p": (-689.3, 330), "nome": "Vico Prefettura", "dritto": True, "liscio": 0.3},
    {"p": (-690, 321), "nome": "", "dritto": True},
    {"p": (-694, 313), "nome": "", "dritto": True},
    # Piazza della Libertà e inversione a U in fondo al Corso...
    {"p": (-713, 309), "nome": "Piazza della Libertà", "dritto": True},
    {"p": (-735, 307), "nome": "", "dritto": True},
    {"p": (-735, 295), "nome": "", "dritto": True},
    # ...RITORNO verso est sul lato SUD del Corso (lo spartitraffico lo divide dall'andata), fino a Via Sparano
    {"p": (-718, 282), "nome": "", "dritto": True},
    {"p": (-683, 284), "nome": "", "dritto": True},
    {"p": (-632, 288), "nome": "", "dritto": True},
    {"p": (-577, 291), "nome": "", "dritto": True},
    # giù per Via Sparano (pedonale) fino a Via Calefati, poi a est verso Corso Cavour
    {"p": (-574, 265), "nome": "Via Sparano", "dritto": True},
    {"p": (-570, 220), "nome": "", "dritto": True},
    {"p": (-566, 160), "nome": "", "dritto": True},
    {"p": (-563, 110), "nome": "", "dritto": True},
    {"p": (-560, 73), "nome": "", "dritto": True},
    # Via Calefati NON è dritta verso est: sale piano verso nord (da y 70 a y 88), un punto per ogni isolato.
    # (Con un solo punto la pista tagliava dentro il palazzo all'angolo con Corso Cavour.)
    {"p": (-500, 74.5), "nome": "Via Calefati", "dritto": True},
    {"p": (-474, 76.6), "nome": "", "dritto": True},
    {"p": (-423, 80.7), "nome": "", "dritto": True},
    {"p": (-400, 82.4), "nome": "", "dritto": True},
    {"p": (-346, 86.4), "nome": "", "dritto": True},
    # passato l'angolo del palazzo si piega a destra: a sud della fontana, in mezzo a Corso Cavour
    {"p": (-334, 80), "nome": "Corso Cavour", "dritto": True},
    {"p": (-322, 75), "nome": "", "dritto": True, "larga": (3.8, 8.5)},     # a sinistra c'è la vasca, con gli spigoli
    {"p": (-306, 70), "nome": "Teatro Petruzzelli", "dritto": True},
    {"p": (-297, -27), "nome": "Via Cognetti"},
    {"p": (65, 4), "nome": "Largo Adua"},
]


# ------------------------------------------------------------------ quote del suolo (dalla mappa grande)
QUOTE = QUI / "tools" / "quote_suolo_pista.npz"     # cache (si rifà da sola se la mappa grande è più nuova)
QUOTE_VERSIONE = 2          # cambiala se cambia come si calcolano le quote (2: niente fioriere, le toglie ritaglia_mappa)
SUOLO = ("terreno", "strada", "ciclabile", "marciapiede", "piazza", "verde", "parcheggio", "cordolo", "strisce",
         "banchina", "molo")


class Quote:
    """Quota del suolo (metri) ogni metro, letta dai triangoli di strade, piazze e terreno della mappa grande.
    -999 = niente suolo (mare, fuori mappa)."""

    def __init__(self, box):
        import numpy as np
        from ritaglia_mappa import SORGENTE, USCITA as RITAGLIO
        self.np = np
        if QUOTE.exists() and (not SORGENTE.exists() or QUOTE.stat().st_mtime > SORGENTE.stat().st_mtime):
            z = np.load(QUOTE)
            if [int(v) for v in z["box"]] == list(box) and ("versione" in z.files and int(z["versione"]) == QUOTE_VERSIONE):
                self.a, self.x0, self.y0 = z["alto"], box[0], box[2]
                return
        # senza la mappa grande (non sta su GitHub) va bene quella della pista: il suolo è lo stesso
        mappa = SORGENTE if SORGENTE.exists() else RITAGLIO
        if not mappa.exists():
            raise SystemExit("mancano la mappa grande %s e quella della pista (per le quote del suolo)" % SORGENTE)
        self.a, self.x0, self.y0 = self._calcola(box, mappa), box[0], box[2]
        np.savez_compressed(QUOTE, alto=self.a, box=np.array(box), versione=QUOTE_VERSIONE)

    @staticmethod
    def _calcola(box, mappa):
        import numpy as np
        import ritaglia_mappa as R
        x0, x1, y0, y1 = box
        w, h = x1 - x0, y1 - y0
        alto = np.full((h, w), -999.0, dtype=np.float32)
        j, b = R.leggi_glb(mappa)

        def visita(i, padre):
            n = j["nodes"][i]
            m = padre @ R.matrice(n)
            if "mesh" in n and n.get("name", "").startswith(SUOLO) and not n.get("name", "").startswith(R.SGOMBRA):
                for prim in j["meshes"][n["mesh"]]["primitives"]:
                    if "indices" not in prim or prim.get("mode", 4) != 4:
                        continue
                    pos = R.leggi_accessor(j, b, prim["attributes"]["POSITION"]).astype(np.float64)
                    tri = R.leggi_accessor(j, b, prim["indices"]).astype(np.int64).reshape(-1, 3)
                    wv = pos @ m[:3, :3].T + m[:3, 3]
                    t = np.stack([wv[:, 0], -wv[:, 2], wv[:, 1]], 1)[tri]       # x, y nord, quota
                    e = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
                    ok = ((np.abs(e[:, 2]) / (np.linalg.norm(e, axis=1) + 1e-9) > 0.5)
                          & (t[:, :, 0].max(1) > x0) & (t[:, :, 0].min(1) < x1)
                          & (t[:, :, 1].max(1) > y0) & (t[:, :, 1].min(1) < y1))
                    t = t[ok]
                    if len(t) == 0:
                        continue
                    lato = np.max(np.linalg.norm(t[:, [1, 2, 0], :2] - t[:, :, :2], axis=2), 1)
                    k = np.clip(np.ceil(lato / 0.7).astype(int), 1, 200)
                    for kk in np.unique(k):
                        s = t[k == kk]
                        u, v = np.meshgrid(np.arange(kk + 1), np.arange(kk + 1))
                        u, v = u.ravel() / kk, v.ravel() / kk
                        dent = u + v <= 1
                        u, v = u[dent], v[dent]
                        pts = (s[:, None, 0, :] * (1 - u - v)[None, :, None] + s[:, None, 1, :] * u[None, :, None]
                               + s[:, None, 2, :] * v[None, :, None]).reshape(-1, 3)
                        gx = (pts[:, 0] - x0).astype(int)
                        gy = (pts[:, 1] - y0).astype(int)
                        d = (gx >= 0) & (gx < w) & (gy >= 0) & (gy < h)
                        np.maximum.at(alto, (gy[d], gx[d]), pts[d, 2].astype(np.float32))
            for f in n.get("children", []):
                visita(f, m)

        for r in j["scenes"][j.get("scene", 0)]["nodes"]:
            visita(r, np.eye(4))
        return alto

    def q(self, p):
        """Quota nel punto (la più alta della cella), None se non c'è suolo."""
        gx, gy = int(p[0] - self.x0), int(p[1] - self.y0)
        if gy < 0 or gx < 0 or gy >= self.a.shape[0] or gx >= self.a.shape[1]:
            return None
        v = float(self.a[gy, gx])
        return None if v < -900 else v

    def centro(self, p):
        """Quota della strada nel punto: la mediana dei dintorni (2 m), per non prendere un cordolo o un buco."""
        vals = [self.q((p[0] + dx, p[1] + dy)) for dx in (-1.5, 0, 1.5) for dy in (-1.5, 0, 1.5)]
        vals = sorted(v for v in vals if v is not None)
        return vals[len(vals) // 2] if vals else None


# ------------------------------------------------------------------ distanza dai palazzi
class Palazzi:
    """Distanza dal palazzo più vicino (metri), con una griglia di 10 m per andare veloce."""

    def __init__(self, poligoni, cella=10.0):
        self.c = cella
        self.g = {}
        self.poli = poligoni
        for pi, p in enumerate(poligoni):
            for i in range(len(p)):
                a, b = p[i], p[(i + 1) % len(p)]
                for gx in range(math.floor(min(a[0], b[0]) / cella), math.floor(max(a[0], b[0]) / cella) + 1):
                    for gy in range(math.floor(min(a[1], b[1]) / cella), math.floor(max(a[1], b[1]) / cella) + 1):
                        self.g.setdefault((gx, gy), []).append((a, b, pi))

    def distanza(self, p, massimo=20.0):
        best = massimo
        vicini = set()
        r = math.ceil(massimo / self.c)
        gx, gy = math.floor(p[0] / self.c), math.floor(p[1] / self.c)
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                for a, b, pi in self.g.get((gx + dx, gy + dy), ()):
                    vicini.add(pi)
                    ex, ey = b[0] - a[0], b[1] - a[1]
                    l2 = ex * ex + ey * ey or 1e-9
                    t = max(0.0, min(1.0, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ey) / l2))
                    best = min(best, math.hypot(p[0] - a[0] - ex * t, p[1] - a[1] - ey * t))
        for pi in vicini:
            if dentro(p, self.poli[pi]):
                return 0.0
        return best

    def muro_vicino(self, p, d, fino):
        """C'è un palazzo nella direzione d entro `fino` metri?"""
        s = 0.0
        while s <= fino:
            if self.distanza((p[0] + d[0] * s, p[1] + d[1] * s), 1.0) < 0.3:
                return True
            s += 0.25
        return False

    def muro(self, p, d, massimo):
        """Distanza precisa (10 cm) da p alla facciata del primo palazzo nella direzione d (massimo se non c'è)."""
        s = 0.0
        while s < massimo:
            if self.distanza((p[0] + d[0] * s, p[1] + d[1] * s), 0.6) < 0.05:
                return s
            s += 0.1
        return massimo

    def raggio(self, p, d, massimo, quote=None, h0=None, margine=MARGINE_PALAZZI):
        """Quanto si può andare da p nella direzione d (versore) prima di arrivare a MARGINE dai palazzi, al mare
        o a un dislivello più alto di SALTO (con le quote del suolo)."""
        s = 0.0
        while s < massimo:
            q = (p[0] + d[0] * (s + 0.5), p[1] + d[1] * (s + 0.5))
            if self.distanza(q, 3.0) < margine:
                return s
            if quote is not None and h0 is not None:
                h = quote.q((p[0] + d[0] * (s + 1.0), p[1] + d[1] * (s + 1.0)))
                if h is None or abs(h - h0) > SALTO:
                    return s
            s += 0.5
        return massimo


def dentro(p, poli):
    x, y = p
    c = False
    for i in range(len(poli)):
        a, b = poli[i], poli[(i + 1) % len(poli)]
        if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
            c = not c
    return c


# ------------------------------------------------------------------ strade (grafo)
def grafo(linee, vicoli=False):
    """Strade di OSM (larghe almeno 6,5 m); con vicoli=True anche le vie pedonali con nome (Bari vecchia)."""
    chiave = lambda p: (round(p[0], 1), round(p[1], 1))
    g = {}
    larg = {}
    for l in linee:
        strada = l["tipo"] == "strada" and l.get("larg", 7) >= 6.5
        vicolo = vicoli and l["tipo"] == "marciapiede" and l.get("nome") and l.get("larg", 0) >= 6
        if not (strada or vicolo):
            continue
        for a, b in zip(l["p"], l["p"][1:]):
            u, v = chiave(a), chiave(b)
            lung = math.dist(a, b)
            for x, y in ((u, v), (v, u)):
                g.setdefault(x, []).append((y, lung))
            larg[(u, v)] = larg[(v, u)] = float(l.get("larg", 7))
    return g, larg


def piu_vicino(g, p):
    return min(g, key=lambda k: math.dist(k, p))


def cammino(g, a, b):
    dist = {a: 0.0}
    prima = {}
    coda = [(0.0, a)]
    while coda:
        d, u = heapq.heappop(coda)
        if u == b:
            break
        if d > dist.get(u, 1e18):
            continue
        for v, l in g[u]:
            nd = d + l
            if nd < dist.get(v, 1e18):
                dist[v] = nd
                prima[v] = u
                heapq.heappush(coda, (nd, v))
    if b not in prima and a != b:
        raise SystemExit("nessuna strada tra %s e %s" % (a, b))
    out = [b]
    while out[-1] != a:
        out.append(prima[out[-1]])
    return out[::-1]


# ------------------------------------------------------------------ linea della pista
def ricampiona(punti, passo):
    """Punti ogni `passo` metri lungo la linea chiusa."""
    out = []
    resto = 0.0
    n = len(punti)
    for i in range(n):
        a, b = punti[i], punti[(i + 1) % n]
        lung = math.dist(a, b)
        s = resto
        while s < lung:
            t = s / lung
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            s += passo
        resto = s - lung
    return out


def arrotonda(punti, volte, quanto=None):
    """Media mobile ripetuta (linea chiusa): toglie gli spigoli degli incroci. quanto[i] (0..1) = quanto si può
    spostare il punto i (vicino ai palazzi poco, se no la curva arrotondata entra nei muri)."""
    p = list(punti)
    n = len(p)
    k = quanto or [1.0] * n
    for _ in range(volte):
        p = [(p[i][0] + k[i] * ((p[i - 1][0] + p[(i + 1) % n][0]) / 2 - p[i][0]) / 2,
              p[i][1] + k[i] * ((p[i - 1][1] + p[(i + 1) % n][1]) / 2 - p[i][1]) / 2) for i in range(n)]
    return p


def tangente(p, i):
    n = len(p)
    a, b = p[i - 2], p[(i + 2) % n]
    d = (b[0] - a[0], b[1] - a[1])
    l = math.hypot(*d) or 1.0
    return d[0] / l, d[1] / l


def innesta(nuovi, vecchi, box):
    """--tratto: la pista vecchia con dentro il pezzo nuovo che sta nel rettangolo box (x0, x1, y0, y1).
    Restituisce (punti, primo e ultimo indice del pezzo nuovo, di quanto scorrono gli indici dopo)."""
    dentro_box = lambda q: box[0] <= q[0] <= box[1] and box[2] <= q[1] <= box[3]
    iv = [i for i, q in enumerate(vecchi) if dentro_box(q)]
    ip = [i for i, q in enumerate(nuovi) if dentro_box(q)]
    for ii in (iv, ip):
        if not ii or ii[-1] - ii[0] != len(ii) - 1 or ii[0] < 2 or ii[-1] > len(vecchi) - 3:
            raise SystemExit("--tratto: nel rettangolo ci deve essere UN pezzo solo di pista, e non la partenza")
    a, b = vecchi[iv[0] - 1], vecchi[iv[-1] + 1]                  # punti fermi prima e dopo
    pezzo = [q for q in nuovi[ip[0]:ip[-1] + 1] if math.dist(q, a) > PASSO and math.dist(q, b) > PASSO]
    for fermo in (a, b):
        # la pista nuova passa per il punto fermo? (distanza dal segmento tra i due punti nuovi più vicini)
        k = min(range(len(nuovi)), key=lambda i: math.dist(nuovi[i], fermo))
        t = tangente(nuovi, k)
        scarto = abs(t[0] * (fermo[1] - nuovi[k][1]) - t[1] * (fermo[0] - nuovi[k][0]))
        if scarto > 0.3:
            raise SystemExit("--tratto: a (%.0f, %.0f) la pista nuova è a %.1f m dalla vecchia: rettangolo più grande"
                             % (*fermo, scarto))
    linea = [a] + pezzo + [b]
    lung = sum(math.dist(u, v) for u, v in zip(linea, linea[1:]))
    m = round(lung / PASSO)                                        # passi interi tra i due punti fermi
    fuori, s, j = [], 0.0, 0
    for k in range(1, m):
        voglio = lung * k / m
        while s + math.dist(linea[j], linea[j + 1]) < voglio:
            s += math.dist(linea[j], linea[j + 1])
            j += 1
        u = (voglio - s) / math.dist(linea[j], linea[j + 1])
        fuori.append((linea[j][0] + (linea[j + 1][0] - linea[j][0]) * u, linea[j][1] + (linea[j + 1][1] - linea[j][1]) * u))
    tutti = [tuple(q) for q in vecchi[:iv[0]]] + fuori + [tuple(q) for q in vecchi[iv[-1] + 1:]]
    return tutti, iv[0], iv[0] + len(fuori) - 1, len(fuori) - len(iv)


def main() -> None:
    tratto = next((tuple(float(v) for v in a.split("=", 1)[1].split(",")) for a in sys.argv if a.startswith("--tratto=")), None)
    prima = json.loads(USCITA.read_text(encoding="utf-8")) if tratto else None
    d = json.loads(DATI.read_text(encoding="utf-8"))
    # palazzi + monumenti (colonne, statue: un ottagono di raggio MONUMENTO, restano fuori dalla pista)
    ostacoli = [g["p"] for g in d["poligoni"] if g["tipo"] == "edificio" and len(g["p"]) >= 3]
    for pt in d.get("punti", []):
        if pt.get("tipo") == "monumento":
            x, y = pt["p"]
            ostacoli.append([(x + MONUMENTO * math.cos(k * math.pi / 4), y + MONUMENTO * math.sin(k * math.pi / 4))
                             for k in range(8)])
    for x, y, r in OSTACOLI_EXTRA:
        ostacoli.append([(x + r * math.cos(k * math.pi / 6), y + r * math.sin(k * math.pi / 6)) for k in range(12)])
    palazzi = Palazzi(ostacoli)
    g, larghezze = grafo(d["linee"])
    gv, larghezze_v = grafo(d["linee"], vicoli=True)

    # 1. le strade da un passaggio al successivo
    grezzo = []          # (punto, mezza larghezza della strada di OSM)
    lisci = []           # quanto si arrotonda (dal passaggio "liscio", 1 = normale)
    larghe = []          # mezza larghezza voluta (sinistra, destra) dal passaggio "larga" (None = dalla strada)
    for i, pa in enumerate(PASSAGGI):
        pb = PASSAGGI[(i + 1) % len(PASSAGGI)]
        lg = pa.get("larga")
        if lg is not None and not isinstance(lg, (tuple, list)):
            lg = (lg, lg)
        if pb.get("dritto"):
            grezzo.append((pa["p"], 7.0))
            lisci.append((pa["p"], float(pa.get("liscio", 1.0))))
            larghe.append((pa["p"], lg))
            continue
        gg, ll = (gv, larghezze_v) if pa.get("vicoli") else (g, larghezze)
        a, b = piu_vicino(gg, pa["p"]), piu_vicino(gg, pb["p"])
        nodi = cammino(gg, a, b)
        for k, u in enumerate(nodi[:-1]):
            grezzo.append((u, ll.get((u, nodi[k + 1]), 7.0) / 2.0))
            lisci.append((u, float(pa.get("liscio", 1.0))))
            larghe.append((u, lg))

    # niente punti doppi (la fine di un tratto = l'inizio del successivo)
    pulito = []
    for p, w in grezzo:
        if not pulito or math.dist(pulito[-1][0], p) > 0.5:
            pulito.append((p, w))
    linea = [p for p, _ in pulito]

    # 2. punti ogni PASSO metri, curve arrotondate
    fitti = ricampiona(linea, PASSO)
    def liscio(p):
        return min(lisci, key=lambda e: math.dist(p, e[0]))[1]

    quanto = [max(0.12, min(1.0, (palazzi.distanza(q, 10.0) - 2.0) / 5.0)) * liscio(q) for q in fitti]
    tondi = arrotonda(fitti, RAGGIO_CURVE * 4, quanto)
    # la linea arrotondata si accorcia un po': si ricampiona ancora per avere PASSO costante
    tondi = ricampiona(tondi, PASSO)
    # nei vicoli la linea sta in mezzo tra i due muri (OSM e l'arrotondamento la spostano di qualche metro)
    for _ in range(3):
        sposta = []
        for i, p in enumerate(tondi):
            t = tangente(tondi, i)
            dl = palazzi.raggio(p, (-t[1], t[0]), VICOLO, margine=0.05)
            dr = palazzi.raggio(p, (t[1], -t[0]), VICOLO, margine=0.05)
            sposta.append((dl - dr) / 2.0 if dl + dr < VICOLO else 0.0)
        for _ in range(4):                     # spostamenti lisci (niente zig-zag)
            m = len(sposta)
            sposta = [(sposta[k - 1] + 2 * sposta[k] + sposta[(k + 1) % m]) / 4 for k in range(m)]
        nuovi = []
        for i, p in enumerate(tondi):
            t = tangente(tondi, i)
            nuovi.append((p[0] - t[1] * sposta[i], p[1] + t[0] * sposta[i]))
        tondi = ricampiona(nuovi, PASSO)
    # la linea del VIA: il punto più vicino a PARTENZA diventa il primo
    k0 = min(range(len(tondi)), key=lambda k: math.dist(tondi[k], PARTENZA))
    tondi = tondi[k0:] + tondi[:k0]
    if tratto:
        tondi, primo, ultimo, scorre = innesta(tondi, [q[:2] for q in prima["punti"]], tratto)
        # fermo[i] = indice di prima del punto i (None = pezzo rifatto, con un po' di pista prima e dopo)
        fermo = [i if i < primo - 6 else i - scorre if i > ultimo + 6 else None for i in range(len(tondi))]
    xs, ys = [q[0] for q in tondi], [q[1] for q in tondi]
    quote = Quote((int(min(xs)) - 40, int(max(xs)) + 40, int(min(ys)) - 40, int(max(ys)) + 40))

    # mezza strada OSM nel punto (la più vicina della linea grezza)
    def mezza_osm(p):
        best, w = 1e9, 3.5
        for q, ww in pulito:
            dd = math.dist(p, q)
            if dd < best:
                best, w = dd, ww
        return w

    # 3. larghezza a sinistra e a destra: strada + marciapiede, fermata dai palazzi, dal mare e dai dislivelli
    out = []
    quote_centro = []
    forzati = []          # punti dove la transenna finisce troppo vicina a un muro, al mare o a un dislivello
    facciate = []         # nei vicoli: distanza vera dalla facciata (sinistra, destra), None = non è un muro
    for i, p in enumerate(tondi):
        t = tangente(tondi, i)
        sx = (-t[1], t[0])        # sinistra guardando avanti
        dx = (t[1], -t[0])
        h0 = quote.centro(p)
        quote_centro.append(h0)
        facciate.append([None, None])
        voluta = max(LARGA_MIN, min(LARGA_MAX, mezza_osm(p) + MARCIAPIEDE))
        lg = min(larghe, key=lambda e: math.dist(p, e[0]))[1]     # piazze dove la pista si allarga apposta
        volute = lg if lg is not None else (voluta, voluta)
        lati = []
        muri = 0
        for (bit, d_), voluta in zip(((1, sx), (2, dx)), volute):
            r = palazzi.raggio(p, d_, voluta, quote, h0)
            if r >= STRETTA_MIN:
                lati.append(min(voluta, r))
                continue
            # troppo stretto per la transenna: se è un palazzo, fa da bordo il suo muro
            rm = palazzi.raggio(p, d_, voluta, quote, h0, margine=MURO_STACCO)
            if rm < STRETTA_MIN and palazzi.muro_vicino(p, d_, rm + MURO_STACCO + 0.6):
                muri |= bit
                fm = palazzi.muro(p, d_, voluta + 1.0)          # la facciata vera (raggio sbaglia di ~0,5 m)
                facciate[-1][bit - 1] = fm
                lati.append(max(MURO_MIN, fm - MURO_STACCO))
            else:
                lati.append(STRETTA_MIN)
                forzati.append((i, r, rm))
        # vicolo (muri da tutte e due le parti): almeno VICOLO_MEZZA per parte; muro da una parte sola: si
        # allarga solo se in tutto non c'è posto (dall'altra parte la transenna di solito lascia spazio)
        if muri == 3:
            lati = [max(VICOLO_MEZZA, v) for v in lati]
        elif muri:
            k = 0 if muri == 1 else 1
            lati[k] = max(lati[k], min(VICOLO_MEZZA, 2 * VICOLO_MEZZA - lati[1 - k]))
        out.append([p[0], p[1], lati[0], lati[1], muri])
    # curve strette: dal lato interno la transenna sta entro 0,75 x il raggio della curva
    n = len(out)
    for i, q in enumerate(out):
        ta, tb = tangente([r[:2] for r in out], (i - 3) % n), tangente([r[:2] for r in out], (i + 3) % n)
        ang = math.atan2(ta[0] * tb[1] - ta[1] * tb[0], ta[0] * tb[0] + ta[1] * tb[1])
        if abs(ang) < 1e-4:
            continue
        raggio = 6 * PASSO / abs(ang)
        k = 2 if ang > 0 else 3                       # a sinistra se la curva gira a sinistra
        q[k] = min(q[k], max(1.2, 0.75 * raggio))
    # un altro pezzo della pista accanto (stessa piazza, due sensi): ognuno tiene la sua metà
    n = len(out)
    celle = {}
    for j, q in enumerate(out):
        celle.setdefault((int(q[0] // 10), int(q[1] // 10)), []).append(j)
    for i, q in enumerate(out):
        t = tangente([r[:2] for r in out], i)
        for gx in range(int(q[0] // 10) - 3, int(q[0] // 10) + 4):
            for gy in range(int(q[1] // 10) - 3, int(q[1] // 10) + 4):
                for j in celle.get((gx, gy), ()):
                    if min(abs(i - j), n - abs(i - j)) < 30:
                        continue
                    vx, vy = out[j][0] - q[0], out[j][1] - q[1]
                    dd = math.hypot(vx, vy)
                    lat = -t[1] * vx + t[0] * vy         # + = a sinistra
                    if dd > 28.0 or abs(lat) < 0.5 * dd:
                        continue
                    lim = max(1.2, abs(lat) / 2.0 - 0.6)
                    k = 2 if lat > 0 else 3
                    if q[k] > lim:
                        q[k] = lim
                        q[4] &= ~(1 if k == 2 else 2)    # lì c'è una transenna, non un muro
    # larghezze senza scatti (le transenne non fanno zig-zag)
    for _ in range(12):
        n = len(out)
        out = [[q[0], q[1], min(q[2], (out[k - 1][2] + q[2] + out[(k + 1) % n][2]) / 3.0),
                min(q[3], (out[k - 1][3] + q[3] + out[(k + 1) % n][3]) / 3.0), q[4]] for k, q in enumerate(out)]
    # ...e senza spigoli: davanti a un ostacolo la transenna si stringe piano (imbuto), al massimo SVASATURA metri
    # per metro di pista. Non dove fa da bordo il muro di una casa (lì la collisione sta sulla facciata).
    n = len(out)
    for k, bit in ((2, 1), (3, 2)):
        for _ in range(2):                             # giro chiuso: due passate in avanti e indietro
            for i in range(n):
                if not out[i][4] & bit:
                    out[i][k] = min(out[i][k], out[i - 1][k] + SVASATURA * PASSO)
            for i in range(n - 1, -1, -1):
                if not out[i][4] & bit:
                    out[i][k] = min(out[i][k], out[(i + 1) % n][k] + SVASATURA * PASSO)

    if tratto:                                         # il resto della pista resta uguale a prima
        for i, k in enumerate(fermo):
            if k is not None:
                out[i] = list(prima["punti"][k])

    # 3b. VICOLI ALLARGATI: dove il muro (collisione) sta oltre la facciata vera, la casa va spostata indietro di
    # tanto (lo fa ritaglia_mappa.py): [indice, lato (1 = sinistra, 2 = destra), di quanto, facciata vera]
    allarga = []
    for i, q in enumerate(out):
        for bit, k in ((1, 2), (2, 3)):
            fm = facciate[i][bit - 1]
            if fm is not None and q[4] & bit and q[k] + MURO_STACCO - fm > 0.05:
                allarga.append([i, bit, round(q[k] + MURO_STACCO - fm, 2), round(fm, 2)])
    if tratto:
        nuovo_i = {k: i for i, k in enumerate(fermo) if k is not None}
        allarga = sorted([a for a in allarga if fermo[a[0]] is None]
                         + [[nuovo_i[a[0]]] + a[1:] for a in prima["allarga"] if a[0] in nuovo_i])

    # 3c. SALTI: dove la pista attraversa il bordo della rampa, larga quanto la pista (+ 0,8 m sotto le transenne)
    salti = []
    n = len(out)
    for sa in SALTI:
        (ax, ay), (bx, by) = sa["muro"]
        L = math.hypot(bx - ax, by - ay)
        mx, my = (bx - ax) / L, (by - ay) / L                       # lungo il muro
        lato = lambda q: mx * (q[1] - ay) - my * (q[0] - ax)        # + = a sinistra del muro
        lungo = lambda q: mx * (q[0] - ax) + my * (q[1] - ay)        # metri lungo il muro da (ax, ay)
        ib = next((i for i in range(n) if lato(out[i - 1]) * lato(out[i]) < 0
                   and abs(lato(out[i])) < 5 and -5 < lungo(out[i]) < L + 5), None)
        if ib is None:
            print("  ATTENZIONE: il salto '%s' non è sulla pista" % sa["nome"])
            continue
        verso = 1.0 if lato(out[ib - 3]) > 0 else -1.0             # da che parte si arriva
        ox, oy = -my * verso * sa["davanti"], mx * verso * sa["davanti"]
        bordo = lambda q: lato((q[0] - ox, q[1] - oy))
        il = next(i for i in range(ib - 8, ib + 1) if bordo(out[i - 1]) * bordo(out[i]) <= 0)
        t = tangente([r[:2] for r in out], il)
        estremi = []
        for k, segno in ((2, 1.0), (3, -1.0)):                      # transenna di sinistra, di destra
            w = out[il][k] + 0.8
            q0 = (out[il][0] - t[1] * w * segno, out[il][1] + t[0] * w * segno)
            # da q0 lungo la pista fino al bordo
            den = mx * t[1] - my * t[0]
            u = -bordo(q0) / den if abs(den) > 1e-6 else 0.0
            estremi.append((q0[0] + t[0] * u, q0[1] + t[1] * u))
        inizio = (out[il][0] - t[0] * sa["lunga"], out[il][1] - t[1] * sa["lunga"])
        base = quote.centro(inizio) or 0.0
        salti.append({"nome": sa["nome"], "a": [round(v, 2) for v in estremi[0]], "b": [round(v, 2) for v in estremi[1]],
                      "dir": [round(t[0], 4), round(t[1], 4)], "lunga": sa["lunga"], "base": round(base, 2),
                      "alta": sa["alta"], "i": il})
        print("  salto '%s': bordo al punto %d, rampa %.0f m alta %.1f m, larga %.1f m" % (
            sa["nome"], il, sa["lunga"], sa["alta"], math.dist(*estremi)))

    # 4. controllo: la pista non deve toccare se stessa (due pezzi lontani nel giro ma vicini sulla mappa)
    n = len(out)
    problemi = 0
    for i in range(0, n, 3):
        for j in range(i + 40, n - 40 + i if i < 40 else n, 3):
            ti, tj = tangente([r[:2] for r in out], i), tangente([r[:2] for r in out], j)
            vx, vy = out[j][0] - out[i][0], out[j][1] - out[i][1]
            wi = out[i][2] if -ti[1] * vx + ti[0] * vy > 0 else out[i][3]      # il lato che guarda l'altro pezzo
            wj = out[j][2] if tj[1] * vx - tj[0] * vy > 0 else out[j][3]
            if math.dist(out[i][:2], out[j][:2]) < wi + wj + 0.3:
                problemi += 1
                if problemi < 6:
                    print("  ATTENZIONE: pista che si tocca vicino a (%.0f, %.0f) e (%.0f, %.0f)" % (*out[i][:2], *out[j][:2]))

    # 5. tifosi: ogni ~110 m, dal lato dove dietro la transenna c'è più spazio (e non è mare)
    terra = d["terra"][0] if isinstance(d["terra"][0][0], list) else d["terra"]
    tifosi = []
    ultimo = -1e9
    for i in range(0, n, 5):
        if i * PASSO - ultimo < 110:
            continue
        t = tangente([q[:2] for q in out], i)
        for lato, w in ((1, out[i][2]), (-1, out[i][3])):
            nrm = (-t[1] * lato, t[0] * lato)
            q = (out[i][0] + nrm[0] * (w + 2.2), out[i][1] + nrm[1] * (w + 2.2))
            hq = quote.q(q)
            if palazzi.distanza(q, 4.0) >= 2.0 and dentro(q, terra) and hq is not None and                     quote_centro[i] is not None and abs(hq - quote_centro[i]) < 1.5:
                tifosi.append([round(q[0], 2), round(q[1], 2), round(math.degrees(math.atan2(-nrm[0], -nrm[1])), 1), i])
                ultimo = i * PASSO
                break

    if tratto:                                         # tifosi e salti fermi dove la pista non è cambiata
        tifosi = sorted([f for f in tifosi if fermo[f[3]] is None]
                        + [f[:3] + [nuovo_i[f[3]]] for f in prima["tifosi"] if f[3] in nuovo_i], key=lambda f: f[3])
        salti = sorted([s for s in salti if fermo[s["i"]] is None]
                       + [{**s, "i": nuovo_i[s["i"]]} for s in prima["salti"] if s["i"] in nuovo_i], key=lambda s: s["i"])

    # 4b. suolo: buchi (niente strada sotto), salite troppo ripide, gradini
    buchi = [i for i in range(n) if quote_centro[i] is None]
    if buchi:
        print("  ATTENZIONE: %d punti senza suolo, il primo a (%.0f, %.0f)" % (len(buchi), *out[buchi[0]][:2]))
    pend = []
    for i in range(n):
        a, b = quote_centro[i - 3], quote_centro[(i + 3) % n]
        if a is not None and b is not None:
            pend.append((abs(b - a) / (6 * PASSO) * 100.0, i))
    pend.sort(reverse=True)
    for pp, i in pend[:3]:
        print("  pendenza %.0f%% a (%.0f, %.0f)" % (pp, *out[i][:2]))
    hq = [v for v in quote_centro if v is not None]
    stretti = sorted(range(n), key=lambda i: out[i][2] + out[i][3])[:1]
    print("  quote della pista: da %.1f a %.1f m; punto più stretto %.1f m a (%.0f, %.0f)" % (
        min(hq), max(hq), out[stretti[0]][2] + out[stretti[0]][3], *out[stretti[0]][:2]))
    problemi += len(buchi) + sum(1 for pp, _ in pend if pp > 14.0)
    if forzati:
        gruppi = []
        for i, r, rm in forzati:
            if gruppi and i - gruppi[-1][-1][0] <= 3:
                gruppi[-1].append((i, r, rm))
            else:
                gruppi.append([(i, r, rm)])
        for gr in gruppi:
            i = gr[len(gr) // 2][0]
            peggio = min(rm for _, r, rm in gr)
            print("  stretto: %d punti a (%.0f, %.0f), indice %d, solo %.1f m dal centro a un ostacolo" % (
                len(gr), *out[i][:2], i, peggio))
    nm = sum(1 for q in out if q[4])
    print("  muri delle case come bordo: %d punti (%.0f m)" % (nm, nm * PASSO))
    if allarga:
        peggio = max(allarga, key=lambda e: e[2])
        print("  vicoli allargati (case spostate indietro): %d lati, fino a %.1f m a (%.0f, %.0f)" % (
            len(allarga), peggio[2], *out[peggio[0]][:2]))
    vic = [q[2] + q[3] for q in out if q[4] == 3]
    if vic:
        print("  vicoli: da muro a muro almeno %.1f m" % min(vic))

    lunghezza = n * PASSO
    USCITA.parent.mkdir(parents=True, exist_ok=True)
    USCITA.write_text(json.dumps({
        "_note": "Fatto da tools/pista_percorso.py: non modificare a mano. punti = [x est, y nord, mezza larghezza a "
                 "sinistra, mezza larghezza a destra, muri (1 = a sinistra fa da bordo il muro di una casa, 2 = a destra)] ogni 'passo' metri, in ordine di gara; il primo e' la partenza. "
                 "tifosi = [x, y, direzione verso cui guardano (gradi, 0 = nord, orario), indice del punto]. "
                 "allarga = [indice, lato (1 = sinistra, 2 = destra), metri, facciata vera]: nei vicoli la casa va "
                 "spostata indietro di tanto (ritaglia_mappa.py). salti = rampe (pista.gd): a, b = bordo (sinistra, "
                 "destra), dir = verso di gara, lunga, base = quota dove comincia, alta. ostacoli = [x, y, raggio]: "
                 "fontane, solide nel gioco.",
        "passo": PASSO,
        "lunghezza": round(lunghezza, 1),
        "punti": [[round(v, 2) for v in q[:4]] + [q[4]] for q in out],
        "tifosi": tifosi,
        "allarga": allarga,
        "salti": salti,
        "ostacoli": [list(o) for o in OSTACOLI_EXTRA],
        "passaggi": [{"nome": pp["nome"], "p": list(pp["p"])} for pp in PASSAGGI],
    }, ensure_ascii=False), encoding="utf-8")
    print("pista: %.0f m, %d punti, larghezza %.1f-%.1f m, %d gruppi di tifosi, %d problemi -> %s" % (
        lunghezza, n, min(q[2] + q[3] for q in out), max(q[2] + q[3] for q in out), len(tifosi), problemi,
        USCITA.relative_to(QUI)))
    anteprima(d, out, tifosi, salti)


def anteprima(d, out, tifosi, salti=()) -> None:
    from PIL import Image, ImageDraw
    xs = [q[0] for q in out]
    ys = [q[1] for q in out]
    x0, x1, y0, y1 = min(xs) - 60, max(xs) + 60, min(ys) - 60, max(ys) + 60
    s = 1.6
    w, h = int((x1 - x0) * s), int((y1 - y0) * s)
    im = Image.new("RGB", (w, h), (35, 70, 120))
    dr = ImageDraw.Draw(im)
    f = lambda p: ((p[0] - x0) * s, (y1 - p[1]) * s)
    terra = d["terra"][0] if isinstance(d["terra"][0][0], list) else d["terra"]
    dr.polygon([f(p) for p in terra], fill=(90, 90, 85))
    for l in d["linee"]:
        if l["tipo"] == "strada":
            dr.line([f(p) for p in l["p"]], fill=(130, 130, 130), width=max(1, int(l.get("larg", 5) * s)))
    for g in d["poligoni"]:
        if g["tipo"] == "edificio":
            dr.polygon([f(p) for p in g["p"]], fill=(190, 175, 150))
    n = len(out)
    sinistra, destra = [], []
    for i in range(n):
        t = tangente([q[:2] for q in out], i)
        sinistra.append(f((out[i][0] - t[1] * out[i][2], out[i][1] + t[0] * out[i][2])))
        destra.append(f((out[i][0] + t[1] * out[i][3], out[i][1] - t[0] * out[i][3])))
    for i in range(n):
        dr.polygon([sinistra[i], sinistra[(i + 1) % n], destra[(i + 1) % n], destra[i]], fill=(60, 60, 65))
    dr.line(sinistra + [sinistra[0]], fill=(230, 40, 40), width=2)
    dr.line(destra + [destra[0]], fill=(240, 240, 240), width=2)
    dr.line([f(q) for q in out] + [f(out[0])], fill=(255, 220, 0), width=1)
    for sa in salti:
        a, b, t, L = sa["a"], sa["b"], sa["dir"], sa["lunga"]
        dr.polygon([f(a), f(b), f((b[0] - t[0] * L, b[1] - t[1] * L)), f((a[0] - t[0] * L, a[1] - t[1] * L))],
                   fill=(255, 150, 0))
    for tf in tifosi:
        c = f(tf)
        dr.ellipse([c[0] - 4, c[1] - 4, c[0] + 4, c[1] + 4], fill=(0, 220, 255))
    c = f(out[0])
    dr.rectangle([c[0] - 6, c[1] - 6, c[0] + 6, c[1] + 6], fill=(0, 255, 0))
    for k in range(0, n, 100):          # ogni 200 m una freccia di direzione
        a, b = f(out[k]), f(out[(k + 3) % n])
        dr.line([a, b], fill=(0, 255, 0), width=4)
    for pp in PASSAGGI:
        dr.text(f(pp["p"]), pp["nome"], fill=(255, 255, 255))
    im.save(ANTEPRIMA)
    print("anteprima:", ANTEPRIMA.relative_to(QUI))


if __name__ == "__main__":
    main()
