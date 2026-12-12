"""Эльдархан / «не в тему, брат» (12.12.2026): персонажи, BMW, Кофемания, квартира, самокат.
Поверх kit.py (аниме-набор khamovniki: cel-заливка + контуры)."""
import math, random
import bpy
from mathutils import Vector
import kit as K

HERO_TOP = '#6a5acd'


# ---------- персонажи ----------
def eldar(loc=(0, 0, 0), heading=0.0, pose='stand', expr='normal', glasses=True, arms=None, name='Eldar', stride=None,
          phone_hand=0):
    """Персонаж-отсылка: кудри, густая борода, клетчатая рубашка, джинсы, белые кроссовки."""
    return K.person(loc, heading, top=K.plaid(), legs='#3b5a8c', hair='#3a2a20', pose=pose, expr=expr,
                    hair_style='curly', beard=True, glasses=glasses, shoes='#f6f6f6', name=name, arms=arms,
                    stride=stride, h=1.8, phone_hand=phone_hand, eyes='#2a1a10')


def hero(loc=(0, 0, 0), heading=0.0, pose='stand', expr='normal', arms=None, name='Hero', stride=None, phone_hand=0):
    """Рассказчик: обычный парень в фиолетовом свитшоте."""
    return K.person(loc, heading, top=HERO_TOP, legs='#22263a', hair='#2a2238', pose=pose, expr=expr,
                    hair_style='spiky', shoes='#e8e8ee', name=name, arms=arms, stride=stride, h=1.76,
                    phone_hand=phone_hand)


ARMS_PHONE_R = {1: ((0.24, -0.16, 1.12), (0.1, -0.36, 1.32))}       # правой рукой держит телефон у лица
ARMS_CROSS = {-1: ((-0.27, -0.12, 1.15), (0.08, -0.25, 1.2)), 1: ((0.27, -0.12, 1.15), (-0.08, -0.27, 1.17))}
ARMS_SHRUG = {-1: ((-0.36, -0.05, 1.22), (-0.42, -0.2, 1.42)), 1: ((0.36, -0.05, 1.22), (0.42, -0.2, 1.42))}
ARMS_ASK = {1: ((0.26, -0.18, 1.15), (0.2, -0.45, 1.2))}             # протянутая ладонь «верни»


# ---------- машины ----------
def bmw(loc, heading=0.0, col='#c8141e', name='BMW'):
    """Низкое спорт-купе: длинный капот, «ноздри» решётки, без логотипов. Перед в +X."""
    root = bpy.data.objects.new(name, None)
    K._new(root)
    mb = K.toon('Car' + col, col, shade='#5a0410', hi='#ff8a8a', steps=(0.4,))
    mg = K.toon('CarGlassD', '#141a28', shade='#0a0d16', hi='#8fb2e0', steps=(0.55,))
    mw = K.toon('Tyre', '#151518')
    mr = K.toon('RimD', '#2a2c33', hi='#c0c6d2')
    ch = K.flat('Chrome', '#e8eef7', 1.0)
    obs = [K.box((4.9, 1.95, 0.62), (0, 0, 0.6), mb, bevel=0.14, thick=0.02),
           K.box((2.3, 1.75, 0.5), (-0.45, 0, 1.08), mg, bevel=0.18, thick=0.02),
           K.box((1.9, 1.8, 0.1), (-0.5, 0, 1.36), mb, bevel=0.05, thick=0.015),
           K.box((0.9, 2.0, 0.18), (-2.25, 0, 0.98), mb, bevel=0.06, thick=0.015)]   # спойлер-утка
    for sy in (-0.16, 0.16):
        obs.append(K.box((0.06, 0.26, 0.22), (2.46, sy, 0.66), K.flat('Grille', '#111114', 1.0), bevel=0.04, thick=0.006))
    for sy in (-0.72, 0.72):
        obs.append(K.box((0.06, 0.42, 0.1), (2.44, sy, 0.75), K.flat('HeadL', '#e8f4ff', 2.5), outline=False))
        obs.append(K.box((0.06, 0.4, 0.1), (-2.45, sy, 0.78), K.flat('TailL', '#ff2030', 3.0), outline=False))
    for sx in (-1.55, 1.55):
        for sy in (-0.92, 0.92):
            obs.append(K.cyl(0.36, 0.3, (sx, sy, 0.36), mw, rot=(math.pi / 2, 0, 0), thick=0.01))
            obs.append(K.cyl(0.24, 0.32, (sx, sy, 0.36), mr, rot=(math.pi / 2, 0, 0), outline=False))
    obs.append(K.box((0.1, 0.6, 0.12), (-2.46, 0, 0.48), ch, outline=False))   # номерная рамка
    for o in obs:
        o.parent = root
    root.location = loc
    root.rotation_euler = (0, 0, heading)
    return root


