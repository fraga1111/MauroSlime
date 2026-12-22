"""MAPPA DELLA PISTA: ritaglia la mappa grande di Bari (Mauro of Duty, largo_adua.glb, 160 MB) lungo la pista.

- tiene solo i pezzi di città entro VISTA metri dalla pista (la mappa è a quadretti da 80 m);
- ALLARGA I VICOLI: dove pista_percorso.py ha messo il muro della pista oltre la facciata vera ("allarga" in
  percorso.json), le case si spostano un po' indietro (facciate, finestre, balconi, cornici...: tutto tranne il suolo);
- SVUOTA LA CARREGGIATA: auto parcheggiate, motorini, cassonetti, pali, alberi, panchine, dehors, fioriere... che stanno
  DENTRO le transenne vengono tolti (ogni oggetto è un pezzo staccato della mesh: se il suo centro è in pista, via).
  Strade, piazze, marciapiedi e palazzi (TIENI) non si toccano mai.

Legge  gioco/pista/percorso.json (lo fa tools/pista_percorso.py)
Scrive gioco/mappa/bari_pista.glb

Uso (nella cartella "mauro cars"):  python tools/ritaglia_mappa.py
Rilancialo dopo ogni modifica della pista o della mappa grande.

SENZA LA MAPPA GRANDE (non sta su GitHub) lavora sulla mappa della pista che c'è già: rimette al loro posto le case
spostate per la pista di prima dove la pista è cambiata, sgombra la carreggiata nuova e sposta le case dei vicoli nuovi.
Va bene per correggere la pista di poco: la città a più di VISTA metri dalla pista vecchia non c'è, e gli oggetti già
tolti (pali, panchine) non tornano. La pista con cui è stata fatta la mappa sta scritta nel .glb ("fatta_con"); per
una mappa più vecchia:  python tools/ritaglia_mappa.py --fatta_con=percorso_di_prima.json
"""
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

QUI = Path(__file__).resolve().parent.parent
SORGENTE = QUI.parent / "StanzaFPS" / "mappe" / "largo_adua" / "largo_adua.glb"
PISTA = QUI / "gioco" / "pista" / "percorso.json"
USCITA = QUI / "gioco" / "mappa" / "bari_pista.glb"

VISTA = 130.0          # metri di città tenuti intorno alla pista
MARGINE = 0.6          # un oggetto conta "in pista" anche se sta fino a tanto fuori dalle transenne
## Pezzi che non si toccano mai (il nome dell'oggetto comincia così): terra, strade e palazzi.
TIENI = ("terreno", "strada", "ciclabile", "marciapiede", "piazza", "verde", "parcheggio", "cordolo", "strisce",
         "facciata", "tetto", "cornice", "finestra", "persiana", "tapparella", "infisso", "portone", "serranda",
         "grondaia", "clima", "zoccolo", "cisterna", "q_", "insegna", "cassone", "tenda", "mattoni_fondo",
         "muro_invisibile", "scogli", "mare", "acqua", "vetro_chiesa", "banchina", "molo",
         "pietra_fontana", "cotto_fontana", "bronzo")          # le fontane sono solide: la pista ci gira intorno
## ...tranne questi: sono "verde" ma stanno IN MEZZO alla strada (le fioriere alte 1,2 m di Via Sparano), quindi
## dentro le transenne si tolgono come le panchine (e pista_percorso.py non le conta come suolo); e il parapetto
## della Muraglia dove la pista la salta (rampa al Ferrarese: le macchine ci passavano attraverso).
SGOMBRA = ("verde_fioriera", "cornice_mura", "cassonetto_giallo", "cassonetto_verde", "cassonetto_grigio")
GRANDE = 600.0         # pezzi più grandi di così (mare, terreno lontano) si tengono comunque
## VICOLI ALLARGATI: la casa si sposta indietro di "quanto" fino alla facciata, poi sempre meno fino a CEDE metri
## dentro la casa (si stringe un po'). SIGMA = metri lungo la pista in cui lo spostamento di un punto si allarga ai
## vicini (niente scalini tra un punto e l'altro). Il suolo (strade, piazze, terreno) non si sposta mai.
CEDE = 5.0
SIGMA = 1.6
FERMI = ("terreno", "strada", "ciclabile", "marciapiede", "piazza", "verde", "parcheggio", "cordolo", "strisce",
         "banchina", "molo", "mare", "acqua", "scogli")


