"""Formülden hesaplanan SVG çizimleri.

Her çizim bir fonksiyondur; CIZIMLER sözlüğü ad -> fonksiyon eşler.
build.py çizimleri sayfaya satır içi (inline) SVG olarak gömer; renkler
stil.css'teki .cz sınıflarından gelir.
"""
import math
import re

G = 10.0


# ---------------------------------------------------------------- yardımcılar
def _tx(s):
    """Etiket metni: & < > kaçır, _{..} alt indis, ^{..} üst indis."""
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    s = re.sub(r"_\{([^}]*)\}", r'<tspan baseline-shift="sub" font-size="72%">\1</tspan>', s)
    s = re.sub(r"\^\{([^}]*)\}", r'<tspan baseline-shift="super" font-size="72%">\1</tspan>', s)
    return s


class Cizim:
    def __init__(self, xmin, xmax, ymin, ymax, w=460, h=None, kenar=(44, 14, 14, 34), esit=False):
        self.xmin, self.xmax, self.ymin, self.ymax = xmin, xmax, ymin, ymax
        self.l, self.t, self.r, self.b = kenar
        self.w = w
        self.sx = (w - self.l - self.r) / (xmax - xmin)
        if esit:
            self.sy = self.sx
            h = self.sy * (ymax - ymin) + self.t + self.b
        elif h is None:
            h = 260
        self.h = h
        self.sy = (h - self.t - self.b) / (ymax - ymin) if not esit else self.sy
        self.p = []

    # koordinat dönüşümü
    def X(self, x):
        return self.l + (x - self.xmin) * self.sx

    def Y(self, y):
        return self.t + (self.ymax - y) * self.sy

    def _pts(self, pts):
        return " ".join(f"{self.X(x):.1f},{self.Y(y):.1f}" for x, y in pts)

    # çizim öğeleri
    def cizgi(self, pts, k="k0", kalin=2.0, kesik=False):
        da = ' stroke-dasharray="5 4"' if kesik else ""
        self.p.append(f'<polyline points="{self._pts(pts)}" class="{k}" fill="none" '
                      f'stroke-width="{kalin}" stroke-linejoin="round" stroke-linecap="round"{da}/>')

    def egri(self, f, a, b, n=300, **kw):
        self.cizgi([(a + (b - a) * i / n, f(a + (b - a) * i / n)) for i in range(n + 1)], **kw)

    def parametrik(self, fx, fy, t0, t1, n=300, **kw):
        ts = [t0 + (t1 - t0) * i / n for i in range(n + 1)]
        self.cizgi([(fx(t), fy(t)) for t in ts], **kw)

    def alan(self, pts, d="a1"):
        self.p.append(f'<polygon points="{self._pts(pts)}" class="{d}" stroke="none"/>')

    def cokgen(self, pts, k="k0", d="bos", kalin=1.6, kesik=False):
        da = ' stroke-dasharray="5 4"' if kesik else ""
        self.p.append(f'<polygon points="{self._pts(pts)}" class="{k} {d}" stroke-width="{kalin}"'
                      f' stroke-linejoin="round"{da}/>')

    def kutu(self, x, y, w, h, k="k0", d="beyaz", kalin=1.6, kesik=False):
        self.cokgen([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], k, d, kalin, kesik)

    def ok(self, x0, y0, x1, y1, k="k1", kalin=2.4, bas=10, kesik=False):
        X0, Y0, X1, Y1 = self.X(x0), self.Y(y0), self.X(x1), self.Y(y1)
        L = math.hypot(X1 - X0, Y1 - Y0)
        if L < 1e-6:
            return
        ux, uy = (X1 - X0) / L, (Y1 - Y0) / L
        bas = min(bas, L * 0.6)
        gen = bas * 0.42 + kalin * 0.5
        bx, by = X1 - ux * bas, Y1 - uy * bas
        da = ' stroke-dasharray="5 4"' if kesik else ""
        d = "d" + k[1:]
        self.p.append(f'<line x1="{X0:.1f}" y1="{Y0:.1f}" x2="{bx + ux * 1.5:.1f}" y2="{by + uy * 1.5:.1f}" '
                      f'class="{k}" stroke-width="{kalin}" stroke-linecap="round"{da}/>')
        self.p.append(f'<polygon points="{X1:.1f},{Y1:.1f} {bx - uy * gen:.1f},{by + ux * gen:.1f} '
                      f'{bx + uy * gen:.1f},{by - ux * gen:.1f}" class="{d}"/>')

    def metin(self, x, y, s, cls="v", hiza="middle", dx=0, dy=0, px=False, don=0):
        X = x if px else self.X(x)
        Y = y if px else self.Y(y)
        X, Y = X + dx, Y + dy
        rot = f' transform="rotate({don} {X:.1f} {Y:.1f})"' if don else ""
        self.p.append(f'<text x="{X:.1f}" y="{Y:.1f}" class="{cls}" text-anchor="{hiza}" '
                      f'dominant-baseline="middle"{rot}>{_tx(s)}</text>')

    def nokta(self, x, y, r=3.6, d="d0"):
        self.p.append(f'<circle cx="{self.X(x):.1f}" cy="{self.Y(y):.1f}" r="{r}" class="{d}"/>')

    def daire(self, cx, cy, r, k="k0", d="bos", kalin=1.6, kesik=False):
        da = ' stroke-dasharray="5 4"' if kesik else ""
        self.p.append(f'<ellipse cx="{self.X(cx):.1f}" cy="{self.Y(cy):.1f}" rx="{r * self.sx:.1f}" '
                      f'ry="{r * self.sy:.1f}" class="{k} {d}" stroke-width="{kalin}"{da}/>')

    def yay(self, cx, cy, r, a0, a1, k="k0", kalin=1.4, kesik=False, n=60):
        a0, a1 = math.radians(a0), math.radians(a1)
        self.cizgi([(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n))
                    for i in range(n + 1)], k=k, kalin=kalin, kesik=kesik)

    def eksen(self, xet="", yet="", xt=(), yt=(), x0=None, y0=None, izgara=False, oklu=True):
        """xt / yt: değerler ya da (değer, etiket) çiftleri."""
        x0 = self.xmin if x0 is None else x0
        y0 = 0 if (y0 is None and self.ymin <= 0 <= self.ymax) else (self.ymin if y0 is None else y0)
        if izgara:
            for v in xt:
                v = v[0] if isinstance(v, tuple) else v
                self.cizgi([(v, self.ymin), (v, self.ymax)], k="kiz", kalin=0.8)
            for v in yt:
                v = v[0] if isinstance(v, tuple) else v
                self.cizgi([(self.xmin, v), (self.xmax, v)], k="kiz", kalin=0.8)
        if oklu:
            self.ok(self.xmin, y0, self.xmax, y0, k="k9", kalin=1.3, bas=8)
            self.ok(x0, self.ymin, x0, self.ymax, k="k9", kalin=1.3, bas=8)
        for v in xt:
            v, e = v if isinstance(v, tuple) else (v, _sayi(v))
            self.p.append(f'<line x1="{self.X(v):.1f}" y1="{self.Y(y0) - 3:.1f}" x2="{self.X(v):.1f}" '
                          f'y2="{self.Y(y0) + 3:.1f}" class="k9" stroke-width="1.2"/>')
            if e:
                self.metin(v, y0, e, cls="s", dy=13)
        for v in yt:
            v, e = v if isinstance(v, tuple) else (v, _sayi(v))
            self.p.append(f'<line x1="{self.X(x0) - 3:.1f}" y1="{self.Y(v):.1f}" x2="{self.X(x0) + 3:.1f}" '
                          f'y2="{self.Y(v):.1f}" class="k9" stroke-width="1.2"/>')
            if e:
                self.metin(x0, v, e, cls="s", hiza="end", dx=-7)
        if xet:
            self.metin(self.xmax, y0, xet, cls="t", hiza="end", dy=-11)
        if yet:
            self.metin(x0, self.ymax, yet, cls="t", hiza="start", dx=9, dy=4)

    def govde(self):
        return self.w, self.h, "\n".join(self.p)

    def svg(self, baslik=""):
        return _svg(self.w, self.h, "\n".join(self.p), baslik)


