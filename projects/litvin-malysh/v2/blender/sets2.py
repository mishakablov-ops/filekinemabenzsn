"""Сцены «Сын Литвина» v2 (13.12.2026) в аниме-стиле khamovniki v2: батч-геометрия, cel-материалы, много мелочей.
matinee — новогодний утренник в музыкальном зале садика; penthouse — пентхаус в Дубае утром; street — бульвар
с пальмами и небоскрёбами (день / закат); group — группа садика «Солнышко»; nursery — детская ночью.
Ось: камера обычно смотрит в +Y, герои лицом в −Y."""
import math, random
from mathutils import Vector
import bpy
import anime_kit as K
import anime_v2 as V
import anime_city as C

PASTEL = ['#ff8fb0', '#7fc8ff', '#ffd25a', '#8fe08a', '#c79bff', '#ff9a5a', '#5ad0c0', '#ff6a6a', '#ffffff']


def M2():
    mm = C.M()
    mm.update({
        'gold': V.mat('Gold', '#f6c445', shade='#b0781c', hi='#fff6c8', step=0.42, hi_step=0.8, floodlit=True),
        'white': V.mat('White', '#fbfaf6', shade='#c9cbe0', step=0.42),
        'green': V.mat('FirG', '#2f8a5a', shade='#1c5a44', hi='#5fc08a', step=0.42, hi_step=0.86),
        'string': V.mat('String', '#e9e6f0', step=0.5),
    })
    return mm


def mat_(name, col, **kw):
    kw.setdefault('step', 0.42)
    return V.mat(name, col, **kw)


# ---------------------------------------------------------------- общие мелочи
def fir(B, loc, h=3.0, seed=1, mm=None, ornaments=40, bulbs=60, star=True):
    """Наряженная ёлка: ярусы-конусы, шары, огоньки, мишура, звезда."""
    mm = mm or M2()
    rng = random.Random(seed)
    x, y, z = loc
    g = mm['green']
    B.cyl(0.08, 0.35, (x, y, z + 0.17), mat_('Trunk', '#6a4428'), segs=8)
    B.cyl(0.32, 0.28, (x, y, z + 0.14), mat_('Pot', '#c83a3a', hi='#ff8a8a', hi_step=0.85), r2=0.38, segs=14, outline=0.01)
    tiers = 4
    for k in range(tiers):
        t = k / tiers
        r = h * 0.36 * (1 - t * 0.72)
        z0 = z + 0.3 + h * 0.2 * k
        B.cyl(r, h * 0.34, (x, y, z0 + h * 0.17), g, r2=r * 0.18, segs=18, outline=0.012)
    cols = ['#ff3a4a', '#ffd23a', '#3aa0ff', '#ff7ad0', '#ffffff', '#9a5aff']
    for k in range(ornaments):
        u = rng.uniform(0.05, 0.92)
        a = rng.uniform(0, 2 * math.pi)
        zz = z + 0.35 + u * h * 0.9
        rr = h * 0.36 * (1 - u * 0.8) * 0.92
        if abs(math.sin(a)) < 0.2 and math.cos(a) > 0:
            continue
        c = rng.choice(cols)
        B.sph(0.06 + 0.03 * (1 - u), (x + math.cos(a) * rr, y - abs(math.sin(a)) * rr if rng.random() < 0.8 else y + math.sin(a) * rr, zz),
              mat_('Orn' + c, c, hi='#ffffff', hi_step=0.7, floodlit=True), segs=10, rings=6, outline=0.004, smooth=True)
    for k in range(bulbs):
        u = k / bulbs
        a = u * 2 * math.pi * 5
        zz = z + 0.4 + u * h * 0.86
        rr = h * 0.36 * (1 - u * 0.8) * 1.0
        B.sph(0.03, (x + math.cos(a) * rr, y + math.sin(a) * rr, zz), mm['bulb'] if k % 3 else mm['bulbw'], segs=6, rings=4)
    if star:
        sc = Vector((x, y - 0.02, z + 0.3 + h * 0.98))
        pts = []
        for k in range(10):
            a = math.pi / 2 + k * math.pi / 5
            r = 0.2 if k % 2 == 0 else 0.09
            pts.append(sc + Vector((math.cos(a) * r, 0, math.sin(a) * r)))
        B.poly(pts, V.glow('StarG', '#ffd84a', 2.6))
        B.poly(list(reversed([p + Vector((0, 0.01, 0)) for p in pts])), V.glow('StarG', '#ffd84a', 2.6))


def balloons(B, loc, n=5, seed=0, h=2.2, mm=None):
    mm = mm or M2()
    rng = random.Random(seed)
    x, y, z = loc
    for k in range(n):
        c = rng.choice(PASTEL[:-1])
        p = Vector((x + rng.uniform(-0.35, 0.35), y + rng.uniform(-0.25, 0.25), z + h + rng.uniform(-0.25, 0.35)))
        B.sph(0.2, p, mat_('Bal' + c, c, hi='#ffffff', hi_step=0.75, floodlit=True), scale=(1, 1, 1.18), segs=14, rings=8,
              outline=0.008, smooth=True)
        B.seg(p - Vector((0, 0, 0.23)), Vector((x, y, z + 0.05)), 0.005, mm['string'], segs=4)


def hang_snowflakes(B, n, x_rng, y_rng, z_ceil, seed=0, mm=None, keep_out=None):
    """keep_out(x, y) -> True: в этой точке не вешать (например, перед надписью на стене)."""
    mm = mm or M2()
    rng = random.Random(seed)
    for k in range(n):
        x, y = rng.uniform(*x_rng), rng.uniform(*y_rng)
        if keep_out and keep_out(x, y):
            continue
        zz = z_ceil - rng.uniform(0.5, 1.2)
        B.seg((x, y, z_ceil), (x, y, zz + 0.2), 0.004, mm['string'], segs=4)
        C.snowflake(B, (x, y, zz), rng.uniform(0.14, 0.24), mm['white'])


def flags(B, p0, p1, n=16, sag=0.3, seed=0, mm=None):
    """Гирлянда-флажки."""
    mm = mm or M2()
    rng = random.Random(seed)
    p0, p1 = Vector(p0), Vector(p1)
    prev = None
    for i in range(n + 1):
        t = i / n
        p = p0.lerp(p1, t) - Vector((0, 0, sag * 4 * t * (1 - t)))
        if prev is not None:
            B.seg(prev, p, 0.006, mm['string'], segs=4)
            c = PASTEL[(i + seed) % (len(PASTEL) - 1)]
            mid = (prev + p) / 2
            B.poly([prev, p, mid - Vector((0, 0, 0.22))], mat_('Flag' + c, c, floodlit=True))
            B.poly([p, prev, mid - Vector((0, 0, 0.22))], mat_('Flag' + c, c, floodlit=True))
        prev = p


def wall_text(body, size, loc, col, rot=(math.pi / 2, 0, 0), emit=0.0):
    m = V.glow('Txt' + col, col, emit) if emit else mat_('Txt' + col, col, floodlit=True)
    return C.text(body, size, loc, m, rot=rot, extrude=0.02)


def drawing(B, c, w=0.5, h=0.38, seed=0, face='+y'):
    """Детский рисунок на стене: лист, солнце, домик, человечек — набор цветных штрихов."""
    rng = random.Random(seed)
    x, y, z = c
    paper = mat_('Paper', '#fffdf4', floodlit=True)
    dy = -0.012 if face == '+y' else 0.012
    B.box((w, 0.01, h), (x, y, z), paper, outline=0.003)
    sun = mat_('DSun', '#ffc21a', floodlit=True)
    B.cyl(0.05, 0.005, (x + w * 0.3, y + dy, z + h * 0.28), sun, rot=(math.pi / 2, 0, 0), segs=10)
    for k in range(rng.randint(3, 6)):
        c = rng.choice(['#ff4a5a', '#3a8aff', '#2ab05a', '#8a4aff', '#ff8a1a'])
        a = Vector((x + rng.uniform(-w * 0.4, w * 0.3), y + dy, z + rng.uniform(-h * 0.4, h * 0.2)))
        b = a + Vector((rng.uniform(-0.15, 0.15), 0, rng.uniform(-0.12, 0.12)))
        B.seg(a, b, 0.008, mat_('Crayon' + c, c, floodlit=True), segs=4)


def window_frame(B, x, y, w, h, z0, m, axis='y'):
    """Рама окна: стена вдоль X (axis 'y' — окно в плоскости XZ на y)."""
    t = 0.1
    if axis == 'y':
        B.box((w + t, 0.16, t), (x, y, z0), m, outline=0.006)
        B.box((w + t, 0.16, t), (x, y, z0 + h), m, outline=0.006)
        for xx in (x - w / 2, x, x + w / 2):
            B.box((t * 0.8, 0.16, h), (xx, y, z0 + h / 2), m, outline=0.006)
        B.box((w + 0.3, 0.3, 0.06), (x, y - 0.12, z0 - 0.02), m, outline=0.006)
    else:
        B.box((0.16, w + t, t), (x, y, z0), m, outline=0.006)
        B.box((0.16, w + t, t), (x, y, z0 + h), m, outline=0.006)
        for yy in (y - w / 2, y, y + w / 2):
            B.box((0.16, t * 0.8, h), (x, yy, z0 + h / 2), m, outline=0.006)
        B.box((0.3, w + 0.3, 0.06), (x + (0.12 if x < 0 else -0.12), y, z0 - 0.02), m, outline=0.006)