# ------------------------------------------------------------------ glb
def leggi_glb(p: Path):
    dati = p.read_bytes()
    n, _ = struct.unpack_from("<II", dati, 12)
    j = json.loads(dati[20:20 + n])
    pos = 20 + n
    m, _ = struct.unpack_from("<II", dati, pos)
    return j, dati[pos + 8:pos + 8 + m]


def scrivi_glb(p: Path, j: dict, binario: bytes) -> None:
    js = json.dumps(j, separators=(",", ":")).encode("utf-8")
    js += b" " * (-len(js) % 4)
    binario += b"\0" * (-len(binario) % 4)
    tot = 12 + 8 + len(js) + 8 + len(binario)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, tot))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(binario), 0x004E4942) + binario)


def matrice(nodo: dict) -> np.ndarray:
    if "matrix" in nodo:
        return np.array(nodo["matrix"], dtype=np.float64).reshape(4, 4).T
    tx, ty, tz = nodo.get("translation", [0, 0, 0])
    x, y, z, w = nodo.get("rotation", [0, 0, 0, 1])
    sx, sy, sz = nodo.get("scale", [1, 1, 1])
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    m = np.eye(4)
    m[:3, :3] = r * np.array([sx, sy, sz])
    m[:3, 3] = [tx, ty, tz]
    return m


TIPI = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
COMPONENTI = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def leggi_accessor(j, binario, i) -> np.ndarray:
    acc = j["accessors"][i]
    bv = j["bufferViews"][acc["bufferView"]]
    tipo = np.dtype(TIPI[acc["componentType"]])
    nc = COMPONENTI[acc["type"]]
    inizio = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    passo = bv.get("byteStride", tipo.itemsize * nc)
    n = acc["count"]
    if passo == tipo.itemsize * nc:
        a = np.frombuffer(binario, dtype=tipo, count=n * nc, offset=inizio)
    else:
        righe = np.frombuffer(binario, dtype=np.uint8, count=passo * (n - 1) + tipo.itemsize * nc, offset=inizio)
        a = np.lib.stride_tricks.as_strided(righe, shape=(n, tipo.itemsize * nc), strides=(passo, 1)).copy().view(tipo)
    return a.reshape(n, nc) if nc > 1 else a


