"""Остоженка зимним рассветом: улица к ХХС, особняки и элитные дома, гирлянды, фонари, деревья в огоньках,
машины со снегом, синяя табличка «ул. Остоженка», метро «Кропоткинская» в конце улицы. Камера смотрит в +Y."""
import math, random
from mathutils import Vector
import anime_kit as K
import anime_v2 as V
import anime_city as C

XL, XR = -10.0, 10.0


def sky_dawn():
    V.FOG.update({'on': True, 'col': '#e8c8cc', 'start': 25.0, 'end': 420.0, 'max': 0.78})
    w = K.sky(top='#4b6fb8', mid='#c7a3cf', horizon='#ffcfaa')
    sun = K.sun(2.6, rot=(math.radians(82), 0, math.radians(-38)), col='#ffd7ae', angle=1.5)
    return sun


def sky_day():
    V.FOG.update({'on': True, 'col': '#dbe6fa', 'start': 25.0, 'end': 450.0, 'max': 0.72})
    K.sky(top='#2f6fd6', mid='#86b4f2', horizon='#e6f0ff')
    return K.sun(3.2, rot=(math.radians(70), 0, math.radians(-40)), col='#fff1dc', angle=1.0)


def build(time='dawn', crowd=True, f0=1, f1=90, door_y=14.0, seed=11, near=None, gap=None, lanes=None):
    mm = C.M()
    B = C.Batch('Ost')
    C.street(B, y0=-40, y1=420, x_l=XL, x_r=XR, mm=mm)
    # левая сторона (фасады к +X)
    rng = random.Random(seed)
    y = -30.0
    left = [('classic', 3, '#f3d79a'), ('modern', 7, '#dccbb3'), ('classic', 4, '#f2c4c0'), ('classic', 3, '#cfe3d8'),
            ('modern', 8, '#e4d6c2'), ('classic', 4, '#f6e7c6'), ('classic', 2, '#f3d79a'), ('modern', 6, '#d8c6b0'),
            ('classic', 4, '#e9c9d6'), ('classic', 3, '#d8e6f0'), ('modern', 7, '#e2d2bc'), ('classic', 4, '#f3d79a')]
    k = 0
    while y < 335:
        st, fl, col = left[k % len(left)]
        w = rng.uniform(18, 30)
        if gap and y < gap[1] and y + w > gap[0]:
            if y < gap[0] - 2:
                C.facade(B, XL, y, gap[0], face=1, floors=fl, col=col, lit=0.2, seed=k + 100, mm=mm)
            y = gap[1]
            k += 1
            continue
        if st == 'classic':
            C.facade(B, XL, y, y + w, face=1, floors=fl, col=col, shop=C.SHOPS[(k * 5 + 1) % len(C.SHOPS)] if rng.random() < 0.8 else None,
                     lit=0.45 if time == 'dawn' else 0.12, seed=k + 100, mm=mm)
        else:
            C.modern_block(B, XL, y, y + w, face=1, floors=fl, col=col, lit=0.45 if time == 'dawn' else 0.12, seed=k + 100, mm=mm)
        y += w
        k += 1
    # правая сторона (фасады к -X) — с входом в элитный дом у камеры
    y = -30.0
    right = [('classic', 4, '#e6d0ec'), ('modern', 7, '#e8dccb'), ('classic', 3, '#f3d79a'), ('classic', 4, '#cfe0f0'),
             ('modern', 8, '#d9c6ae'), ('classic', 3, '#f4cfc0'), ('classic', 4, '#e3edd5'), ('modern', 6, '#e2d2bc'),
             ('classic', 3, '#f6e7c6'), ('classic', 4, '#f2c4c0'), ('modern', 7, '#d8c6b0')]
    k = 0
    while y < 335:
        st, fl, col = right[k % len(right)]
        w = rng.uniform(18, 30)
        if y < door_y < y + w:
            C.facade(B, XR, y, y + w, face=-1, floors=5, col='#efe1cc', trim='#fffaf0', base='#cdbba6', lit=0.5,
                     seed=k + 200, mm=mm, balcony=0.5, roof='#4f6e8a')
            C.elite_door(B, XR, door_y, face=-1, mm=mm, number='11')
        elif st == 'classic':
            C.facade(B, XR, y, y + w, face=-1, floors=fl, col=col, shop=C.SHOPS[(k * 7 + 3) % len(C.SHOPS)] if rng.random() < 0.8 else None,
                     lit=0.45, seed=k + 200, mm=mm)
        else:
            C.modern_block(B, XR, y, y + w, face=-1, floors=fl, col=col, lit=0.45, seed=k + 200, mm=mm)
        y += w
        k += 1
    # синяя табличка на углу у камеры
    C.blue_sign(B, (XR - 0.05, door_y + 4.2, 3.6), ['ул. ОСТОЖЕНКА', '11'], face=-1, w=2.4, h=0.85, size=0.26, mm=mm)
    C.blue_sign(B, (XL + 0.05, 9.0, 3.6), ['ул. ОСТОЖЕНКА', '8'], face=1, w=2.4, h=0.85, size=0.26, mm=mm)
    C.street_sign_pole(B, (XR - 3.9, door_y + 5.0, 0.15), 'ул. Остоженка', face_rot=0.0, mm=mm)
    C.sidewalk_snow(B, XL, -30, 330, face=1, mm=mm, seed=3)
    C.sidewalk_snow(B, XR, -30, 330, face=-1, mm=mm, seed=4)
    C.bollards(B, XR - 3.75, -10, door_y - 3, step=2.0, mm=mm)
    C.bollards(B, XR - 3.75, door_y + 3, 120, step=2.0, mm=mm)
    # фонари, деревья, гирлянды
    for yy in range(-20, 330, 22):
        C.lamp_moscow(B, (XL + 3.2, yy, 0.15), mm=mm)
        if abs(yy + 11 - door_y) > 4:
            C.lamp_moscow(B, (XR - 3.2, yy + 11, 0.15), mm=mm)
    for yy in range(-14, 330, 16):
        C.winter_tree(B, (XL + 2.0, yy + rng.uniform(-2, 2), 0.15), h=rng.uniform(6.5, 8.0), seed=yy, mm=mm)
        if not (door_y - 6 < yy + 8 < door_y + 6):
            C.winter_tree(B, (XR - 2.0, yy + 8 + rng.uniform(-2, 2), 0.15), h=rng.uniform(6.5, 8.0), seed=yy + 1000, mm=mm)
    for yy in range(-10, 300, 13):
        C.garland(B, (XL + 0.3, yy, 8.5), (XR - 0.3, yy + 6.5, 8.5), sag=1.0, n=30, mm=mm)
    for yy in (60, 140, 220):
        C.light_arch(B, XL + 3.6, XR - 3.6, yy, h=8.5, mm=mm)
    # машины
    cars = [(XL + 4.9, -6, 'suv', '#141418'), (XL + 4.9, 3, 'sedan', '#e9edf3'), (XL + 4.9, 30, 'suv', '#1c1d22'),
            (XL + 4.9, 52, 'taxi', '#ffcf2a'), (XL + 4.9, 80, 'suv', '#e9edf3'), (XL + 4.9, 110, 'sedan', '#2a3a5a'),
            (XR - 4.9, 26, 'suv', '#141418'), (XR - 4.9, 40, 'sedan', '#7a1f2a'), (XR - 4.9, 70, 'suv', '#141418'),
            (XR - 4.9, 95, 'taxi', '#ffcf2a'), (XR - 4.9, 130, 'suv', '#2b2f3c'), (XR - 4.9, 160, 'sedan', '#e9edf3')]
    for x, yy, kind, col in cars:
        C.car(B, (x, yy, 0.0), heading=math.pi / 2, kind=kind, col=col, mm=mm)
    # движущееся такси (огни) — статичный кадр, движение даст anim
    # ХХС в конце улицы + метро
    C.xxc(B, (2, 330, 0), s=1.5, mm=mm)
    C.clouds(B, n=16, seed=4)
    C.metro_sign(B, (XL + 3.0, 318, 0.15), mm=mm)
    C.far_city(B, -260, -70, 450, seed=5, lit=0.25, mm=mm)
    C.far_city(B, 75, 300, 450, seed=6, lit=0.25, mm=mm)
    obs = B.done()
    texts = []
    chars = []
    if crowd:
        import anime_crowd as CR
        chars += CR.walkers(lanes or [(XL + 1.2, 1), (XL + 2.8, -1), (XR - 1.2, -1), (XR - 2.8, 1)], f0, f1, seed=seed,
                            density=0.09, y_range=(-5, 110), near=near)
    return mm, chars
