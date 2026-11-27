# PALAZZI ISTITUZIONALI A CORTILE (Corso Cavour): pezzi comuni a banca_italia.py e camera_commercio.py.
# NON è in SPECIALI: lo usano gli altri file. Viste di Google Earth 3D (skill /dettagli, "P19 P112").
# Idea: corpo quadrato coi muri OSM, tetto piano con il BUCO del cortile (il cortile si vede dall'alto, con le sue
# facciate interne e il tetto della sala in fondo: piramide di vetro o volta), basamento di pietra a bugne,
# cantonali, fasce, cornicione, finestre a righe (cornici diverse per piano) e il PORTALE al centro del fronte su
# Corso Cavour (colonne, trabeazione con la scritta, balcone con balaustra).
# Misure "del palazzo": u = metri dal fronte verso l'interno, v = metri verso nord dal centro del fronte.
from mappa.base import *


class Palazzo:
    def __init__(self, nome, cfg):
        self.nome = nome; self.c = cfg
        self.p = [tuple(v) for v in next(q for q in EDIFICI if q.get("nome") == nome)["p"]]
        fa, fd, ffu, fL = max((m for m in self.muri(self.p) if m[2].x < -0.7), key=lambda m: m[3])
        self.O = fa + fd * (fL / 2); self.e_in = -ffu; self.e_n = -fd
        self.rot = math.atan2(self.e_in.y, self.e_in.x)
        uv = [self.uv(v) for v in self.p]
        self.umax = max(u for u, _ in uv); self.vmin = min(v for _, v in uv); self.vmax = max(v for _, v in uv)
        self.fronte = (fa, fd, ffu, fL)
        k = cfg["prefisso"]
        self.F, self.B, self.K = f"facciata_{k}", f"cornice_{k}", f"pietra_{k}"

    # ------------------------------------------------------------ sistema del palazzo
    def W(self, u, v, z=None):
        p = self.O + self.e_in * u + self.e_n * v
        return (p.x, p.y) if z is None else (p.x, p.y, z)

    def uv(self, pt):
        d = Vector(pt) - self.O
        return d.dot(self.e_in), d.dot(self.e_n)

    @staticmethod
    def muri(p):
        for i in range(len(p)):
            a, b = Vector(p[i]), Vector(p[(i + 1) % len(p)])
            d = b - a; L = d.length
            if L < 0.5: continue
            d.normalize()
            yield a, d, Vector((d.y, -d.x)), L

    def faccia(self, u, pts):
        """Faccia da punti (u, v, z) del palazzo."""
        try: U[u].bm.faces.new([U[u].bm.verts.new(self.W(*p)) for p in pts])
        except ValueError: pass

    def rett(self, u0, u1, v0, v1):
        return [self.W(u0, v0), self.W(u1, v0), self.W(u1, v1), self.W(u0, v1)]

    # ------------------------------------------------------------ pezzi
    def finestra(self, c0, d, fu, z, h, w, tipo, k=0):
        rot = math.atan2(d.y, d.x); B = self.B
        c = c0 + fu * 0.04
        U["finestra"].pezzo((c.x, c.y, z + h / 2), (w, 0.06, h), rot)
        for s in (-1, 1):
            cs = c0 + d * s * (w / 2 + 0.11) + fu * 0.1
            U[B].pezzo((cs.x, cs.y, z + h / 2), (0.22, 0.2, h + 0.1), rot)
        cd = c0 + fu * 0.14
        U[B].pezzo((cd.x, cd.y, z - 0.1), (w + 0.5, 0.3, 0.16), rot)          # davanzale
        ct = c0 + fu * 0.14
        if tipo == "alterna": tipo = "timpano" if k % 2 else "curvo"
        if tipo == "arco":                                                 # lunetta + arco
            for j in range(3):
                ww = w * math.cos((j + 0.5) * math.pi / 6)
                U["finestra"].pezzo((c.x, c.y, z + h + (j + 0.5) * w / 6), (ww, 0.06, w / 6 + 0.02), rot)
            for j in range(5):
                a = (j + 0.5) * math.pi / 5; r = w / 2 + 0.12
                q = c0 + d * (r * math.cos(a)) + fu * 0.1
                U[B].pezzo((q.x, q.y, z + h + r * math.sin(a)), (0.45, 0.2, 0.22), rot)
        elif tipo == "timpano":                                            # timpano triangolare (a gradini)
            for j, ww in enumerate((w + 0.7, w * 0.8, w * 0.45)):
                U[B].pezzo((ct.x, ct.y, z + h + 0.15 + j * 0.17), (ww, 0.32, 0.17), rot)
        elif tipo == "curvo":                                              # timpano curvo
            for j in range(5):
                a = (j + 0.5) * math.pi / 5; r = w / 2 + 0.35
                q = c0 + d * (r * math.cos(a)) + fu * 0.14
                U[B].pezzo((q.x, q.y, z + h + 0.1 + r * 0.45 * math.sin(a)), (0.55, 0.32, 0.18), rot)
        else:
            U[B].pezzo((ct.x, ct.y, z + h + 0.12), (w + 0.5, 0.28, 0.24), rot)

    def balaustra(self, c, d, larg, z):
        rot = math.atan2(d.y, d.x); B = self.B
        U[B].pezzo((c.x, c.y, z + 0.08), (larg, 0.26, 0.16), rot)
        U[B].pezzo((c.x, c.y, z + 0.95), (larg + 0.1, 0.3, 0.12), rot)
        n = max(2, int(larg / 0.34))
        for k in range(n):
            cb = c + d * (-larg / 2 + (k + 0.5) * larg / n)
            U[B].pezzo((cb.x, cb.y, z + 0.52), (0.12, 0.12, 0.74), rot)

    def lucernario(self, u0, u1, v0, v1, z, alto, unione="vetro_lucernario"):
        """Tetto a padiglione di vetro (u, v del palazzo) con i costoloni di ferro."""
        cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
        if u1 - u0 >= v1 - v0:
            r = (v1 - v0) / 2; a, b = (u0 + r, cv, z + alto), (u1 - r, cv, z + alto)
        else:
            r = (u1 - u0) / 2; a, b = (cu, v0 + r, z + alto), (cu, v1 - r, z + alto)
        A, Bq, C, D = (u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)
        if u1 - u0 >= v1 - v0:
            for f in ([A, Bq, b, a], [C, D, a, b], [D, A, a], [Bq, C, b]): self.faccia(unione, f)
        else:
            for f in ([Bq, C, b, a], [D, A, a, b], [A, Bq, a], [C, D, b]): self.faccia(unione, f)
        for q0, q1 in ((A, a), (Bq, b), (C, b), (D, a), (a, b)):           # costoloni
            m = [(q0[i] + q1[i]) / 2 for i in range(3)]
            du, dv, dz = q1[0] - q0[0], q1[1] - q0[1], q1[2] - q0[2]
            Lh = math.hypot(du, dv)
            if Lh + abs(dz) < 0.1: continue
            ang = self.rot + math.atan2(dv, du)
            U["ferro"].pezzo(self.W(*m), (0.12, math.hypot(Lh, dz) + 0.1, 0.12), ang - math.pi / 2,
                             math.atan2(dz, Lh) if Lh > 0 else math.pi / 2)

    # ------------------------------------------------------------ costruzione
    def costruisci(self):
        c = self.c; H = c["H"]; BASE = c["base"]
        U[self.F] = Unione(self.F, c["muro"])
        U[self.B] = Unione(self.B, c["cornici"])                 # "cornice...": solido nel gioco
        U[self.K] = Unione(self.K, c["pietra"])
        U[self.K + "_bugne"] = Unione(f"cornice_bugne_{c['prefisso']}", tuple(x * 0.72 for x in c["pietra"]))
        U[self.F + "_top"] = Unione(f"cornice_top_{c['prefisso']}", c.get("cornicione", c["cornici"]))
        U[self.F + "_cortile"] = Unione(f"facciata_cortile_{c['prefisso']}", c.get("cortile_muro", (0.80, 0.75, 0.62)))
        if "vetro_lucernario" not in U: U["vetro_lucernario"] = Unione("vetro_lucernario", (0.50, 0.60, 0.64), rough=0.1)
        scarto = Unione("scarto_" + c["prefisso"], (0, 0, 0))      # tetti che non servono (mai esportati)
        p = self.p
        U[self.F].prisma(p, BASE, H, tetto=scarto)
        U[self.K].prisma(p, 0.0, BASE, tetto=scarto)
        # tetto piano col buco del cortile
        cu0, cu1, cv0, cv1 = c["cortile"]
        dentro_ = [self.W(cu0, cv0), self.W(cu0, cv1), self.W(cu1, cv1), self.W(cu1, cv0)]
        tris = tessellate_polygon([[Vector((x, y, 0)) for x, y in p], [Vector((x, y, 0)) for x, y in dentro_]])
        tutti = p + dentro_
        vs = [U["tetto"].bm.verts.new((x, y, H)) for x, y in tutti]
        for t in tris:
            q = [tutti[i] for i in t]
            if area(q) < 0: t = t[::-1]
            try: U["tetto"].bm.faces.new([vs[i] for i in t])
            except ValueError: pass
        # cortile: facciate interne (girate verso dentro), finestre semplici, tetto della sala in fondo
        zc = H - c.get("cortile_fondo", 5.0)
        U[self.F + "_cortile"].prisma(dentro_, zc, H, tetto=scarto)       # ordine orario = facce verso il cortile
        inner = [self.W(cu0, cv0), self.W(cu1, cv0), self.W(cu1, cv1), self.W(cu0, cv1)]
        for a, d, fu, L in self.muri(inner):
            fu = -fu; rot = math.atan2(d.y, d.x)
            for k in range(int(L // 3.6)):
                q = a + d * (L / int(L // 3.6) * (k + 0.5)) + fu * 0.03
                U["finestra"].pezzo((q.x, q.y, zc + 2.0), (1.0, 0.06, 1.6), rot)
        U["tetto"].poli(inner, zc)
        if c.get("sala") == "piramide":
            self.lucernario(cu0 + 1.2, cu1 - 1.2, cv0 + 1.2, cv1 - 1.2, zc, min(cu1 - cu0, cv1 - cv0) * 0.28)
        elif c.get("sala") == "volta":
            U["volta_" + c["prefisso"]] = Unione("volta_" + c["prefisso"], (0.46, 0.49, 0.52), rough=0.5)
            r = (cv1 - cv0) / 2 - 1.5; cv = (cv0 + cv1) / 2; n = 10
            for j in range(n):                                           # volta a botte: spicchi metallo/vetro
                a0, a1 = j * math.pi / n, (j + 1) * math.pi / n
                P = lambda a, u: (u, cv + r * math.cos(a), zc + r * 0.55 * math.sin(a))
                f = [P(a1, cu0 + 1.5), P(a1, cu1 - 1.5), P(a0, cu1 - 1.5), P(a0, cu0 + 1.5)]
                self.faccia("vetro_lucernario" if j % 3 == 1 else "volta_" + c["prefisso"], f)
        # muri esterni: basamento a bugne, fasce, cornicione, finestre
        for a, d, fu, L in self.muri(p):
            self.muro(a, d, fu, L)
        self.cantonali()
        self.portale()

    def muro(self, a, d, fu, L):
        c = self.c; H = c["H"]; BASE = c["base"]; B = self.B
        rot = math.atan2(d.y, d.x); mid = a + d * (L / 2)
        for z in [0.9 + 0.6 * k for k in range(int((BASE - 1.0) / 0.6))]:        # righe del bugnato
            q = mid + fu * 0.02
            U[self.K + "_bugne"].pezzo((q.x, q.y, z), (L, 0.05, 0.07), rot)
        for z, hh, sp, u in ((0.0, 0.8, 0.14, self.K + "_bugne"), (BASE - 0.1, 0.45, 0.3, B),
                             (H - 0.7, 0.75, 0.9, self.F + "_top"), (H + 0.05, 0.85, 0.3, self.F + "_top")):
            q = mid + fu * (sp / 2 - (0.15 if z > H else 0))
            U[u].pezzo((q.x, q.y, z + hh / 2), (L + sp, sp, hh), rot)
        for zf in c.get("fasce", []):
            q = mid + fu * 0.08
            U[B].pezzo((q.x, q.y, zf), (L + 0.16, 0.16, 0.28), rot)
        if L < 3.5: return
        n = max(1, int(L // c.get("passo", 3.9))); passo = L / n
        porta = self.e_in.dot(-fu) > 0.9 and L > 20                             # fronte: lascia il portale al centro
        for k in range(n):
            c0 = a + d * (passo * (k + 0.5))
            if porta and abs((c0 - mid).dot(d)) < 4.5: continue
            if c.get("lesene") and k > 0:
                cl = a + d * (passo * k) + fu * 0.1
                U[B].pezzo((cl.x, cl.y, (BASE + H - 0.7) / 2), (0.55, 0.2, H - 0.7 - BASE), rot)
            for z, h, w, tipo in c["piani"]:
                self.finestra(c0, d, fu, z, h, w, tipo, k)

    def cantonali(self):
        """Conci di pietra chiara alternati lunghi e corti sugli spigoli."""
        p = self.p; H = self.c["H"]
        for i in range(len(p)):
            v = Vector(p[i]); a = Vector(p[i - 1]); b = Vector(p[(i + 1) % len(p)])
            if (v - a).length < 3 or (b - v).length < 3: continue
            da = (a - v).normalized(); db = (b - v).normalized()
            if abs(da.dot(db)) > 0.5: continue
            z = self.c["base"]; k = 0
            while z < H - 1.0:
                lung = 1.2 if k % 2 == 0 else 0.7
                for dd in (da, db):
                    q = v + dd * (lung / 2)
                    U[self.K].pezzo((q.x, q.y, z + 0.29), (lung, 0.5, 0.52), math.atan2(dd.y, dd.x))
                z += 0.6; k += 1

    def portale(self):
        c = self.c; BASE = c["base"]; B = self.B
        a, d, fu, L = self.fronte
        mid = a + d * (L / 2); rot = math.atan2(d.y, d.x)
        hp = min(5.0, BASE - 1.8)
        q = mid + fu * 0.05
        U["portone"].pezzo((q.x, q.y, hp / 2), (3.0, 0.06, hp), rot)
        for j in range(6):                                            # arco del portale
            an = (j + 0.5) * math.pi / 6; r = 1.75
            qa = mid + d * (r * math.cos(an)) + fu * 0.2
            U[self.K].pezzo((qa.x, qa.y, hp - 1.3 + r * math.sin(an)), (1.0, 0.4, 0.5), rot)
        for s in (-1, 1):                                             # colonne e paraste
            for off in (2.3, 3.5):
                qc = mid + d * s * off + fu * 0.9
                ott = [(qc.x + 0.38 * math.cos(t * math.tau / 8), qc.y + 0.38 * math.sin(t * math.tau / 8)) for t in range(8)]
                U[B].prisma(ott, 0.6, BASE - 1.3)
                U[B].cubo((qc.x, qc.y, 0.0), (0.95, 0.95, 0.6), rot)
                U[B].cubo((qc.x, qc.y, BASE - 1.3), (1.0, 1.0, 0.35), rot)
        qt = mid + fu * 0.85                                          # trabeazione con la scritta
        U[B].pezzo((qt.x, qt.y, BASE - 0.55), (8.6, 1.9, 1.2), rot)
        if c.get("scritta"):
            quadro(c["scritta"], mid + fu * 1.8, d, fu, 7.2, 0.75, BASE - 1.05)
        qb = mid + fu * 1.0                                           # balcone con balaustra
        U[B].pezzo((qb.x, qb.y, BASE + 0.1), (8.8, 2.2, 0.3), rot)
        self.balaustra(mid + fu * 2.0, d, 8.4, BASE + 0.25)
        # piano nobile: portafinestra centrale grande (o trifora) con timpano
        if c.get("trifora"):
            for s in (-1.9, 0.0, 1.9):
                self.finestra(mid + d * s, d, fu, BASE + 0.8, 3.2, 1.4, "arco")
        else:
            self.finestra(mid, d, fu, BASE + 0.8, 3.4, 1.8, "timpano")
            for s in (-3.0, 3.0):
                self.finestra(mid + d * s, d, fu, BASE + 1.0, 2.8, 1.3, "curvo")
        for z_, h_, w_, t_ in c["piani"]:                             # piani sopra il balcone
            if z_ > BASE + 4.0:
                for s in (-3.0, 0.0, 3.0):
                    self.finestra(mid + d * s, d, fu, z_, h_, w_, t_)