# ------------------------------------------------------------------ pista
class Pista:
    """Dove sta la pista: una griglia di 1 m (vero = dentro le transenne + MARGINE)."""

    def __init__(self, dati: dict):
        p = np.array(dati["punti"], dtype=np.float64)
        self.p = p
        self.x0, self.y0 = p[:, 0].min() - VISTA - 10, p[:, 1].min() - VISTA - 10
        w = int(p[:, 0].max() + VISTA + 10 - self.x0) + 1
        h = int(p[:, 1].max() + VISTA + 10 - self.y0) + 1
        self.dentro = np.zeros((h, w), dtype=bool)
        self.vicino = np.zeros((h, w), dtype=bool)
        n = len(p)
        for i in range(n):
            a, b = p[i - 2, :2], p[(i + 2) % n, :2]
            t = (b - a) / (np.linalg.norm(b - a) or 1.0)
            nrm = np.array([-t[1], t[0]])
            for s in np.arange(-p[i, 3] - MARGINE, p[i, 2] + MARGINE + 0.01, 0.5):
                for k in (0.0, 0.5, 1.0, 1.5):
                    q = p[i, :2] + nrm * s + t * k
                    self.dentro[int(q[1] - self.y0), int(q[0] - self.x0)] = True
        # vicino = entro VISTA (dilatazione a passi di 10 m con i punti della pista)
        for q in p[::5, :2]:
            gx, gy = int(q[0] - self.x0), int(q[1] - self.y0)
            r = int(VISTA)
            yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
            disco = xx * xx + yy * yy <= r * r
            self.vicino[gy - r:gy + r + 1, gx - r:gx + r + 1] |= disco

    def _cella(self, x, ynord):
        gx = np.clip((x - self.x0).astype(int), 0, self.dentro.shape[1] - 1)
        gy = np.clip((ynord - self.y0).astype(int), 0, self.dentro.shape[0] - 1)
        fuori = (x < self.x0) | (ynord < self.y0) | (x - self.x0 >= self.dentro.shape[1]) | (ynord - self.y0 >= self.dentro.shape[0])
        return gx, gy, fuori

    def in_pista(self, x, ynord):
        gx, gy, fuori = self._cella(x, ynord)
        return self.dentro[gy, gx] & ~fuori

    def scatola_vicina(self, lo, hi) -> bool:
        """La scatola (x, y nord) tocca la zona entro VISTA?"""
        x0 = max(int(lo[0] - self.x0), 0)
        x1 = min(int(hi[0] - self.x0) + 1, self.vicino.shape[1])
        y0 = max(int(lo[1] - self.y0), 0)
        y1 = min(int(hi[1] - self.y0) + 1, self.vicino.shape[0])
        if x0 >= x1 or y0 >= y1:
            return False
        return bool(self.vicino[y0:y1, x0:x1].any())

    def scatola_in_pista(self, lo, hi) -> bool:
        x0 = max(int(lo[0] - self.x0), 0)
        x1 = min(int(hi[0] - self.x0) + 1, self.dentro.shape[1])
        y0 = max(int(lo[1] - self.y0), 0)
        y1 = min(int(hi[1] - self.y0) + 1, self.dentro.shape[0])
        if x0 >= x1 or y0 >= y1:
            return False
        return bool(self.dentro[y0:y1, x0:x1].any())


class Allarga:
    """Spostamento delle case nei vicoli allargati ("allarga" di percorso.json): [indice, lato, metri, facciata]."""

    def __init__(self, dati: dict, al=None):
        p = np.array(dati["punti"], dtype=np.float64)
        al = dati.get("allarga", []) if al is None else al
        self.vuoto = not al
        if self.vuoto:
            return
        n = len(p)
        # i punti allargati e qualche vicino (lì lo spostamento torna a zero)
        usa = sorted({(i + k) % n for i, *_ in al for k in range(-4, 5)})
        k = {i: j for j, i in enumerate(usa)}
        t = p[[(i + 1) % n for i in usa], :2] - p[[(i - 1) % n for i in usa], :2]
        self.T = t / np.linalg.norm(t, axis=1, keepdims=True)
        self.N = np.stack([-self.T[:, 1], self.T[:, 0]], 1)            # verso sinistra
        self.P = p[usa, :2]
        self.D = np.zeros((len(usa), 2))                                 # metri (sinistra, destra)
        self.F = np.ones((len(usa), 2))                                  # facciata vera (sinistra, destra)
        for i, lato, quanto, fac in al:
            self.D[k[i], lato - 1] = quanto
            self.F[k[i], lato - 1] = fac
        self.lo = self.P.min(0) - CEDE - 10.0
        self.hi = self.P.max(0) + CEDE + 10.0

    def tocca(self, lo, hi) -> bool:
        return not self.vuoto and lo[0] < self.hi[0] and hi[0] > self.lo[0] and lo[1] < self.hi[1] and hi[1] > self.lo[1]

    def spostamento(self, xy: np.ndarray) -> np.ndarray:
        """Spostamento (metri, x est e y nord) dei punti xy (k x 2)."""
        out = np.zeros_like(xy)
        for a in range(0, len(xy), 20000):
            q = xy[a:a + 20000]
            v = q[:, None, :] - self.P[None, :, :]                          # k x m x 2
            s = (v * self.T[None]).sum(2)                                  # lungo la pista
            u = (v * self.N[None]).sum(2)                                  # di lato (+ = sinistra)
            lato = (u < 0).astype(int)
            D = np.take_along_axis(np.broadcast_to(self.D[None], (len(q),) + self.D.shape), lato[..., None], 2)[..., 0]
            F = np.take_along_axis(np.broadcast_to(self.F[None], (len(q),) + self.F.shape), lato[..., None], 2)[..., 0]
            f = np.clip(1.0 - (np.abs(u) - F) / CEDE, 0.0, 1.0)
            w = np.exp(-s * s / (2 * SIGMA * SIGMA))
            quanto = w * D * f                                             # k x m
            M = quanto.max(1)                                              # quanto si sposta (il più grande)
            verso = (quanto[..., None] * np.sign(u)[..., None] * self.N[None]).sum(1)
            lung = np.linalg.norm(verso, axis=1)
            ok = (M > 0.005) & (lung > 1e-9)
            out[a:a + 20000][ok] = verso[ok] / lung[ok, None] * M[ok, None]
        return out

    def ritorno(self, xy: np.ndarray) -> np.ndarray:
        """Il contrario di spostamento: xy sono punti GIÀ spostati, dà quanto muoverli per rimetterli al loro posto."""
        prima = xy.copy()
        for _ in range(60):
            nuovo = xy - self.spostamento(prima)
            fatto = np.abs(nuovo - prima).max(initial=0.0) < 1e-5
            prima = nuovo
            if fatto:
                break
        return prima - xy