def traffic(y0, y1, lanes=(9.2,), seed=0, n=6):
    rng = random.Random(seed)
    cols = ['#e9edf3', '#2b2f3a', '#7a8494', '#f2d24a', '#3a5a8a', '#141418']
    for i in range(n):
        x = lanes[i % len(lanes)]
        y = y0 + (y1 - y0) * (i + rng.random() * 0.5) / n
        hd = -math.pi / 2
        if i % 3 == 2:
            K.gelik((x, y, 0), hd, name=f'G{i}')
        else:
            K.sedan((x, y, 0), hd, col=rng.choice(cols), name=f'S{i}')


# ---------- мелочи ----------
def eclair(loc, rot=0.0, s=1.0):
    x, y, z = loc
    K.cyl(0.025 * s, 0.13 * s, (x, y, z + 0.022 * s), K.toon('Choux', '#e0a85a', shade='#a4682a', hi='#ffd9a0'),
          rot=(0, math.pi / 2, rot), thick=0.003, verts=12)
    K.cyl(0.022 * s, 0.12 * s, (x, y, z + 0.04 * s), K.toon('Glaze', '#4a2516', hi='#a0603a', steps=(0.5,)),
          rot=(0, math.pi / 2, rot), outline=False, verts=12)


def plate(loc, r=0.13):
    K.cyl(r, 0.012, (loc[0], loc[1], loc[2] + 0.006), K.toon('Plate', '#ffffff', shade='#b8c0d8'), thick=0.003)


def cup(loc):
    x, y, z = loc
    K.cyl(0.045, 0.012, (x, y, z + 0.006), K.toon('Plate', '#ffffff', shade='#b8c0d8'), outline=False)
    K.cyl(0.035, 0.08, (x, y, z + 0.05), K.toon('Cup', '#ffffff', shade='#b8c0d8'), r2=0.042, thick=0.003)
    K.cyl(0.036, 0.005, (x, y, z + 0.088), K.flat('Latte', '#d8a878', 1.0), outline=False)


def table(loc, r=0.42, h=0.75, top='#3a2a22'):
    x, y, z = loc
    K.cyl(r, 0.04, (x, y, z + h), K.toon('TableTop' + top, top, hi='#8a6a52'), thick=0.008)
    K.cyl(0.04, h, (x, y, z + h / 2), K.toon('Brass', '#c9a24a', hi='#fff0b0'), thick=0.005, verts=10)
    K.cyl(0.22, 0.03, (x, y, z + 0.015), K.toon('Brass', '#c9a24a', hi='#fff0b0'), thick=0.005)


def chair(loc, heading=0.0, col='#5a3a2a'):
    x, y, z = loc
    m = K.toon('Chair' + col, col, hi='#a07a5a')
    c, s = math.cos(heading), math.sin(heading)
    K.box((0.44, 0.44, 0.06), (x, y, z + 0.46), m, rot=(0, 0, heading), thick=0.005, bevel=0.02)
    bx, by = x - s * -0.2, y + c * 0.2
    K.box((0.44, 0.05, 0.5), (bx, by, z + 0.72), m, rot=(0, 0, heading), thick=0.005, bevel=0.02)
    for dx in (-0.18, 0.18):
        for dy in (-0.18, 0.18):
            K.cyl(0.02, 0.46, (x + dx * c - dy * s, y + dx * s + dy * c, z + 0.23), m, outline=False, verts=8)