def _sayi(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s.replace("-", "−")


def _svg(w, h, govde, baslik=""):
    t = f"<title>{_tx(baslik)}</title>" if baslik else ""
    return (f'<svg class="cz" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" '
            f'xmlns="http://www.w3.org/2000/svg" role="img">{t}{govde}</svg>')


def yan_yana(*cizimler, bosluk=16, baslik=""):
    x, H, parca = 0, 0, []
    for c in cizimler:
        w, h, g = c.govde()
        parca.append(f'<g transform="translate({x:.1f},0)">{g}</g>')
        x += w + bosluk
        H = max(H, h)
    return _svg(x - bosluk, H, "\n".join(parca), baslik)


def alt_alta(*cizimler, bosluk=6, baslik=""):
    y, W, parca = 0, 0, []
    for c in cizimler:
        w, h, g = c.govde()
        parca.append(f'<g transform="translate(0,{y:.1f})">{g}</g>')
        y += h + bosluk
        W = max(W, w)
    return _svg(W, y - bosluk, "\n".join(parca), baslik)


def _birim(a):
    a = math.radians(a)
    return math.cos(a), math.sin(a)


# ===================================================== Ünite 1: birimler, vektörler
def vektor_bilesen():
    c = Cizim(-0.6, 6.2, -0.7, 3.7, w=440, esit=True, kenar=(8, 8, 8, 8))
    c.ok(-0.5, 0, 6.0, 0, "k9", 1.3, 8)
    c.ok(0, -0.6, 0, 3.6, "k9", 1.3, 8)
    c.metin(6.0, 0, "x", cls="v s", dy=14)
    c.metin(0, 3.55, "y", cls="v s", dx=-12)
    c.cizgi([(0, 3), (4, 3)], "k9", 1.2, kesik=True)
    c.ok(0, 0, 4, 0, "k2", 2.6)
    c.ok(4, 0, 4, 3, "k3", 2.6)
    c.ok(0, 0, 4, 3, "k1", 3.2, 12)
    c.yay(0, 0, 0.9, 0, 36.87, "k0", 1.3)
    c.metin(1.15, 0.36, "θ")
    c.metin(1.85, 1.72, "A", cls="v c1")
    c.metin(2.0, -0.38, "A_{x} = A cos θ", cls="v c2")
    c.metin(4.15, 1.5, "A_{y} = A sin θ", cls="v c3", hiza="start")
    return c.svg("Vektör ve bileşenleri")


def vektor_toplama():
    A, B = (3.0, 1.0), (1.0, 2.5)
    R = (A[0] + B[0], A[1] + B[1])
    a = Cizim(-0.4, 4.6, -0.8, 3.9, w=280, esit=True, kenar=(6, 6, 6, 6))
    a.ok(0, 0, *A, "k1", 2.8)
    a.ok(A[0], A[1], R[0], R[1], "k2", 2.8)
    a.ok(0, 0, *R, "k3", 3.0)
    a.metin(1.6, 0.2, "A", cls="v c1")
    a.metin(3.85, 2.1, "B", cls="v c2")
    a.metin(1.6, 2.0, "R = A + B", cls="v c3", hiza="end")
    a.metin(2.1, -0.55, "(a) uç uca ekleme", cls="t")
    b = Cizim(-0.4, 4.6, -0.8, 3.9, w=280, esit=True, kenar=(6, 6, 6, 6))
    b.cizgi([(A[0], A[1]), R], "k2", 1.4, kesik=True)
    b.cizgi([(B[0], B[1]), R], "k1", 1.4, kesik=True)
    b.ok(0, 0, *A, "k1", 2.8)
    b.ok(0, 0, *B, "k2", 2.8)
    b.ok(0, 0, *R, "k3", 3.0)
    b.metin(1.6, 0.2, "A", cls="v c1")
    b.metin(0.25, 1.4, "B", cls="v c2")
    b.metin(2.75, 2.75, "R", cls="v c3")
    b.metin(2.1, -0.55, "(b) paralelkenar", cls="t")
    return yan_yana(a, b, bosluk=24, baslik="Vektör toplama")


def skaler_carpim():
    c = Cizim(-0.4, 5.0, -0.9, 3.2, w=420, esit=True, kenar=(6, 6, 6, 6))
    ua = _birim(10)
    A = (4.5 * ua[0], 4.5 * ua[1])
    Bt = (3.2 * math.cos(math.radians(55)), 3.2 * math.sin(math.radians(55)))
    proj = 3.2 * math.cos(math.radians(45))
    F = (proj * ua[0], proj * ua[1])
    c.cizgi([Bt, F], "k9", 1.2, kesik=True)
    c.ok(0, 0, *A, "k1", 3.0)
    c.ok(0, 0, *Bt, "k2", 3.0)
    off = (math.sin(math.radians(10)) * 0.16, -math.cos(math.radians(10)) * 0.16)
    c.cizgi([(off[0], off[1]), (F[0] + off[0], F[1] + off[1])], "k3", 4.0)
    c.yay(0, 0, 0.8, 10, 55, "k0", 1.3)
    c.metin(0.95 * math.cos(math.radians(32)), 0.95 * math.sin(math.radians(32)), "θ")
    c.metin(A[0] + 0.15, A[1] + 0.05, "A", cls="v c1", hiza="start")
    c.metin(Bt[0] - 0.12, Bt[1] + 0.12, "B", cls="v c2", hiza="end")
    m = (F[0] / 2 + 0.25, F[1] / 2 - 0.5)
    c.metin(*m, "B cos θ", cls="v c3")
    return c.svg("Skaler çarpım ve izdüşüm")


# ===================================================== Ünite 2: doğrusal hareket
def xva_grafik():
    T = [0, 1, 2, 3, 4, 5, 6]
    x = Cizim(0, 6.6, -6, 14, w=460, h=170, kenar=(48, 10, 14, 20))
    x.cizgi([(2, -6), (2, 14)], "k9", 1, kesik=True)
    x.eksen("t (s)", "x (m)", xt=[(t, "") for t in T], yt=[-4, 4, 8, 12])
    x.egri(lambda t: -4 * t + t * t, 0, 6, k="k1", kalin=2.6)
    x.nokta(2, -4, d="d1")
    x.metin(2.2, -4.4, "en küçük x: dönüş anı", cls="t", hiza="start")
    v = Cizim(0, 6.6, -6, 10, w=460, h=150, kenar=(48, 8, 14, 20))
    v.cizgi([(2, -6), (2, 10)], "k9", 1, kesik=True)
    v.eksen("t (s)", "v (m/s)", xt=[(t, "") for t in T], yt=[-4, 4, 8])
    v.egri(lambda t: -4 + 2 * t, 0, 6, k="k3", kalin=2.6)
    v.nokta(2, 0, d="d3")
    v.metin(2.25, 1.3, "v = 0", cls="v", hiza="start")
    v.metin(4.4, 3.2, "eğim = a", cls="t c3", hiza="start")
    a = Cizim(0, 6.6, -1.5, 3.5, w=460, h=110, kenar=(48, 8, 14, 28))
    a.cizgi([(2, -1.5), (2, 3.5)], "k9", 1, kesik=True)
    a.eksen("t (s)", "a (m/s²)", xt=T, yt=[2])
    a.cizgi([(0, 2), (6, 2)], "k2", 2.6)
    return alt_alta(x, v, a, baslik="Sabit ivmeli hareketin x–t, v–t, a–t grafikleri")


def serbest_dusme():
    v0 = 20.0
    tt = 2 * v0 / G
    y = Cizim(0, 4.6, 0, 24, w=290, h=230, kenar=(42, 10, 12, 26))
    y.eksen("t (s)", "y (m)", xt=[1, 2, 3, 4], yt=[5, 10, 15, 20])
    y.egri(lambda t: v0 * t - G / 2 * t * t, 0, tt, k="k1", kalin=2.6)
    y.nokta(v0 / G, v0 ** 2 / (2 * G), d="d1")
    y.metin(v0 / G, v0 ** 2 / (2 * G) + 1.8, "tepe: v = 0", cls="t")
    v = Cizim(0, 4.6, -24, 24, w=290, h=230, kenar=(42, 10, 12, 26))
    v.eksen("t (s)", "v (m/s)", xt=[1, 2, 3, 4], yt=[-20, -10, 10, 20])
    v.egri(lambda t: v0 - G * t, 0, tt, k="k3", kalin=2.6)
    v.nokta(v0 / G, 0, d="d3")
    v.metin(2.3, 6, "eğim = −g", cls="t c3", hiza="start")
    return yan_yana(y, v, bosluk=18, baslik="Yukarı atılan cismin y–t ve v–t grafiği")


def vt_alan():
    c = Cizim(0, 5, 0, 10, w=400, h=230, kenar=(42, 10, 12, 26))
    f = lambda t: 2 + 1.5 * t
    c.alan([(0, 0)] + [(t / 10, f(t / 10)) for t in range(41)] + [(4, 0)], "a3")
    c.eksen("t (s)", "v (m/s)", xt=[1, 2, 3, 4], yt=[2, 4, 6, 8])
    c.egri(f, 0, 4.6, k="k3", kalin=2.6)
    c.cizgi([(4, 0), (4, f(4))], "k3", 1.2, kesik=True)
    c.metin(2, 2.4, "alan = Δx = 20 m", cls="t")
    c.metin(0.25, 6.8, "v = 2 + 1.5t", cls="v c3", hiza="start")
    return c.svg("v–t grafiğinin altındaki alan yer değiştirmedir")


# ===================================================== Ünite 3: iki boyutta hareket
def egik_atis_acilar():
    v0 = 20.0
    c = Cizim(-1, 45, -2.5, 22, w=540, esit=True, kenar=(10, 8, 10, 8))
    c.ok(-1, 0, 44.5, 0, "k9", 1.3, 8)
    renk = {15: "k5", 30: "k4", 45: "k1", 60: "k3", 75: "k2"}
    for aci, k in renk.items():
        a = math.radians(aci)
        T = 2 * v0 * math.sin(a) / G
        c.parametrik(lambda t: v0 * math.cos(a) * t, lambda t: v0 * math.sin(a) * t - G / 2 * t * t,
                     0, T, k=k, kalin=2.3)
        H = (v0 * math.sin(a)) ** 2 / (2 * G)
        c.metin(v0 * math.cos(a) * T / 2, H + 1.0, f"{aci}°", cls="t c" + k[1:])
    for aci in (15, 30, 45):
        R = v0 ** 2 * math.sin(math.radians(2 * aci)) / G
        c.nokta(R, 0, d="d0")
        c.metin(R, 0, _sayi(round(R, 1)) + " m", cls="s", dy=13)
    return c.svg("v₀ = 20 m/s ile farklı açılarda eğik atış")


def egik_atis_bilesen():
    v0, aci = 20.0, 50
    a = math.radians(aci)
    vx, vy0 = v0 * math.cos(a), v0 * math.sin(a)
    T = 2 * vy0 / G
    c = Cizim(-2, 44, -2.5, 19.5, w=540, esit=True, kenar=(8, 8, 8, 8))
    c.ok(-2, 0, 43.5, 0, "k9", 1.3, 8)
    c.parametrik(lambda t: vx * t, lambda t: vy0 * t - G / 2 * t * t, 0, T, k="k9", kalin=1.6, kesik=True)
    s = 0.36
    for i, t in enumerate([0, T / 4, T / 2, 3 * T / 4, T]):
        px, py = vx * t, vy0 * t - G / 2 * t * t
        vy = vy0 - G * t
        if abs(vy) > 0.1:
            c.ok(px, py, px, py + vy * s, "k3", 2.0, 8)
        c.ok(px, py, px + vx * s, py, "k2", 2.0, 8)
        c.ok(px, py, px + vx * s, py + vy * s, "k1", 2.6, 10)
        c.nokta(px, py, 3, "d0")
    c.metin(vx * s + 0.4, vy0 * s + 0.6, "v_{0}", cls="v c1", hiza="start")
    c.metin(vx * 0.36 / 2, -1.2, "v_{x}", cls="v c2")
    c.metin(-0.5, vy0 * 0.36 / 2, "v_{y}", cls="v c3", hiza="end")
    c.metin(vx * T / 2, vy0 ** 2 / (2 * G) + 1.4, "tepede v_{y} = 0", cls="t")
    return c.svg("Eğik atışta hız vektörü ve bileşenleri")


def merkezcil():
    c = Cizim(-3.6, 3.6, -3.2, 3.4, w=360, esit=True, kenar=(6, 6, 6, 6))
    r = 2.2
    c.daire(0, 0, r, "k9", kalin=1.4)
    c.nokta(0, 0, 3, "d0")
    for i, aci in enumerate((35, 155, 265)):
        ux, uy = _birim(aci)
        px, py = r * ux, r * uy
        c.ok(px, py, px - 1.3 * uy, py + 1.3 * ux, "k1", 2.6)
        c.ok(px, py, px - 0.95 * ux, py - 0.95 * uy, "k2", 2.6)
        c.nokta(px, py, 4, "d0")
    ux, uy = _birim(35)
    c.metin(r * ux - 1.3 * uy + 0.15, r * uy + 1.3 * ux + 0.1, "v", cls="v c1", hiza="start")
    c.metin(r * ux - 0.55 * ux + 0.05, r * uy - 0.55 * uy - 0.35, "a_{r}", cls="v c2")
    c.cizgi([(0, 0), (r * math.cos(math.radians(265)), r * math.sin(math.radians(265)))], "k9", 1.1, kesik=True)
    c.metin(-0.35, -1.0, "r", cls="v")
    c.yay(0, 0, 2.75, 95, 130, "k0", 1.4)
    c.ok(2.75 * math.cos(math.radians(125)), 2.75 * math.sin(math.radians(125)),
         2.75 * math.cos(math.radians(133)), 2.75 * math.sin(math.radians(133)), "k0", 1.4, 8)
    return c.svg("Düzgün dairesel harekette hız ve merkezcil ivme")


def bagil_hareket():
    c = Cizim(-0.3, 6.6, -0.8, 4.7, w=440, esit=True, kenar=(6, 6, 6, 6))
    c.alan([(-0.3, 0), (6.6, 0), (6.6, 4), (-0.3, 4)], "a1")
    c.cizgi([(-0.3, 0), (6.6, 0)], "k0", 2)
    c.cizgi([(-0.3, 4), (6.6, 4)], "k0", 2)
    for yy in (0.8, 2.0, 3.2):
        for xx in (4.6, 5.6):
            c.ok(xx, yy, xx + 0.6, yy, "k9", 1.1, 6)
    S = (1.0, 0.0)
    c.cizgi([S, (1 + 4 * 2 / 3, 4)], "k3", 1.2, kesik=True)
    c.ok(S[0], S[1], 1.0, 3.0, "k1", 2.8)
    c.ok(1.0, 3.0, 3.0, 3.0, "k2", 2.8)
    c.ok(S[0], S[1], 3.0, 3.0, "k3", 3.0)
    c.metin(0.85, 1.5, "v_{kayık/su}", cls="v c1", hiza="end")
    c.metin(2.0, 3.35, "v_{su/yer}", cls="v c2")
    c.metin(2.35, 1.2, "v_{kayık/yer}", cls="v c3", hiza="start")
    c.metin(1.0, -0.45, "kalkış", cls="t")
    c.metin(1 + 8 / 3, 4.35, "varış", cls="t")
    return c.svg("Akıntılı nehirde kayık: bağıl hız")


# ===================================================== Ünite 4: Newton yasaları
def egik_duzlem():
    th = 30
    u = _birim(th)
    n = (-u[1], u[0])
    c = Cizim(-0.4, 7.0, -0.7, 5.6, w=440, esit=True, kenar=(6, 6, 6, 6))
    c.cokgen([(0, 0), (6.4, 0), (6.4, 6.4 * math.tan(math.radians(th)))], "k0", "a9", 1.6)
    s = 3.4
    P = (s * u[0], s * u[1])
    kose = [(P[0] + a * u[0] + b * n[0], P[1] + a * u[1] + b * n[1]) for a, b in
            ((-0.55, 0), (0.55, 0), (0.55, 1.1), (-0.55, 1.1))]
    c.cokgen(kose, "k0", "beyaz", 1.6)
    C = (P[0] + 0.55 * n[0], P[1] + 0.55 * n[1])
    mg = 2.3
    msin, mcos = mg * math.sin(math.radians(th)), mg * math.cos(math.radians(th))
    c.ok(C[0], C[1], C[0] - msin * u[0], C[1] - msin * u[1], "k2", 1.6, 8, kesik=True)
    c.ok(C[0], C[1], C[0] - mcos * n[0], C[1] - mcos * n[1], "k2", 1.6, 8, kesik=True)
    c.ok(C[0], C[1], C[0], C[1] - mg, "k2", 2.8)
    c.ok(C[0], C[1], C[0] + mcos * n[0], C[1] + mcos * n[1], "k1", 2.8)
    c.ok(C[0], C[1], C[0] + msin * u[0], C[1] + msin * u[1], "k3", 2.8)
    c.nokta(*C, 3, "d0")
    c.metin(C[0] + 0.12, C[1] - mg - 0.1, "mg", cls="v c2", hiza="start")
    c.metin(C[0] + mcos * n[0] - 0.12, C[1] + mcos * n[1], "N", cls="v c1", hiza="end")
    c.metin(C[0] + msin * u[0] + 0.1, C[1] + msin * u[1] + 0.25, "f_{s}", cls="v c3", hiza="start")
    c.metin(C[0] - msin * u[0] - 0.15, C[1] - msin * u[1] + 0.2, "mg sin θ", cls="v c2", hiza="end")
    c.metin(C[0] - mcos * n[0] + 0.25, C[1] - mcos * n[1] - 0.2, "mg cos θ", cls="v c2", hiza="start")
    c.yay(0, 0, 1.2, 0, th, "k0", 1.3)
    c.metin(1.5, 0.35, "θ")
    return c.svg("Eğik düzlemdeki blok için serbest cisim diyagramı")


def atwood():
    c = Cizim(-3, 3, -0.4, 5.6, w=320, esit=True, kenar=(6, 6, 6, 6))
    c.cizgi([(-1.4, 5.4), (1.4, 5.4)], "k0", 2.4)
    c.cizgi([(0, 5.4), (0, 4.0)], "k0", 1.6)
    c.daire(0, 4.0, 0.8, "k0", "beyaz", 2)
    c.nokta(0, 4.0, 2.5, "d0")
    c.cizgi([(-0.8, 4.0), (-0.8, 2.0)], "k0", 1.6)
    c.cizgi([(0.8, 4.0), (0.8, 2.6)], "k0", 1.6)
    c.kutu(-1.25, 1.1, 0.9, 0.9, "k0", "beyaz")
    c.kutu(0.25, 1.5, 1.1, 1.1, "k0", "beyaz")
    c.metin(-0.8, 1.55, "m_{1}", cls="v")
    c.metin(0.8, 2.05, "m_{2}", cls="v")
    c.ok(-0.8, 2.0, -0.8, 3.1, "k1", 2.4)
    c.ok(0.8, 2.6, 0.8, 3.7, "k1", 2.4)
    c.metin(-0.95, 2.8, "T", cls="v c1", hiza="end")
    c.metin(0.95, 3.3, "T", cls="v c1", hiza="start")
    c.ok(-0.8, 1.1, -0.8, 0.1, "k2", 2.4)
    c.ok(0.8, 1.5, 0.8, 0.1, "k2", 2.4)
    c.metin(-0.95, 0.45, "m_{1}g", cls="v c2", hiza="end")
    c.metin(0.95, 0.5, "m_{2}g", cls="v c2", hiza="start")
    c.ok(-2.0, 1.0, -2.0, 2.0, "k3", 2.0, 8)
    c.ok(2.0, 2.4, 2.0, 1.4, "k3", 2.0, 8)
    c.metin(-2.15, 1.5, "a", cls="v c3", hiza="end")
    c.metin(2.15, 1.9, "a", cls="v c3", hiza="start")
    return c.svg("Atwood makinesi (m₂ > m₁)")


def surtunme_grafik():
    c = Cizim(0, 11, 0, 8, w=440, h=230, kenar=(52, 10, 14, 22))
    c.eksen("uygulanan F", "sürtünme f", xt=[], yt=[])
    c.cizgi([(0, 0), (6, 6)], "k3", 2.6)
    c.cizgi([(6, 6), (6, 4)], "k9", 1.2, kesik=True)
    c.cizgi([(6, 4), (10.6, 4)], "k2", 2.6)
    c.cizgi([(0, 6), (6, 6)], "k9", 1, kesik=True)
    c.cizgi([(0, 4), (6, 4)], "k9", 1, kesik=True)
    c.metin(0, 6, "μ_{s}N", cls="v", hiza="end", dx=-4)
    c.metin(0, 4, "μ_{k}N", cls="v", hiza="end", dx=-4)
    c.metin(3.7, 2.2, "statik: f_{s} = F", cls="t c3", hiza="start")
    c.metin(8.3, 4.6, "kinetik: f_{k} = μ_{k}N", cls="t c2")
    c.metin(6.1, 6.6, "kayma başlar", cls="t", hiza="start")
    return c.svg("Uygulanan kuvvete karşı sürtünme kuvveti")


# ===================================================== Ünite 5: iş ve enerji
def is_acili_kuvvet():
    c = Cizim(-0.4, 6.4, -1.1, 2.4, w=460, esit=True, kenar=(6, 6, 6, 6))
    c.alan([(-0.4, -0.18), (6.4, -0.18), (6.4, 0), (-0.4, 0)], "a9")
    c.cizgi([(-0.4, 0), (6.4, 0)], "k0", 1.6)
    c.kutu(0, 0, 1.2, 0.9, "k9", "bos", 1.2, kesik=True)
    c.kutu(3.2, 0, 1.2, 0.9, "k0", "beyaz")
    C = (3.8, 0.45)
    u = _birim(30)
    L = 1.9
    c.cizgi([(C[0] + L * u[0], C[1]), (C[0] + L * u[0], C[1] + L * u[1])], "k9", 1, kesik=True)
    c.ok(C[0], C[1], C[0] + L * u[0], C[1], "k1", 1.8, 8, kesik=True)
    c.ok(C[0], C[1], C[0] + L * u[0], C[1] + L * u[1], "k1", 2.8)
    c.yay(C[0], C[1], 0.7, 0, 30, "k0", 1.2)
    c.metin(C[0] + 0.88, C[1] + 0.2, "θ", hiza="start")
    c.metin(C[0] + L * u[0] + 0.1, C[1] + L * u[1], "F", cls="v c1", hiza="start")
    c.metin(C[0] + L * u[0] / 2 + 0.3, C[1] - 0.25, "F cos θ", cls="v c1")
    c.ok(0.6, -0.6, 3.8, -0.6, "k3", 2.2, 9)
    c.metin(2.2, -0.88, "d", cls="v c3")
    return c.svg("Yatayla θ açısı yapan kuvvetin işi")


def yay_alan():
    k, xm = 1.0, 6.0
    c = Cizim(0, 7.4, 0, 7.6, w=380, h=240, kenar=(40, 10, 14, 26))
    c.alan([(0, 0), (xm, 0), (xm, k * xm)], "a4")
    c.eksen("x", "F_{uyg}", xt=[(xm, "x_{m}")], yt=[(k * xm, "kx_{m}")])
    c.egri(lambda x: k * x, 0, 7.0, k="k4", kalin=2.6)
    c.cizgi([(xm, 0), (xm, k * xm)], "k4", 1.2, kesik=True)
    c.cizgi([(0, k * xm), (xm, k * xm)], "k9", 1, kesik=True)
    c.metin(3.9, 1.6, "W = ½ k x_{m}^{2}", cls="v")
    c.metin(6.0, 7.3, "eğim = k", cls="t c4", hiza="end")
    return c.svg("Yayı germek için yapılan iş: üçgenin alanı")


def enerji_diyagrami():
    k, A = 2.0, 2.0
    E = 0.5 * k * A * A
    c = Cizim(-3.2, 3.2, -0.6, 7.2, w=440, h=260, kenar=(10, 8, 10, 24))
    c.alan([(-3.2, 0), (-A, 0), (-A, 7.2), (-3.2, 7.2)], "a9")
    c.alan([(A, 0), (3.2, 0), (3.2, 7.2), (A, 7.2)], "a9")
    c.eksen("x", "enerji", xt=[(-A, "−A"), (0, "0"), (A, "A")], yt=[], x0=0)
    c.egri(lambda x: 0.5 * k * x * x, -2.65, 2.65, k="k1", kalin=2.6)
    c.cizgi([(-A, E), (A, E)], "k2", 2.2)
    c.metin(-A - 0.1, E + 0.35, "E = ½kA^{2}", cls="v c2", hiza="end")
    x1 = 1.05
    U1 = 0.5 * k * x1 * x1
    c.cizgi([(x1, 0), (x1, U1)], "k1", 3.4)
    c.cizgi([(x1, U1), (x1, E)], "k3", 3.4)
    c.metin(x1 + 0.12, U1 / 2, "U", cls="v c1", hiza="start")
    c.metin(x1 + 0.12, (U1 + E) / 2, "K", cls="v c3", hiza="start")
    for s in (-1, 1):
        c.nokta(s * A, E, 4, "d2")
    c.metin(2.6, 5.2, "U(x) = ½kx^{2}", cls="v c1", hiza="end")
    c.metin(-2.6, 6.6, "yasak", cls="t s")
    c.metin(2.6, 6.6, "yasak", cls="t s")
    return c.svg("Yay–kütle sisteminin enerji diyagramı")


# ===================================================== Ünite 6: momentum
def itme_grafik():
    tau, Fm = 4.0, 10.0
    f = lambda t: Fm * math.sin(math.pi * t / tau) ** 2
    c = Cizim(0, 5.2, 0, 12, w=420, h=230, kenar=(40, 10, 14, 26))
    c.alan([(0, 0)] + [(tau * i / 100, f(tau * i / 100)) for i in range(101)] + [(tau, 0)], "a1")
    c.eksen("t (ms)", "F (kN)", xt=[1, 2, 3, 4], yt=[5, 10])
    c.egri(f, 0, tau, k="k1", kalin=2.6)
    c.cizgi([(0, 5), (tau, 5), (tau, 0)], "k2", 1.6, kesik=True)
    c.metin(2, 2.6, "J = alan", cls="t")
    c.metin(4.1, 5.6, "F_{ort}", cls="v c2", hiza="start")
    return c.svg("Çarpışma sırasında kuvvet–zaman grafiği")


def esnek_carpisma():
    c = Cizim(0, 5.6, -1.25, 2.35, w=460, h=250, kenar=(40, 10, 14, 26))
    c.eksen("m_{1}/m_{2}", "", xt=[1, 2, 3, 4, 5], yt=[-1, 1, 2], izgara=False)
    c.cizgi([(0, 1), (5.3, 1)], "k9", 1, kesik=True)
    c.cizgi([(0, 2), (5.3, 2)], "k9", 1, kesik=True)
    c.cizgi([(1, -1.2), (1, 2.2)], "k9", 1, kesik=True)
    c.egri(lambda x: (x - 1) / (x + 1), 0, 5.3, k="k1", kalin=2.6)
    c.egri(lambda x: 2 * x / (x + 1), 0, 5.3, k="k2", kalin=2.6)
    c.metin(3.0, 0.2, "v_{1s} / v_{1i}", cls="v c1")
    c.metin(3.0, 1.8, "v_{2s} / v_{1i}", cls="v c2")
    c.metin(1.08, -0.9, "eşit kütle: hızlar takas edilir", cls="t", hiza="start")
    c.nokta(1, 0, d="d1")
    c.nokta(1, 1, d="d2")
    return c.svg("Durgun hedefle esnek çarpışmada son hızlar")


def kutle_merkezi():
    m = [(1, 0, 0), (2, 4, 0), (3, 2, 3)]
    M = sum(k for k, _, _ in m)
    xc = sum(k * x for k, x, _ in m) / M
    yc = sum(k * y for k, _, y in m) / M
    c = Cizim(-0.8, 5.0, -0.9, 3.9, w=400, esit=True, kenar=(6, 6, 6, 6))
    c.ok(-0.7, 0, 4.9, 0, "k9", 1.1, 7)
    c.ok(0, -0.8, 0, 3.8, "k9", 1.1, 7)
    for k, x, y in m:
        c.cizgi([(xc, yc), (x, y)], "k9", 1, kesik=True)
    for k, x, y in m:
        c.daire(x, y, 0.2 * math.sqrt(k), "k1", "beyaz", 2)
        r = 0.2 * math.sqrt(k) * c.sx + 11
        c.metin(x, y, f"{k} kg", cls="t c1", dy=-r if y > 1 else r)
    c.daire(xc, yc, 0.16, "k2", "beyaz", 2)
    c.cizgi([(xc - 0.16, yc), (xc + 0.16, yc)], "k2", 1.6)
    c.cizgi([(xc, yc - 0.16), (xc, yc + 0.16)], "k2", 1.6)
    c.metin(xc + 0.28, yc + 0.05, "KM (2.33 ; 1.5)", cls="t c2", hiza="start")
    return c.svg("Üç noktasal kütlenin kütle merkezi")


# ===================================================== Ünite 7: dönme
def acisal_dogrusal():
    r, th = 2.4, 50
    c = Cizim(-1.0, 4.4, -0.8, 4.4, w=380, esit=True, kenar=(6, 6, 6, 6))
    c.yay(0, 0, r, -20, 110, "k9", 1.4)
    c.cizgi([(0, 0), (r + 0.6, 0)], "k9", 1.1, kesik=True)
    c.yay(0, 0, r, 0, th, "k4", 4.0)
    u = _birim(th)
    P = (r * u[0], r * u[1])
    c.cizgi([(0, 0), P], "k0", 1.6)
    c.nokta(0, 0, 3, "d0")
    c.yay(0, 0, 0.6, 0, th, "k0", 1.2)
    c.metin(0.78 * math.cos(math.radians(25)), 0.78 * math.sin(math.radians(25)), "θ")
    c.metin(r * math.cos(math.radians(22)) + 0.2, r * math.sin(math.radians(22)), "s = rθ", cls="v c4", hiza="start")
    c.metin(0.95 * u[0] - 0.22, 0.95 * u[1] + 0.12, "r", cls="v")
    t = (-u[1], u[0])
    c.ok(P[0], P[1], P[0] + 1.5 * t[0], P[1] + 1.5 * t[1], "k1", 2.6)
    o = (u[0] * 0.2, u[1] * 0.2)
    c.ok(P[0] + o[0], P[1] + o[1], P[0] + o[0] + 0.8 * t[0], P[1] + o[1] + 0.8 * t[1], "k3", 2.2, 8)
    c.ok(P[0], P[1], P[0] - 0.9 * u[0], P[1] - 0.9 * u[1], "k2", 2.4)
    c.nokta(*P, 4, "d0")
    c.metin(P[0] + 1.5 * t[0] - 0.1, P[1] + 1.5 * t[1] + 0.2, "v = rω", cls="v c1", hiza="end")
    c.metin(P[0] + o[0] + 0.8 * t[0] + 0.15, P[1] + o[1] + 0.8 * t[1] + 0.1, "a_{t} = rα", cls="v c3", hiza="start")
    c.metin(P[0] - 0.9 * u[0] + 0.25, P[1] - 0.9 * u[1] - 0.15, "a_{r} = rω^{2}", cls="v c2", hiza="start")
    return c.svg("Dönen cisimde bir noktanın doğrusal büyüklükleri")


def yuvarlanma_hiz():
    R, v, s = 1.6, 1.0, 1.05
    w = v / R
    c = Cizim(-2.6, 4.6, -0.5, 4.0, w=460, esit=True, kenar=(6, 6, 6, 6))
    c.cizgi([(-2.6, 0), (4.6, 0)], "k0", 2)
    c.daire(0, R, R, "k0", "a9", 2)
    for aci in range(0, 360, 45):
        ux, uy = _birim(aci)
        rx, ry = R * ux, R * uy
        vx, vy = v + w * ry, -w * rx
        if math.hypot(vx, vy) < 1e-6:
            c.nokta(rx, R + ry, 4.5, "d2")
            continue
        c.ok(rx, R + ry, rx + s * vx, R + ry + s * vy, "k1", 2.4, 9)
        c.nokta(rx, R + ry, 3, "d0")
    c.ok(0, R, s * v, R, "k2", 2.6, 9)
    c.nokta(0, R, 3, "d0")
    c.cizgi([(0, 0), (0, 2 * R)], "k9", 1, kesik=True)
    c.metin(2 * s * v + 0.15, 2 * R, "2v", cls="v c1", hiza="start")
    c.metin(s * v + 0.12, R + 0.2, "v_{KM}", cls="v c2", hiza="start")
    c.metin(0.15, -0.28, "v = 0 (temas noktası)", cls="t", hiza="start")
    c.metin(R + s * v + 0.15, R - s * v - 0.05, "√2 v", cls="v c1", hiza="start")
    return c.svg("Kaymadan yuvarlanan tekerlekte noktaların hızı")


def tork():
    r, phi = 4.0, 60
    u = _birim(phi)
    P = (r, 0.0)
    c = Cizim(-0.6, 5.8, -3.0, 2.4, w=440, esit=True, kenar=(6, 6, 6, 6))
    c.cizgi([(P[0] - 3.0 * u[0], P[1] - 3.0 * u[1]), (P[0] + 2.2 * u[0], P[1] + 2.2 * u[1])], "k9", 1.1, kesik=True)
    c.cizgi([(0, 0), (r + 1.0, 0)], "k9", 1, kesik=True)
    c.cizgi([(0, 0), P], "k0", 6)
    c.daire(0, 0, 0.2, "k0", "beyaz", 2)
    foot = (P[0] - r * math.cos(math.radians(phi)) * u[0], P[1] - r * math.cos(math.radians(phi)) * u[1])
    c.cizgi([(0, 0), foot], "k4", 2.2)
    ds = 0.22
    c.cizgi([(foot[0] - ds * u[0], foot[1] - ds * u[1]),
             (foot[0] - ds * u[0] - ds * u[1], foot[1] - ds * u[1] + ds * u[0]),
             (foot[0] - ds * u[1], foot[1] + ds * u[0])], "k4", 1.1)
    c.ok(P[0], P[1], P[0] + 2.0 * u[0], P[1] + 2.0 * u[1], "k1", 3.0)
    c.yay(P[0], P[1], 0.6, 0, phi, "k0", 1.2)
    c.metin(P[0] + 0.8, P[1] + 0.3, "φ", hiza="start")
    c.metin(P[0] + 2.0 * u[0] + 0.12, P[1] + 2.0 * u[1], "F", cls="v c1", hiza="start")
    c.metin(2.0, 0.32, "r", cls="v")
    c.metin(foot[0] / 2 - 0.15, foot[1] / 2 - 0.2, "d = r sin φ", cls="v c4", hiza="end")
    c.metin(0, 0, "O", cls="v", dx=-14, dy=-12)
    c.metin(P[0] - 2.6 * u[0] + 0.15, P[1] - 2.6 * u[1], "etki çizgisi", cls="t s", hiza="start")
    return c.svg("Tork ve moment kolu")


# ===================================================== Ünite 8: statik denge
def kiris():
    sk = 0.004
    W, Y, xy = 200, 400, 4.5
    N2 = (W * 3 + Y * xy) / 6
    N1 = W + Y - N2
    c = Cizim(-0.8, 6.8, -2.0, 2.2, w=480, esit=True, kenar=(6, 6, 6, 6))
    c.kutu(0, 0, 6, 0.18, "k0", "a9")
    for x in (0, 6):
        c.cokgen([(x, 0), (x - 0.25, -0.45), (x + 0.25, -0.45)], "k0", "beyaz", 1.4)
    c.kutu(xy - 0.35, 0.18, 0.7, 0.55, "k0", "beyaz")
    c.ok(3, 0.09, 3, 0.09 - W * sk, "k2", 2.6)
    c.ok(xy, 0.45, xy, 0.45 - Y * sk - 0.36, "k2", 2.6)
    c.ok(0, -0.45 - N1 * sk, 0, -0.45, "k1", 2.6)
    c.ok(6, -0.45 - N2 * sk, 6, -0.45, "k1", 2.6)
    c.metin(3.12, 0.09 - W * sk, f"W = {W} N", cls="v c2", hiza="start")
    c.metin(xy + 0.12, 0.45 - Y * sk - 0.3, f"{Y} N", cls="v c2", hiza="start")
    c.metin(0.12, -0.45 - N1 * sk + 0.15, f"N_{{1}} = {N1:.0f} N", cls="v c1", hiza="start")
    c.metin(5.88, -0.45 - N2 * sk + 0.1, f"N_{{2}} = {N2:.0f} N", cls="v c1", hiza="end")
    for x, e in ((3, "3 m"), (xy, "4.5 m"), (6, "6 m")):
        c.cizgi([(0, 1.25 + 0.3 * (x / 1.5 - 2)), (x, 1.25 + 0.3 * (x / 1.5 - 2))], "k9", 1)
        c.cizgi([(x, 1.15 + 0.3 * (x / 1.5 - 2)), (x, 1.35 + 0.3 * (x / 1.5 - 2))], "k9", 1)
        c.metin(x, 1.25 + 0.3 * (x / 1.5 - 2), e, cls="s", hiza="start", dx=5)
    return c.svg("İki desteğe oturan yüklü kiriş")


def merdiven():
    L, th = 5.0, 60
    Bx = L * math.cos(math.radians(th))
    Ty = L * math.sin(math.radians(th))
    Wl = 1.7
    P = Wl / (2 * math.tan(math.radians(th)))
    c = Cizim(-0.7, 4.4, -0.95, 5.2, w=340, esit=True, kenar=(6, 6, 6, 6))
    c.alan([(-0.7, -0.2), (4.4, -0.2), (4.4, 0), (-0.7, 0)], "a9")
    c.alan([(-0.3, 0), (0, 0), (0, 5.2), (-0.3, 5.2)], "a9")
    c.cizgi([(-0.7, 0), (4.4, 0)], "k0", 1.8)
    c.cizgi([(0, 0), (0, 5.2)], "k0", 1.8)
    c.cizgi([(Bx, 0), (0, Ty)], "k0", 5)
    M = (Bx / 2, Ty / 2)
    c.ok(M[0], M[1], M[0], M[1] - Wl, "k2", 2.6)
    c.ok(Bx, 0, Bx, Wl, "k1", 2.6)
    c.ok(Bx, 0, Bx - P, 0, "k3", 2.6, 9)
    c.ok(0, Ty, P, Ty, "k1", 2.6, 9)
    c.metin(M[0] + 0.12, M[1] - Wl + 0.1, "mg", cls="v c2", hiza="start")
    c.metin(Bx + 0.12, Wl - 0.1, "n", cls="v c1", hiza="start")
    c.metin(Bx - P / 2, -0.35, "f", cls="v c3")
    c.metin(P + 0.12, Ty, "P", cls="v c1", hiza="start")
    c.yay(Bx, 0, 0.6, 180 - th, 180, "k0", 1.2)
    c.metin(Bx - 0.8, 0.25, "θ", hiza="end")
    return c.svg("Duvara dayalı merdiven")


def gerilme_zorlanma():
    c = Cizim(0, 1.45, 0, 3.8, w=440, h=250, kenar=(30, 10, 14, 26))
    pts = [(0, 0), (0.2, 2.0)]
    for i in range(1, 41):
        t = i / 40
        pts.append((0.2 + 0.08 * t, 2.0 + 0.4 * math.sin(t * math.pi / 2)))
    for i in range(1, 81):
        t = i / 80
        pts.append((0.28 + 0.72 * t, 2.4 + 0.8 * math.sin(t * math.pi / 2)))
    for i in range(1, 31):
        t = i / 30
        pts.append((1.0 + 0.2 * t, 3.2 - 0.3 * t * t))
    c.alan([(0, 0), (0.2, 2.0), (0.28, 2.4), (0.28, 0)], "a3")
    c.eksen("zorlanma ΔL/L", "gerilme F/A", xt=[], yt=[])
    c.cizgi(pts, "k1", 2.6)
    for (x, y), e, d in (((0.2, 2.0), "orantı sınırı", (0.03, -0.25)),
                         ((0.28, 2.4), "elastik sınır", (0.03, 0.05)),
                         ((1.2, 2.9), "kopma", (0.0, -0.35))):
        c.nokta(x, y, 4, "d1")
        c.metin(x + d[0], y + d[1], e, cls="t", hiza="start" if e != "kopma" else "middle")
    c.metin(0.2, 0.3, "elastik", cls="t c3")
    c.metin(0.75, 2.0, "plastik bölge", cls="t s")
    c.metin(0.17, 1.2, "eğim = Y", cls="t", hiza="start")
    return c.svg("Bir metal tel için gerilme–zorlanma eğrisi")


# ===================================================== Ünite 9: harmonik hareket
def bhh_xva():
    T = 1.0
    w = 2 * math.pi / T
    xt = [(0.25, ""), (0.5, "T/2"), (0.75, ""), (1.0, "T"), (1.5, "3T/2"), (2.0, "2T")]

    def panel(ad, f, k, et, son=False):
        p = Cizim(0, 2.2, -1.35, 1.35, w=460, h=110 if not son else 124, kenar=(54, 8, 14, 8 if not son else 22))
        for t in (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0):
            p.cizgi([(t, -1.3), (t, 1.3)], "kiz", 0.8)
        p.eksen("t" if son else "", ad, xt=xt if son else [(x, "") for x, _ in xt], yt=[(1, et), (-1, "−" + et)])
        p.egri(f, 0, 2.0, k=k, kalin=2.6)
        return p

    x = panel("x", lambda t: math.cos(w * t), "k1", "A")
    v = panel("v", lambda t: -math.sin(w * t), "k3", "ωA")
    a = panel("a", lambda t: -math.cos(w * t), "k2", "ω²A", son=True)
    return alt_alta(x, v, a, baslik="BHH'de x, v ve a (φ = 0)")


def bhh_enerji():
    c = Cizim(0, 1.15, 0, 1.25, w=440, h=220, kenar=(44, 10, 14, 26))
    w = 2 * math.pi
    c.eksen("t", "enerji", xt=[(0.25, "T/4"), (0.5, "T/2"), (0.75, "3T/4"), (1.0, "T")], yt=[(1, "E")])
    c.cizgi([(0, 1), (1.05, 1)], "k0", 2.0)
    c.egri(lambda t: math.cos(w * t) ** 2, 0, 1.0, k="k1", kalin=2.6)
    c.egri(lambda t: math.sin(w * t) ** 2, 0, 1.0, k="k3", kalin=2.6)
    c.metin(0.07, 0.78, "U", cls="v c1")
    c.metin(0.2, 0.78, "K", cls="v c3")
    c.metin(1.06, 1.0, "K + U", cls="v", hiza="start")
    return c.svg("BHH'de kinetik ve potansiyel enerjinin zamanla değişimi")


def sarkac():
    L, th = 4.0, 25
    t = math.radians(th)
    B = (L * math.sin(t), -L * math.cos(t))
    c = Cizim(-2.6, 3.8, -5.9, 0.5, w=380, esit=True, kenar=(6, 6, 6, 6))
    c.cizgi([(-1.0, 0), (1.0, 0)], "k0", 2.4)
    c.cizgi([(0, 0), (0, -L - 0.5)], "k9", 1.1, kesik=True)
    c.yay(0, 0, L, -90 - 32, -90 + 32, "k9", 1.1, kesik=True)
    c.yay(0, 0, L, -90, -90 + th, "k4", 3.6)
    c.cizgi([(0, 0), B], "k0", 1.6)
    c.yay(0, 0, 1.1, -90, -90 + th, "k0", 1.2)
    c.metin(0.3, -1.45, "θ")
    c.metin(1.0, -L / 2 + 0.2, "L", cls="v")
    mg = 1.6
    tan = (math.cos(t), math.sin(t))
    rad = (math.sin(t), -math.cos(t))
    c.ok(B[0], B[1], B[0] - mg * math.sin(t) * tan[0], B[1] - mg * math.sin(t) * tan[1], "k2", 1.6, 8, kesik=True)
    c.ok(B[0], B[1], B[0] + mg * math.cos(t) * rad[0], B[1] + mg * math.cos(t) * rad[1], "k2", 1.6, 8, kesik=True)
    c.ok(B[0], B[1], B[0], B[1] - mg, "k2", 2.6)
    c.ok(B[0], B[1], B[0] - 1.45 * rad[0], B[1] - 1.45 * rad[1], "k1", 2.6)
    c.daire(B[0], B[1], 0.28, "k0", "beyaz", 2)
    c.metin(B[0] + 0.12, B[1] - mg - 0.05, "mg", cls="v c2", hiza="start")
    c.metin(B[0] - 1.45 * rad[0] + 0.15, B[1] - 1.45 * rad[1] - 0.1, "T", cls="v c1", hiza="start")
    c.metin(B[0] - 0.55, B[1] + 0.35, "mg sin θ", cls="v c2", hiza="end")
    c.metin(B[0] + mg * math.cos(t) * rad[0] + 0.15, B[1] + mg * math.cos(t) * rad[1], "mg cos θ", cls="v c2", hiza="start")
    c.metin(0.55, -L - 0.35, "s = Lθ", cls="v c4", hiza="start")
    return c.svg("Basit sarkaç ve geri getirici kuvvet")


def donme_izdusum():
    A, th = 2.2, 50
    u = _birim(th)
    P = (A * u[0], A * u[1])
    c = Cizim(-3.0, 3.6, -2.7, 2.9, w=380, esit=True, kenar=(6, 6, 6, 6))
    c.ok(-2.9, 0, 3.5, 0, "k9", 1.2, 8)
    c.daire(0, 0, A, "k9", kalin=1.3)
    c.cizgi([(-A, 0), (A, 0)], "k4", 4.0)
    c.cizgi([(0, 0), P], "k0", 1.6)
    c.cizgi([P, (P[0], 0)], "k9", 1.2, kesik=True)
    c.yay(0, 0, 0.55, 0, th, "k0", 1.2)
    c.metin(0.75, 0.32, "ωt + φ", cls="v", hiza="start")
    c.nokta(*P, 4.5, "d1")
    c.nokta(P[0], 0, 5, "d2")
    c.metin(P[0] + 0.15, P[1] + 0.2, "P", cls="v c1", hiza="start")
    c.metin(P[0], -0.42, "x = A cos(ωt + φ)", cls="v c2")
    c.metin(-A, 0.32, "−A", cls="v s")
    c.metin(A + 0.2, 0.32, "A", cls="v s", hiza="start")
    c.yay(0, 0, A + 0.35, 100, 140, "k0", 1.3)
    c.ok((A + 0.35) * math.cos(math.radians(134)), (A + 0.35) * math.sin(math.radians(134)),
         (A + 0.35) * math.cos(math.radians(141)), (A + 0.35) * math.sin(math.radians(141)), "k0", 1.3, 8)
    c.metin(-1.25, 2.55, "ω", cls="v")
    return c.svg("Düzgün dairesel hareketin izdüşümü BHH'dir")


def sonumlu():
    g = 0.12
    wd = math.sqrt(1 - g * g)
    c = Cizim(0, 21, -1.1, 1.25, w=480, h=230, kenar=(30, 10, 14, 22))
    c.eksen("t", "x", xt=[], yt=[(1, "A")])
    c.egri(lambda t: math.exp(-g * t), 0, 20, k="k1", kalin=1.1, kesik=True)
    c.egri(lambda t: -math.exp(-g * t), 0, 20, k="k1", kalin=1.1, kesik=True)
    c.egri(lambda t: math.exp(-g * t) * (math.cos(wd * t) + g / wd * math.sin(wd * t)), 0, 20, k="k1", kalin=2.4, n=600)
    c.egri(lambda t: (1 + t) * math.exp(-t), 0, 20, k="k2", kalin=2.4)
    G2, b = 2.0, math.sqrt(3)
    c.egri(lambda t: math.exp(-G2 * t) * (math.cosh(b * t) + G2 / b * math.sinh(b * t)), 0, 20, k="k3", kalin=2.4)
    c.metin(3.3, -0.86, "az sönümlü", cls="t c1")
    c.metin(1.3, 0.2, "kritik", cls="t c2", hiza="start")
    c.metin(3.2, 0.62, "aşırı sönümlü", cls="t c3", hiza="start")
    c.metin(13.5, -0.32, "zarf A e^{−bt/2m}", cls="t c1", hiza="start")
    return c.svg("Sönümlü salınımın üç durumu")


def rezonans():
    c = Cizim(0, 2.35, 0, 11.5, w=460, h=250, kenar=(40, 10, 14, 26))
    c.eksen("ω", "genlik", xt=[(1, "ω₀"), (2, "2ω₀")], yt=[])
    c.cizgi([(1, 0), (1, 11)], "k9", 1, kesik=True)
    for bm, k, ex in ((0.1, "k1", (1.06, 10.0)), (0.25, "k3", (1.1, 4.4)), (0.5, "k2", (1.15, 2.6))):
        c.egri(lambda w: 1 / math.sqrt((w * w - 1) ** 2 + (bm * w) ** 2), 0, 2.3, k=k, kalin=2.4, n=500)
        c.metin(*ex, f"b/m = {_sayi(bm)}", cls="t c" + k[1:], hiza="start")
    return c.svg("Zorlanmış salınımda rezonans eğrileri")


CIZIMLER = {
    "vektor-bilesen": vektor_bilesen,
    "vektor-toplama": vektor_toplama,
    "skaler-carpim": skaler_carpim,
    "xva-grafik": xva_grafik,
    "serbest-dusme": serbest_dusme,
    "vt-alan": vt_alan,
    "egik-atis-acilar": egik_atis_acilar,
    "egik-atis-bilesen": egik_atis_bilesen,
    "merkezcil": merkezcil,
    "bagil-hareket": bagil_hareket,
    "egik-duzlem": egik_duzlem,
    "atwood": atwood,
    "surtunme-grafik": surtunme_grafik,
    "is-acili-kuvvet": is_acili_kuvvet,
    "yay-alan": yay_alan,
    "enerji-diyagrami": enerji_diyagrami,
    "itme-grafik": itme_grafik,
    "esnek-carpisma": esnek_carpisma,
    "kutle-merkezi": kutle_merkezi,
    "acisal-dogrusal": acisal_dogrusal,
    "yuvarlanma-hiz": yuvarlanma_hiz,
    "tork": tork,
    "kiris": kiris,
    "merdiven": merdiven,
    "gerilme-zorlanma": gerilme_zorlanma,
    "bhh-xva": bhh_xva,
    "bhh-enerji": bhh_enerji,
    "sarkac": sarkac,
    "donme-izdusum": donme_izdusum,
    "sonumlu": sonumlu,
    "rezonans": rezonans,
}

_onbellek = {}


def ciz(ad):
    if ad not in _onbellek:
        _onbellek[ad] = CIZIMLER[ad]()
    return _onbellek[ad]