def palm(B, loc, h=7.0, seed=0, lean=0.0, fronds=9, sc=1.0):
    """Пальма; sc — масштаб кроны и ствола (0.3 — пальма в кадке)."""
    rng = random.Random(seed)
    x, y, z = loc
    tr = mat_('PalmT', '#a77a4a', shade='#6a4a2e', hi='#d9b07a', hi_step=0.85, pattern=('stripes', '#8a6038', 0.35, 'Z'))
    lf = mat_('PalmL', '#3aa05a', shade='#1f6a44', hi='#7ad07a', hi_step=0.86)
    pts = []
    n = 8
    for i in range(n + 1):
        t = i / n
        pts.append(Vector((x + lean * h * t * t, y, z + h * t)))
    for a, b in zip(pts[:-1], pts[1:]):
        r = (0.22 - 0.08 * (a.z - z) / h) * sc
        B.seg(a, b, r, tr, segs=8, r2=r * 0.95)
    top = pts[-1]
    B.sph(0.32 * sc, top, mat_('PalmC', '#7a5a2a'), segs=8, rings=5)
    for k in range(fronds):
        ang = 2 * math.pi * k / fronds + rng.uniform(-0.2, 0.2)
        L = rng.uniform(2.4, 3.2) * sc
        d = Vector((math.cos(ang), math.sin(ang), 0))
        prev = top
        prev_w = 0.05
        for j in range(1, 7):
            t = j / 6
            p = top + d * L * t + Vector((0, 0, (0.9 * t - 2.2 * t * t) * sc))
            w = (0.42 * math.sin(math.pi * min(1, t * 1.05)) + 0.04) * sc
            side = Vector((-d.y, d.x, 0)) * w
            B.poly([prev - side * prev_w / max(w, 1e-3), prev + side * prev_w / max(w, 1e-3), p + side, p - side], lf)
            B.poly([prev + side * prev_w / max(w, 1e-3), prev - side * prev_w / max(w, 1e-3), p - side, p + side], lf)
            prev, prev_w = p, w
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        B.sph(0.12 * sc, top + Vector((math.cos(a) * 0.25, math.sin(a) * 0.25, -0.3)) * sc, mat_('Coco', '#5a3a1e'),
              segs=8, rings=5)


def tower(B, x, y, w, d, h, col='#9fc3e6', band='#e8f2ff', seed=0, crown=None, lit=0.0, mm=None):
    """Небоскрёб: стекло с горизонтальными полосами и вертикальными рёбрами; crown — 'spire'/'slant'/'ring'."""
    mm = mm or M2()
    rng = random.Random(seed)
    g = mat_('Tw' + col, col, shade=C._darken(col, 0.7), hi='#ffffff', step=0.45, hi_step=0.83)
    bm_ = mat_('TwB' + band, band, step=0.45)
    B.box((w, d, h), (x, y, h / 2), g, outline=0.04)
    fl = 4.0
    for k in range(1, int(h / fl)):
        if k % 3 == 0:
            B.box((w + 0.12, d + 0.12, 0.35), (x, y, k * fl), bm_)
    for k in range(1, int(w / 3.0)):
        B.box((0.25, d + 0.1, h), (x - w / 2 + k * 3.0, y, h / 2), bm_)
    if lit:
        for k in range(int(w * h / 14)):
            if rng.random() < lit:
                B.box((1.8, 0.2, 1.6), (x + rng.uniform(-w / 2 + 1, w / 2 - 1), y - d / 2 - 0.1, rng.uniform(3, h - 3)),
                      mm['warm'])
    if crown == 'spire':
        B.cyl(w * 0.18, h * 0.25, (x, y, h + h * 0.125), bm_, r2=0.15, segs=8, outline=0.02)
    elif crown == 'slant':
        B.box((w, d, h * 0.15), (x, y, h + h * 0.05), g, rot=(0.35, 0, 0), outline=0.03)
    elif crown == 'ring':
        B.cyl(w * 0.62, 2.0, (x, y, h + 1.0), bm_, segs=16, outline=0.02)


def needle(B, c, s=1.0, col='#d9e6f4'):
    """Сверхвысокая башня-игла на горизонте (обобщённый силуэт): ступенчатые секции сужаются к шпилю."""
    x, y, z = c
    m = mat_('Needle', col, shade='#8aa0c0', hi='#ffffff', step=0.45, hi_step=0.82)
    hz = z
    for k in range(9):
        w = (34 - k * 3.4) * s
        hh = (38 - k * 2.2) * s
        for dx, dy in ((0, 0), (w * 0.35, w * 0.2), (-w * 0.35, w * 0.2)):
            B.box((w * 0.55, w * 0.55, hh), (x + dx * (1 - k / 10), y + dy * (1 - k / 10), hz + hh / 2), m, outline=0.05)
        hz += hh
    B.cyl(2.2 * s, 120 * s, (x, y, hz + 60 * s), m, r2=0.2, segs=10, outline=0.03)


def supercar(B, loc, heading=0.0, col='#ff6a1a', lights=True, s=1.0):
    """Низкий суперкар-клин (≈4.6 м × s). Лицом в −Y до поворота (heading — поворот вокруг Z)."""
    from mathutils import Euler
    c = Vector(loc)
    rot = Euler((0, 0, heading))

    def P(x, y, z):
        v = Vector((x, y, z)) * s
        v.rotate(rot)
        return c + v
    o = (lambda w: w * s)
    body = mat_('SC' + col, col, shade=C._darken(col, 0.62), hi='#ffffff', hi_step=0.84)
    blk = mat_('SCblk', '#141418', hi='#5a5a70', hi_step=0.85)
    glass = mat_('SCgl2', '#2c4470', shade='#1a2848', hi='#bcd8ff', step=0.5, hi_step=0.74)
    rim = mat_('SCrim', '#c9ccd6', hi='#ffffff', hi_step=0.8)
    ref = P(1, 0, 0) - c
    B.loft([(P(0, -2.3, 0.5), o(0.84), o(0.1)), (P(0, -1.7, 0.58), o(0.98), o(0.18)), (P(0, -0.4, 0.68), o(1.0), o(0.27)),
            (P(0, 1.0, 0.72), o(1.02), o(0.3)), (P(0, 2.25, 0.68), o(0.96), o(0.24))], body, segs=16, outline=0.02 * s,
           ref=ref)
    # кабина-капля: узкая и светлая, чтобы не читалась тёмным пузырём
    B.loft([(P(0, -0.85, 0.96), o(0.44), o(0.04)), (P(0, -0.25, 1.1), o(0.52), o(0.12)), (P(0, 0.6, 1.08), o(0.5), o(0.11)),
            (P(0, 1.35, 0.98), o(0.42), o(0.04))], glass, segs=12, outline=0.012 * s, ref=ref)
    # чёрный низ: сплиттер, пороги, диффузор
    B.box((o(1.8), o(0.3), o(0.06)), P(0, -2.2, 0.36), blk, rot=(0, 0, heading), outline=0.006 * s)
    for sx in (-1, 1):
        B.box((o(0.06), o(2.0), o(0.12)), P(sx * 0.98, 0.0, 0.4), blk, rot=(0, 0, heading))
        B.box((o(0.05), o(0.6), o(0.18)), P(sx * 1.0, 0.6, 0.66), blk, rot=(0, 0, heading))   # воздухозаборник
        for sy in (-1.45, 1.4):
            B.cyl(o(0.36), o(0.3), P(sx * 0.92, sy, 0.36), blk, rot=(0, math.pi / 2, heading), segs=16, outline=0.012 * s)
            B.cyl(o(0.22), o(0.31), P(sx * 0.93, sy, 0.36), rim, rot=(0, math.pi / 2, heading), segs=10)
        B.box((o(0.45), o(0.05), o(0.07)), P(sx * 0.55, -2.27, 0.58), V.glow('SChead', '#f4faff', 3.2 if lights else 1.2),
              rot=(0, 0, heading + sx * 0.18))
        B.box((o(0.5), o(0.05), o(0.07)), P(sx * 0.5, 2.38, 0.74), V.glow('SCtail', '#ff2a40', 2.6), rot=(0, 0, heading))
    B.box((o(0.9), o(0.04), o(0.12)), P(0, -2.31, 0.44), blk, rot=(0, 0, heading))           # решётка
    B.box((o(1.9), o(0.25), o(0.04)), P(0, 2.25, 1.0), blk, rot=(0, 0, heading), outline=0.008 * s)  # антикрыло
    for sx in (-0.7, 0.7):
        B.box((o(0.05), o(0.05), o(0.2)), P(sx, 2.25, 0.88), blk, rot=(0, 0, heading))


