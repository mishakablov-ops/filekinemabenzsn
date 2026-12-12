"""Улица Льва Толстого солнечным зимним днём: невысокие особняки, снег, фонари, гирлянды, справа —
церковь Николая в Хамовниках (белая, оранжевый и зелёный декор, шатровая колокольня). Камера смотрит в +Y."""
import math, random
from mathutils import Vector
import anime_kit as K
import anime_v2 as V
import anime_city as C

XL, XR = -9.0, 9.0


def sky_day():
    V.FOG.update({'on': True, 'col': '#d8e6fb', 'start': 25.0, 'end': 420.0, 'max': 0.7})
    K.sky(top='#2f6fd6', mid='#86b4f2', horizon='#e6f0ff')
    K.sun(3.2, rot=(math.radians(72), 0, math.radians(-25)), col='#fff1dc', angle=1.0)


def build(seed=31, crowd=True, f0=1, f1=110, near=None):
    mm = C.M()
    B = C.Batch('Tol')
    C.street(B, y0=-40, y1=300, x_l=XL, x_r=XR, mm=mm)
    rng = random.Random(seed)
    cols = ['#f3d79a', '#e9c9d6', '#cfe3d8', '#f6e7c6', '#d8e6f0', '#f2c4c0', '#e6d0ec']
    y = -30.0
    k = 0
    while y < 260:
        w = rng.uniform(16, 26)
        C.facade(B, XL, y, y + w, face=1, floors=rng.choice([2, 3, 3, 4]), col=cols[k % len(cols)],
                 shop=C.SHOPS[(k * 3 + 6) % len(C.SHOPS)] if rng.random() < 0.6 else None, lit=0.15, seed=k + 300, mm=mm)
        y += w
        k += 1
    y = -30.0
    k = 0
    while y < 260:
        w = rng.uniform(16, 26)
        if 22 < y + w and y < 72:      # место под церковь
            y = 72
            continue
        C.facade(B, XR, y, y + w, face=-1, floors=rng.choice([2, 3, 4]), col=cols[(k + 3) % len(cols)],
                 shop=C.SHOPS[(k * 5 + 2) % len(C.SHOPS)] if rng.random() < 0.6 else None, lit=0.15, seed=k + 400, mm=mm)
        y += w
        k += 1
    # церковь за низкой оградой
    C.nikola_church(B, (XR + 16, 52, 0.15), s=1.0, heading=-math.pi / 2 + 0.45, mm=mm)
    fence = V.mat('Fence', '#2b2f3c', step=0.45)
    for k in range(26):
        B.box((0.06, 0.06, 1.5), (XR + 0.3, 22 + k * 2.0, 0.9), fence)
    B.box((0.08, 52, 0.08), (XR + 0.3, 47, 1.6), fence)
    B.box((0.12, 52, 0.06), (XR + 0.3, 47, 1.66), mm['snow'])
    B.box((26, 52, 0.3), (XR + 13, 47, 0.1), mm['snow'])
    for yy in (26, 36, 58, 68):
        C.winter_tree(B, (XR + 4, yy, 0.15), h=rng.uniform(8, 10), seed=yy, mm=mm, lights=False)
    C.blue_sign(B, (XL + 0.05, 6.0, 3.4), ['ул. ЛЬВА ТОЛСТОГО', '5'], face=1, w=2.8, h=0.85, size=0.24, mm=mm)
    C.street_sign_pole(B, (XR - 3.9, 14.0, 0.15), 'ул. Льва Толстого', face_rot=0.0, mm=mm)
    for yy in range(-20, 260, 22):
        C.lamp_moscow(B, (XL + 3.2, yy, 0.15), mm=mm)
        if not (20 < yy + 11 < 74):
            C.lamp_moscow(B, (XR - 3.2, yy + 11, 0.15), mm=mm)
    for yy in range(-14, 260, 16):
        C.winter_tree(B, (XL + 2.0, yy + rng.uniform(-2, 2), 0.15), h=rng.uniform(6.5, 8.0), seed=yy + 7, mm=mm)
    for yy in range(-10, 240, 14):
        C.garland(B, (XL + 0.3, yy, 8.0), (XR - 0.3, yy + 6.0, 8.0), sag=0.9, n=30, mm=mm)
    C.sidewalk_snow(B, XL, -30, 260, face=1, mm=mm, seed=8)
    C.sidewalk_snow(B, XR, -30, 22, face=-1, mm=mm, seed=9)
    C.sidewalk_snow(B, XR, 72, 260, face=-1, mm=mm, seed=10)
    for x, yy, kind, col in [(XL + 4.9, 8, 'suv', '#141418'), (XL + 4.9, 30, 'taxi', '#ffcf2a'), (XL + 4.9, 60, 'sedan', '#e9edf3'),
                             (XR - 4.9, 4, 'suv', '#e9edf3'), (XR - 4.9, 85, 'suv', '#141418'), (XR - 4.9, 110, 'sedan', '#7a1f2a')]:
        C.car(B, (x, yy, 0.0), heading=math.pi / 2, kind=kind, col=col, mm=mm)
    C.clouds(B, n=12, seed=9, col='#ffffff', shade='#b9cdf0', y=(450, 800), z=(90, 220))
    C.far_city(B, -220, -60, 330, seed=12, lit=0.0, mm=mm)
    C.far_city(B, 60, 240, 330, seed=13, lit=0.0, mm=mm)
    B.done()
    chars = []
    if crowd:
        import anime_crowd as CR
        chars += CR.walkers([(XL + 1.2, 1), (XL + 2.8, -1), (XR - 1.2, -1), (XR - 2.8, 1)], f0, f1, seed=seed,
                            density=0.08, y_range=(-5, 90), near=near)
    return mm, chars