def allarga_diversi(vecchio: dict, nuovo: dict):
    """Le voci di "allarga" da disfare (pista vecchia) e da fare (pista nuova): solo dove qualcosa è cambiato
    (e i vicini entro 12 m, che spostano le stesse case)."""
    def voci(d):
        return [(tuple(d["punti"][a[0]][:2]) + tuple(a[1:]), a) for a in d.get("allarga", [])]
    v, n = voci(vecchio), voci(nuovo)
    cv, cn = {k for k, _ in v}, {k for k, _ in n}
    cambiati = [k[:2] for k in cv ^ cn]
    vicino = lambda k: any(math.dist(k[:2], c) < 12.0 for c in cambiati)
    return [a for k, a in v if vicino(k)], [a for k, a in n if vicino(k)]


def pezzi_staccati(pos: np.ndarray, tri: np.ndarray) -> np.ndarray:
    """Per ogni vertice, il numero del pezzo staccato (vertici nello stesso punto = uniti)."""
    q = np.round(pos * 50.0).astype(np.int64)                 # 2 cm
    _, saldato = np.unique(q, axis=0, return_inverse=True)
    saldato = saldato.ravel()
    t = saldato[tri]
    lab = np.arange(saldato.max() + 1)
    while True:
        m = lab[t].min(axis=1)
        nuovo = lab.copy()
        for k in range(3):
            np.minimum.at(nuovo, t[:, k], m)
        nuovo = nuovo[nuovo]
        nuovo = nuovo[nuovo]
        if np.array_equal(nuovo, lab):
            break
        lab = nuovo
    return lab[saldato]