def garland(p0, p1, n=24, col='#ffd77a', sag=0.25):
    m = K.flat('Bulb' + col, col, 4.0)
    p0, p1 = Vector(p0), Vector(p1)
    for i in range(n + 1):
        t = i / n
        p = p0.lerp(p1, t)
        p.z -= sag * math.sin(math.pi * t)
        K.sphere(0.035, p, m, outline=False, segs=8, rings=4)


def snow_pile(loc, size=(1.2, 0.6, 0.35)):
    K.sphere(1, loc, K.toon('Snow', '#f4f8ff', shade='#a9b8de', steps=(0.35,)), scale=size, thick=0.01, segs=16, rings=8)


def scooter(loc, heading=0.0, name='Scoot'):
    root = bpy.data.objects.new(name, None)
    K._new(root)
    mk = K.toon('ScootBody', '#22252e', hi='#7d8aa8')
    ma = K.toon('ScootAccent', '#33d17a')
    obs = [K.box((0.95, 0.16, 0.05), (0, 0, 0.12), mk, bevel=0.02, thick=0.005),
           K.cyl(0.11, 0.05, (0.5, 0, 0.11), K.toon('Tyre', '#151518'), rot=(math.pi / 2, 0, 0), thick=0.004),
           K.cyl(0.11, 0.05, (-0.48, 0, 0.11), K.toon('Tyre', '#151518'), rot=(math.pi / 2, 0, 0), thick=0.004),
           K.limb((0.5, 0, 0.12), (0.42, 0, 1.08), 0.025, mk, thick=0.004),
           K.limb((0.42, -0.26, 1.08), (0.42, 0.26, 1.08), 0.02, mk, thick=0.004),
           K.box((0.3, 0.17, 0.02), (0, 0, 0.152), ma, outline=False)]
    for o in obs:
        o.parent = root
    root.location = loc
    root.rotation_euler = (0, 0, heading)
    return root


def sign_board(text, loc, rot=(math.pi / 2, 0, 0), w=1.6, h=0.5, col='#fff6d8', txt='#c8141e', size=0.2):
    x, y, z = loc
    b = K.box((w, 0.03, h), (0, 0, 0), K.toon('Board' + col, col, steps=(0.3,)), thick=0.008)
    t = K.text(text, size, (0, -0.03, 0), K.flat('BoardTxt' + txt, txt, 1.0), rot=(math.pi / 2, 0, 0))
    t.parent = b
    b.location = loc
    b.rotation_euler = (rot[0] - math.pi / 2, rot[1], rot[2])
    return b


