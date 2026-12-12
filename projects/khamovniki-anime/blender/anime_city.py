"""Зимние Хамовники для аниме v2 (12.12.2026): батч-геометрия (меньше объектов), фасады с окнами и снегом,
улица со снежными валами, гирлянды и световые арки, синие таблички, метро «М», такси, деревья в огоньках,
машины со снегом, а также ориентиры: ХХС, Новодевичий, церковь Николая в Хамовниках, Пушкинский мост."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler
import anime_kit as K
import anime_v2 as V

SNOW = ('#f3f7ff', '#a8bde3')


def snow_m():
    return V.mat('Snow', SNOW[0], shade=SNOW[1], step=0.4)


# ---------------------------------------------------------------- батч
_PRIM = {}


def _prim(kind, segs=12, rings=6, caps=True):
    """Единичные примитивы (вершины, грани) — кэш."""
    key = (kind, segs, rings, caps)
    if key in _PRIM:
        return _PRIM[key]
    vs, fs = [], []
    if kind == 'cube':
        vs = [(x, y, z) for z in (-0.5, 0.5) for y in (-0.5, 0.5) for x in (-0.5, 0.5)]
        fs = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    elif kind == 'cone':   # радиус 1 снизу, параметр r2 — отдельной вершиной верхнего кольца (масштаб в add)
        for z in (-0.5, 0.5):
            for k in range(segs):
                a = 2 * math.pi * k / segs
                vs.append((math.cos(a), math.sin(a), z))
        for k in range(segs):
            fs.append((k, (k + 1) % segs, segs + (k + 1) % segs, segs + k))
        if caps:
            fs.append(tuple(reversed(range(segs))))
            fs.append(tuple(range(segs, 2 * segs)))
    elif kind == 'sphere':
        vs.append((0, 0, -1))
        for j in range(1, rings):
            ph = -math.pi / 2 + math.pi * j / rings
            for k in range(segs):
                a = 2 * math.pi * k / segs
                vs.append((math.cos(ph) * math.cos(a), math.cos(ph) * math.sin(a), math.sin(ph)))
        vs.append((0, 0, 1))
        top = len(vs) - 1
        for k in range(segs):
            fs.append((0, 1 + (k + 1) % segs, 1 + k))
        for j in range(rings - 2):
            r0 = 1 + j * segs
            r1 = r0 + segs
            for k in range(segs):
                fs.append((r0 + k, r0 + (k + 1) % segs, r1 + (k + 1) % segs, r1 + k))
        last = 1 + (rings - 2) * segs
        for k in range(segs):
            fs.append((last + k, last + (k + 1) % segs, top))
    _PRIM[key] = (vs, fs)
    return vs, fs


class Batch:
    """Копит геометрию списками (быстро, без bmesh-операторов) по (материал, контур);
    в конце — один объект на материал."""

    def __init__(self, name='B'):
        self.name = name
        self.acc = {}

    def _acc(self, m, outline, smooth=False):
        key = (m.name, round(outline, 4), smooth)
        if key not in self.acc:
            self.acc[key] = ([], [], m, outline)
        return self.acc[key]

    def _add(self, m, outline, vs, fs, mt, smooth=False):
        V_, F_, _, _ = self._acc(m, outline, smooth)
        o = len(V_)
        V_.extend((mt @ Vector(v))[:] for v in vs)
        F_.extend(tuple(i + o for i in f) for f in fs)

    def box(self, size, loc, m, rot=(0, 0, 0), outline=0.0):
        vs, fs = _prim('cube')
        self._add(m, outline, vs, fs, Matrix.LocRotScale(Vector(loc), Euler(rot).to_quaternion(), Vector(size)))

    def cyl(self, r, h, loc, m, rot=(0, 0, 0), r2=None, segs=12, outline=0.0, caps=True):
        vs, fs = _prim('cone', segs, caps=caps)
        r2 = r if r2 is None else r2
        vs = [(x * (r if z < 0 else r2), y * (r if z < 0 else r2), z * h) for x, y, z in vs]
        self._add(m, outline, vs, fs, Matrix.LocRotScale(Vector(loc), Euler(rot).to_quaternion(), Vector((1, 1, 1))))

    def sph(self, r, loc, m, scale=(1, 1, 1), segs=10, rings=6, outline=0.0, rot=(0, 0, 0), smooth=False):
        vs, fs = _prim('sphere', segs, rings)
        self._add(m, outline, vs, fs, Matrix.LocRotScale(Vector(loc), Euler(rot).to_quaternion(),
                                                         Vector(scale) * r), smooth)

    def seg(self, a, b, r, m, segs=6, outline=0.0, r2=None):
        a, b = Vector(a), Vector(b)
        d = b - a
        if d.length < 1e-5:
            return
        q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        vs, fs = _prim('cone', segs)
        r2 = r if r2 is None else r2
        vs = [(x * (r if z < 0 else r2), y * (r if z < 0 else r2), z * d.length) for x, y, z in vs]
        self._add(m, outline, vs, fs, Matrix.LocRotScale((a + b) / 2, q, Vector((1, 1, 1))))

    def poly(self, pts, m, outline=0.0):
        self._add(m, outline, [tuple(p) for p in pts], [tuple(range(len(pts)))], Matrix.Identity(4))

    def loft(self, rings, m, segs=12, outline=0.0, cap0=True, cap1=True, ref=Vector((1, 0, 0)), smooth=True):
        bm = bmesh.new()
        V.loft_bm([(Vector(c), rx, ry, {}) for c, rx, ry in rings], segs=segs, cap0=cap0, cap1=cap1, ref=ref, bm=bm)
        bm.verts.index_update()
        vs = [v.co[:] for v in bm.verts]
        fs = [tuple(v.index for v in f.verts) for f in bm.faces]
        bm.free()
        self._add(m, outline, vs, fs, Matrix.Identity(4), smooth)

    def done(self):
        out = []
        for (mn, ol, smooth), (vs, fs, m, outline) in self.acc.items():
            me = bpy.data.meshes.new(self.name + '_' + mn)
            me.from_pydata(vs, [], fs)
            me.validate(clean_customdata=False)
            if smooth:
                me.shade_smooth()
            ob = bpy.data.objects.new(self.name + '_' + mn, me)
            K._new(ob)
            V.assign(ob, m, outline)
            out.append(ob)
        self.acc = {}
        return out


def text(body, size, loc, m, rot=(math.pi / 2, 0, 0), align='CENTER', font=None, extrude=0.01):
    return K.text(body, size, loc, m, rot=rot, align=align, font=font or K.FONT_INTER, extrude=extrude)


# ---------------------------------------------------------------- материалы города
def M():
    return {
        'snow': snow_m(),
        'glass': V.mat('Glass', '#2f4a78', shade='#1c2d4d', hi='#9cc0ef', step=0.5, hi_step=0.8),
        'warm': V.glow('WinWarm', '#ffc27a', 1.15),
        'warm2': V.glow('WinWarm2', '#ff9a5c', 1.0),
        'cool': V.glow('WinCool', '#cfe4ff', 1.0),
        'dark': V.mat('Dark', '#262433', step=0.5),
        'metal': V.mat('Metal', '#2b2f3c', step=0.45),
        'bulb': V.glow('Bulb', '#ffd98a', 2.2),
        'bulbw': V.glow('BulbW', '#eef4ff', 2.4),
        'wire': V.mat('Wire', '#2a2633', step=0.5, fog=True),
    }


# ---------------------------------------------------------------- фасады
SHOPS = [('КОФЕЙНЯ', '#2c4a3c'), ('ЦВЕТЫ', '#7a2f4a'), ('ПЕКАРНЯ', '#6b3f22'), ('ВИНОТЕКА', '#4a1f2c'),
         ('АПТЕКА', '#1f6a4a'), ('ГАСТРОНОМ', '#1f3a6a'), ('САЛОН', '#3a2a5a'), ('ЧАЙ', '#7a5a1f'),
         ('БУТИК', '#1d1d24'), ('ОПТИКА', '#2a4f6a'), ('ЮВЕЛИР', '#5a4a1f'), ('ГРУМИНГ', '#a04a6a')]


def facade(B, x0, y0, y1, face=1, floors=4, fh=3.4, col='#f0d9a8', trim='#fbf6ea', roof='#5e7f78',
           base='#b9a99a', shop=None, lit=0.35, seed=0, depth=14, ground=0.15, style='classic', mm=None,
           balcony=0.3, signs=True, roof_kind='pitch'):
    """Дом фасадом к +X (face=1) или к -X (face=-1); x0 — линия фасада; улица вдоль Y.
    Окна в рамах, подоконники и карнизы со снегом, магазины на первом этаже с вывесками и маркизами."""
    rng = random.Random(seed)
    mm = mm or M()
    mw = V.mat('Wall' + col, col, step=0.42)
    mt = V.mat('Trim' + trim, trim, step=0.42)
    mb = V.mat('Base' + base, base, step=0.42, pattern=('stripes', _darken(base, 0.88), 0.45, 'Z'))
    mr = V.mat('Roof' + roof, roof, step=0.4)
    sn = mm['snow']
    w = y1 - y0
    yc = (y0 + y1) / 2
    H = floors * fh + 0.8
    cx = x0 - face * depth / 2
    ol = 0.035
    B.box((depth, w, H), (cx, yc, ground + H / 2), mw, outline=ol)
    # цоколь/первый этаж — руст
    B.box((0.25, w, fh + 0.4), (x0 + face * 0.1, yc, ground + (fh + 0.4) / 2), mb, outline=0.02)
    # межэтажные тяги
    for f in range(1, floors):
        B.box((0.22, w + 0.05, 0.16), (x0 + face * 0.11, yc, ground + f * fh + 0.35), mt, outline=0.012)
        B.box((0.3, w + 0.05, 0.06), (x0 + face * 0.2, yc, ground + f * fh + 0.46), sn)
    # венчающий карниз + снег
    B.box((0.7, w + 0.4, 0.45), (x0 + face * 0.15, yc, ground + H - 0.1), mt, outline=0.02)
    B.box((0.75, w + 0.45, 0.14), (x0 + face * 0.2, yc, ground + H + 0.17), sn, outline=0.01)
    # крыша
    if roof_kind == 'pitch':
        rb = bmesh.new()
        r_h = min(3.2, depth * 0.3)
        xa, xb = x0 + face * 0.4, x0 - face * (depth + 0.4)
        pts = [(xa, y0 - 0.2, ground + H + 0.1), (xb, y0 - 0.2, ground + H + 0.1), ((xa + xb) / 2, y0 - 0.2, ground + H + r_h)]
        B.poly([pts[0], pts[1], pts[2]], mr)
        pts2 = [(p[0], y1 + 0.2, p[2]) for p in pts]
        B.poly([pts2[2], pts2[1], pts2[0]], mr)
        B.poly([pts[0], pts[2], pts2[2], pts2[0]], mr, outline=0.02)
        B.poly([pts[2], pts[1], pts2[1], pts2[2]], mr, outline=0.02)
        # снег на скате к улице
        lift = Vector((0, 0, 0.12))
        B.poly([Vector(pts[0]) + lift + Vector((face * 0.05, 0, 0)), Vector(pts[2]) + lift,
                Vector(pts2[2]) + lift, Vector(pts2[0]) + lift + Vector((face * 0.05, 0, 0))], sn, outline=0.015)
        # трубы
        for k in range(max(1, int(w / 9))):
            yy = y0 + rng.uniform(1.5, w - 1.5)
            xx = x0 - face * depth * rng.uniform(0.3, 0.6)
            B.box((0.9, 0.9, 2.2), (xx, yy, ground + H + r_h * 0.6), mw, outline=0.02)
            B.box((1.05, 1.05, 0.25), (xx, yy, ground + H + r_h * 0.6 + 1.15), sn, outline=0.01)
    else:
        B.box((depth + 0.2, w + 0.2, 0.3), (cx, yc, ground + H + 0.25), sn, outline=0.015)
    # окна
    n = max(2, int(w / 2.6))
    step = w / n
    for f in range(floors):
        z = ground + f * fh + fh * 0.55
        for i in range(n):
            y = y0 + step * (i + 0.5)
            if f == 0 and shop:
                continue
            ww, wh = min(1.25, step * 0.55), 1.85
            B.box((0.14, ww + 0.26, wh + 0.26), (x0 + face * 0.04, y, z), mt, outline=0.01)
            r = rng.random()
            gm = mm['warm'] if r < lit * 0.6 else (mm['warm2'] if r < lit else mm['glass'])
            B.box((0.16, ww, wh), (x0 + face * 0.05, y, z), gm)
            B.box((0.17, 0.06, wh), (x0 + face * 0.06, y, z), mt)
            B.box((0.17, ww, 0.06), (x0 + face * 0.06, y, z + wh * 0.18), mt)
            if gm is not mm['glass'] and rng.random() < 0.6:  # шторы
                B.box((0.17, ww * 0.28, wh * 0.9), (x0 + face * 0.055, y - ww * 0.33, z), V.mat('Curtain', '#e9d7b8', step=0.3))
            # подоконник со снегом
            B.box((0.32, ww + 0.4, 0.1), (x0 + face * 0.15, y, z - wh / 2 - 0.12), mt, outline=0.008)
            B.box((0.34, ww + 0.36, 0.08), (x0 + face * 0.17, y, z - wh / 2 - 0.04), sn)
            if style == 'classic' and f >= 1:
                # сандрик
                B.box((0.3, ww + 0.5, 0.14), (x0 + face * 0.14, y, z + wh / 2 + 0.28), mt, outline=0.008)
                B.box((0.32, ww + 0.45, 0.07), (x0 + face * 0.16, y, z + wh / 2 + 0.38), sn)
            if f >= 2 and balcony and rng.random() < balcony and i % 2 == 0:
                bz = z - wh / 2 - 0.1
                B.box((1.0, ww + 0.9, 0.18), (x0 + face * 0.55, y, bz), mt, outline=0.01)
                B.box((1.02, ww + 0.92, 0.07), (x0 + face * 0.56, y, bz + 0.12), sn)
                for k in range(7):
                    B.box((0.04, 0.04, 0.9), (x0 + face * 1.0, y - (ww + 0.8) / 2 + k * (ww + 0.8) / 6, bz + 0.5),
                          mm['metal'])
                B.box((0.06, ww + 0.9, 0.06), (x0 + face * 1.0, y, bz + 0.95), mm['metal'])
                B.box((0.07, ww + 0.9, 0.06), (x0 + face * 1.0, y, bz + 1.0), sn)
    # пилястры
    if style == 'classic':
        for i in range(n + 1):
            y = y0 + step * i
            B.box((0.16, 0.34, H - fh - 0.8), (x0 + face * 0.08, y, ground + fh + 0.4 + (H - fh - 0.8) / 2), mt,
                  outline=0.01)
    # магазин на первом этаже
    if shop:
        name, sc = shop if isinstance(shop, tuple) else SHOPS[seed % len(SHOPS)]
        nwin = max(1, int(w / 3.2))
        sw = (w - 0.8) / nwin
        for k in range(nwin):
            y = y0 + 0.4 + sw * (k + 0.5)
            B.box((0.18, sw - 0.4, 2.5), (x0 + face * 0.2, y, ground + 1.45), mm['warm'] if rng.random() < 0.8 else mm['glass'])
            B.box((0.22, sw - 0.25, 0.12), (x0 + face * 0.22, y, ground + 2.72), V.mat('ShopFr' + sc, sc, step=0.4), outline=0.008)
            B.box((0.22, 0.12, 2.6), (x0 + face * 0.22, y - sw / 2 + 0.1, ground + 1.45), V.mat('ShopFr' + sc, sc, step=0.4), outline=0.008)
            # силуэты товаров/полки в витрине
            for j in range(3):
                B.box((0.1, sw * 0.6, 0.05), (x0 + face * 0.12, y, ground + 0.7 + j * 0.65), mm['dark'])
        # вывеска
        B.box((0.2, min(w * 0.75, len(name) * 0.62 + 1.2), 0.75), (x0 + face * 0.3, yc, ground + 3.25),
              V.mat('Sign' + sc, sc, step=0.4), outline=0.012)
        if signs:
            t = text(name, 0.5, (x0 + face * 0.42, yc, ground + 3.25), V.glow('SignTxt', '#fff6e0', 2.2),
                     rot=(math.pi / 2, 0, math.pi / 2 * face))
        # маркиза в полоску
        aw = V.mat('Awn' + sc, sc, step=0.4, pattern=('stripes', '#f4efe6', 0.5, 'Y'))
        B.box((1.5, w * 0.8, 0.08), (x0 + face * 0.85, yc, ground + 2.85), aw, rot=(0, -0.32 * face, 0), outline=0.01)
        B.box((1.5, w * 0.8, 0.05), (x0 + face * 0.86, yc, ground + 2.91), sn, rot=(0, -0.32 * face, 0))
    return H


def _darken(h, k):
    h = h.lstrip('#')
    c = [int(int(h[i:i + 2], 16) * k) for i in (0, 2, 4)]
    return '#%02x%02x%02x' % tuple(c)


def modern_block(B, x0, y0, y1, face=1, floors=7, fh=3.3, col='#d9cbb5', frame='#8a7a68', lit=0.4, seed=0,
                 depth=18, ground=0.15, mm=None):
    """Современный элитный дом (камень + стекло) — «золотая миля» Остоженки."""
    rng = random.Random(seed)
    mm = mm or M()
    mw = V.mat('Stone' + col, col, step=0.42, pattern=('stripes', _darken(col, 0.93), 1.1, 'Z'))
    mf = V.mat('Frame' + frame, frame, step=0.42)
    sn = mm['snow']
    w = y1 - y0
    yc = (y0 + y1) / 2
    H = floors * fh + 1.0
    B.box((depth, w, H), (x0 - face * depth / 2, yc, ground + H / 2), mw, outline=0.035)
    n = max(2, int(w / 3.0))
    step = w / n
    for f in range(1, floors):
        z = ground + f * fh + fh * 0.5
        for i in range(n):
            y = y0 + step * (i + 0.5)
            r = rng.random()
            gm = mm['warm'] if r < lit * 0.5 else (mm['cool'] if r < lit * 0.65 else mm['glass'])
            B.box((0.12, step * 0.78, fh * 0.72), (x0 + face * 0.03, y, z), gm)
            B.box((0.16, 0.08, fh * 0.74), (x0 + face * 0.05, y - step * 0.39, z), mf)
        B.box((0.4, w, 0.2), (x0 + face * 0.18, yc, ground + f * fh), mf, outline=0.01)
        B.box((0.42, w, 0.06), (x0 + face * 0.19, yc, ground + f * fh + 0.13), sn)
        # стеклянные ограждения балконов
        if f % 2 == 0:
            B.box((0.05, w * 0.9, 1.0), (x0 + face * 0.4, yc, ground + f * fh + 0.6),
                  V.mat('BalGlass', '#8fb3d9', step=0.5, hi='#e6f2ff'))
    B.box((depth + 0.4, w + 0.4, 0.6), (x0 - face * depth / 2, yc, ground + H + 0.2), mf, outline=0.02)
    B.box((depth + 0.5, w + 0.5, 0.2), (x0 - face * depth / 2, yc, ground + H + 0.6), sn, outline=0.01)
    return H


def elite_door(B, x0, y, face=1, ground=0.15, mm=None, number='7'):
    """Входная группа дорогого дома: портал, стеклянный козырёк, золото, вазоны с ёлками, номер."""
    mm = mm or M()
    gold = gold_m()
    stone = V.mat('Portal', '#e9dfcf', step=0.42, pattern=('stripes', '#ddd1bd', 0.5, 'Z'))
    B.box((0.6, 3.6, 4.2), (x0 + face * 0.3, y, ground + 2.1), stone, outline=0.02)
    B.box((0.2, 1.9, 2.8), (x0 + face * 0.6, y, ground + 1.4), V.mat('DoorWood', '#3a2418', step=0.4, hi='#8a5a3a'),
          outline=0.012)
    B.box((0.24, 0.05, 2.6), (x0 + face * 0.62, y, ground + 1.4), gold)
    for s in (-1, 1):
        B.box((0.08, 0.06, 0.9), (x0 + face * 0.74, y + s * 0.22, ground + 1.3), gold)
        # вазоны с ёлочками
        B.cyl(0.32, 0.6, (x0 + face * 1.1, y + s * 1.6, ground + 0.3), V.mat('Pot', '#2b2a30', step=0.4), outline=0.01)
        B.cyl(0.38, 1.4, (x0 + face * 1.1, y + s * 1.6, ground + 1.2), V.mat('Fir', '#2f5a45', shade='#1b3a2e', step=0.4),
              r2=0.02, outline=0.01, segs=10)
        for k in range(10):
            a = k * 2.4
            hh = 0.7 + (k % 5) * 0.2
            rr = 0.38 * (1 - (hh - 0.5) / 1.4)
            B.sph(0.035, (x0 + face * 1.1 + math.cos(a) * rr, y + s * 1.6 + math.sin(a) * rr, ground + hh), mm['bulb'])
        B.sph(0.3, (x0 + face * 1.1, y + s * 1.6, ground + 1.0), mm['snow'], scale=(1, 1, 0.35))
    # козырёк: бронзовая рама, стекло, снег
    bronze = V.mat('Bronze', '#3a3038', step=0.45, hi='#a08a6a', hi_step=0.85)
    B.box((1.0, 2.6, 0.08), (x0 + face * 0.7, y, ground + 3.75), bronze, outline=0.008)
    B.box((0.95, 2.5, 0.06), (x0 + face * 0.7, y, ground + 3.81), mm['snow'])
    for s in (-1, 1):
        B.seg((x0 + face * 0.3, y + s * 1.2, ground + 4.35), (x0 + face * 1.15, y + s * 1.2, ground + 3.8), 0.02, bronze)
    # светильники-бра
    for s in (-1, 1):
        B.box((0.08, 0.08, 0.5), (x0 + face * 0.66, y + s * 1.25, ground + 2.55), bronze)
        B.cyl(0.07, 0.28, (x0 + face * 0.78, y + s * 1.25, ground + 2.45), mm['bulb'], segs=8, outline=0.004)
        B.cyl(0.09, 0.05, (x0 + face * 0.78, y + s * 1.25, ground + 2.61), bronze, segs=8)
    # табличка с номером
    plate = V.mat('PlateBlue', '#1d3f8a', step=0.3)
    B.box((0.08, 0.7, 0.5), (x0 + face * 0.62, y + 1.4, ground + 3.0), plate, outline=0.006)
    text(number, 0.36, (x0 + face * 0.67, y + 1.4, ground + 3.0), V.glow('PlateTxt', '#ffffff', 1.4),
         rot=(math.pi / 2, 0, math.pi / 2 * face))


def gold_m():
    return V.mat('Gold', '#f4c34f', shade='#b06a1c', hi='#fff6c2', step=0.42, hi_step=0.72)


# ---------------------------------------------------------------- улица
def street(B, y0=-30, y1=260, x_l=-9.0, x_r=9.0, curb_w=3.6, ground=0.15, mm=None, slush=True):
    """Улица вдоль Y. Проезжая часть x_l+curb_w .. x_r-curb_w, тротуары до фасадов x_l / x_r.
    Снежные валы вдоль бордюров, разметка, мокрый асфальт."""
    mm = mm or M()
    L = y1 - y0
    yc = (y0 + y1) / 2
    ra = V.mat('Asphalt', '#4d5263', shade='#353847', step=0.4, pattern=('noise', '#5f6577', 0.6, 0.3))
    tile = V.mat('Tile', '#c3bdbb', shade='#8d8a99', step=0.4, pattern=('brick', '#b7b0b0', '#a29fa8', 4.5, (0.5, 0.25)))
    curb = V.mat('Curb', '#e6e2da', step=0.4)
    rl, rr = x_l + curb_w, x_r - curb_w
    B.box((rr - rl + 2, L, 0.1), ((rl + rr) / 2, yc, -0.05), ra)
    for xa, xb in ((x_l - 30, rl), (rr, x_r + 30)):
        B.box((xb - xa, L, ground), ((xa + xb) / 2, yc, ground / 2), tile)
    for x in (rl, rr):
        B.box((0.3, L, ground + 0.04), (x, yc, (ground + 0.04) / 2), curb, outline=0.008)
    mark = V.glow('Mark', '#eef2f7', 0.9)
    for k in range(int(L / 7)):
        B.box((0.16, 3.2, 0.02), ((rl + rr) / 2, y0 + k * 7, 0.012), mark)
    # снежные валы у бордюров (комковатые)
    sn = mm['snow']
    rng = random.Random(7)
    for x, sgn in ((rl + 0.45, 1), (rr - 0.45, -1)):
        yy = y0
        while yy < y1:
            ln = rng.uniform(2.5, 6.0)
            h = rng.uniform(0.3, 0.6)
            B.sph(1.0, (x + rng.uniform(-0.1, 0.1), yy + ln / 2, 0.0), sn, scale=(0.55, ln / 2, h), segs=16, rings=8,
                  outline=0.0, smooth=True)
            yy += ln * rng.uniform(0.7, 1.05)
    return rl, rr


def lamp_moscow(B, loc, face=1, h=5.6, mm=None):
    """Чугунный фонарь с фонарём-«головой» (как на Остоженке), шапка снега."""
    mm = mm or M()
    x, y, z = loc
    m = mm['metal']
    B.cyl(0.11, 0.9, (x, y, z + 0.45), m, outline=0.008)
    B.cyl(0.06, h, (x, y, z + h / 2), m, outline=0.006, segs=8)
    B.box((0.08, 0.08, 0.7), (x, y, z + h + 0.1), m)
    for s in (-1, 1):
        B.seg((x, y, z + h - 0.2), (x + s * 0.55, y, z + h + 0.15), 0.03, m)
        B.cyl(0.13, 0.38, (x + s * 0.6, y, z + h - 0.12), mm['bulb'], r2=0.09, segs=8, outline=0.004)
        B.cyl(0.17, 0.08, (x + s * 0.6, y, z + h + 0.1), m, segs=8, r2=0.05)
        B.cyl(0.13, 0.05, (x + s * 0.6, y, z + h + 0.15), mm['snow'], segs=8)


def garland(B, p0, p1, sag=1.0, n=24, mm=None, col='bulb', wire=True, small=False):
    mm = mm or M()
    p0, p1 = Vector(p0), Vector(p1)
    prev = None
    for i in range(n + 1):
        t = i / n
        p = p0.lerp(p1, t) - Vector((0, 0, sag * 4 * t * (1 - t)))
        if wire and prev is not None:
            B.seg(prev, p, 0.012, mm['wire'], segs=4)
        if 0 < i < n:
            if small:
                B.sph(0.014, p - Vector((0, 0, 0.016)), mm[col], segs=10, rings=6, smooth=True)
            else:
                B.sph(0.045, p - Vector((0, 0, 0.05)), mm[col], segs=8, rings=5, smooth=True)
        prev = p


def light_arch(B, x0, x1, y, h=6.5, mm=None, col='bulbw'):
    """Световая арка через улицу/тротуар (новогодняя)."""
    mm = mm or M()
    n = 40
    pts = []
    for i in range(n + 1):
        a = math.pi * i / n
        pts.append(Vector(((x0 + x1) / 2 - math.cos(a) * (x1 - x0) / 2, y, math.sin(a) * h)))
    for a, b in zip(pts[:-1], pts[1:]):
        B.seg(a, b, 0.05, mm['wire'], segs=5)
        B.sph(0.09, a, mm[col], segs=6, rings=4)
    # снежинки-декор по арке
    for k in (0.3, 0.5, 0.7):
        p = pts[int(n * k)]
        snowflake(B, p - Vector((0, 0, 0.6)), 0.5, mm[col])


def snowflake(B, c, r, m, rot_y=True):
    c = Vector(c)
    for k in range(6):
        a = math.pi * k / 3
        d = Vector((math.cos(a), 0, math.sin(a))) * r
        B.seg(c, c + d, 0.025, m, segs=4)
        for s in (-1, 1):
            e = c + d * 0.6
            d2 = Vector((math.cos(a + s * 0.7), 0, math.sin(a + s * 0.7))) * r * 0.3
            B.seg(e, e + d2, 0.02, m, segs=4)


def winter_tree(B, loc, h=7.0, seed=0, lights=True, mm=None, spread=1.0):
    """Голое дерево: ствол и ветки, снег на ветках, гирлянда-огоньки по кроне."""
    mm = mm or M()
    rng = random.Random(seed)
    bark = V.mat('Bark', '#4a3a36', shade='#2a2028', step=0.42)
    sn = mm['snow']
    base = Vector(loc)
    tips = []

    def branch(p, d, ln, r, depth):
        q = p + d * ln
        B.seg(p, q, r, bark, segs=6, r2=r * 0.7, outline=0.006 if depth < 2 else 0.0)
        if d.z < 0.9 and depth >= 1:
            B.seg(p + Vector((0, 0, r * 0.8)), q + Vector((0, 0, r * 0.6)), r * 0.55, sn, segs=4)
        if depth >= 4:
            tips.append(q)
            return
        nkids = 2 if depth > 0 else 4
        for k in range(nkids):
            a = rng.uniform(0, 2 * math.pi)
            nd = (d * 1.0 + Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.45, 0.9) * spread
                  + Vector((0, 0, rng.uniform(0.1, 0.5)))).normalized()
            branch(q, nd, ln * rng.uniform(0.62, 0.78), r * 0.62, depth + 1)

    B.seg(base, base + Vector((0, 0, h * 0.4)), 0.2 * h / 7, bark, segs=8, r2=0.16 * h / 7, outline=0.01)
    branch(base + Vector((0, 0, h * 0.4)), Vector((0, 0, 1)), h * 0.28, 0.15 * h / 7, 0)
    if lights:
        for t in tips:
            if rng.random() < 0.85:
                B.sph(0.05, t, mm['bulb'], segs=6, rings=4)
        for k in range(60):
            t = rng.choice(tips)
            p = base.lerp(t, rng.uniform(0.55, 0.95)) + Vector((0, 0, h * 0.1))
            B.sph(0.04, p, mm['bulb'], segs=6, rings=4)
    # приствольная решётка + снег
    B.cyl(0.8, 0.06, base + Vector((0, 0, 0.03)), V.mat('Grate', '#3e3f4a', step=0.4), segs=16)
    B.sph(0.75, base, sn, scale=(1, 1, 0.25), segs=14, rings=6, smooth=True)


def blue_sign(B, loc, lines, face=1, w=1.8, h=0.6, mm=None, size=0.24):
    """Синяя московская адресная табличка (белый текст), на стене фасадом face."""
    x, y, z = loc
    plate = V.mat('PlateBlue', '#1d3f8a', step=0.3)
    B.box((0.06, w, h), (x, y, z), plate, outline=0.006)
    B.box((0.065, w - 0.06, h - 0.06), (x + face * 0.004, y, z), V.mat('PlateEdge', '#ffffff', step=0.3))
    B.box((0.07, w - 0.12, h - 0.12), (x + face * 0.008, y, z), plate)
    tm = V.glow('PlateTxt', '#ffffff', 1.4)
    for i, ln in enumerate(lines):
        dz = (len(lines) - 1) * size * 0.65 - i * size * 1.3
        text(ln, size if i == 0 else size * 0.85, (x + face * 0.05, y, z + dz), tm,
             rot=(math.pi / 2, 0, math.pi / 2 * face))


def street_sign_pole(B, loc, label, face_rot=0.0, mm=None):
    """Указатель улицы на столбе (синяя плашка)."""
    mm = mm or M()
    x, y, z = loc
    B.cyl(0.05, 3.2, (x, y, z + 1.6), mm['metal'], outline=0.005, segs=8)
    plate = V.mat('PlateBlue', '#1d3f8a', step=0.3)
    c = Vector((x, y, z + 2.9))
    d = Vector((math.cos(face_rot), math.sin(face_rot), 0))
    n = Vector((-d.y, d.x, 0))
    B.box((1.9, 0.05, 0.42), c + d * 0.95, plate, rot=(0, 0, face_rot), outline=0.005)
    t = text(label, 0.2, c + d * 0.95 - n * 0.04, V.glow('PlateTxt', '#ffffff', 1.4), rot=(math.pi / 2, 0, face_rot))
    t2 = text(label, 0.2, c + d * 0.95 + n * 0.04, V.glow('PlateTxt', '#ffffff', 1.4), rot=(math.pi / 2, 0, face_rot + math.pi))
    return t


def metro_sign(B, loc, mm=None, h=4.2, label='Кропоткинская'):
    """Красная «М» на столбе-пилоне у входа в метро."""
    mm = mm or M()
    x, y, z = loc
    B.cyl(0.08, h, (x, y, z + h / 2), mm['metal'], outline=0.006, segs=8)
    red = V.glow('MetroRed', '#e3262b', 1.6)
    B.cyl(0.55, 0.14, (x, y, z + h + 0.3), red, rot=(math.pi / 2, 0, 0), segs=24, outline=0.01)
    text('М', 0.75, (x, y - 0.09, z + h + 0.28), V.glow('MetroW', '#ffffff', 2.0), rot=(math.pi / 2, 0, 0))
    text('М', 0.75, (x, y + 0.09, z + h + 0.28), V.glow('MetroW', '#ffffff', 2.0), rot=(math.pi / 2, 0, math.pi))
    B.box((0.06, 2.0, 0.4), (x, y, z + h - 0.5), V.mat('PlateBlue', '#1d3f8a', step=0.3), rot=(0, 0, math.pi / 2), outline=0.004)
    text(label, 0.17, (x, y - 0.05, z + h - 0.5), V.glow('PlateTxt', '#ffffff', 1.4), rot=(math.pi / 2, 0, 0))


# ---------------------------------------------------------------- машины
def car(B, loc, heading=0.0, kind='suv', col='#141418', mm=None, snow=True, lights=False):
    """kind: suv (угловатый внедорожник), sedan, taxi (жёлтое с шашками). Лицом в +X до поворота."""
    mm = mm or M()
    c = Vector(loc)
    rot = Euler((0, 0, heading))

    def P(x, y, z):
        v = Vector((x, y, z))
        v.rotate(rot)
        return c + v
    body = V.mat('Car' + col, col, step=0.4, hi='#9aa6c2' if col in ('#141418', '#1c1d22') else '#ffffff', hi_step=0.82)
    glass = V.mat('CarGlass', '#22314a', shade='#121a2a', hi='#a9c8f0', step=0.55, hi_step=0.8)
    tyre = V.mat('Tyre', '#18181c', step=0.5)
    rim = V.mat('Rim', '#b8bcc6', step=0.4)
    r = (0, 0, heading)
    if kind == 'suv':
        B.box((4.7, 1.9, 1.0), P(0, 0, 0.85), body, rot=r, outline=0.02)
        B.box((3.0, 1.8, 0.85), P(-0.35, 0, 1.75), body, rot=r, outline=0.02)
        B.box((2.85, 1.84, 0.6), P(-0.35, 0, 1.78), glass, rot=r)
        B.box((0.08, 1.6, 0.55), P(1.18, 0, 1.78), glass, rot=r)
        B.box((0.1, 1.7, 0.35), P(2.36, 0, 0.95), V.glow('Chrome', '#e8eef7', 1.0), rot=r)
        B.cyl(0.4, 0.25, P(-2.45, 0, 1.15), tyre, rot=(0, math.pi / 2, heading), outline=0.01)
        top_z, top_l = 2.2, 3.0
        wheels = ((-1.55, 0.95), (1.5, 0.95), (-1.55, -0.95), (1.5, -0.95))
        wr = 0.42
    else:
        B.box((4.8, 1.85, 0.75), P(0, 0, 0.72), body, rot=r, outline=0.02)
        B.loft([(P(-1.5, 0, 1.08), 0.8, 0.88), (P(-0.4, 0, 1.45), 0.75, 0.82), (P(0.7, 0, 1.08), 0.8, 0.88)], glass,
               segs=4, outline=0.02, ref=Vector((0, 1, 0)))
        top_z, top_l = 1.5, 1.8
        wheels = ((-1.6, 0.9), (1.55, 0.9), (-1.6, -0.9), (1.55, -0.9))
        wr = 0.36
        if kind == 'taxi':
            chk = V.mat('Checker', '#1a1a1a', pattern=('checker', '#f2f2f2', 7.0), step=0.4)
            for s in (-1, 1):
                B.box((3.6, 0.03, 0.2), P(0, s * 0.94, 0.85), chk, rot=r)
            B.box((0.5, 0.25, 0.22), P(-0.4, 0, 1.6), V.glow('TaxiTop', '#ffe27a', 1.8), rot=r, outline=0.006)
    for x, y in wheels:
        B.cyl(wr, 0.3, P(x, y, wr), tyre, rot=(math.pi / 2, 0, heading), outline=0.01)
        B.cyl(wr * 0.55, 0.32, P(x, y, wr), rim, rot=(math.pi / 2, 0, heading))
    fl = V.glow('HeadL', '#fffbe8', 3.0 if lights else 1.2)
    tl = V.glow('TailL', '#ff3a3a', 2.5 if lights else 1.0)
    half = 2.36 if kind == 'suv' else 2.4
    for s in (-0.65, 0.65):
        B.box((0.08, 0.32, 0.16), P(half, s, 0.95 if kind == 'suv' else 0.82), fl, rot=r)
        B.box((0.08, 0.3, 0.14), P(-half, s, 0.95 if kind == 'suv' else 0.85), tl, rot=r)
    if snow:
        B.box((top_l * 0.95, 1.6 if kind == 'suv' else 1.4, 0.12), P(-0.35 if kind == 'suv' else -0.4, 0, top_z), mm['snow'],
              rot=r, outline=0.006)


# ---------------------------------------------------------------- мелочи
def bench(B, loc, heading=0.0, mm=None, snow=True):
    mm = mm or M()
    c = Vector(loc)
    rot = Euler((0, 0, heading))

    def P(x, y, z):
        v = Vector((x, y, z))
        v.rotate(rot)
        return c + v
    wood = V.mat('BenchWood', '#8a5a3a', shade='#4d2f22', step=0.4)
    r = (0, 0, heading)
    for k in range(3):
        B.box((1.8, 0.12, 0.05), P(0, -0.18 + k * 0.14, 0.46), wood, rot=r, outline=0.006)
    for k in range(2):
        B.box((1.8, 0.05, 0.12), P(0, 0.2, 0.62 + k * 0.17), wood, rot=(0.2, 0, heading), outline=0.006)
    for s in (-0.75, 0.75):
        B.box((0.08, 0.5, 0.46), P(s, 0, 0.23), mm['metal'], rot=r, outline=0.006)
        B.box((0.08, 0.08, 0.5), P(s, 0.24, 0.65), mm['metal'], rot=r)
    if snow:
        B.box((1.7, 0.06, 0.05), P(0, 0.2, 0.92), mm['snow'], rot=r)


def kiosk(B, loc, heading=0.0, label='КОФЕ 24/7', col='#2a6a5a', mm=None):
    mm = mm or M()
    c = Vector(loc)
    r = (0, 0, heading)
    body = V.mat('Kiosk' + col, col, step=0.4)
    rot = Euler(r)

    def P(x, y, z):
        v = Vector((x, y, z))
        v.rotate(rot)
        return c + v
    B.box((2.4, 1.8, 2.6), P(0, 0, 1.3), body, rot=r, outline=0.015)
    B.box((2.0, 0.05, 1.1), P(0, -0.91, 1.5), mm['warm'], rot=r)
    B.box((2.6, 2.0, 0.15), P(0, 0, 2.7), body, rot=r, outline=0.01)
    B.box((2.6, 2.0, 0.12), P(0, 0, 2.83), mm['snow'], rot=r)
    B.box((2.2, 0.08, 0.45), P(0, -0.95, 2.35), V.glow('KioskSign', '#fff2d6', 1.6), rot=r, outline=0.006)
    t = text(label, 0.26, P(0, -1.0, 2.35), V.mat('KioskTxt', '#2a1d16', step=0.1), rot=(math.pi / 2, 0, heading))
    return t


def bollards(B, x, y0, y1, step=2.2, mm=None):
    mm = mm or M()
    y = y0
    while y < y1:
        B.cyl(0.09, 0.9, (x, y, 0.6), mm['metal'], outline=0.006, segs=8)
        B.sph(0.1, (x, y, 1.05), mm['snow'], scale=(1, 1, 0.6), segs=8, rings=4)
        y += step


# ---------------------------------------------------------------- ориентиры
def onion(B, c, r, h, m, outline=0.02, helmet=False, cross=None):
    """Луковичный (или шлемовидный) купол + крест."""
    c = Vector(c)
    rings = []
    prof = ([(0.0, 0.95), (0.15, 1.0), (0.4, 0.92), (0.65, 0.62), (0.85, 0.28), (1.0, 0.04)] if helmet else
            [(0.0, 0.8), (0.12, 1.0), (0.3, 1.06), (0.5, 0.88), (0.7, 0.5), (0.86, 0.2), (1.0, 0.03)])
    for t, k in prof:
        rings.append((c + Vector((0, 0, t * h)), r * k, r * k))
    B.loft(rings, m, segs=16, outline=outline, cap0=True, cap1=True)
    cross_m = cross or gold_m()
    top = c + Vector((0, 0, h))
    B.box((r * 0.06, r * 0.06, h * 0.55), top + Vector((0, 0, h * 0.27)), cross_m)
    B.box((r * 0.4, r * 0.05, r * 0.05), top + Vector((0, 0, h * 0.42)), cross_m)


def xxc(B, c, s=1.0, lit=False, mm=None):
    """Храм Христа Спасителя: белый крестово-купольный объём, закомары, 4 звонницы, золотой шлемовидный купол."""
    mm = mm or M()
    c = Vector(c)
    fk = 0.4
    white = V.mat('XXCWhite', '#f8f1ea', shade='#b9b3d3', step=0.42, fogk=fk)
    if lit:
        white = V.mat('XXCWhiteLit', '#fff4e2', shade='#e8c89a', step=0.3, fogk=fk, floodlit=True)
    gold = V.mat('XXCGold', '#f4c34f', shade='#c0762a', hi='#fff6c2', step=0.42, hi_step=0.72, fogk=fk)
    if lit:
        gold = V.mat('GoldLit', '#ffd56a', shade='#ffb84a', hi='#fff8d0', step=0.3, hi_step=0.6, fogk=fk, floodlit=True)
    ol = 0.12 * s

    def P(x, y, z):
        return c + Vector((x, y, z)) * s
    B.box((100 * s, 100 * s, 6 * s), P(0, 0, 3), V.mat('XXCPod', '#d9c8c0', step=0.42, fogk=fk, floodlit=lit), outline=ol)
    B.box((60 * s, 60 * s, 34 * s), P(0, 0, 6 + 17), white, outline=ol)
    for rx, ry in ((76, 40), (40, 76)):
        B.box((rx * s, ry * s, 32 * s), P(0, 0, 6 + 16), white, outline=ol)
        # закомары: 3 полукруга на каждом торце рукава
    for ang in range(4):
        a = ang * math.pi / 2
        d = Vector((math.cos(a), math.sin(a), 0))
        n = Vector((-d.y, d.x, 0))
        for k, (off, rr) in enumerate(((-12, 7.5), (0, 9.5), (12, 7.5))):
            pc = c + (d * 38 + n * off + Vector((0, 0, 38))) * s
            B.cyl(rr * s, 2.0 * s, pc, white, rot=(math.pi / 2, 0, a + math.pi / 2), segs=24, outline=ol * 0.6)
            B.cyl(rr * 1.08 * s, 1.0 * s, pc - d * 0.8 * s, gold, rot=(math.pi / 2, 0, a + math.pi / 2), segs=24)
        # окна-арки
        for off in (-12, 0, 12):
            pw = c + (d * 38.2 + n * off + Vector((0, 0, 22))) * s
            B.box((0.6 * s, 3.6 * s, 11 * s), pw, V.mat('XXCWin', '#3a4a6a', step=0.5) if not lit else mm['warm'],
                  rot=(0, 0, a))
        # портики/колонны
        for k in range(6):
            pcol = c + (d * 39 + n * (-15 + k * 6) + Vector((0, 0, 14))) * s
            B.cyl(1.0 * s, 16 * s, pcol, white, segs=10, outline=ol * 0.4)
    # звонницы
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = P(sx * 26, sy * 26, 6 + 34)
            B.box((9 * s, 9 * s, 14 * s), p + Vector((0, 0, 7 * s)), white, outline=ol * 0.6)
            B.cyl(3.6 * s, 4 * s, p + Vector((0, 0, 16 * s)), white, segs=16, outline=ol * 0.5)
            onion(B, p + Vector((0, 0, 18 * s)), 4.2 * s, 9 * s, gold, outline=ol * 0.5, helmet=True, cross=gold)
    # центральный барабан и купол
    B.cyl(15 * s, 26 * s, P(0, 0, 40 + 13), white, segs=32, outline=ol)
    for k in range(16):
        a = 2 * math.pi * k / 16
        B.box((1.6 * s, 0.6 * s, 10 * s), P(math.cos(a) * 15.1, math.sin(a) * 15.1, 54),
              V.mat('XXCWin', '#3a4a6a', step=0.5) if not lit else mm['warm'], rot=(0, 0, a + math.pi / 2))
    B.cyl(16 * s, 2.0 * s, P(0, 0, 66.5), white, segs=32, outline=ol * 0.6)
    onion(B, P(0, 0, 67), 17 * s, 26 * s, gold, outline=ol, helmet=True, cross=gold)


def novodevichy(B, c, s=1.0, lit=True, mm=None, walls=True):
    """Новодевичий: шестиярусная колокольня (красная с белым), Смоленский собор (белый, 5 глав),
    зубчатые стены с башнями. c — центр колокольни на земле."""
    mm = mm or M()
    c = Vector(c)
    red = V.mat('NDRed', '#d65a3e', shade='#8a2f2a', step=0.4)
    white = V.mat('NDWhite', '#fbf3e4', shade='#b9a9b8', step=0.4)
    gold = gold_m()
    if lit:
        red = V.mat('NDRedLit', '#ea8460', shade='#bf5a46', step=0.3, floodlit=True)
        white = V.mat('NDWhiteLit', '#fff6e6', shade='#f2cc9a', step=0.3, floodlit=True)
        gold = V.mat('NDGoldLit', '#ffe08a', shade='#ffc04a', hi='#fffbe0', step=0.3, floodlit=True)
    ol = 0.08 * s
    # колокольня: ярусы-восьмерики
    z = 0.0
    tiers = [(9.0, 10.0), (7.6, 9.0), (6.6, 8.0), (5.6, 7.2), (4.6, 6.4), (3.6, 5.6)]
    for i, (r, h) in enumerate(tiers):
        p = c + Vector((0, 0, (z + h / 2) * s))
        B.cyl(r * s, h * s, p, red if i % 2 == 0 else red, segs=8, outline=ol)
        # белые карнизы, арки
        B.cyl(r * 1.08 * s, 0.7 * s, c + Vector((0, 0, (z + h) * s)), white, segs=8, outline=ol * 0.5)
        for k in range(8):
            a = 2 * math.pi * (k + 0.5) / 8
            pw = c + Vector((math.cos(a) * r * 0.93, math.sin(a) * r * 0.93, z + h * 0.5)) * s
            B.box((0.4 * s, r * 0.5 * s, h * 0.55 * s), pw, mm['warm'] if (lit and i in (1, 3, 5)) else white,
                  rot=(0, 0, a))
        z += h
    onion(B, c + Vector((0, 0, z * s)), 2.6 * s, 7 * s, gold, outline=ol * 0.5, cross=gold)
    # собор
    cc = c + Vector((-38, 14, 0)) * s
    B.box((30 * s, 26 * s, 24 * s), cc + Vector((0, 0, 12 * s)), white, outline=ol)
    for k in range(4):  # закомары
        for side in (-1, 1):
            B.cyl(3.6 * s, 1.0 * s, cc + Vector(((-11.25 + k * 7.5) * s, side * 13.2 * s, 24 * s)), white,
                  rot=(math.pi / 2, 0, 0), segs=16, outline=ol * 0.5)
    for (dx, dy, big) in ((0, 0, True), (-8, -7, False), (8, -7, False), (-8, 7, False), (8, 7, False)):
        p = cc + Vector((dx, dy, 24)) * s
        rr = 4.2 if big else 3.0
        B.cyl(rr * s, 7 * s, p + Vector((0, 0, 3.5 * s)), white, segs=16, outline=ol * 0.5)
        onion(B, p + Vector((0, 0, 7 * s)), rr * 1.25 * s, rr * 2.6 * s, gold if big else V.mat('Silver', '#e6ecf6', shade='#a9b6cf', hi='#ffffff', step=0.42, hi_step=0.75, floodlit=lit), outline=ol * 0.5, cross=gold)
    if walls:
        # зубчатая стена с башнями вдоль X перед монастырём (со стороны пруда, -Y)
        wy = c.y - 30 * s
        for k in range(40):
            x = c.x + (-110 + k * 5.0) * s
            p = Vector((x, wy, 0))
            B.box((5.0 * s, 2.0 * s, 9 * s), p + Vector((0, 0, 4.5 * s)), red, outline=ol * 0.5)
            for dx in (-1.25, 1.25):
                B.box((1.6 * s, 2.1 * s, 1.7 * s), p + Vector((dx * s, 0, 9.85 * s)), red, outline=ol * 0.3)
        for x in (-110, -55, 45, 90):
            p = Vector((c.x + x * s, wy, 0))
            B.cyl(4.5 * s, 16 * s, p + Vector((0, 0, 8 * s)), red, segs=8, outline=ol * 0.6)
            B.cyl(4.9 * s, 0.8 * s, p + Vector((0, 0, 16.2 * s)), white, segs=8)
            B.cyl(3.4 * s, 3 * s, p + Vector((0, 0, 18 * s)), red, segs=8, outline=ol * 0.4)
            B.cyl(3.8 * s, 7 * s, p + Vector((0, 0, 23 * s)), V.mat('TowerRoof', '#4f8a72', shade='#2f5a4a', step=0.4, floodlit=lit), r2=0.2 * s,
                  segs=8, outline=ol * 0.5)
            onion(B, p + Vector((0, 0, 26.5 * s)), 0.7 * s, 2.0 * s, gold, outline=0, cross=gold)


def nikola_church(B, c, s=1.0, heading=0.0, mm=None):
    """Церковь Николая в Хамовниках: белые стены, оранжево-красный и зелёный декор, изразцы,
    пять зелёных глав, шатровая колокольня. c — центр храма; колокольня по -Y (к улице)."""
    mm = mm or M()
    c = Vector(c)
    rot = Euler((0, 0, heading))

    def P(x, y, z):
        v = Vector((x, y, z)) * s
        v.rotate(rot)
        return c + v
    white = V.mat('NkWhite', '#fbf6ee', shade='#b7b5c9', step=0.42)
    orange = V.mat('NkOrange', '#ee6a2a', shade='#a83a1f', step=0.42)
    green = V.mat('NkGreen', '#2f9a6a', shade='#1d5a44', hi='#7fdcae', step=0.42, hi_step=0.8)
    gold = gold_m()
    ol = 0.06 * s
    r = (0, 0, heading)
    # основной четверик
    B.box((14 * s, 14 * s, 12 * s), P(0, 0, 6), white, rot=r, outline=ol)
    # оранжевые лопатки по углам и пояса
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box((1.2 * s, 1.2 * s, 12 * s), P(sx * 6.6, sy * 6.6, 6), orange, rot=r)
    for z in (4.2, 8.4, 11.6):
        B.box((14.4 * s, 14.4 * s, 0.45 * s), P(0, 0, z), orange, rot=r)
    # кокошники с зелёными изразцами (ярусами)
    for side in range(4):
        a = heading + side * math.pi / 2
        for k in range(3):
            off = -4.5 + k * 4.5
            d = Vector((math.cos(a), math.sin(a), 0))
            n = Vector((-d.y, d.x, 0))
            pc = c + (d * 7.05 + n * off + Vector((0, 0, 12.2))) * s
            B.cyl(2.2 * s, 0.6 * s, pc, white, rot=(math.pi / 2, 0, a + math.pi / 2), segs=16, outline=ol * 0.5)
            B.cyl(2.45 * s, 0.3 * s, pc + d * 0.2 * s, orange, rot=(math.pi / 2, 0, a + math.pi / 2), segs=16)
            for t in range(3):
                B.box((0.2 * s, 0.6 * s, 0.6 * s), pc + d * 0.32 * s + n * (t - 1) * 0.8 * s - Vector((0, 0, 0.6 * s)),
                      green, rot=(0, 0, a))
            # окна с наличниками
            pw = c + (d * 7.05 + n * off + Vector((0, 0, 6.5))) * s
            B.box((0.3 * s, 1.6 * s, 2.8 * s), pw, orange, rot=(0, 0, a))
            B.box((0.35 * s, 1.0 * s, 2.2 * s), pw, mm['warm'], rot=(0, 0, a))
    # барабаны и главы: центральная + 4
    for (dx, dy, big) in ((0, 0, True), (-4, -4, False), (4, -4, False), (-4, 4, False), (4, 4, False)):
        p = P(dx, dy, 13)
        rr = 1.8 if big else 1.2
        B.cyl(rr * s, (5 if big else 3.5) * s, p + Vector((0, 0, (2.5 if big else 1.75) * s)), white, segs=12, outline=ol * 0.5)
        B.cyl(rr * 1.1 * s, 0.4 * s, p + Vector((0, 0, (4.6 if big else 3.2) * s)), orange, segs=12)
        onion(B, p + Vector((0, 0, (5 if big else 3.5) * s)), rr * 1.35 * s, rr * 2.8 * s, green, outline=ol * 0.5)
    # трапезная к колокольне
    B.box((10 * s, 12 * s, 7 * s), P(0, -12, 3.5), white, rot=r, outline=ol)
    B.box((10.4 * s, 12.4 * s, 0.5 * s), P(0, -12, 7.1), orange, rot=r)
    for k in range(3):
        for sd in (-1, 1):
            pw = P(sd * 5.05, -16 + k * 4, 3.8)
            B.box((0.3 * s, 1.2 * s, 2.0 * s), pw, mm['warm'], rot=r)
            B.box((0.25 * s, 1.6 * s, 2.5 * s), pw - Vector((0, 0, 0)) , orange, rot=r)
    # колокольня: четверик-восьмерик-шатёр
    bt = P(0, -21, 0)
    B.box((7 * s, 7 * s, 10 * s), bt + Vector((0, 0, 5 * s)), white, rot=r, outline=ol)
    B.box((7.4 * s, 7.4 * s, 0.5 * s), bt + Vector((0, 0, 10 * s)), orange, rot=r)
    B.cyl(3.6 * s, 7 * s, bt + Vector((0, 0, 13.5 * s)), white, segs=8, outline=ol)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8 + heading
        B.box((0.3 * s, 1.6 * s, 3.2 * s), bt + Vector((math.cos(a) * 3.4, math.sin(a) * 3.4, 13.5)) * s,
              orange, rot=(0, 0, a))
    B.cyl(3.9 * s, 0.5 * s, bt + Vector((0, 0, 17.2 * s)), orange, segs=8)
    # шатёр (зелёный в «ширинках»)
    B.cyl(3.6 * s, 11 * s, bt + Vector((0, 0, 23 * s)), V.mat('NkTent', '#2f9a6a', shade='#1d5a44', step=0.42,
                                                               pattern=('checker', '#f6f0e4', 1.3)), r2=0.6 * s, segs=8,
          outline=ol)
    for z, rr in ((20.5, 2.9), (24.5, 1.9)):  # слухи
        for k in range(4):
            a = 2 * math.pi * k / 4 + heading
            B.box((0.5 * s, 1.0 * s, 1.4 * s), bt + Vector((math.cos(a) * rr, math.sin(a) * rr, z)) * s, white,
                  rot=(0, 0, a))
    onion(B, bt + Vector((0, 0, 28.5 * s)), 0.9 * s, 2.4 * s, green, outline=ol * 0.4)
    # снег на крышах
    B.box((14.2 * s, 14.2 * s, 0.35 * s), P(0, 0, 12.3), mm['snow'], rot=r)
    B.box((10.2 * s, 12.2 * s, 0.3 * s), P(0, -12, 7.45), mm['snow'], rot=r)


def pushkinsky_bridge(B, c, span=200, heading=0.0, s=1.0, lit=False, mm=None):
    """Пушкинский (Андреевский) мост: арка-ферма и застеклённая галерея сверху. Ось моста по X (до поворота)."""
    mm = mm or M()
    c = Vector(c)
    rot = Euler((0, 0, heading))

    def P(x, y, z):
        v = Vector((x, y, z))
        v.rotate(rot)
        return c + v
    steel = V.mat('BridgeSteel', '#9fb0c8', shade='#5a6a88', step=0.42, hi='#e6f0ff', hi_step=0.85)
    deck_m = V.mat('BridgeDeck', '#c9cdd6', step=0.42)
    gal = mm['warm'] if lit else V.mat('GalleryGlass', '#7fb2d9', shade='#4a7aa6', hi='#e0f2ff', step=0.5, hi_step=0.75)
    L = span
    H = 14.0
    r = (0, 0, heading)
    B.box((L, 14, 1.2), P(0, 0, 9), deck_m, rot=r, outline=0.05)
    for sy in (-6.5, 6.5):
        prev = None
        for i in range(41):
            t = i / 40
            x = -L / 2 + L * t
            z = 9 + H * 4 * t * (1 - t) + 0.6
            p = P(x, sy, z)
            if prev:
                B.seg(prev, p, 0.7, steel, segs=6, outline=0.03)
            # подвески
            if 0 < i < 40 and i % 2 == 0:
                B.seg(P(x, sy, 9.6), p, 0.12, steel, segs=4)
            prev = p
    # галерея
    B.box((L * 0.86, 10, 4.2), P(0, 0, 9.6 + 2.1), gal, rot=r, outline=0.04)
    for k in range(30):
        x = -L * 0.43 + k * (L * 0.86 / 29)
        B.box((0.4, 10.2, 4.3), P(x, 0, 9.6 + 2.15), steel, rot=r)
    B.box((L * 0.87, 10.6, 0.5), P(0, 0, 14.0), steel, rot=r, outline=0.03)
    B.box((L * 0.87, 10.6, 0.25), P(0, 0, 14.35), mm['snow'], rot=r)
    # опоры
    for sx in (-L / 2, L / 2):
        B.box((10, 16, 10), P(sx, 0, 4.5), V.mat('Granite', '#9a8a86', step=0.42), rot=r, outline=0.05)


def embankment(B, y0, y1, x_parapet, mm=None, ground=0.15, lamps_step=24.0, lit=True):
    """Гранитный парапет набережной вдоль Y, фонари. Река — со стороны +X."""
    mm = mm or M()
    gran = V.mat('Granite', '#9a8a86', shade='#5e5462', step=0.42, pattern=('brick', '#8f7f7c', '#6f6470', 0.9, (0.6, 0.45)))
    L = y1 - y0
    yc = (y0 + y1) / 2
    B.box((0.6, L, 1.05), (x_parapet, yc, ground + 0.52), gran, outline=0.02)
    B.box((0.72, L, 0.12), (x_parapet, yc, ground + 1.1), V.mat('GraniteTop', '#b3a5a1', step=0.42), outline=0.01)
    B.box((0.74, L, 0.06), (x_parapet, yc, ground + 1.18), mm['snow'])
    y = y0
    while y < y1:
        lamp_moscow(B, (x_parapet - 0.6, y, ground), mm=mm)
        y += lamps_step


def river(B, x0, x1, y0, y1, z=-1.6, seed=1, mm=None):
    """Река зимой: тёмная вода и льдины."""
    mm = mm or M()
    water = V.mat('Water', '#2c4a72', shade='#1d3150', hi='#8fb6e6', step=0.5, hi_step=0.88,
                  pattern=('noise', '#35598a', 0.08, 0.35))
    B.box((x1 - x0, y1 - y0, 0.2), ((x0 + x1) / 2, (y0 + y1) / 2, z), water)
    rng = random.Random(seed)
    ice = V.mat('Ice', '#eef4ff', shade='#9fb4dc', step=0.4)
    for k in range(260):
        x = rng.uniform(x0 + 2, x1 - 2)
        y = rng.uniform(y0, y1)
        sz = rng.uniform(0.8, 4.0)
        B.box((sz, sz * rng.uniform(0.6, 1.4), 0.15), (x, y, z + 0.15), ice, rot=(0, 0, rng.uniform(0, 3)), outline=0.0)


def far_city(B, x0, x1, y, depth=20, seed=3, hmin=12, hmax=40, lit=0.3, mm=None, cols=None):
    """Дальний ряд домов-силуэтов (без деталей, с окнами-точками)."""
    mm = mm or M()
    rng = random.Random(seed)
    cols = cols or ['#e8d9c4', '#d8c7ce', '#cfd6e4', '#efe2c8', '#d9cbd8']
    x = x0
    while x < x1:
        w = rng.uniform(10, 26)
        h = rng.uniform(hmin, hmax)
        col = rng.choice(cols)
        m = V.mat('Far' + col, col, step=0.42)
        B.box((w, depth, h), (x + w / 2, y + rng.uniform(-4, 4), h / 2), m, outline=0.0)
        B.box((w + 0.4, depth + 0.4, 0.5), (x + w / 2, y, h + 0.2), mm['snow'])
        if lit:
            for k in range(int(w * h / 18)):
                if rng.random() < lit:
                    B.box((0.3, 1.2, 1.4), (x + rng.uniform(1, w - 1), y - depth / 2 - 0.2, rng.uniform(2, h - 2)),
                          mm['warm'], rot=(0, 0, math.pi / 2))
        x += w + rng.uniform(0, 3)


def moscow_city(B, c, s=1.0, mm=None):
    """Небоскрёбы Москва-Сити вдали (силуэты в дымке)."""
    mm = mm or M()
    c = Vector(c)
    gl = V.mat('CityGlass', '#7f9fc9', shade='#56739e', hi='#d6e6ff', step=0.45, hi_step=0.8)
    for (dx, dy, w, h, tw) in ((0, 0, 30, 330, 0.0), (40, 10, 34, 300, 0.3), (-40, -5, 28, 260, 0.0), (80, -10, 26, 240, 0.0),
                               (-80, 10, 24, 200, 0.0), (120, 0, 22, 180, 0.0), (20, 40, 20, 190, 0.0)):
        p = c + Vector((dx, dy, 0)) * s
        B.box((w * s, w * s, h * s), p + Vector((0, 0, h * s / 2)), gl, rot=(0, 0, tw))
        B.box((w * 0.3 * s, w * 0.3 * s, 15 * s), p + Vector((0, 0, (h + 7) * s)), gl)


def clouds(B, n=14, seed=4, y=(500, 900), x=(-500, 500), z=(120, 300), col='#f6d2dc', shade='#9a8ac6', hi=None, size=(30, 70)):
    """Аниме-облака: гроздья сфер, светлый верх/розовый низ, без дымки."""
    rng = random.Random(seed)
    m = V.mat('Cloud' + col, col, shade=shade, hi=hi, step=0.38, fog=False)
    for i in range(n):
        cx, cy, cz = rng.uniform(*x), rng.uniform(*y), rng.uniform(*z)
        S = rng.uniform(*size)
        for k in range(9):
            r = S * rng.uniform(0.28, 0.5)
            px = cx + rng.uniform(-1, 1) * S
            pz = cz + rng.uniform(0, 0.5) * S * 0.5 + (S * 0.25 if abs(px - cx) < S * 0.45 else 0)
            B.sph(r, (px, cy + rng.uniform(-6, 6), pz), m, scale=(1, 0.6, 0.72), segs=18, rings=9, smooth=True)


def sidewalk_snow(B, x_wall, y0, y1, face=1, mm=None, seed=2, ground=0.15):
    """Снег, сдвинутый к стене дома, и мокрые пятна на плитке."""
    mm = mm or M()
    rng = random.Random(seed)
    y = y0
    while y < y1:
        ln = rng.uniform(1.5, 5)
        B.sph(1.0, (x_wall + face * 0.35, y + ln / 2, ground), mm['snow'], scale=(0.55, ln / 2, rng.uniform(0.15, 0.35)),
              segs=14, rings=6, smooth=True)
        y += ln * rng.uniform(0.9, 1.6)
    wet = V.mat('Slush', '#b6b0b6', shade='#857f93', step=0.4)
    for k in range(int((y1 - y0) / 3)):
        B.sph(1.0, (x_wall + face * rng.uniform(1.5, 3.2), rng.uniform(y0, y1), ground - 0.045),
              wet, scale=(rng.uniform(0.4, 1.2), rng.uniform(0.6, 1.8), 0.05), segs=12, rings=4, smooth=True)


# ---------------------------------------------------------------- шпиц v2
def spitz2(name, loc=(0, 0, 0), heading=0.0, fur='#f4a24c', coat='#ff8fc0', s=1.0):
    """Пушистый шпиц в стёганом пуховике с капюшоном. Мордой в -Y. Возвращает (root, legs) — ноги для анимации."""
    import bpy
    root = bpy.data.objects.new(name, None)
    K._new(root)
    B = Batch(name)
    mf = V.mat('Fur' + fur, fur, shade='#c9702e', hi='#ffd8a0', step=0.4, hi_step=0.85)
    mc = V.mat('DogCoat' + coat, coat, shade='#c4508a', hi='#ffe0f0', step=0.35, hi_step=0.85)
    dark = V.glow('DogEye', '#120c14', 1.0)
    wh = V.glow('DogEyeW', '#ffffff', 1.2)
    # тело в пуховике: стёганые кольца
    for k in range(6):
        y = -0.12 + k * 0.06
        B.loft([(Vector((0, y - 0.03, 0.31)), 0.155, 0.135), (Vector((0, y, 0.31)), 0.17, 0.15), (Vector((0, y + 0.03, 0.31)), 0.155, 0.135)],
               mc, segs=16, outline=0.006, ref=Vector((1, 0, 0)))
    B.sph(0.16, (0, 0.2, 0.3), mf, scale=(0.95, 0.8, 0.9), segs=16, rings=8, smooth=True, outline=0.006)
    # капюшон пуховика (опущен на шею) + «лого» без бренда
    B.loft([(Vector((0, -0.18, 0.36)), 0.15, 0.13), (Vector((0, -0.2, 0.44)), 0.14, 0.12)], mc, segs=16, outline=0.006)
    B.box((0.06, 0.01, 0.03), (0.12, -0.08, 0.36), V.glow('PatchW', '#ffffff', 1.0), rot=(0, 0, 0.4))
    # голова: грива из пушистых сфер
    hc = Vector((0, -0.26, 0.5))
    B.sph(0.13, hc, mf, segs=18, rings=9, smooth=True, outline=0.006)
    rng = random.Random(3)
    for k in range(16):
        a = 2 * math.pi * k / 16
        p = hc + Vector((math.cos(a) * 0.13, 0.04, math.sin(a) * 0.12 - 0.02))
        B.sph(0.06, p, mf, segs=10, rings=6, smooth=True, outline=0.004)
    B.sph(0.055, hc + Vector((0, -0.11, -0.03)), mf, scale=(1, 1.1, 0.85), segs=12, rings=6, smooth=True, outline=0.004)
    B.sph(0.018, hc + Vector((0, -0.165, -0.02)), dark, segs=10, rings=6, smooth=True)
    for sd in (-1, 1):
        B.sph(0.024, hc + Vector((0.05 * sd, -0.11, 0.035)), dark, scale=(1, 0.6, 1.15), segs=10, rings=6, smooth=True)
        B.sph(0.008, hc + Vector((0.045 * sd, -0.128, 0.045)), wh, segs=8, rings=4)
        B.cyl(0.038, 0.08, hc + Vector((0.06 * sd, 0.0, 0.14)), mf, r2=0.004, rot=(0, 0.35 * sd, 0), segs=8, outline=0.004)
    B.sph(0.01, hc + Vector((0, -0.15, -0.065)), V.glow('DogTongue', '#ff7a8a', 1.0), scale=(1.3, 1, 0.6), segs=8, rings=4)
    # хвост-бублик
    B.sph(0.1, (0, 0.24, 0.47), mf, scale=(0.8, 1.0, 1.1), segs=14, rings=7, smooth=True, outline=0.006)
    obs = B.done()
    for o in obs:
        o.parent = root
    legs = []
    for sd in (-1, 1):
        for fy in (-0.12, 0.16):
            Bl = Batch(name + 'leg')
            Bl.cyl(0.05, 0.16, (0, 0, -0.07), mf, r2=0.042, segs=10, outline=0.004)
            Bl.sph(0.052, (0, -0.015, -0.16), mf, scale=(1, 1.25, 0.65), segs=10, rings=5, smooth=True, outline=0.004)
            lo = Bl.done()[0]
            pivot = bpy.data.objects.new(name + '_legp', None)
            K._new(pivot)
            pivot.parent = root
            pivot.location = (0.09 * sd, fy, 0.19)
            lo.parent = pivot
            legs.append(pivot)
    root.location = loc
    root.rotation_euler = (0, 0, heading)
    root.scale = (s, s, s)
    return root, legs


def trot(root, legs, f0, f1, speed=0.45, start=(0, 0), heading=0.0, z=0.15, cycle=12):
    """Рысь шпица: ноги по диагонали, лёгкое подпрыгивание, перемещение вдоль heading (морда в -Y)."""
    d = Vector((0, -1, 0))
    d.rotate(Euler((0, 0, heading)))
    p0 = Vector((start[0], start[1], z))
    root.rotation_euler = (0, 0, heading)
    root.location = p0
    root.keyframe_insert('location', frame=f0)
    root.location = p0 + d * speed * (f1 - f0) / 30.0
    root.keyframe_insert('location', frame=f1)
    for fc in K._iter_fcurves(root):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    for i, lp in enumerate(legs):
        ph = 0.0 if i in (0, 3) else 0.5
        for k in range(5):
            t = k / 4
            lp.rotation_euler = (math.radians(28 * math.sin(2 * math.pi * (t + ph))), 0, 0)
            lp.keyframe_insert('rotation_euler', frame=f0 + t * cycle)
        for fc in K._iter_fcurves(lp):
            fc.modifiers.new('CYCLES')