# ---------------------------------------------------------------- 1. утренник
def light_matinee():
    V.NIGHT = None
    V.CHAR_TINT = None
    V.FOG.update({'on': False})
    K.sky(top='#8fc6ff', mid='#cfe6ff', horizon='#fff4e0')
    K.sun(2.6, rot=(math.radians(58), 0, math.radians(-125)), col='#fff1dc', angle=3.0)


def matinee(seed=31, parents=True):
    """Музыкальный зал садика, утренник. Ёлка у задней стены (y≈+4.4), «сцена»-ковёр в центре (0, 1.4),
    ряды стульчиков с родителями y≈-3.2 и -4.3 лицом в +Y. Возвращает mm и список точек родителей."""
    mm = M2()
    rng = random.Random(seed)
    B = C.Batch('Hall')
    floor = mat_('Parquet', '#d9a06a', shade='#a8703e', hi='#f0c690', hi_step=0.9,
                 pattern=('brick', '#c98f5a', '#8a5a34', 2.2, (0.6, 0.15)))
    wall = mat_('HallWall', '#bfe4f6', shade='#8ab4d8', step=0.42)
    wall2 = mat_('HallWall2', '#ffe9b8', shade='#e0b880', step=0.42)
    trim = mat_('Trim', '#ffffff', shade='#c9d6ea')
    W, D, Hh = 7.0, 6.0, 3.6
    B.box((2 * W, 2 * D + 4, 0.1), (0, -2, -0.05), floor)
    B.box((2 * W, 0.3, Hh), (0, D, Hh / 2), wall, outline=0.02)
    B.box((0.3, 2 * D + 4, Hh), (-W, -2, Hh / 2), wall2, outline=0.02)
    B.box((0.3, 2 * D + 4, Hh), (W, -2, Hh / 2), wall2, outline=0.02)
    B.box((2 * W, 2 * D + 4, 0.2), (0, -2, Hh + 0.1), mat_('HallCeil', '#fbf6ee'))
    # панели и плинтусы
    for x in (-W + 0.16, W - 0.16):
        B.box((0.04, 2 * D + 4, 0.12), (x, -2, 0.06), trim)
        B.box((0.04, 2 * D + 4, 0.06), (x, -2, 1.0), trim)
    B.box((2 * W, 0.04, 0.12), (0, D - 0.16, 0.06), trim)
    # окна по левой стене: за ними пальмы и солнце (Дубай)
    fr = mat_('WinFr', '#ffffff', shade='#c9d6ea')
    for y in (-3.0, 0.2, 3.4):
        B.box((0.05, 2.0, 2.0), (-W + 0.1, y, 1.9), V.glow('SkyWin', '#cfeaff', 1.15))
        window_frame(B, -W + 0.18, y, 2.0, 2.0, 0.9, fr, axis='x')
        for k in range(2):
            pass
    # снаружи — пальмы и небо, видны в окна
    Bo = C.Batch('HallOut')
    for i, y in enumerate((-4.0, -0.8, 2.6, 5.0)):
        palm(Bo, (-W - 4.0 - (i % 2) * 2.5, y, 0), h=6.0 + (i % 2), seed=i, lean=0.05)
    Bo.done()
    # надпись и снежинки на задней стене
    t = wall_text('С НОВЫМ ГОДОМ!', 0.4, (0, D - 0.18, 2.72), '#e8344a')
    for k in range(12):
        x = -6.2 + k * 1.12
        if abs(x) < 3.2:
            continue
        C.snowflake(B, (x, D - 0.17, 2.6 + 0.4 * math.sin(k)), 0.22 + 0.08 * (k % 2), mm['white'])
    flags(B, (-W + 0.2, -1.0, 3.45), (W - 0.2, 2.5, 3.45), n=26, sag=0.4, seed=3, mm=mm)
    flags(B, (-W + 0.2, 2.5, 3.45), (W - 0.2, -1.0, 3.45), n=26, sag=0.4, seed=5, mm=mm)
    C.garland(B, (-W + 0.2, D - 0.25, 3.0), (-3.4, D - 0.25, 3.0), sag=0.3, n=20, mm=mm)
    C.garland(B, (3.4, D - 0.25, 3.0), (W - 0.2, D - 0.25, 3.0), sag=0.3, n=20, mm=mm)
    # снежинки на нитках — по бокам и над родителями, но не перед надписью «С Новым годом!»
    hang_snowflakes(B, 30, (-6, 6), (-5.5, 5), Hh, seed=2, mm=mm, keep_out=lambda x, y: abs(x) < 3.6 and y > -1.6)
    # задняя стена (за родителями): дверь с аркой из шаров, растяжка, окна-иллюминаторы, рисунки, гирлянды
    BY = -6.3
    B.box((2 * W, 0.3, Hh), (0, BY, Hh / 2), wall, outline=0.02)
    B.box((2 * W, 0.04, 0.12), (0, BY + 0.16, 0.06), trim)
    B.box((2 * W, 0.04, 0.06), (0, BY + 0.16, 1.0), trim)
    door = mat_('HallDoor', '#ffffff', shade='#b8c4d8', hi='#ffffff')
    B.box((1.7, 0.08, 2.3), (0, BY + 0.17, 1.15), door, outline=0.012)
    B.box((0.04, 0.1, 2.2), (0, BY + 0.2, 1.15), mat_('DoorGap', '#8aa0c0'))
    for sx in (-0.18, 0.18):
        B.box((0.05, 0.08, 0.35), (sx, BY + 0.24, 1.1), mm['gold'], outline=0.003)
    for k in range(34):
        a = math.pi * k / 33
        c = PASTEL[k % (len(PASTEL) - 1)]
        B.sph(0.16, (math.cos(a) * 1.15, BY + 0.35, 0.15 + math.sin(a) * 2.55),
              mat_('Bal' + c, c, hi='#ffffff', hi_step=0.75, floodlit=True), segs=10, rings=6, outline=0.006)
    wall_text('УТРЕННИК «ЗИМНЯЯ СКАЗКА»', 0.26, (0, BY + 0.18, 3.0), '#3a6ad0', rot=(math.pi / 2, 0, math.pi))
    for x in (-5.2, -3.4, 3.4, 5.2):
        B.cyl(0.55, 0.06, (x, BY + 0.17, 2.0), V.glow('PortWin', '#cfeaff', 1.2), rot=(math.pi / 2, 0, 0), segs=24)
        B.cyl(0.62, 0.08, (x, BY + 0.16, 2.0), fr, rot=(math.pi / 2, 0, 0), segs=24, outline=0.008)
        C.snowflake(B, (x, BY + 0.24, 2.0), 0.3, mm['white'])
    for k in range(8):
        x = -6.0 + k * 1.7
        if abs(x) < 1.6:
            continue
        drawing(B, (x, BY + 0.17, 1.25), w=0.5, h=0.38, seed=40 + k, face='-y')
    C.garland(B, (-W + 0.2, BY + 0.3, 3.3), (-1.3, BY + 0.3, 3.3), sag=0.35, n=22, mm=mm)
    C.garland(B, (1.3, BY + 0.3, 3.3), (W - 0.2, BY + 0.3, 3.3), sag=0.35, n=22, mm=mm)
    flags(B, (-W + 0.2, BY + 0.5, 3.4), (W - 0.2, BY + 0.5, 3.4), n=30, sag=0.35, seed=7, mm=mm)
    balloons(B, (-6.3, BY + 0.6, 0), n=6, seed=8, mm=mm)
    balloons(B, (6.3, BY + 0.6, 0), n=6, seed=9, mm=mm)
    fir(B, (-5.0, BY + 1.0, 0), h=2.2, seed=11, mm=mm, ornaments=30, bulbs=40)
    fir(B, (5.0, BY + 1.0, 0), h=2.2, seed=12, mm=mm, ornaments=30, bulbs=40)
    # ёлка, подарки
    fir(B, (1.7, 4.4, 0), h=3.1, seed=4, mm=mm, ornaments=55, bulbs=80)
    for k in range(7):
        c = rng.choice(PASTEL[:-1])
        s = rng.uniform(0.22, 0.4)
        p = (1.7 + rng.uniform(-1.2, 1.2), 4.4 - rng.uniform(0.7, 1.3), s / 2)
        B.box((s, s, s), p, mat_('Gift' + c, c, hi='#ffffff', hi_step=0.86, floodlit=True), rot=(0, 0, rng.uniform(0, 1)),
              outline=0.006)
        B.box((s + 0.01, 0.05, s + 0.01), p, mm['gold'], rot=(0, 0, 0))
    # детские рисунки-снеговики под надписью и арка из мишуры над «сценой»
    for k in range(8):
        x = -4.6 + k * 1.3
        if 0.6 < x < 2.8:
            continue
        drawing(B, (x, D - 0.17, 1.55), w=0.55, h=0.42, seed=20 + k)
    tins = [mat_('Tinsel' + c, c, hi='#ffffff', hi_step=0.7, floodlit=True) for c in ('#ffd23a', '#ff3a6a', '#3ad0ff')]
    for k in range(60):
        a = math.pi * k / 59
        p = Vector((math.cos(a) * 2.7, D - 0.5, 0.1 + math.sin(a) * 2.45))
        B.sph(0.09, p, tins[k % 3], segs=6, rings=4)
    # пианино слева у стены
    blk = mat_('Piano', '#1a1a22', hi='#5a5a7a', hi_step=0.8)
    B.box((1.5, 0.6, 1.3), (-4.6, 5.3, 0.65), blk, outline=0.012)
    B.box((1.4, 0.3, 0.05), (-4.6, 4.95, 0.78), mm['white'])
    for k in range(14):
        B.box((0.04, 0.18, 0.04), (-5.25 + k * 0.1, 4.95, 0.81), blk)
    B.box((0.5, 0.05, 0.35), (-4.6, 5.0, 1.45), mat_('Notes', '#fffdf4', floodlit=True), rot=(-0.2, 0, 0), outline=0.003)
    # шары по углам
    balloons(B, (-6.3, 5.3, 0), n=7, seed=1, mm=mm)
    balloons(B, (6.3, 5.3, 0), n=7, seed=2, mm=mm)
    balloons(B, (6.4, -1.0, 0), n=5, seed=3, mm=mm)
    balloons(B, (-6.4, -2.0, 0), n=5, seed=4, mm=mm)
    # ковёр-сцена
    B.cyl(2.3, 0.02, (0, 1.4, 0.011), mat_('Rug', '#e8344a', hi='#ff8a9a', hi_step=0.9,
                                             pattern=('stripes', '#ffd25a', 0.35, 'X')), segs=40, outline=0.006)
    B.cyl(1.9, 0.024, (0, 1.4, 0.012), mat_('Rug2', '#3a6ad0', pattern=('checker', '#5a8af0', 14.0)), segs=40)
    # лампы-плафоны
    for x in (-4, 0, 4):
        for y in (-3, 1.5):
            B.cyl(0.4, 0.08, (x, y, Hh - 0.05), V.glow('Lamp', '#fff6e0', 1.6), segs=16)
    # стульчики для родителей
    seats = []
    chair = mat_('Chair', '#ffd25a', hi='#fff0b0', hi_step=0.86)
    chair2 = mat_('Chair2', '#7fc8ff', hi='#d0ecff', hi_step=0.86)
    for row, yy in enumerate((-3.0, -4.2)):
        for k in range(8):
            x = -3.85 + k * 1.1 + (0.3 if row else 0)
            m_ = chair if (k + row) % 2 else chair2
            B.box((0.4, 0.38, 0.05), (x, yy, 0.32), m_, outline=0.005)
            B.box((0.4, 0.05, 0.36), (x, yy - 0.18, 0.52), m_, outline=0.005)
            for sx in (-0.17, 0.17):
                for sy in (-0.16, 0.16):
                    B.box((0.035, 0.035, 0.32), (x + sx, yy + sy, 0.16), m_)
            seats.append((x, yy))
    B.done()
    K.point((0, 0.5, 3.2), energy=420, col='#fff1dc', r=0.3)
    K.point((1.7, 3.6, 2.0), energy=120, col='#ffd08a', r=0.2)
    K.point((0, -3.5, 3.0), energy=260, col='#fff1dc', r=0.3)
    return mm, seats