# ---------- квартира героя (вечер) ----------
def room(seed=0):
    rng = random.Random(seed)
    K.sky(top='#0c1030', mid='#1a1d4a', horizon='#3a3570', strength=1.0)
    floor = K.toon('Parquet', '#b07a4a', shade='#6a4434', hi='#e0aa72', steps=(0.4,))
    K.box((8, 8, 0.1), (0, 0, -0.05), floor, outline=False)
    for k in range(-20, 21):
        K.box((0.015, 8, 0.002), (k * 0.2, 0, 0.001), K.toon('ParqJ', '#8a5a3a'), outline=False)
    wall = K.toon('WallR', '#e8dcc8', shade='#9c8fa8', steps=(0.35,))
    K.box((8, 0.2, 3.4), (0, 2.6, 1.7), wall, thick=0.02)
    K.box((0.2, 8, 3.4), (-3.0, 0, 1.7), wall, thick=0.02)
    K.box((0.2, 8, 3.4), (3.0, 0, 1.7), wall, thick=0.02)
    K.box((8, 8, 0.1), (0, 0, 3.4), K.toon('CeilR', '#f4ecdc'), outline=False)
    K.box((8, 0.12, 0.12), (0, 2.45, 3.3), K.toon('Cornice', '#fbf6ec'), thick=0.006)
    # окно с ночным городом
    K.box((1.9, 0.22, 1.6), (1.2, 2.55, 1.6), K.toon('Frame', '#f4f4f0'), thick=0.01)
    K.box((1.7, 0.24, 1.42), (1.2, 2.55, 1.6), K.flat('NightSky', '#1a2058', 1.0), outline=False)
    for i in range(60):
        K.box((0.04, 0.01, 0.05), (1.2 + rng.uniform(-0.8, 0.8), 2.42, 0.95 + rng.uniform(0, 0.9) ** 1.6),
              K.flat('CityWin', rng.choice(['#ffd27a', '#ffe9b0', '#9fd0ff']), 2.0), outline=False)
    K.box((0.05, 0.25, 1.42), (1.2, 2.5, 1.6), K.toon('Frame', '#f4f4f0'), outline=False)
    # диван
    sofa = K.toon('Sofa', '#3f6e8a', shade='#24405a', hi='#7fb2cc')
    K.box((2.0, 0.85, 0.42), (-1.5, 1.9, 0.3), sofa, bevel=0.08, thick=0.01)
    K.box((2.0, 0.25, 0.6), (-1.5, 2.25, 0.75), sofa, bevel=0.08, thick=0.01)
    for sx in (-2.45, -0.55):
        K.box((0.2, 0.85, 0.55), (sx, 1.9, 0.45), sofa, bevel=0.06, thick=0.01)
    K.box((0.45, 0.15, 0.4), (-1.9, 2.0, 0.7), K.toon('Pillow', '#f2a04a'), bevel=0.06, thick=0.008)
    # торшер
    K.cyl(0.02, 1.5, (-2.65, 1.2, 0.75), K.toon('LampPole', '#2c3140'), outline=False, verts=8)
    K.cyl(0.22, 0.3, (-2.65, 1.2, 1.6), K.flat('Shade', '#ffe2a8', 1.6), r2=0.14, thick=0.006)
    K.point((-2.6, 1.1, 1.5), energy=180, col='#ffcf8a', r=0.3)
    # стеллаж с книгами
    shelf = K.toon('Shelf', '#6a4a3a', hi='#a07a5a')
    for k in range(4):
        K.box((0.3, 1.2, 0.04), (2.75, 0.6, 0.4 + k * 0.45), shelf, thick=0.005)
        x = 0.05
        while x < 1.1:
            w = rng.uniform(0.04, 0.08)
            hh = rng.uniform(0.22, 0.36)
            K.box((0.22, w, hh), (2.75, 0.05 + x, 0.42 + k * 0.45 + hh / 2),
                  K.toon('Book' + str(k) + str(int(x * 10)), rng.choice(['#c84a3a', '#3a6ac8', '#e8c44a', '#4a9a6a', '#8a4ac8'])),
                  outline=False)
            x += w + 0.01
    # картина, растение, ковёр, гирлянда
    K.box((0.9, 0.05, 0.6), (-1.5, 2.48, 1.75), K.toon('PicFrame', '#2a2a30'), thick=0.006)
    K.box((0.8, 0.06, 0.5), (-1.5, 2.46, 1.75), K.flat('Pic', '#e88a5a', 1.0), outline=False)
    K.cyl(0.16, 0.35, (2.3, 2.1, 0.17), K.toon('Pot', '#d86a4a'), r2=0.12, thick=0.006)
    for i in range(7):
        a = i / 7 * 6.28
        K.limb((2.3, 2.1, 0.35), (2.3 + 0.35 * math.cos(a), 2.1 + 0.35 * math.sin(a), 0.85 + 0.2 * (i % 2)), 0.04,
               K.toon('Leaf', '#7cc35e', shade='#3d7a4a', hi='#c4ec8a', steps=(0.45,)), r2=0.01)
    K.cyl(1.3, 0.01, (0, 0.6, 0.005), K.toon('Rug', '#c8b4e8', shade='#8a78b0'), outline=False, verts=32)
    garland((-2.9, 2.45, 2.6), (2.9, 2.45, 2.6), n=40, sag=0.2)
    K.point((0, -1.8, 2.4), energy=250, col='#ffe8d0', r=1.2)
    K.point((1.2, 1.5, 2.2), energy=60, col='#7a9aff', r=1.0)
    K.sun(1.2, rot=(math.radians(55), 0, math.radians(20)), col='#ffeedd')


