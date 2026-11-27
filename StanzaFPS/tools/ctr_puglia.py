# LETTURA della Carta Tecnica Regionale della Puglia (shapefile, SIT Puglia): la usano mappa_altezze.py e mappa_quote.py.
# I riquadri si scaricano senza login da http://cartografia.sit.puglia.it/download/CTR/SHP/438/438NNN_ctr.zip
# (438 = foglio di Bari) e vanno in mappe/<zona>/ctr_puglia/. Coordinate UTM 33 WGS84 (allineate a OSM).
import glob, json, math, os, struct, zipfile


def utm(lat, lon, zona=33):
    a = 6378137.0; f = 1 / 298.257223563; e2 = f * (2 - f); k0 = 0.9996
    l0 = math.radians(zona * 6 - 183); la = math.radians(lat); lo = math.radians(lon)
    N = a / math.sqrt(1 - e2 * math.sin(la) ** 2); T = math.tan(la) ** 2; ep = e2 / (1 - e2)
    C = ep * math.cos(la) ** 2; A = math.cos(la) * (lo - l0)
    M = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * la - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * la)
             + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * la) - (35 * e2 ** 3 / 3072) * math.sin(6 * la))
    E = k0 * N * (A + (1 - T + C) * A ** 3 / 6 + (5 - 18 * T + T * T + 72 * C - 58 * ep) * A ** 5 / 120) + 500000
    No = k0 * (M + N * math.tan(la) * (A * A / 2 + (5 - T + 9 * C + 4 * C * C) * A ** 4 / 24 + (61 - 58 * T + T * T + 600 * C - 330 * ep) * A ** 6 / 720))
    return E, No


def convertitore(lat0, lon0):
    """Da UTM ai metri della mappa (x est, y nord come in mappa_osm.py): la griglia UTM qui è ruotata di ~1,2°."""
    E0, N0 = utm(lat0, lon0)
    ex = utm(lat0, lon0 + 100 / 83846); ny = utm(lat0 + 100 / 110540, lon0)
    a, b, c, d = (ex[0] - E0) / 100, (ny[0] - E0) / 100, (ex[1] - N0) / 100, (ny[1] - N0) / 100
    det = a * d - b * c
    def locale(E, N):
        e, n = E - E0, N - N0
        return (d * e - b * n) / det, (-c * e + a * n) / det
    return locale


def dbf(b):
    n = struct.unpack("<I", b[4:8])[0]; hl, rl = struct.unpack("<HH", b[8:12]); campi = []; p = 32
    while b[p] != 0x0D:
        campi.append((b[p:p + 11].split(b"\0")[0].decode(), b[p + 16])); p += 32
    righe = []
    for i in range(n):
        r = b[hl + i * rl + 1:hl + (i + 1) * rl]; o = 0; d = {}
        for nome, l in campi: d[nome] = r[o:o + l].decode("latin1").strip(); o += l
        righe.append(d)
    return righe


def punti_z(b):
    p = 100; out = []
    while p < len(b):
        cl = struct.unpack(">i", b[p + 4:p + 8])[0] * 2
        x, y = struct.unpack("<dd", b[p + 12:p + 28]); z = struct.unpack("<d", b[p + 28:p + 36])[0]
        out.append((x, y, z)); p += 8 + cl
    return out


def punti_quotati(cart):
    """{DESCR: [(x, y, quota s.l.m.), ...]} in metri della mappa, da tutti i riquadri di mappe/<zona>/ctr_puglia/."""
    D = json.load(open(os.path.join(cart, "mappa.json"), encoding="utf-8"))
    locale = convertitore(*D["origine"])
    out = {}; zips = sorted(glob.glob(os.path.join(cart, "ctr_puglia", "*_ctr.zip")))
    for zf in zips:
        z = zipfile.ZipFile(zf); base = [n for n in z.namelist() if n.endswith("_poi.shp")][0][:-4]
        for r, (x, y, q) in zip(dbf(z.read(base + ".dbf")), punti_z(z.read(base + ".shp"))):
            out.setdefault(r["DESCR"], []).append(locale(x, y) + (q,))
    return out, len(zips)