# ---------------------------------------------------------------- 2. пентхаус
def light_penthouse():
    V.NIGHT = None
    V.CHAR_TINT = None
    V.FOG.update({'on': True, 'col': '#ffd6c0', 'start': 40.0, 'end': 900.0, 'max': 0.7})
    K.sky(top='#5a8ad8', mid='#f2b8c8', horizon='#ffd8a8')
    return K.sun(3.0, rot=(math.radians(76), 0, math.radians(165)), col='#ffd9b0', angle=2.0)


def penthouse(seed=41):
    """Пентхаус утром. Окно во всю стену за малышом (y=+3.2), город и башня-игла в дымке; слева стеллаж с мини-
    кроссовками, справа стойка с цепями, диван, мишка в очках, люстра. Малыш у (0, 0.6) лицом в −Y (камера — зеркало)."""
    mm = M2()
    rng = random.Random(seed)
    B = C.Batch('PH')
    marble = mat_('PMarble', '#f2eee8', shade='#c4bcc8', hi='#ffffff', hi_step=0.9, pattern=('noise', '#e2dad8', 2.5, 0.35))
    wall = mat_('PWall', '#f4ece2', shade='#d0bfae')
    goldm = mm['gold']
    B.box((14, 14, 0.1), (0, 0, -0.05), marble)
    B.box((0.3, 12, 4.2), (-4.6, -1.5, 2.1), wall, outline=0.02)
    B.box((0.3, 12, 4.2), (4.6, -1.5, 2.1), wall, outline=0.02)
    B.box((10, 12, 0.2), (0, -1.5, 4.25), mat_('PCeil', '#fbf6ee'))
    # стеклянная стена с рамами
    fr = mat_('PFrame', '#2a2a32', hi='#6a6a80', hi_step=0.85)
    for x in (-4.4, -2.2, 0.0, 2.2, 4.4):
        B.box((0.08, 0.15, 4.2), (x, 3.2, 2.1), fr, outline=0.006)
    B.box((9.2, 0.15, 0.1), (0, 3.2, 0.05), fr)
    B.box((9.2, 0.15, 0.12), (0, 3.2, 4.15), fr)
    # терраса за стеклом: деревянный пол, бассейн с подсветкой, шезлонги, пальмы в кадках, стеклянное ограждение
    deck = mat_('PDeck', '#c89a6a', shade='#8a6440', pattern=('brick', '#b88a5a', '#8a6440', 1.4, (1.2, 0.18)))
    B.box((9.2, 3.6, 0.06), (0, 5.0, 0.03), deck)
    B.box((3.4, 1.5, 0.04), (1.4, 4.75, 0.07), V.glow('Pool', '#4ad6f0', 1.35), outline=0.01)
    B.box((3.6, 1.7, 0.05), (1.4, 4.75, 0.045), mat_('PoolRim', '#ffffff', shade='#c8d4e0'), outline=0.006)
    for k in range(5):
        B.box((3.3, 0.02, 0.005), (1.4, 4.2 + k * 0.27, 0.093), V.glow('PoolWave', '#c8f6ff', 1.6))
    lng = mat_('Lounger', '#ffffff', shade='#c8c4d8', hi='#ffffff')
    for x in (-1.0, -2.3):
        B.box((0.62, 1.5, 0.08), (x, 4.9, 0.32), lng, outline=0.008)
        B.box((0.62, 0.55, 0.08), (x, 5.75, 0.55), lng, rot=(math.radians(-50), 0, 0), outline=0.008)
        for sy in (4.3, 5.5):
            B.box((0.56, 0.05, 0.3), (x, sy, 0.15), fr)
        B.box((0.6, 0.6, 0.04), (x, 4.5, 0.38), mat_('Towel', '#f6c445', floodlit=True), outline=0.004)
    B.cyl(0.5, 0.03, (-1.65, 4.3, 1.9), mat_('Umbr', '#fbf4e6', shade='#d8c8b0'), r2=0.02, segs=16, outline=0.008)
    B.cyl(1.0, 0.25, (-1.65, 5.0, 1.95), mat_('Umbr', '#fbf4e6', shade='#d8c8b0'), r2=0.05, segs=16, outline=0.01)
    B.seg((-1.65, 5.0, 0.06), (-1.65, 5.0, 1.95), 0.025, fr)
    for x in (-4.0, 3.9):
        B.cyl(0.3, 0.55, (x, 6.2, 0.28), goldm, r2=0.36, segs=14, outline=0.008)
        palm(B, (x, 6.2, 0.5), h=2.2, seed=int(x * 10) + 60, fronds=8, sc=0.42)
    for k in range(9):
        B.box((1.0, 0.04, 1.05), (-4.0 + k * 1.0, 6.7, 0.55), V.glow('RailGl', '#d8f0ff', 0.9), outline=0.004)
    B.box((9.2, 0.06, 0.05), (0, 6.7, 1.1), goldm)
    # ковёр: светлый с золотой каймой и медальоном
    B.cyl(1.6, 0.02, (0, 0.4, 0.011), mat_('PRug', '#d9a531', hi='#fff2b0', hi_step=0.88), segs=48, outline=0.004)
    B.cyl(1.5, 0.024, (0, 0.4, 0.012), mat_('PRug2', '#f6eddc', shade='#d8c8b0', hi='#ffffff', hi_step=0.92,
                                              pattern=('checker', '#efe2c8', 22.0)), segs=48)
    B.cyl(1.36, 0.004, (0, 0.4, 0.026), mat_('PRugLine', '#b98a3a'), segs=48)
    B.cyl(1.33, 0.005, (0, 0.4, 0.027), mat_('PRug2', '#f6eddc'), segs=48)
    for k in range(32):
        a = 2 * math.pi * k / 32
        B.sph(0.022, (math.cos(a) * 1.43, 0.4 + math.sin(a) * 1.43, 0.026), goldm, scale=(1, 1, 0.3), segs=6, rings=3)
    # на полу перед «зеркалом» (в нижних углах кадра): коробки из-под кроссовок, кроссовки, игрушечный суперкар
    box_o = mat_('ShoeBox', '#ff7a1a', shade='#c04a0a', hi='#ffc08a', hi_step=0.86)
    for (bx, by, bz, r) in ((-0.45, 0.32, 0.075, 0.35), (-0.47, 0.33, 0.215, 0.2), (-0.7, 0.62, 0.075, -0.4)):
        B.box((0.34, 0.22, 0.14), (bx, by, bz), box_o, rot=(0, 0, r), outline=0.005)
        B.box((0.35, 0.23, 0.025), (bx, by, bz + 0.07), mat_('ShoeBoxLid', '#1c1c24'), rot=(0, 0, r))
    sm = mat_('SnkW', '#ffffff', shade='#c8c8d8', hi='#ffffff', floodlit=True)
    for sx, sy, r in ((0.36, 0.36, 0.5), (0.48, 0.44, 0.2)):
        B.box((0.09, 0.2, 0.06), (sx, sy, 0.035), sm, rot=(0, 0, r), outline=0.004)
        B.box((0.085, 0.08, 0.05), (sx + 0.05 * math.sin(r), sy + 0.05 * math.cos(r), 0.085), sm, rot=(0, 0, r))
        B.box((0.095, 0.205, 0.018), (sx, sy, 0.009), mat_('SnkSole', '#e8344a'), rot=(0, 0, r))
    B.cyl(0.3, 0.32, (1.25, 0.55, 0.16), mat_('Pouf', '#f2e6d6', shade='#c8b49a', hi='#ffffff', hi_step=0.9), segs=20,
          outline=0.008)
    B.cyl(0.31, 0.02, (1.25, 0.55, 0.33), goldm, segs=20)
    # стеллаж с кроссовками (левая стена)
    wood = mat_('PShelf', '#ffffff', shade='#c8c4d8', hi='#ffffff')
    SX = -1.75
    B.box((0.44, 2.8, 2.2), (SX - 0.24, 1.7, 1.1), mat_('ShelfBack', '#e8dcc8', shade='#b8a890'), outline=0.01)
    for z in (0.35, 0.75, 1.15, 1.55, 1.95):
        B.box((0.4, 2.8, 0.04), (SX, 1.7, z), wood, outline=0.004)
        B.box((0.02, 2.8, 0.02), (SX + 0.2, 1.7, z + 0.03), V.glow('ShelfLed', '#fff2d0', 1.6))
        for k in range(7):
            c = rng.choice(['#ff3a4a', '#ffffff', '#1a1a22', '#f6c445', '#3a8aff', '#8fe08a', '#ff8fb0'])
            y = 0.55 + k * 0.38
            sm = mat_('Snk' + c, c, hi='#ffffff', hi_step=0.82, floodlit=True)
            B.box((0.24, 0.12, 0.07), (SX + 0.02, y, z + 0.06), sm, rot=(0, 0, 0.5), outline=0.003)
            B.box((0.1, 0.1, 0.06), (SX - 0.02, y, z + 0.12), sm, rot=(0, 0, 0.5))
            B.box((0.25, 0.125, 0.02), (SX + 0.02, y, z + 0.03), mm['white'], rot=(0, 0, 0.5))
    for y in (0.3, 3.1):
        B.box((0.42, 0.04, 2.2), (SX, y, 1.1), wood, outline=0.004)
    # стойка с цепями (справа)
    st = mat_('Stand', '#1a1a22', hi='#6a6a8a', hi_step=0.85)
    CX, CY = 1.45, 1.5
    B.box((0.5, 0.5, 1.0), (CX, CY, 0.5), st, outline=0.008)
    B.box((0.52, 0.52, 0.04), (CX, CY, 1.02), V.glow('StandTop', '#fff6dc', 1.2))
    for k in range(4):
        x = CX - 0.18 + k * 0.12
        B.seg((x - 0.04, CY - 0.2, 1.55), (x + 0.04, CY - 0.2, 1.55), 0.01, st)
        for j in range(10):
            a = math.pi * j / 9
            B.sph(0.016, (x + 0.06 * math.cos(a), CY - 0.2, 1.55 - 0.2 * math.sin(a)), goldm, segs=6, rings=4)
    B.seg((CX - 0.24, CY - 0.2, 1.04), (CX - 0.24, CY - 0.2, 1.58), 0.012, st)
    B.seg((CX + 0.25, CY - 0.2, 1.04), (CX + 0.25, CY - 0.2, 1.58), 0.012, st)
    B.seg((CX - 0.24, CY - 0.2, 1.58), (CX + 0.25, CY - 0.2, 1.58), 0.012, st)
    # диван и мишка в очках
    sofa = mat_('Sofa', '#f2e6d6', shade='#c8b49a', hi='#ffffff', hi_step=0.9)
    B.box((2.6, 0.9, 0.42), (2.2, 2.5, 0.21), sofa, outline=0.012)
    B.box((2.6, 0.25, 0.8), (2.2, 2.9, 0.55), sofa, outline=0.012)
    for x in (0.95, 3.45):
        B.box((0.22, 0.9, 0.6), (x, 2.5, 0.3), sofa, outline=0.01)
    bear = mat_('Bear', '#b07a4a', shade='#7a4a2a', hi='#e0a878', hi_step=0.86)
    B.sph(0.22, (2.0, 2.35, 0.65), bear, scale=(1, 0.85, 1.1), segs=14, outline=0.008, smooth=True)
    B.sph(0.17, (2.0, 2.28, 1.0), bear, segs=14, outline=0.008, smooth=True)
    for s in (-1, 1):
        B.sph(0.06, (2.0 + s * 0.12, 2.3, 1.15), bear, segs=8, outline=0.005)
        B.box((0.09, 0.02, 0.05), (2.0 + s * 0.06, 2.12, 1.02), mat_('Shd', '#101014', hi='#8aa0ff', hi_step=0.7))
    B.sph(0.05, (2.0, 2.13, 0.96), mat_('BearNose', '#e8c8a0'), segs=8)
    # пальма в золотой кадке
    B.cyl(0.2, 0.4, (-1.25, 2.85, 0.2), goldm, r2=0.25, segs=16, outline=0.008)
    palm(B, (-1.25, 2.85, 0.38), h=0.85, seed=77, fronds=9, sc=0.26)
    # люстра
    B.seg((0, 0.4, 4.15), (0, 0.4, 3.4), 0.01, goldm)
    for r, z in ((0.6, 3.4), (0.4, 3.25)):
        for k in range(16):
            a = 2 * math.pi * k / 16
            B.sph(0.035, (math.cos(a) * r, 0.4 + math.sin(a) * r, z), V.glow('Crystal', '#fffaf0', 1.8), segs=6, rings=4)
    B.done()
    # город за окном
    Bo = C.Batch('PHOut')
    rng2 = random.Random(seed + 1)
    for k in range(26):
        x = -260 + k * 21 + rng2.uniform(-5, 5)
        y = rng2.uniform(120, 260)
        h = rng2.uniform(60, 190)
        c = rng2.choice(['#bcd4ee', '#d8c6d8', '#f0d6c0', '#9ab8d8', '#e8e0f0'])
        tower(Bo, x, y, rng2.uniform(12, 22), rng2.uniform(12, 20), h, col=c, seed=k,
              crown=rng2.choice([None, 'spire', 'slant', 'ring', None]))
    needle(Bo, (40, 420, 0), s=1.0)
    Bo.box((2000, 400, 1), (0, 500, -30), V.glow('Sea', '#9ec8f0', 1.0))
    Bo.done()
    K.point((0, -1.2, 2.4), energy=240, col='#fff3e2', r=0.4)
    K.point((0, 2.4, 2.0), energy=200, col='#ffd0a0', r=0.3)
    return mm