# ---------- улица с Кофеманией (Y — вдоль улицы, фасад кафе смотрит в +X) ----------
def kofemania_street(night=True, cafe_y=(-6, 8), people=True, frames=(1, 150), seed=3, bmw_parked=True):
    rng = random.Random(seed)
    K.sky(top='#101a4a', mid='#2a3d8a', horizon='#e89a7a', strength=1.25)
    K.sun(1.0, rot=(math.radians(60), 0, math.radians(120)), col='#c8d4ff')
    xr = K.street(y0=-80, y1=160, side_l=-3.0, curb=1.6, road_w=9.0)
    # кафе: тёмный фасад, огромные окна, золотая вывеска, гирлянды, ёлки в кадках
    y0, y1 = cafe_y
    w = y1 - y0
    yc = (y0 + y1) / 2
    dark = K.toon('CafeDark', '#2a2420', hi='#6a5a4a', steps=(0.35,))
    gold = K.flat('CafeGold', '#ffcf6a', 2.4)
    K.mansion(-3.0, y0, y1, floors=4, col='#d9c8a8', seed=9, shop=(' ', '#2a2420', None))
    K.box((0.35, w + 0.2, 4.2), (-3.05, yc, 2.25), dark, thick=0.02)
    K.box((0.4, w * 0.85, 0.75), (-2.85, yc, 3.85), dark, thick=0.015)
    K.box((0.45, w * 0.9, 1.0), (-2.8, yc, 3.95), dark, thick=0.015)
    K.text('КОФЕМАНИЯ', 0.8, (-2.5, yc, 3.95), gold, rot=(math.pi / 2, 0, math.pi / 2))
    K.point((-1.2, yc, 4.6), energy=600, col='#ffc77a', r=1.0)
    warm = K.flat('CafeWin', '#ffc887', 1.8)
    n = int(w / 2.2)
    for i in range(n):
        y = y0 + 0.6 + i * (w - 1.2) / n + (w - 1.2) / n / 2
        K.box((0.38, (w - 1.2) / n - 0.25, 2.6), (-3.0, y, 1.65), warm, outline=False)
        K.box((0.42, 0.06, 2.6), (-2.98, y + (w - 1.2) / n / 2, 1.65), dark, outline=False)
        # силуэты посетителей в окнах
        if rng.random() < 0.8:
            K.sphere(0.13, (-2.82, y + rng.uniform(-0.4, 0.4), 1.6), K.flat('Silh', '#6a3a2a', 1.0), outline=False)
            K.box((0.05, 0.4, 0.45), (-2.82, y, 1.2), K.flat('Silh', '#6a3a2a', 1.0), outline=False)
    K.box((0.45, 1.4, 2.7), (-2.95, yc, 1.5), K.toon('Door', '#1a1512', hi='#5a4a3a'), thick=0.01)
    K.box((0.5, 1.1, 2.3), (-2.9, yc, 1.4), K.flat('DoorGlass', '#ffd39a', 1.5), outline=False)
    garland((-2.7, y0, 3.35), (-2.7, y1, 3.35), n=60, sag=0.15)
    garland((-2.7, y0, 4.45), (-2.7, y1, 4.45), n=60, sag=0.1, col='#fff2c0')
    for y in (y0 + 0.4, yc - 1.2, yc + 1.2, y1 - 0.4):
        K.cyl(0.25, 0.5, (-2.4, y, 0.4), K.toon('Tub', '#2a2420'), thick=0.006)
        K.cyl(0.38, 1.3, (-2.4, y, 1.2), K.toon('Fir', '#2f6a4a', shade='#1a3a32', hi='#5aa07a'), r2=0.02, thick=0.008)
    for x, y in ((-1.6, yc - 3), (-1.6, yc + 3)):
        K.point((x, y, 3.0), energy=400, col='#ffc77a', r=0.8)
    # соседи по улице
    K.mansion(-3.0, y1 + 0.3, y1 + 16, floors=4, col='#e8c890', seed=1, shop=('АПТЕКА', '#2a8a5a', None))
    K.mansion(-3.0, y1 + 16.3, y1 + 34, floors=5, col='#c8d8e8', seed=2, shop=('ЦВЕТЫ', '#c84a7a', '#ff9ab8'))
    K.mansion(-3.0, y0 - 16, y0 - 0.3, floors=4, col='#d89a7a', seed=3, shop=('БАНК', '#2a4a8a', None))
    K.mansion(-3.0, y0 - 34, y0 - 16.3, floors=5, col='#f0e0b0', seed=4)
    # другая сторона
    for k, (ya, yb, c) in enumerate([(-40, -18, '#d8b0a0'), (-18, 2, '#b8c8a8'), (2, 22, '#e8d0a0'), (22, 44, '#a8b8d8')]):
        K.mansion(xr + 3.0, ya, yb, floors=5 + k % 2, col=c, face=-1, seed=10 + k,
                  shop=(['ПРОДУКТЫ', 'ШАУРМА', 'ОПТИКА', 'СУШИ'][k], ['#c84a3a', '#e8a03a', '#3a6ac8', '#2a2a30'][k], None))
    K.glass_tower(-30, 40, h=55)
    K.glass_tower(40, 70, h=70, col='#b8a8e6')
    for y in range(-40, 60, 9):
        K.lamp((1.3, y, 0.15), face=1)
        K.point((2.0, y, 4.8), energy=250, col='#ffe0a0', r=0.4)
    for y in range(-36, 60, 9):
        if y0 - 6 < y + 4.5 < y1 + 4 or -22 < y + 4.5 < -6:
            continue
        K.tree((1.0, y + 4.5, 0.15), h=5.5, seed=y + 50)
    for y in range(-30, 50, 6):
        if -22 < y < -6:
            continue
        snow_pile((1.25, y + rng.uniform(-1, 1), 0.15), size=(0.5, rng.uniform(0.8, 1.6), 0.25))
        snow_pile((xr + 0.6, y + rng.uniform(-1, 1), 0.15), size=(0.5, rng.uniform(0.8, 1.6), 0.25))
    traffic(-40, 60, seed=seed, n=7)
    car = bmw((2.9, yc - 1.0, 0), heading=math.pi / 2) if bmw_parked else None
    if people:
        f0, f1 = frames
        for i in range(12):
            side_x = rng.uniform(-1.8, 0.6) if i % 3 else rng.uniform(xr + 1.0, xr + 3.0)
            hd = 0.0 if i % 2 else math.pi
            y = rng.uniform(-25, 30)
            if abs(y - yc) < 3 and side_x < 1:
                y += 7
            K.walker((side_x, y, 0.15), hd, rng.uniform(1.2, 1.45), (f0, f1), step_frames=8,
                     top=rng.choice(['#c84a3a', '#2a2a30', '#e8c44a', '#3a6ac8', '#8a6a5a', '#f2f2f2', '#4a9a6a']),
                     legs=rng.choice(['#22263a', '#3a3a44', '#5a4a3a']), hair=rng.choice(['#1a1410', '#6a4a2a', '#e8c88a']),
                     girl=(i % 4 == 1), hair_style='long' if i % 4 == 1 else 'spiky', name=f'W{i}', h=rng.uniform(1.62, 1.86))
    return car, xr


