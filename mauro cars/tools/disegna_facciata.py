"""DISEGNA UNA FACCIATA da zero (nessun pixel di foto): intonaco, finestre, persiane, cornici, negozi, coi rilievi veri.
Ogni pezzo ha un colore e una SPORGENZA in metri; alla fine le ombre si calcolano dalle sporgenze (sole in alto a sinistra),
poi si sporca (macchie, colature). La usa facciate_corso.py. Misure in metri: x da sinistra, y dal marciapiede in su."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

R = 80                 # pixel per metro mentre si disegna
FUORI = 40             # pixel per metro del file


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)
    return np.array(c, float)


def unisci(pezzi):
    """Piu' muri uno accanto all'altro -> un muro solo."""
    m = pezzi[0]
    da = m.w
    for p in pezzi[1:]:
        for b in p.balconi:
            m.balconi.append({**b, "s": [round(v + da, 2) for v in b["s"]]})
        m.luci += [[round(l[0] + da, 2)] + l[1:] for l in p.luci]
        da += p.w
    for k in ("c", "z", "ombra", "grana"):
        setattr(m, k, np.concatenate([getattr(p, k) for p in pezzi], 1))
    m.w, m.W = da, m.c.shape[1]
    return m


def taglia(m, largo, finale):
    """Tiene i primi `largo` metri e li allarga fino a `finale` (i fianchi: lo stesso palazzo con meno finestre)."""
    n = int(largo * R)
    for k in ("c", "z", "ombra", "grana"):
        setattr(m, k, getattr(m, k)[:, :n])
    q = finale / largo
    m.balconi = [{**b, "s": [round(b["s"][0] * q, 2), round(min(b["s"][1], largo) * q, 2)]} for b in m.balconi if b["s"][0] < largo - 0.8]
    m.luci = [[round(l[0] * q, 2), l[1], round(l[2] * q, 2), l[3]] for l in m.luci if l[0] + l[2] / 2 < largo]
    m.w, m.W = largo, m.c.shape[1]
    return m


class Muro:
    def __init__(self, largo, alto, colore, seme=1, vecchio=1.0, sole=True):
        self.w, self.h, self.sole, self.vecchio = largo, alto, sole, vecchio
        self.W, self.H = int(round(largo * R)), int(round(alto * R))
        self.c = np.ones((self.H, self.W, 3), np.float32) * rgb(colore).astype(np.float32)
        self.z = np.zeros((self.H, self.W), np.float32)
        self.ombra = np.zeros((self.H, self.W), np.float32)        # sporgenze solo per l'ombra (balconi e tende in 3D)
        self.grana = np.ones((self.H, self.W), np.float32)         # 1 = intonaco, 0 = vetro e legno
        self.r = np.random.default_rng(seme)
        self.balconi = []
        self.luci = []                                             # vetri che la sera si possono accendere: centro x, centro y, w, h

    # ------------------------------------------------ pezzi semplici
    def _f(self, x0, y0, x1, y1):
        a, b = sorted((int(round(x0 * R)), int(round(x1 * R))))
        s, g = sorted((self.H - int(round(y1 * R)), self.H - int(round(y0 * R))))
        return slice(max(0, s), max(0, min(self.H, g))), slice(max(0, a), max(0, min(self.W, b)))

    def box(self, x0, y0, x1, y1, col=None, z=None, grana=None):
        f = self._f(x0, y0, x1, y1)
        if col is not None:
            self.c[f] = rgb(col)
        if z is not None:
            self.z[f] = z
        if grana is not None:
            self.grana[f] = grana
        return f

    def forma(self, punti, col=None, z=None, grana=None):
        """Poligono (o arco) in metri."""
        xs, ys = [p[0] for p in punti], [p[1] for p in punti]
        f = self._f(min(xs), min(ys), max(xs), max(ys))
        hh, ww = f[0].stop - f[0].start, f[1].stop - f[1].start
        if hh <= 0 or ww <= 0:
            return None
        m = Image.new("L", (ww, hh), 0)
        ImageDraw.Draw(m).polygon([(x * R - f[1].start, self.H - y * R - f[0].start) for x, y in punti], fill=255)
        k = np.asarray(m) > 127
        if col is not None:
            self.c[f][k] = rgb(col)
        if z is not None:
            self.z[f][k] = z
        if grana is not None:
            self.grana[f][k] = grana
        return f, k

    @staticmethod
    def arco(x0, y0, x1, y1, freccia=None):
        """Contorno di un'apertura con la testa ad arco: y1 = cima."""
        r = (x1 - x0) / 2
        fr = r if freccia is None else freccia
        t = np.linspace(0, np.pi, 28)
        return [(x0, y0)] + [((x0 + x1) / 2 - r * np.cos(a), y1 - fr + fr * np.sin(a)) for a in t] + [(x1, y0)]

    def bugnato(self, x0, y0, x1, y1, passo=0.45, col=None, giunti=0.0, scuro=0.8):
        """Fasce orizzontali incise (giunti > 0: anche le fughe verticali, a file sfalsate)."""
        if col is not None:
            self.box(x0, y0, x1, y1, col)
        y, i = y0, 0
        while y < y1 - 0.05:
            f = self.box(x0, y, x1, y + 0.035, z=-0.03)
            self.c[f] *= scuro
            if giunti:
                x = x0 + (giunti / 2 if i % 2 else giunti)
                while x < x1:
                    f = self.box(x, y, x + 0.03, min(y1, y + passo), z=-0.025)
                    self.c[f] *= scuro
                    x += giunti
            y, i = y + passo, i + 1

    def pietre(self, x0, y0, x1, y1, passo=0.3, largo=0.7, varia=0.09, scuro=0.82):
        """Conci a vista, ognuno di una tinta un po' diversa."""
        y = y0
        while y < y1 - 0.02:
            x = x0 - self.r.uniform(0, largo)
            cima = min(y1, y + passo)
            while x < x1:
                l = largo * self.r.uniform(0.65, 1.35)
                f = self._f(max(x0, x), y, min(x1, x + l), cima)
                self.c[f] *= 1 + self.r.normal(0, varia)
                g = self._f(max(x0, min(x1, x + l - 0.018)), y, min(x1, x + l), cima)
                self.c[g] *= scuro
                self.z[g] -= 0.012
                x += l
            g = self._f(x0, y, x1, y + 0.018)
            self.c[g] *= scuro
            self.z[g] -= 0.012
            y += passo

    def conci(self, x0, x1, y0, y1, col, passo=0.42, verso=1, corto=0.6, z=0.05):
        """Spigolo di pietre lunghe e corte (verso 1 = attaccato a x0, -1 = a x1)."""
        y, i = y0, 0
        while y < y1 - 0.05:
            l = (x1 - x0) * (1 if i % 2 == 0 else corto)
            a, b = (x0, x0 + l) if verso > 0 else (x1 - l, x1)
            self.box(a, y + 0.03, b, min(y1, y + passo), col, z)
            y, i = y + passo, i + 1

    def cornice(self, y0, y1, col, z=0.3, x0=0.0, x1=None, dentelli=0.0):
        x1 = self.w if x1 is None else x1
        a = y1 - y0
        self.box(x0, y0, x1, y0 + a * 0.35, col, z * 0.35)
        self.box(x0, y0 + a * 0.35, x1, y0 + a * 0.62, rgb(col) * 0.97, z * 0.65)
        self.box(x0, y0 + a * 0.62, x1, y1, rgb(col) * 1.03, z)
        if dentelli:
            x = x0
            while x < x1:
                self.box(x, y0 + a * 0.2, x + dentelli * 0.5, y0 + a * 0.55, col, z * 0.75)
                x += dentelli

    # ------------------------------------------------ finestre
    def _vetro(self, f, k=None, scuro=1.0, tenda=None):
        hh, ww = f[0].stop - f[0].start, f[1].stop - f[1].start
        if hh < 2 or ww < 2:
            return
        v = np.linspace(0, 1, hh)[:, None, None]
        g = (rgb("#8d9fae") * (1 - v) + rgb("#333b42") * v) * scuro
        g = np.repeat(g, ww, 1)
        g *= 1 + 0.10 * gaussian_filter(self.r.normal(0, 1, (hh, ww)), (hh / 9, ww / 5))[..., None] * np.sqrt(hh * ww) / 14
        t = self.r.random() < 0.55 if tenda is None else tenda
        if t:                                                      # tende chiare dietro il vetro
            x = np.linspace(0, 1, ww)[None, :, None]
            q = np.clip((np.abs(x - 0.5) - self.r.uniform(0.02, 0.22)) * 9, 0, 1) * 0.5
            g = g * (1 - q) + rgb("#ddd8cc") * (0.86 + 0.14 * np.sin(x * ww / 2.6)) * q
        if k is None:
            self.c[f] = g
        else:
            self.c[f][k] = g[k]

    def _doghe(self, x0, y0, x1, y1, col, z, passo=0.085, telaio=0.07):
        """Anta di persiana: telaio e stecche."""
        if x1 - x0 < 0.05:
            return
        col = rgb(col) * self.r.uniform(0.92, 1.08)
        self.box(x0, y0, x1, y1, col, z, 0.25)
        f = self._f(x0 + telaio, y0 + telaio, x1 - telaio, y1 - telaio)
        hh = f[0].stop - f[0].start
        if hh > 0:
            on = (np.arange(hh) / R % passo) / passo
            self.c[f] *= (0.62 + 0.55 * on)[:, None, None]
        m = (y0 + y1) / 2
        self.box(x0, m - 0.04, x1, m + 0.04, col, z, 0.25)

    def finestra(self, xc, y, w, h, arco=False, bordo=None, largo=0.16, cappello=None, davanzale=False, persiane=None,
                 legno="#4a2f24", infisso="#eceae4", rientro=0.22, traverso=True, ante=2, sopraluce=0.0, tenda=None, scuro=1.0):
        """persiane: aperte (ai lati), chiuse, mezze (una si' una no), tapparella; cappello: piano, timpano, arco."""
        x0, x1 = xc - w / 2, xc + w / 2
        cima = y + h
        if persiane != "chiuse" and not arco:
            self.luci.append([round(float(v), 2) for v in (xc, y + h / 2, w, h)])
        if bordo is not None:
            if arco:
                self.forma(self.arco(x0 - largo, y, x1 + largo, cima + largo), bordo, 0.05)
                self.box(xc - 0.12, cima - 0.02, xc + 0.12, cima + largo + 0.08, bordo, 0.09)
            else:
                self.box(x0 - largo, y, x1 + largo, cima + largo, bordo, 0.05)
        if cappello:
            c = bordo if bordo is not None else "#e8e2d4"
            a, b, q = x0 - largo - 0.14, x1 + largo + 0.14, cima + largo + 0.1
            self.box(a + 0.08, q - 0.1, b - 0.08, q + 0.04, rgb(c) * 0.96, 0.08)
            self.box(a, q + 0.04, b, q + 0.16, c, 0.2)
            if cappello == "timpano":
                self.forma([(a, q + 0.16), (b, q + 0.16), (xc, q + 0.62)], c, 0.2)
                self.forma([(a + 0.32, q + 0.2), (b - 0.32, q + 0.2), (xc, q + 0.47)], rgb(c) * 0.93, 0.1)
            elif cappello == "arco":
                p = [(xc + (b - a) / 2 * np.cos(t), q + 0.16 + 0.42 * np.sin(t)) for t in np.linspace(0, np.pi, 24)]
                self.forma(p, c, 0.2)
        if arco:
            fk = self.forma(self.arco(x0, y, x1, cima), infisso, -rientro, 0.0)
            f, k = fk
            self._vetro(f, k, scuro, tenda)
        else:
            f = self.box(x0, y, x1, cima, infisso, -rientro, 0.0)
            self._vetro(f, None, scuro, tenda)
        t = 0.055
        n = ante
        zi = -rientro + 0.05
        chiudi = cima - (w / 2 if arco else 0)
        for i in range(n + 1):
            x = x0 + (w - t) * i / n
            self.box(x, y, x + t, chiudi if i in (0, n) else cima - (0.03 if arco else 0), infisso, zi)
        self.box(x0, y, x1, y + t * 1.6, infisso, zi)
        if not arco:
            self.box(x0, cima - t, x1, cima, infisso, zi)
        if traverso:
            q = cima - sopraluce if sopraluce else y + h * 0.36
            self.box(x0, q, x1, q + t, infisso, zi)
        if persiane in ("aperte", "mezze"):
            a = w * 0.5
            self._doghe(x0 - a, y + 0.02, x0 - 0.01, chiudi, legno, 0.07)
            self._doghe(x1 + 0.01, y + 0.02, x1 + a, chiudi, legno, 0.07)
        if persiane == "chiuse":
            if arco:
                f, k = self.forma(self.arco(x0, y, x1, cima), rgb(legno) * self.r.uniform(0.9, 1.1), -0.1, 0.2)
                on = (np.arange(k.shape[0]) / R % 0.085) / 0.085
                self.c[f][k] *= np.repeat((0.65 + 0.5 * on)[:, None], k.shape[1], 1)[k][:, None]
                self.box(xc - 0.03, y, xc + 0.03, cima - 0.05, rgb(legno) * 0.8, -0.08)
            else:
                self._doghe(x0, y, xc - 0.01, cima, legno, -0.1)
                self._doghe(xc + 0.01, y, x1, cima, legno, -0.1)
        if persiane == "tapparella":
            giu = y + h * self.r.choice([0.0, 0.35, 0.6, 0.75])
            f = self.box(x0, giu, x1, cima, legno, -rientro + 0.08, 0.2)
            hh = f[0].stop - f[0].start
            self.c[f] *= (0.86 + 0.2 * ((np.arange(hh) / R % 0.06) / 0.06))[:, None, None]
        if davanzale:
            self.box(x0 - largo - 0.05, y - 0.12, x1 + largo + 0.05, y, "#d9d3c6", 0.14)

    def balcone(self, x0, x1, y, fuori=0.75, alta=1.0, tipo="ferro", pietra="#d6cfc0", mensole=True, fiori=False):
        """La soletta e la ringhiera sono in 3D (facciate.gd "balconate"); qui solo mensole e ombra."""
        self.balconi.append({"s": [round(x0, 2), round(x1, 2)], "z": round(y, 2), "fuori": fuori, "alta": alta, "tipo": tipo,
                             "pietra": [round(float(v) / 255, 3) for v in rgb(pietra)], **({"fiori": 1} if fiori else {})})
        if mensole:
            n = max(2, int((x1 - x0) / 1.5) + 1)
            for i in range(n):
                x = x0 + 0.12 + (x1 - x0 - 0.42) * i / (n - 1)
                self.box(x, y - 0.42, x + 0.18, y - 0.1, pietra, 0.16)
        f = self._f(x0, y - 0.12, x1, y)
        self.ombra[f] = np.maximum(self.ombra[f], fuori)

    # ------------------------------------------------ piano terra
    def scritta(self, testo, xc, yc, alta, col, font="bahnschrift.ttf", massimo=None):
        def carattere(q):
            return ImageFont.truetype("C:/Windows/Fonts/" + font, int(q * R * 1.35))
        t = carattere(alta)
        if massimo and t.getlength(testo) > massimo * R:
            t = carattere(alta * massimo * R / t.getlength(testo))
        l, s, r, g = t.getbbox(testo)
        m = Image.new("L", (r - l + 4, g - s + 4), 0)
        ImageDraw.Draw(m).text((2 - l, 2 - s), testo, font=t, fill=255)
        k = np.asarray(m, float)[..., None] / 255
        x, y = int(xc * R - k.shape[1] / 2), int(self.H - yc * R - k.shape[0] / 2)
        if x < 0 or y < 0 or x + k.shape[1] > self.W or y + k.shape[0] > self.H:
            return
        zona = self.c[y:y + k.shape[0], x:x + k.shape[1]]
        zona[:] = zona * (1 - k) + rgb(col) * k

    def negozio(self, x0, x1, y0, y1, telaio="#3a3a3c", insegna=None, fascia=None, testo="#f4f1ea", tenda=None, porta=None, luce=1.0,
                arco=False, serranda=False):
        """Vetrina con l'interno illuminato; fascia = colore dell'insegna, tenda = colore della tenda da sole (in 3D l'ombra)."""
        cima = y1 - (0.55 if fascia else 0)
        if arco:
            self.forma(self.arco(x0 - 0.18, y0, x1 + 0.18, y1 + 0.18, 0.55), "#ece7dc", 0.06)
            self.forma(self.arco(x0, y0, x1, y1, 0.5), telaio, -0.25, 0.0)
            cima = y1 - 0.5
        else:
            self.box(x0, y0, x1, y1, telaio, -0.2, 0.0)
        if serranda:
            f = self.box(x0, y0, x1, cima, "#a9a9a6", -0.16, 0.4)
            hh = f[0].stop - f[0].start
            self.c[f] *= (0.8 + 0.28 * ((np.arange(hh) / R % 0.11) / 0.11))[:, None, None]
        else:
            f = self._f(x0 + 0.07, y0 + 0.12, x1 - 0.07, cima - 0.06)
            hh, ww = f[0].stop - f[0].start, f[1].stop - f[1].start
            v = np.linspace(0, 1, hh)[:, None, None]
            g = rgb("#7d6a50") * (1 - v) * luce + rgb("#2c2722") * v
            g = np.repeat(g, ww, 1)
            r = self.r
            for _ in range(int(3 + ww / 26)):                      # sagome e luci dentro
                a, b = r.integers(0, max(1, ww - 8)), r.integers(int(hh * 0.35), max(int(hh * 0.35) + 1, hh - 4))
                q = rgb(["#c9b083", "#8b3a2c", "#d9d2c4", "#40515c", "#5d6b45"][r.integers(0, 5)]) * r.uniform(0.5, 0.95)
                g[b:, a:a + r.integers(5, 20)] = q * (0.75 + 0.25 * r.random())
            for a in range(6, ww, 34):
                g[4:9, a:a + 8] = rgb("#fff1cf")
            g = gaussian_filter(g, (1.6, 1.6, 0))
            x = np.linspace(0, 1, ww)[None, :, None]
            g += 26 * np.clip(1 - np.abs(x + v * 0.35 - 0.62) * 5, 0, 1)        # riflesso della strada
            self.c[f] = g
            n = max(1, int(round((x1 - x0) / 1.5)))
            for i in range(1, n):
                x = x0 + (x1 - x0) * i / n
                self.box(x - 0.035, y0, x + 0.035, cima, telaio, -0.14)
            self.box(x0, y0, x1, y0 + 0.14, telaio, -0.14)
        if fascia:
            self.box(x0 - 0.05, y1 - 0.55, x1 + 0.05, y1, fascia, 0.1, 0.1)
            if insegna:
                self.scritta(insegna, (x0 + x1) / 2, y1 - 0.275, 0.24, testo, massimo=x1 - x0 - 0.2)
        if tenda is not None:
            t = rgb(tenda)
            f = self.box(x0 - 0.1, y1 - 0.75, x1 + 0.1, y1 + 0.02, t, 0.12, 0.2)
            ww = f[1].stop - f[1].start
            self.c[f] *= (0.93 + 0.07 * np.sign(np.sin(np.arange(ww) / R * np.pi * 2 / 0.5)))[None, :, None]
            hh = f[0].stop - f[0].start
            self.c[f] *= np.linspace(1.08, 0.86, hh)[:, None, None]
            g = self._f(x0 - 0.1, y1 - 0.85, x1 + 0.1, y1 - 0.75)
            self.ombra[g] = np.maximum(self.ombra[g], 0.8)

    def portone(self, xc, w, h, arco=True, legno="#4d3424", bordo="#d8d0bf", largo=0.3, y=0.0):
        x0, x1 = xc - w / 2, xc + w / 2
        if arco:
            self.forma(self.arco(x0 - largo, y, x1 + largo, h + largo), bordo, 0.08)
            f, k = self.forma(self.arco(x0, y, x1, h), legno, -0.3, 0.15)
            self.box(xc - 0.18, h - 0.05, xc + 0.18, h + largo + 0.12, bordo, 0.16)
            imp = h - w / 2
        else:
            self.box(x0 - largo, y, x1 + largo, h + largo, bordo, 0.08)
            self.box(x0, y, x1, h, legno, -0.3, 0.15)
            imp = h * 0.78
        for i in range(2):                                         # riquadri delle ante
            a = x0 + 0.1 + i * w / 2
            for j in range(3):
                b0 = y + 0.18 + j * (imp - y - 0.2) / 3
                self.box(a, b0, a + w / 2 - 0.2, b0 + (imp - y) / 3 - 0.18, rgb(legno) * 1.16, -0.26)
        self.box(xc - 0.02, y, xc + 0.02, imp, rgb(legno) * 0.5, -0.3)
        self.box(x0, imp - 0.06, x1, imp + 0.06, rgb(legno) * 1.2, -0.24)

    # ------------------------------------------------ luce, sporco, salvataggio
    def finisci(self):
        z = np.maximum(self.z, -0.5)
        chi = np.maximum(z, self.ombra)
        om = np.zeros_like(z)
        if self.sole:
            for d in list(range(2, 30, 3)) + list(range(32, int(0.85 * R), 6)):
                dx, dy = int(d * 0.55), d
                s = np.zeros_like(z) - 1
                s[dy:, dx:] = chi[:-dy, :z.shape[1] - dx] if dx else chi[:-dy]
                om = np.maximum(om, np.clip((s - d / R - z) * 22, 0, 1))
            om = gaussian_filter(om, 1.4) * 0.46
        else:                                                      # facciata a nord: solo la luce del cielo, ombre morbide
            s = np.zeros_like(z)
            for d in range(4, int(0.6 * R), 6):
                t = np.zeros_like(z) - 1
                t[d:] = chi[:-d]
                s += np.clip((t - z) * 3, 0, 1)
            om = gaussian_filter(np.clip(s / 7, 0, 1), 4) * 0.42
        ao = np.clip(gaussian_filter(z, 0.10 * R) - z, 0, 0.3) * 1.5
        bordo = np.zeros_like(z)
        bordo[1:] = np.clip(z[1:] - z[:-1], -0.12, 0.12)           # spigoli di sopra piu' chiari
        c = self.c * (1 - om)[..., None] * (1 - ao)[..., None] * (1 + gaussian_filter(bordo, 0.8) * 2.2)[..., None]
        if self.sole:
            c[..., 2] *= 1 + om * 0.16                             # ombra un filo azzurra
        r, H, W, v = self.r, self.H, self.W, self.vecchio
        def rumore(sy, sx, giu=4):
            n = gaussian_filter(r.normal(0, 1, (H // giu + 2, W // giu + 2)), (sy * R / giu, sx * R / giu))
            n /= n.std() + 1e-6
            return np.asarray(Image.fromarray(n.astype(np.float32)).resize((W, H), Image.BICUBIC))
        s = 1 + (0.022 * rumore(1.1, 1.6) + 0.018 * rumore(0.22, 0.3) + 0.014 * rumore(0.05, 0.05)) * v
        s -= 0.030 * v * np.clip(rumore(1.6, 0.07) - 0.5, 0, 3)                    # colature
        y = np.arange(H)[::-1, None] / R
        s *= 1 - 0.16 * v * np.exp(-y / 0.55) * (1 + 0.3 * rumore(0.2, 0.6))       # schizzi al piede del muro
        sotto = np.zeros_like(z)
        n = int(0.5 * R)
        sotto[n:] = np.clip(gaussian_filter(chi, 3)[:-n] - 0.12, 0, 0.5)
        s *= 1 - np.clip(gaussian_filter(sotto, (0.35 * R, 3)), 0, 0.4) * 0.35 * v
        c *= (1 + (s - 1) * self.grana)[..., None]
        if self.sole:                                              # nel gioco la facciata si illumina da se': al sole i chiari si bruciano
            grigio = c.mean(-1, keepdims=True)
            c = (grigio + (c - grigio) * 1.22) * 0.86
        c += r.normal(0, 2.2, (H, W, 1)) * self.grana[..., None]
        o = Image.fromarray(np.uint8(np.clip(c, 0, 255)))
        q = FUORI / R
        return o.resize((max(4, round(W * q / 4) * 4), max(4, round(H * q / 4) * 4)), Image.LANCZOS)