# ---------------------------------------------------------------- 3. бульвар
def light_street(t='day'):
    V.CHAR_TINT = None
    if t == 'day':
        V.NIGHT = None
        V.FOG.update({'on': True, 'col': '#dbe8fa', 'start': 40.0, 'end': 900.0, 'max': 0.75})
        K.sky(top='#2f7ae0', mid='#86bdf6', horizon='#eef6ff')
        return K.sun(3.4, rot=(math.radians(62), 0, math.radians(-35)), col='#fff4e0', angle=1.0)
    V.NIGHT = None
    V.FOG.update({'on': True, 'col': '#ffb08a', 'start': 30.0, 'end': 700.0, 'max': 0.8})
    K.sky(top='#3a3a8a', mid='#e86a7a', horizon='#ffb35a')
    return K.sun(2.8, rot=(math.radians(84), 0, math.radians(195)), col='#ffb070', angle=2.5)


def street(t='day', seed=51, gate_y=40.0):
    """Бульвар вдоль Y: дорога x∈[-6,6], тротуары, пальмы, фонари, небоскрёбы по краям, в конце башня-игла,
    справа у gate_y — ворота садика «Звёздочка»."""
    mm = M2()
    rng = random.Random(seed)
    B = C.Batch('Blv')
    asph = mat_('Asph', '#5a5e6e', shade='#3a3e4e', pattern=('noise', '#6a6e7e', 6.0, 0.25))
    walk = mat_('Pav', '#e8dcc6', shade='#b8a88e', pattern=('brick', '#dccfb6', '#b8a88e', 1.6, (0.5, 0.25)))
    curb = mat_('Curb', '#f2f2f2', shade='#b8bccb')
    grass = mat_('Grass', '#5ab85a', shade='#3a8a44', pattern=('noise', '#4aa04e', 4.0, 0.3))
    B.box((12, 900, 0.1), (0, 300, -0.05), asph)
    for s in (-1, 1):
        B.box((7, 900, 0.16), (s * 9.5, 300, 0.08), walk)
        B.box((0.3, 900, 0.18), (s * 6.1, 300, 0.09), curb)
        B.box((1.6, 900, 0.2), (s * 7.2, 300, 0.1), grass)
    for k in range(120):
        y = -20 + k * 6
        B.box((0.18, 2.6, 0.01), (0, y, 0.006), mm['white'])
    B.box((0.12, 900, 0.01), (-5.6, 300, 0.006), mat_('LineY', '#ffd25a'))
    B.box((0.12, 900, 0.01), (5.6, 300, 0.006), mat_('LineY', '#ffd25a'))
    # пальмы и фонари
    lampm = mat_('LampP', '#2a2a32', hi='#6a6a80', hi_step=0.85)
    for k in range(40):
        y = -10 + k * 8.0
        for s in (-1, 1):
            palm(B, (s * 7.2, y + (2 if s > 0 else 0), 0.2), h=rng.uniform(6.0, 7.5), seed=k * 2 + (s > 0), lean=s * 0.03)
            if k % 2 == 0:
                lx = s * 6.6
                B.seg((lx, y + 4, 0.15), (lx, y + 4, 5.2), 0.08, lampm, segs=8)
                B.seg((lx, y + 4, 5.2), (lx - s * 1.0, y + 4, 5.5), 0.05, lampm, segs=6)
                B.box((0.6, 0.25, 0.12), (lx - s * 1.0, y + 4, 5.45), lampm, outline=0.006)
                B.box((0.5, 0.2, 0.04), (lx - s * 1.0, y + 4, 5.38), V.glow('LampL', '#fff1c8', 1.6 if t == 'day' else 3.0))
    # кусты с цветами вдоль тротуара
    flow = [mat_('Fl' + c, c, floodlit=True) for c in ('#ff4a8a', '#ffd25a', '#ffffff', '#c79bff')]
    for k in range(160):
        y = -12 + k * 2.0
        for s in (-1, 1):
            B.sph(0.4, (s * 7.2, y + 1.0, 0.45), mat_('Bush', '#3a9a4a', shade='#25703a'), scale=(1, 1.4, 0.7), segs=8, rings=5)
            if k % 2 == 0:
                B.sph(0.08, (s * (7.2 - 0.25), y + 1.0, 0.72), flow[(k // 2 + (s > 0)) % 4], segs=6, rings=4)
    # небоскрёбы
    lit = 0.0 if t == 'day' else 0.35
    for s in (-1, 1):
        y = -10
        k = 0
        while y < 500:
            w = rng.uniform(16, 26)
            h = rng.uniform(50, 160)
            c = rng.choice(['#9fc3e6', '#bcd4ee', '#d8c6d8', '#f0d6c0', '#cfe0f0', '#8ab0d8'])
            tower(B, s * (14 + w / 2), y + w / 2, w, w * 0.8, h, col=c, seed=k + (s > 0) * 50,
                  crown=rng.choice([None, 'spire', 'slant', 'ring']), lit=lit, mm=mm)
            # витрины первых этажей
            sh = rng.choice(['#ffe08a', '#bfe6ff', '#ffd0e0'])
            B.box((0.1, w * 0.8, 3.0), (s * 13.95, y + w / 2, 1.8), V.glow('Shop' + sh, sh, 1.2 if t == 'day' else 1.8))
            y += w + rng.uniform(2, 6)
            k += 1
    needle(B, (-30, 620, 0), s=1.2)
    # ворота садика справа
    gx = 10.6
    gm = mat_('Gate', '#ff7a5a', hi='#ffc0a0', hi_step=0.85)
    B.box((0.4, 0.4, 3.4), (gx, gate_y - 2.4, 1.7), gm, outline=0.012)
    B.box((0.4, 0.4, 3.4), (gx, gate_y + 2.4, 1.7), gm, outline=0.012)
    B.box((0.5, 5.4, 0.9), (gx, gate_y, 3.7), mat_('GateSign', '#ffffff', shade='#c9d6ea'), outline=0.012)
    for k in range(14):
        B.box((0.06, 0.06, 1.3), (gx + 0.1, gate_y - 9 + k * 0.5 if k < 7 else gate_y + 3 + (k - 7) * 0.5, 0.8), gm)
    wall_text('ДЕТСКИЙ САД', 0.32, (gx - 0.27, gate_y, 3.85), '#e8344a', rot=(math.pi / 2, 0, -math.pi / 2))
    wall_text('«ЗВЁЗДОЧКА»', 0.36, (gx - 0.27, gate_y, 3.42), '#3a6ad0', rot=(math.pi / 2, 0, -math.pi / 2))
    B.sph(0.35, (gx, gate_y, 4.5), V.glow('GStar', '#ffd84a', 1.6), scale=(0.3, 1, 1), segs=5, rings=3)
    balloons(B, (gx, gate_y - 2.6, 3.4), n=4, seed=7, h=0.6, mm=mm)
    balloons(B, (gx, gate_y + 2.6, 3.4), n=4, seed=8, h=0.6, mm=mm)
    B.done()
    return mm


# ---------------------------------------------------------------- 4. группа «Солнышко»
def light_group():
    V.NIGHT = None
    V.CHAR_TINT = None
    V.FOG.update({'on': False})
    K.sky(top='#6fb0f0', mid='#bfe0ff', horizon='#fff6e0')
    K.sun(2.4, rot=(math.radians(55), 0, math.radians(150)), col='#fff1d8', angle=3.0)


def group(seed=61, motos=False):
    """Группа садика: окна с пальмами за спиной героев (y=+5), шкафчики слева, полки с игрушками справа, столики,
    ковёр с дорогами, рисунки, алфавит, вывеска «Солнышко». Центр действия (0, 0)."""
    mm = M2()
    rng = random.Random(seed)
    B = C.Batch('Grp')
    floor = mat_('GFloor', '#e8c08a', shade='#b88a5a', pattern=('brick', '#dcb27a', '#b88a5a', 1.6, (0.8, 0.2)))
    wall = mat_('GWall', '#fff0b8', shade='#e0c080')
    panel = mat_('GPanel', '#8fd0a0', shade='#5aa07a')
    W, D, Hh = 4.5, 3.6, 3.0
    B.box((2 * W, 2 * D + 6, 0.1), (0, -3, -0.05), floor)
    B.box((2 * W, 0.3, Hh), (0, D, Hh / 2), wall, outline=0.02)
    B.box((0.3, 2 * D + 6, Hh), (-W, -3, Hh / 2), wall, outline=0.02)
    B.box((0.3, 2 * D + 6, Hh), (W, -3, Hh / 2), wall, outline=0.02)
    B.box((2 * W, 2 * D + 6, 0.2), (0, -3, Hh + 0.1), mat_('GCeil', '#fffaf0'))
    for (sx, axis) in ((0, 'y'),):
        B.box((2 * W, 0.04, 1.1), (0, D - 0.17, 0.55), panel)
    B.box((0.04, 2 * D + 6, 1.1), (-W + 0.17, -3, 0.55), panel)
    B.box((0.04, 2 * D + 6, 1.1), (W - 0.17, -3, 0.55), panel)
    # окна на задней стене, за ними пальмы, небо
    fr = mat_('GWinFr', '#ffffff', shade='#c9d6ea')
    for x in (-2.7, 0.0, 2.7):
        B.box((1.9, 0.05, 1.5), (x, D - 0.1, 1.85), V.glow('GSky', '#bfe6ff', 1.1))
        window_frame(B, x, D - 0.18, 1.9, 1.5, 1.1, fr)
        for k in range(3):
            c = rng.choice(['#ff6a8a', '#ffd25a', '#ff9a5a'])
            px = x - 0.6 + k * 0.6
            B.cyl(0.09, 0.14, (px, D - 0.3, 1.18), mat_('Pot2', '#d9784a'), r2=0.11, segs=10, outline=0.004)
            B.sph(0.13, (px, D - 0.3, 1.35), mat_('Pl', '#4aa05a', shade='#2a7040'), segs=8, rings=5)
            B.sph(0.04, (px + 0.05, D - 0.38, 1.42), mat_('Fl' + c, c, floodlit=True), segs=6, rings=4)
    Bo = C.Batch('GOut')
    for i, x in enumerate((-4.5, -1.5, 1.4, 4.4)):
        palm(Bo, (x, D + 4 + (i % 2) * 3, 0), h=5.5, seed=i + 10)
    for i in range(5):
        tower(Bo, -40 + i * 22, D + 60 + (i % 2) * 20, 14, 12, 50 + i * 12, col=['#bcd4ee', '#d8c6d8', '#f0d6c0'][i % 3], seed=i)
    Bo.done()
    # вывеска «Солнышко», алфавит
    wall_text('ГРУППА «СОЛНЫШКО»', 0.22, (0.3, D - 0.18, 2.72), '#ff7a1a')
    B.cyl(0.22, 0.03, (-1.85, D - 0.17, 2.8), mat_('SunS', '#ffc21a', floodlit=True), rot=(math.pi / 2, 0, 0), segs=16, outline=0.005)
    for k in range(12):
        a = 2 * math.pi * k / 12
        B.seg((-1.85 + math.cos(a) * 0.26, D - 0.17, 2.8 + math.sin(a) * 0.26),
              (-1.85 + math.cos(a) * 0.38, D - 0.17, 2.8 + math.sin(a) * 0.38), 0.02, mat_('SunS', '#ffc21a', floodlit=True), segs=4)
    letters = 'АБВГДЕЖЗИКЛМН'
    for k, ch in enumerate(letters):
        c = PASTEL[k % (len(PASTEL) - 1)]
        x = -W + 0.18
        y = 3.1 - k * 0.62
        B.box((0.03, 0.5, 0.5), (x, y, 2.5), mat_('LetB' + c, c, floodlit=True), outline=0.004)
        wall_text(ch, 0.3, (x + 0.03, y, 2.38), '#ffffff', rot=(math.pi / 2, 0, math.pi / 2))
    # рисунки на правой и задней стене
    for k in range(6):
        drawing(B, (W - 0.18, 3.0 - k * 0.75, 1.9 + 0.15 * (k % 2)), seed=k, face='+y')
    # шкафчики слева
    cub = [mat_('Cub' + c, c, hi='#ffffff', hi_step=0.88) for c in ('#ff9ab8', '#8fd0ff', '#ffe07a', '#a8e8a0', '#d0b0ff')]
    for k in range(9):
        y = 3.0 - k * 0.62
        B.box((0.45, 0.58, 1.5), (-W + 0.4, y, 0.75), cub[k % 5], outline=0.008)
        B.box((0.02, 0.04, 1.3), (-W + 0.63, y + 0.27, 0.8), mat_('CubLine', '#ffffff'))
        B.box((0.02, 0.2, 0.2), (-W + 0.64, y, 1.2), mm['white'], outline=0.003)
        sym = rng.choice(['#ff3a4a', '#3a8aff', '#2ab05a', '#ff8a1a'])
        B.sph(0.06, (-W + 0.66, y, 1.2), mat_('Sym' + sym, sym, floodlit=True), scale=(0.3, 1, 1), segs=8, rings=4)
        B.box((0.02, 0.05, 0.05), (-W + 0.64, y - 0.2, 0.85), mm['gold'])
    # полки с игрушками справа
    shelf = mat_('GShelf', '#ffffff', shade='#c9cce0')
    for z in (0.4, 0.85, 1.3):
        B.box((0.4, 3.0, 0.04), (W - 0.35, -1.0, z), shelf, outline=0.004)
        for k in range(8):
            y = -2.3 + k * 0.38
            c = rng.choice(PASTEL[:-1])
            kind = rng.random()
            mt = mat_('Toy' + c, c, hi='#ffffff', hi_step=0.82, floodlit=True)
            if kind < 0.35:
                B.sph(0.12, (W - 0.35, y, z + 0.13), mt, segs=10, rings=6, outline=0.004, smooth=True)
            elif kind < 0.7:
                B.box((0.18, 0.18, 0.18), (W - 0.35, y, z + 0.11), mt, rot=(0, 0, rng.uniform(0, 1)), outline=0.004)
            else:
                B.cyl(0.08, 0.26, (W - 0.35, y, z + 0.15), mt, segs=10, outline=0.004)
    for y in (-2.5, 0.5):
        B.box((0.42, 0.04, 1.4), (W - 0.35, y, 0.7), shelf, outline=0.004)
    # ковёр с дорогами
    B.box((4.2, 3.0, 0.02), (0.3, -0.3, 0.011), mat_('RoadRug', '#6ac06a', shade='#4a9a50'), outline=0.004)
    road = mat_('RugRoad', '#6a6e7a')
    B.box((3.9, 0.4, 0.025), (0.3, -0.9, 0.013), road)
    B.box((0.4, 2.7, 0.025), (-1.0, -0.3, 0.013), road)
    B.box((0.4, 2.7, 0.025), (1.7, -0.3, 0.013), road)
    for k in range(9):
        B.box((0.2, 0.04, 0.027), (-1.5 + k * 0.45, -0.9, 0.014), mm['white'])
    # столики и стульчики
    tab = [mat_('Tab' + c, c, hi='#ffffff', hi_step=0.88) for c in ('#ffd25a', '#8fd0ff', '#ff9ab8')]
    for i, (x, y) in enumerate(((-2.9, -2.4), (2.9, 2.2), (-2.9, 2.0))):
        B.box((1.2, 0.8, 0.05), (x, y, 0.52), tab[i % 3], outline=0.006)
        for sx in (-0.55, 0.55):
            for sy in (-0.35, 0.35):
                B.box((0.05, 0.05, 0.5), (x + sx, y + sy, 0.25), tab[i % 3])
        for sx in (-0.35, 0.35):
            for sy in (-0.65, 0.65):
                B.box((0.3, 0.3, 0.04), (x + sx, y + sy, 0.3), tab[(i + 1) % 3], outline=0.004)
                B.box((0.3, 0.04, 0.3), (x + sx, y + sy + (0.15 if sy > 0 else -0.15), 0.46), tab[(i + 1) % 3], outline=0.004)
                for lx in (-0.12, 0.12):
                    for ly in (-0.12, 0.12):
                        B.box((0.03, 0.03, 0.3), (x + sx + lx, y + sy + ly, 0.15), tab[(i + 1) % 3])
        # на столе пластилин, карандаши, бумага
        B.box((0.3, 0.22, 0.01), (x - 0.2, y, 0.55), mm['white'])
        for k in range(5):
            c = rng.choice(['#ff3a4a', '#3a8aff', '#2ab05a', '#ffd25a'])
            B.seg((x + 0.2 + k * 0.04, y - 0.1, 0.56), (x + 0.24 + k * 0.04, y + 0.1, 0.56), 0.01,
                  mat_('Pen' + c, c, floodlit=True), segs=5)
    # кубики и мяч на ковре
    for k in range(9):
        c = rng.choice(PASTEL[:-1])
        B.box((0.16, 0.16, 0.16), (-1.6 + rng.uniform(-0.5, 0.5), 1.2 + rng.uniform(-0.3, 0.3), 0.08 + 0.16 * (k % 3 == 2)),
              mat_('Blk' + c, c, hi='#ffffff', hi_step=0.82, floodlit=True), rot=(0, 0, rng.uniform(0, 1.5)), outline=0.004)
    B.sph(0.16, (2.4, 0.9, 0.16), mat_('Ball', '#ff4a5a', pattern=('stripes', '#ffffff', 0.12, 'X'), floodlit=True),
          segs=14, rings=8, outline=0.005, smooth=True)
    # часы на стене
    B.cyl(0.22, 0.04, (1.9, D - 0.17, 2.3), mm['white'], rot=(math.pi / 2, 0, 0), segs=20, outline=0.006)
    B.seg((1.9, D - 0.2, 2.3), (1.9, D - 0.2, 2.45), 0.012, mat_('Hand', '#1a1a22'), segs=4)
    B.seg((1.9, D - 0.2, 2.3), (2.0, D - 0.2, 2.3), 0.012, mat_('Hand', '#1a1a22'), segs=4)
    # лампы
    for x in (-2.5, 0, 2.5):
        for y in (-2, 1.5):
            B.cyl(0.32, 0.06, (x, y, Hh - 0.04), V.glow('GLamp', '#fff6e0', 1.5), segs=14)
    flags(B, (-W + 0.2, D - 0.3, 2.95), (W - 0.2, D - 0.3, 2.95), n=18, sag=0.15, seed=2, mm=mm)
    flags(B, (-W + 0.2, -2.0, 2.95), (W - 0.2, 2.0, 2.95), n=22, sag=0.3, seed=4, mm=mm)
    B.done()
    K.point((0, 0.0, 2.7), energy=320, col='#fff3e2', r=0.3)
    K.point((0, -3.5, 2.6), energy=220, col='#fff3e2', r=0.3)
    return mm


# ---------------------------------------------------------------- 5. детская ночью
def light_night():
    V.NIGHT = {'amb': '#3a3f8a', 'lit': '#8a8ad0', 'warm': '#ffd6a8', 'wstep': 0.75}
    V.CHAR_TINT = '#b8c0f0'
    V.FOG.update({'on': True, 'col': '#1a1f4a', 'start': 40.0, 'end': 700.0, 'max': 0.6})
    K.sky(top='#0a1030', mid='#1a2060', horizon='#4a3a7a')
    return K.sun(0.8, rot=(math.radians(60), 0, math.radians(160)), col='#a8b8ff', angle=2.0)


def nursery(seed=71):
    """Детская ночью: кровать-машинка у (0, 0.6), окно на ночной город за ней (y=+2.6), ночник-звёзды, игрушки."""
    mm = M2()
    rng = random.Random(seed)
    B = C.Batch('Nur')
    floor = mat_('NFloor', '#c8a070', shade='#8a6a48', pattern=('brick', '#bc946a', '#8a6a48', 2.0, (0.9, 0.15)))
    wall = mat_('NWall', '#a8c8ff', shade='#6a80c0', pattern=('noise', '#b8d4ff', 5.0, 0.15))
    B.box((10, 10, 0.1), (0, 0, -0.05), floor)
    # задняя стена с проёмом окна (x −0.8…1.6, z 1.1…2.7), чтобы за ним был виден ночной город
    B.box((4.2, 0.3, 3.2), (-2.9, 2.8, 1.6), wall, outline=0.02)
    B.box((3.4, 0.3, 3.2), (3.3, 2.8, 1.6), wall, outline=0.02)
    B.box((2.4, 0.3, 1.1), (0.4, 2.8, 0.55), wall, outline=0.02)
    B.box((2.4, 0.3, 0.5), (0.4, 2.8, 2.95), wall, outline=0.02)
    B.box((0.3, 10, 3.2), (-3.4, 0, 1.6), wall, outline=0.02)
    B.box((0.3, 10, 3.2), (3.4, 0, 1.6), wall, outline=0.02)
    B.box((10, 10, 0.2), (0, 0, 3.25), mat_('NCeil', '#8aa0e0'))
    # окно
    fr = mat_('NWinFr', '#ffffff', shade='#9aa8d0')
    window_frame(B, 0.4, 2.62, 2.4, 1.6, 1.1, fr)
    # гирлянда-звёздочки по раме, полка с машинками и кубком, постер, кроссовки у кровати
    for k in range(13):
        x = -0.8 + k * 0.2
        B.sph(0.035, (x, 2.55, 2.68 - 0.08 * math.sin(math.pi * k / 12)), V.glow('NStar', '#ffe08a', 2.4), segs=6, rings=4)
    shelf = mat_('NShelf', '#ffffff', shade='#9aa8d0')
    B.box((1.3, 0.25, 0.04), (-2.0, 2.52, 1.75), shelf, outline=0.004)
    for k, c in enumerate(('#ff3a4a', '#3a8aff', '#ffd23a', '#2ab05a')):
        B.box((0.18, 0.09, 0.07), (-2.5 + k * 0.28, 2.5, 1.81), mat_('NToy' + c, c, floodlit=True), outline=0.003)
        for sx in (-0.06, 0.06):
            B.cyl(0.025, 0.1, (-2.5 + k * 0.28 + sx, 2.5, 1.785), mat_('BedBlk', '#1a1a22', floodlit=True),
                  rot=(0, math.pi / 2, 0), segs=8)
    B.cyl(0.07, 0.18, (-1.5, 2.5, 1.86), mm['gold'], r2=0.03, segs=12, outline=0.003)
    B.sph(0.09, (-1.5, 2.5, 2.02), mm['gold'], segs=10, rings=6, outline=0.003)
    B.box((0.7, 0.02, 0.95), (2.45, 2.63, 1.85), mat_('Poster', '#1c1c24', floodlit=True), outline=0.005)
    B.box((0.6, 0.015, 0.6), (2.45, 2.61, 1.95), mat_('PosterCar', '#ffd21f', floodlit=True))
    B.box((0.5, 0.015, 0.08), (2.45, 2.61, 1.52), mm['gold'])
    for sx in (-0.75, -0.6):
        B.box((0.11, 0.24, 0.07), (sx, 0.0, 0.04), mat_('SnkW', '#ffffff', shade='#c8c8d8', floodlit=True), rot=(0, 0, 0.3),
              outline=0.004)
    cur = mat_('NCur', '#ffd0e0', shade='#c890b0')
    for s in (-1, 1):
        for k in range(4):
            B.cyl(0.1, 2.2, (0.4 + s * (1.45 + k * 0.12), 2.5, 1.9), cur, segs=10, outline=0.005)
    # кровать-машинка
    car = mat_('BedCar', '#e8344a', shade='#a01a2a', hi='#ff9aa8', hi_step=0.86, floodlit=True)
    blk = mat_('BedBlk', '#1a1a22', floodlit=True)
    B.box((1.1, 2.0, 0.45), (0, 0.9, 0.3), car, outline=0.012)
    B.box((1.1, 0.25, 0.85), (0, 1.95, 0.5), car, outline=0.012)
    B.box((1.1, 0.2, 0.6), (0, -0.1, 0.4), car, outline=0.012)
    for sx in (-0.58, 0.58):
        for sy in (0.2, 1.6):
            B.cyl(0.22, 0.12, (sx, sy, 0.22), blk, rot=(0, math.pi / 2, 0), segs=16, outline=0.008)
    B.box((0.3, 0.03, 0.08), (-0.3, -0.21, 0.5), V.glow('BedHL', '#fff6d0', 2.0))
    B.box((0.3, 0.03, 0.08), (0.3, -0.21, 0.5), V.glow('BedHL', '#fff6d0', 2.0))
    # подушка и одеяло (одеяло ставится в плане отдельно)
    B.box((0.8, 0.35, 0.18), (0, 1.65, 0.62), mat_('Pillow', '#ffffff', shade='#b8c0e8', floodlit=True), outline=0.006)
    # тумбочка, ночник-звезда, мишка
    B.box((0.5, 0.45, 0.55), (1.1, 1.6, 0.27), mat_('Tumba', '#ffffff', shade='#9aa8d0'), outline=0.008)
    B.sph(0.14, (1.1, 1.6, 0.72), V.glow('NightL', '#ffd88a', 2.2), segs=12, rings=8)
    K.point((1.1, 1.5, 0.9), energy=40, col='#ffc87a', r=0.1)
    bear = mat_('BearN', '#b07a4a', shade='#7a4a2a', floodlit=True)
    B.sph(0.16, (-0.9, 1.7, 0.2), bear, segs=12, outline=0.006, smooth=True)
    B.sph(0.12, (-0.9, 1.68, 0.45), bear, segs=12, outline=0.006, smooth=True)
    # звёзды-проекции на стенах и потолке
    for k in range(60):
        if k % 3 == 0:
            p = (rng.uniform(-3, 3), rng.uniform(-3, 2.5), 3.14)
        elif k % 3 == 1:
            p = (rng.uniform(-3, 3), 2.64, rng.uniform(2.0, 3.1))
        else:
            p = (-3.24, rng.uniform(-3, 2.5), rng.uniform(1.0, 3.1))
        B.sph(rng.uniform(0.02, 0.05), p, V.glow('StarP', '#fff2b0', 2.0), segs=5, rings=3)
    # игрушки на полу
    for k in range(7):
        c = rng.choice(PASTEL[:-1])
        B.box((0.15, 0.15, 0.15), (rng.uniform(-2.4, 2.4), rng.uniform(-1.5, 0.0), 0.075),
              mat_('NBlk' + c, c, floodlit=True), rot=(0, 0, rng.uniform(0, 1)), outline=0.004)
    B.done()
    # ночной город за окном
    Bo = C.Batch('NOut')
    rng2 = random.Random(seed + 3)
    for k in range(14):
        x = -120 + k * 18
        tower(Bo, x, rng2.uniform(80, 160), rng2.uniform(10, 18), 12, rng2.uniform(40, 140), col='#2a3060', band='#3a4080',
              seed=k, crown=rng2.choice([None, 'spire', 'ring']), lit=0.45, mm=mm)
    needle(Bo, (30, 300, 0), s=0.8, col='#3a4a8a')
    Bo.sph(6, (-60, 260, 120), V.glow('Moon', '#fff6d8', 2.0), segs=16, rings=8)
    Bo.done()
    return mm