def main() -> None:
    dal_ritaglio = not SORGENTE.exists()        # senza la mappa grande si corregge quella della pista
    if dal_ritaglio and not USCITA.exists():
        sys.exit("mancano la mappa grande %s e quella della pista %s" % (SORGENTE, USCITA))
    dati_pista = json.loads(PISTA.read_text(encoding="utf-8"))
    pista = Pista(dati_pista)
    j, binario = leggi_glb(USCITA if dal_ritaglio else SORGENTE)
    disfa = None                            # case da rimettere al loro posto (solo dal ritaglio)
    if dal_ritaglio:
        fatta = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--fatta_con=")), None)
        vecchia = (json.loads(Path(fatta).read_text(encoding="utf-8")) if fatta
                   else j.get("asset", {}).get("extras", {}).get("fatta_con"))
        if not vecchia:
            sys.exit("non so con quale pista è stata fatta %s: --fatta_con=percorso_di_prima.json" % USCITA.name)
        da_disfare, da_fare = allarga_diversi(vecchia, dati_pista)
        disfa, allarga = Allarga(vecchia, da_disfare), Allarga(dati_pista, da_fare)
        print("manca la mappa grande: correggo %s (vicoli: %d lati da rimettere a posto, %d da allargare)" % (
            USCITA.name, len(da_disfare), len(da_fare)))
    else:
        allarga = Allarga(dati_pista)
    spostati = {}                           # accessor POSITION originale -> nuovo (case spostate nei vicoli)
    rimessi = {}                            # lo stesso per le case rimesse al loro posto (disfa)
    posizioni = {}                          # accessor nuovo -> i suoi punti
    n_spostati = 0
    nuovo_bin = bytearray(binario)          # si aggiungono in fondo i nuovi indici
    tolti_oggetti = 0
    tolti_tri = 0

    tenuti = []

    def punti_di(a: int) -> np.ndarray:
        return (posizioni[a] if a in posizioni else leggi_accessor(j, binario, a)).astype(np.float64)

    def sposta_case(n: dict, m: np.ndarray, quanto, spostati: dict) -> int:
        """Vicoli allargati: sposta i vertici del pezzo di quanto(xy) (nuovo accessor POSITION). Quanti ne ha spostati."""
        mesh = json.loads(json.dumps(j["meshes"][n["mesh"]]))
        inv = np.linalg.inv(m[:3, :3])
        mossi = 0
        for prim in mesh["primitives"]:
            a = prim["attributes"]["POSITION"]
            if a in spostati:
                prim["attributes"]["POSITION"] = spostati[a][0]
                mossi += spostati[a][1]
                continue
            pos = punti_di(a)
            mondo = pos @ m[:3, :3].T + m[:3, 3]
            d = quanto(np.stack([mondo[:, 0], -mondo[:, 2]], 1))
            via = np.abs(d).sum(1) > 0.0
            if not via.any():
                spostati[a] = (a, 0)
                continue
            dw = np.stack([d[:, 0], np.zeros(len(d)), -d[:, 1]], 1)            # (x est, y nord) -> glTF
            nuovo = (pos + dw @ inv.T).astype(np.float32)
            nuovo_bin.extend(b"\0" * (-len(nuovo_bin) % 4))
            j["bufferViews"].append({"buffer": 0, "byteOffset": len(nuovo_bin), "byteLength": nuovo.nbytes,
                                     "target": 34962})
            nuovo_bin.extend(nuovo.tobytes())
            j["accessors"].append({"bufferView": len(j["bufferViews"]) - 1, "componentType": 5126,
                                   "count": int(len(nuovo)), "type": "VEC3",
                                   "min": [float(v) for v in nuovo.min(0)], "max": [float(v) for v in nuovo.max(0)]})
            spostati[a] = (len(j["accessors"]) - 1, int(via.sum()))
            posizioni[len(j["accessors"]) - 1] = nuovo
            prim["attributes"]["POSITION"] = spostati[a][0]
            mossi += spostati[a][1]
        if mossi:
            j["meshes"].append(mesh)
            n["mesh"] = len(j["meshes"]) - 1
        return mossi

    def visita(i: int, padre: np.ndarray) -> None:
        nonlocal tolti_oggetti, tolti_tri, n_spostati
        n = j["nodes"][i]
        m = padre @ matrice(n)
        figli = n.get("children", [])
        if "mesh" in n:
            lo = np.full(3, np.inf)
            hi = np.full(3, -np.inf)
            for prim in j["meshes"][n["mesh"]]["primitives"]:
                acc = j["accessors"][prim["attributes"]["POSITION"]]
                for cx in (acc["min"][0], acc["max"][0]):
                    for cy in (acc["min"][1], acc["max"][1]):
                        for cz in (acc["min"][2], acc["max"][2]):
                            v = m @ np.array([cx, cy, cz, 1.0])
                            lo = np.minimum(lo, v[:3])
                            hi = np.maximum(hi, v[:3])
            # glTF: x est, y su, z sud  ->  (x, y nord) = (x, -z)
            lo2, hi2 = (lo[0], -hi[2]), (hi[0], -lo[2])
            grande = max(hi[0] - lo[0], hi[2] - lo[2]) > GRANDE
            if not grande and not dal_ritaglio and not pista.scatola_vicina(lo2, hi2) and not figli:
                return
            nome = n.get("name", "")
            if disfa and disfa.tocca(lo2, hi2) and not nome.startswith(FERMI):
                n_spostati += sposta_case(n, m, disfa.ritorno, rimessi)
            # (non si guarda "grande": auto, motorini e cestini di tutta la città stanno in un pezzo solo, e prima
            # restavano in mezzo alla pista le carrozzerie senza ruote)
            sgombra = nome.startswith(SGOMBRA) or not nome.startswith(TIENI)
            if sgombra and pista.scatola_in_pista(lo2, hi2):
                mesh = json.loads(json.dumps(j["meshes"][n["mesh"]]))
                cambiata = False
                for prim in mesh["primitives"]:
                    if "indices" not in prim or prim.get("mode", 4) != 4:
                        continue
                    pos = punti_di(prim["attributes"]["POSITION"])
                    tri = leggi_accessor(j, binario, prim["indices"]).astype(np.int64).reshape(-1, 3)
                    mondo = pos @ m[:3, :3].T + m[:3, 3]
                    lab = pezzi_staccati(pos, tri)
                    npz = lab.max() + 1
                    cnt = np.bincount(lab, minlength=npz).astype(np.float64)
                    cx = np.bincount(lab, mondo[:, 0], minlength=npz) / np.maximum(cnt, 1)
                    cy = np.bincount(lab, -mondo[:, 2], minlength=npz) / np.maximum(cnt, 1)
                    dentro_v = pista.in_pista(mondo[:, 0], -mondo[:, 2]).astype(np.float64)
                    quota = np.bincount(lab, dentro_v, minlength=npz) / np.maximum(cnt, 1)
                    via = pista.in_pista(cx, cy) | (quota > 0.5)
                    togli = via[lab[tri[:, 0]]]
                    if not togli.any():
                        continue
                    tolti_oggetti += int(np.unique(lab[tri[togli, 0]]).size)
                    tolti_tri += int(togli.sum())
                    resto = tri[~togli].astype(np.uint32).ravel()
                    if resto.size == 0:
                        resto = np.zeros(3, dtype=np.uint32)          # primitiva vuota: un triangolo nullo
                    nuovo_bin.extend(b"\0" * (-len(nuovo_bin) % 4))
                    j["bufferViews"].append({"buffer": 0, "byteOffset": len(nuovo_bin), "byteLength": resto.nbytes,
                                             "target": 34963})
                    nuovo_bin.extend(resto.tobytes())
                    j["accessors"].append({"bufferView": len(j["bufferViews"]) - 1, "componentType": 5125,
                                           "count": int(resto.size), "type": "SCALAR"})
                    prim["indices"] = len(j["accessors"]) - 1
                    cambiata = True
                if cambiata:
                    j["meshes"].append(mesh)
                    n["mesh"] = len(j["meshes"]) - 1
            if allarga.tocca(lo2, hi2) and not nome.startswith(FERMI):
                n_spostati += sposta_case(n, m, allarga.spostamento, spostati)
        tenuti.append(i)
        for f in figli:
            visita(f, m)

    radici = j["scenes"][j.get("scene", 0)]["nodes"]
    for r in radici:
        visita(r, np.eye(4))
    binario = bytes(nuovo_bin)
    tenuti_set = set(tenuti)

    # rinumera tutto quello che serve ai nodi tenuti (come mappa_ritaglia_zona.py di Mauro of Duty)
    nuovi = {k: [] for k in ("nodes", "meshes", "materials", "textures", "images", "samplers", "accessors", "bufferViews")}
    mappa = {k: {} for k in nuovi}

    def prendi(tipo: str, i: int) -> int:
        if i not in mappa[tipo]:
            mappa[tipo][i] = len(nuovi[tipo])
            nuovi[tipo].append(None)
            nuovi[tipo][mappa[tipo][i]] = rifai(tipo, json.loads(json.dumps(j[tipo][i])))
        return mappa[tipo][i]

    def rifai_texinfo(d: dict) -> None:
        for k, v in list(d.items()):
            if isinstance(v, dict):
                if "index" in v and k.lower().endswith("texture"):
                    v["index"] = prendi("textures", v["index"])
                rifai_texinfo(v)

    def rifai(tipo: str, o: dict) -> dict:
        if tipo == "meshes":
            for p in o["primitives"]:
                p["attributes"] = {k: prendi("accessors", v) for k, v in p["attributes"].items()}
                if "indices" in p:
                    p["indices"] = prendi("accessors", p["indices"])
                if "material" in p:
                    p["material"] = prendi("materials", p["material"])
                for t in p.get("targets", []):
                    for k in t:
                        t[k] = prendi("accessors", t[k])
        elif tipo == "materials":
            rifai_texinfo(o)
        elif tipo == "textures":
            if "sampler" in o:
                o["sampler"] = prendi("samplers", o["sampler"])
            if "source" in o:
                o["source"] = prendi("images", o["source"])
            for est in o.get("extensions", {}).values():
                if "source" in est:
                    est["source"] = prendi("images", est["source"])
        elif tipo == "images":
            if "bufferView" in o:
                o["bufferView"] = prendi("bufferViews", o["bufferView"])
        elif tipo == "accessors":
            if "bufferView" in o:
                o["bufferView"] = prendi("bufferViews", o["bufferView"])
        return o

    nodi_nuovi = {i: k for k, i in enumerate(tenuti)}
    for i in tenuti:
        n = json.loads(json.dumps(j["nodes"][i]))
        if "mesh" in n:
            n["mesh"] = prendi("meshes", n["mesh"])
        if "children" in n:
            n["children"] = [nodi_nuovi[c] for c in n["children"] if c in tenuti_set]
        nuovi["nodes"].append(n)

    out_bin = bytearray()
    for bv in nuovi["bufferViews"]:
        inizio = bv.get("byteOffset", 0)
        pezzo = binario[inizio:inizio + bv["byteLength"]]
        out_bin += b"\0" * (-len(out_bin) % 4)
        bv["byteOffset"] = len(out_bin)
        bv["buffer"] = 0
        out_bin += pezzo

    out = {k: v for k, v in j.items() if k not in nuovi and k not in ("scenes", "buffers")}
    for k, v in nuovi.items():
        if v:
            out[k] = v
    out["scenes"] = [{"name": "bari_pista", "nodes": [nodi_nuovi[r] for r in radici if r in tenuti_set]}]
    out["scene"] = 0
    out["buffers"] = [{"byteLength": len(out_bin)}]
    out.setdefault("asset", {})["extras"] = {
        "ritaglio": "pista di Mauro Cars da largo_adua.glb, %g m intorno" % VISTA,
        "fatta_con": {"punti": dati_pista["punti"], "allarga": dati_pista.get("allarga", [])}}
    scrivi_glb(USCITA, out, bytes(out_bin))
    print("mappa della pista: %d pezzi su %d, tolti dalla carreggiata %d oggetti (%d triangoli), vicoli allargati "
          "(%d vertici spostati) -> %s (%.1f MB)" % (
              sum(1 for n in nuovi["nodes"] if "mesh" in n), sum(1 for n in j["nodes"] if "mesh" in n),
              tolti_oggetti, tolti_tri, n_spostati, USCITA.relative_to(QUI), USCITA.stat().st_size / 1e6))


if __name__ == "__main__":
    main()
