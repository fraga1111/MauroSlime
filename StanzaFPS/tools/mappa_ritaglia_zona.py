"""RITAGLIA una ZONA PICCOLA (world/mappe.gd, ZONE) dal .glb della mappa grande: tiene solo i pezzi di città
entro DM_ZONE_VIEW (config.gd) dal bordo della zona e scrive mappe/<zona>/<zona>.glb (pochi MB invece di 160).
La mappa grande (mappe/largo_adua/largo_adua.glb) pesa troppo per GitHub (limite 100 MB): resta solo sul PC,
fuori da git, mentre il ritaglio va nel repo. world/mappa_reale.gd carica il ritaglio se c'è (Mappe.scena).
Rilancialo dopo ogni nuovo export della mappa grande o se cambi il bordo della zona.

Uso (nella cartella StanzaFPS):  python tools/mappa_ritaglia_zona.py --zona=piccolo
"""
import json
import math
import re
import struct
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent


def leggi_zona(zona: str) -> tuple[str, list]:
    testo = (RADICE / "scripts/world/mappe.gd").read_text(encoding="utf-8")
    riga = re.search(r'\{"id":\s*"%s"[^}]*"base":\s*"(\w+)"' % zona, testo)
    bordo = re.search(r'"%s":\s*\{\s*"bordo":\s*(\[\[.*?\]\])' % zona, testo, re.S)
    if not riga or not bordo:
        sys.exit("zona %s non trovata in scripts/world/mappe.gd (LIST con \"base\" e ZONE con \"bordo\")" % zona)
    return riga.group(1), json.loads(bordo.group(1))


def leggi_vista() -> float:
    testo = (RADICE / "scripts/config.gd").read_text(encoding="utf-8")
    return float(re.search(r"DM_ZONE_VIEW\s*:?=\s*([\d.]+)", testo).group(1))


def leggi_glb(p: Path) -> tuple[dict, bytes]:
    dati = p.read_bytes()
    _, _, _ = struct.unpack_from("<III", dati, 0)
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
    with p.open("wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, tot))
        f.write(struct.pack("<II", len(js), 0x4E4F534A) + js)
        f.write(struct.pack("<II", len(binario), 0x004E4942) + binario)


def matrice(nodo: dict) -> list:
    """Matrice 4x4 (righe) del nodo: matrix oppure traslazione * rotazione * scala."""
    if "matrix" in nodo:
        c = nodo["matrix"]                  # glTF: per colonne
        return [[c[col * 4 + r] for col in range(4)] for r in range(4)]
    tx, ty, tz = nodo.get("translation", [0, 0, 0])
    x, y, z, w = nodo.get("rotation", [0, 0, 0, 1])
    sx, sy, sz = nodo.get("scale", [1, 1, 1])
    r = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[r[0][0] * sx, r[0][1] * sy, r[0][2] * sz, tx],
            [r[1][0] * sx, r[1][1] * sy, r[1][2] * sz, ty],
            [r[2][0] * sx, r[2][1] * sy, r[2][2] * sz, tz],
            [0, 0, 0, 1]]


def per(a: list, b: list) -> list:
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def scatola_mesh(j: dict, mesh: int, m: list):
    lo = [math.inf] * 3
    hi = [-math.inf] * 3
    for prim in j["meshes"][mesh]["primitives"]:
        acc = j["accessors"][prim["attributes"]["POSITION"]]
        a, b = acc["min"], acc["max"]
        for cx in (a[0], b[0]):
            for cy in (a[1], b[1]):
                for cz in (a[2], b[2]):
                    for i in range(3):
                        v = m[i][0] * cx + m[i][1] * cy + m[i][2] * cz + m[i][3]
                        lo[i] = min(lo[i], v)
                        hi[i] = max(hi[i], v)
    return lo, hi


def main() -> None:
    zona = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--zona=")), "piccolo")
    base, bordo = leggi_zona(zona)
    vista = leggi_vista()
    # stesso riquadro di world/mappa_reale.gd _vista_zona(): Mappe.nav_aabb().grow(DM_ZONE_VIEW), metri di gioco
    xs = [float(p[0]) for p in bordo]
    zs = [-float(p[1]) for p in bordo]
    lo = [min(xs) - vista, -2.0 - vista, min(zs) - vista]
    hi = [max(xs) + vista, 28.0 + vista, max(zs) + vista]

    sorgente = RADICE / "mappe" / base / (base + ".glb")
    j, binario = leggi_glb(sorgente)

    # nodi da tenere: quelli senza mesh e quelli la cui scatola tocca il riquadro
    tenuti = []
    def visita(i: int, padre: list) -> None:
        n = j["nodes"][i]
        m = per(padre, matrice(n))
        figli = n.get("children", [])
        if "mesh" in n:
            a, b = scatola_mesh(j, n["mesh"], m)
            dentro = all(a[k] <= hi[k] and b[k] >= lo[k] for k in range(3))
            if not dentro and not figli:
                return
        tenuti.append(i)
        for f in figli:
            visita(f, m)
    identita = [[1 if r == c else 0 for c in range(4)] for r in range(4)]
    radici = j["scenes"][j.get("scene", 0)]["nodes"]
    for r in radici:
        visita(r, identita)
    tenuti_set = set(tenuti)

    # rinumera tutto quello che serve ai nodi tenuti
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
            if "sparse" in o:
                sys.exit("accessor sparse: non gestito")
        return o

    nodi_nuovi = {}
    for i in tenuti:
        nodi_nuovi[i] = len(nodi_nuovi)
    for i in tenuti:
        n = json.loads(json.dumps(j["nodes"][i]))
        if "mesh" in n:
            n["mesh"] = prendi("meshes", n["mesh"])
        if "children" in n:
            n["children"] = [nodi_nuovi[c] for c in n["children"] if c in tenuti_set]
        nuovi["nodes"].append(n)

    # nuovo buffer: solo i bufferView usati, allineati a 4 byte
    nuovo_bin = bytearray()
    for bv in nuovi["bufferViews"]:
        inizio = bv.get("byteOffset", 0)
        pezzo = binario[inizio:inizio + bv["byteLength"]]
        nuovo_bin += b"\0" * (-len(nuovo_bin) % 4)
        bv["byteOffset"] = len(nuovo_bin)
        bv["buffer"] = 0
        nuovo_bin += pezzo

    out = {k: v for k, v in j.items() if k not in nuovi and k not in ("scenes", "buffers")}
    for k, v in nuovi.items():
        if v:
            out[k] = v
    out["scenes"] = [{"name": zona, "nodes": [nodi_nuovi[r] for r in radici if r in tenuti_set]}]
    out["scene"] = 0
    out["buffers"] = [{"byteLength": len(nuovo_bin)}]
    out.setdefault("asset", {})["extras"] = {"ritaglio": "%s da %s.glb, bordo %s + %g m" % (zona, base, bordo, vista)}

    dest = RADICE / "mappe" / zona / (zona + ".glb")
    dest.parent.mkdir(parents=True, exist_ok=True)
    scrivi_glb(dest, out, bytes(nuovo_bin))
    print("%s: %d pezzi su %d, %d materiali, %d immagini -> %s (%.1f MB, prima %.1f MB)" % (
        zona, sum(1 for n in nuovi["nodes"] if "mesh" in n), sum(1 for n in j["nodes"] if "mesh" in n),
        len(nuovi["materials"]), len(nuovi["images"]), dest.relative_to(RADICE),
        dest.stat().st_size / 1e6, sorgente.stat().st_size / 1e6))


if __name__ == "__main__":
    main()