# ---------- зал Кофемании ----------
def cafe_interior(seed=5):
    rng = random.Random(seed)
    K.sky(top='#2a2030', mid='#3a2a30', horizon='#5a4040', strength=0.6)
    K.sun(0.6, rot=(math.radians(50), 0, math.radians(30)), col='#fff0e0')
    # пол-шахматка
    a = K.toon('FloorA', '#efe6d6', shade='#a89a98')
    b = K.toon('FloorB', '#3a302c', shade='#201a1c')
    for i in range(-14, 14):
        for j in range(-10, 14):
            K.box((0.5, 0.5, 0.02), (i * 0.5 + 0.25, j * 0.5 + 0.25, -0.01), a if (i + j) % 2 else b, outline=False)
    wall = K.toon('CafeWall', '#e9dcc4', shade='#a08a88', steps=(0.35,))
    pan = K.toon('Panel', '#3a2a22', hi='#7a5a42')
    K.box((14, 0.2, 4.0), (0, 6.5, 2.0), wall, thick=0.02)
    K.box((14, 0.22, 1.1), (0, 6.42, 0.55), pan, thick=0.01)
    K.box((0.2, 14, 4.0), (-6.5, 0, 2.0), wall, thick=0.02)
    # окна на улицу (правая стена): вечерняя синева, огни машин
    K.box((0.2, 14, 4.0), (6.5, 0, 2.0), pan, thick=0.02)
    for y in (-3.5, -0.5, 2.5, 5.0):
        K.box((0.22, 2.4, 2.6), (6.45, y, 1.75), K.flat('StreetBlue', '#3a4a9a', 1.2), outline=False)
        for k in range(5):
            K.sphere(0.05, (6.4, y + rng.uniform(-1, 1), 1.0 + rng.uniform(0, 1.6)),
                     K.flat('StreetLight', rng.choice(['#ffd07a', '#ff5050', '#ffffff']), 3.0), outline=False, segs=8, rings=4)
    # витрина-холодильник с эклерами (задняя стена)
    K.box((3.2, 0.8, 1.0), (-2.5, 5.6, 0.5), pan, thick=0.01)
    K.box((3.1, 0.75, 0.45), (-2.5, 5.55, 1.25), K.flat('Vitrina', '#fff3dc', 1.3), outline=False)
    for k in range(12):
        eclair((-3.9 + k * 0.25, 5.4, 1.1), rot=0.0, s=1.0)
    K.text('ЭКЛЕРЫ', 0.22, (-2.5, 6.3, 2.3), K.flat('CafeGold', '#ffcf6a', 2.4))
    # картины и бра
    for x in (-5, -0.5, 3.5):
        K.box((1.1, 0.05, 0.8), (x, 6.38, 2.5), K.toon('GoldFrame', '#c9a24a', hi='#fff0b0'), thick=0.006)
        K.box((1.0, 0.06, 0.7), (x, 6.36, 2.5), K.flat('Art' + str(x), rng.choice(['#6a8a5a', '#a05a4a', '#5a6aa0']), 1.0), outline=False)
    for x in (-4, -1, 2, 5):
        for y in (-3, 0.5, 3.5):
            K.cyl(0.005, 1.2, (x, y, 3.4), K.toon('Wire', '#1a1a1a'), outline=False, verts=6)
            K.sphere(0.16, (x, y, 2.75), K.flat('Pendant', '#ffd79a', 3.0), outline=False)
        K.point((x, 0.5, 2.6), energy=120, col='#ffcf8a', r=0.5)
    K.box((14, 14, 0.1), (0, 0, 4.0), K.toon('Ceil', '#f2ead8'), outline=False)
    # посетители за столиками
    spots = [(-4.5, -2.5), (-4.5, 1.0), (-1.6, 3.2), (3.5, -3.0), (3.6, 1.2), (4.6, 4.0), (-4.8, 4.3)]
    for i, (x, y) in enumerate(spots):
        table((x, y, 0), r=0.38)
        cup((x - 0.1, y + 0.05, 0.77))
        plate((x + 0.12, y - 0.05, 0.77), r=0.1)
        for sd in (-1, 1):
            if rng.random() < 0.85:
                K.person((x, y + 0.65 * sd, 0.0), heading=0.0 if sd > 0 else math.pi, pose='sit',
                         top=rng.choice(['#c84a3a', '#2a2a30', '#e8c44a', '#3a6ac8', '#f2f2f2', '#d88aa8']),
                         legs='#22263a', hair=rng.choice(['#1a1410', '#6a4a2a', '#e8c88a']), girl=(rng.random() < 0.5),
                         hair_style='long' if rng.random() < 0.5 else 'spiky', expr='smile', name=f'V{i}{sd}')
                chair((x, y + 0.75 * sd, 0), heading=0.0 if sd > 0 else math.pi)
    # официант у витрины
    K.person((0.3, 4.6, 0), heading=math.pi * 0.85, top='#f6f6f6', legs='#1a1a1a', hair='#1a1410', name='WaiterBg',
             arms={1: ((0.26, -0.1, 1.15), (0.3, -0.35, 1.18))})
    K.point((0, -3.5, 2.4), energy=300, col='#ffe6c8', r=1.5)
