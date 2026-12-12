"""Кофейня на Остоженке утром: стойка с мраморной столешницей, кофемашина, витрина с круассанами, меню-доска,
лампы-шары, ёлочка, гирлянда, большое окно на заснеженную улицу. Бариста за стойкой смотрит в -Y (на гостя)."""
import math, random
from mathutils import Vector
import bpy
import anime_kit as K
import anime_v2 as V
import anime_city as C


def light_morning():
    V.FOG.update({'on': True, 'col': '#f2d6c8', 'start': 18.0, 'end': 300.0, 'max': 0.6})
    K.sky(top='#6f8fd0', mid='#d6b0d0', horizon='#ffd6b0')
    K.sun(2.4, rot=(math.radians(80), 0, math.radians(-60)), col='#ffd8b0', angle=1.5)


def build(mm=None, seed=5):
    mm = mm or C.M()
    B = C.Batch('Cafe')
    rng = random.Random(seed)
    floor = V.mat('CafeFloor', '#c9a27a', shade='#8a6a52', step=0.4, pattern=('checker', '#b48d68', 1.2))
    wall = V.mat('CafeWall', '#2f4a40', shade='#1f3029', step=0.4)
    brick = V.mat('CafeBrick', '#c86a4a', shade='#8a4434', step=0.4, pattern=('brick', '#b95e42', '#e8d6c8', 3.0, (0.5, 0.25), 'XZ'))
    wood = V.mat('CafeWood', '#8a5a3a', shade='#5a3626', hi='#b98a5a', step=0.4, hi_step=0.85)
    marble = V.mat('Marble', '#e9e4e2', shade='#b3adbd', hi='#fbfaf8', step=0.42, hi_step=0.9,
                   pattern=('noise', '#d6cfd4', 3.0, 0.4))
    chrome = V.mat('Chrome', '#d9dee8', shade='#7a8296', hi='#ffffff', step=0.45, hi_step=0.8)
    # пол, стены (бариста у задней стены y=+2.5, гость со стороны -Y)
    B.box((12, 12, 0.1), (0, 0, -0.05), floor)
    B.box((12, 0.3, 4), (0, 3.2, 2), brick, outline=0.02)
    for y0, y1, z0, z1 in ((-6, -1.3, 0, 4), (1.7, 6, 0, 4), (-1.3, 1.7, 0, 0.7), (-1.3, 1.7, 2.9, 4)):
        B.box((0.3, y1 - y0, z1 - z0), (-4.2, (y0 + y1) / 2, (z0 + z1) / 2), wall, outline=0.02)
    B.box((12, 12, 0.2), (0, 0, 4.0), V.mat('Ceil', '#2a2630', step=0.4))
    # стойка
    B.box((4.4, 0.8, 1.05), (0.2, 0.9, 0.525), wood, outline=0.012)
    for k in range(9):
        B.box((0.04, 0.82, 0.9), (-1.9 + k * 0.5, 0.9 - 0.42, 0.5), V.mat('WoodLine', '#6b4430', step=0.4))
    B.box((4.6, 0.95, 0.07), (0.2, 0.88, 1.085), marble, outline=0.01)
    # кофемашина на задней стойке (y=2.6) + задняя стойка
    B.box((4.4, 0.7, 0.95), (0.2, 2.65, 0.475), wood, outline=0.012)
    B.box((4.5, 0.75, 0.06), (0.2, 2.62, 0.98), marble, outline=0.008)
    B.box((1.3, 0.6, 0.55), (-0.9, 2.62, 1.3), chrome, outline=0.01)
    B.box((1.32, 0.62, 0.06), (-0.9, 2.62, 1.6), V.mat('MachineTop', '#2a2a30', step=0.4))
    for k in range(2):
        B.cyl(0.06, 0.12, (-1.2 + k * 0.6, 2.3, 1.08), chrome, segs=10)
    for k in range(4):
        B.cyl(0.05, 0.08, (-1.3 + k * 0.25, 2.65, 1.67), V.mat('Cup', '#fbfbf8', step=0.35), segs=10, outline=0.004)
    B.cyl(0.13, 0.4, (1.65, 2.62, 1.2), V.mat('Grinder', '#2a2a30', step=0.4), segs=12, outline=0.008)
    B.cyl(0.16, 0.25, (1.65, 2.62, 1.55), V.mat('Hopper', '#c9d6e6', step=0.45, hi='#ffffff'), r2=0.1, segs=12, outline=0.006)
    # полки с банками и кружками
    for z in (2.0, 2.6):
        B.box((3.2, 0.3, 0.05), (0.6, 3.0, z), wood, outline=0.006)
        for k in range(11):
            col = rng.choice(['#e8d9c4', '#c96a4a', '#3a6a5a', '#f2efe8', '#2f3a4a'])
            B.cyl(0.08, rng.uniform(0.14, 0.26), (-0.85 + k * 0.29, 3.0, z + 0.12), V.mat('Jar' + col, col, step=0.4),
                  segs=10, outline=0.004)
    # меню-доска
    board = V.mat('Board', '#1f2a26', step=0.4)
    B.box((1.8, 0.06, 1.2), (-2.6, 3.02, 2.4), board, outline=0.01)
    B.box((1.9, 0.07, 1.3), (-2.6, 3.04, 2.4), wood)
    menu = [('РАФ', '590'), ('ФЛЭТ УАЙТ', '450'), ('МАТЧА', '620'), ('КРУАССАН', '390')]
    tm = V.glow('Chalk', '#f4f1e6', 1.0)
    for i, (a, b) in enumerate(menu):
        C.text(a, 0.13, (-3.3, 2.98, 2.8 - i * 0.24), tm, align='LEFT')
        C.text(b, 0.13, (-1.9, 2.98, 2.8 - i * 0.24), tm, align='RIGHT')
    C.text('МЕНЮ', 0.18, (-2.6, 2.98, 3.0), V.glow('ChalkY', '#ffd36a', 1.2))
    # неон «КОФЕ»
    C.text('КОФЕ', 0.42, (1.2, 3.0, 3.1), V.glow('Neon', '#ff8ab0', 3.0), extrude=0.03)
    # витрина с выпечкой на стойке
    glassm = V.mat('DispGlass', '#cfe6f6', step=0.5, hi='#ffffff', alpha=0.25)
    B.box((1.2, 0.5, 0.45), (1.55, 0.95, 1.35), glassm)
    cro = V.mat('Croissant', '#e8a24a', shade='#a8622a', hi='#ffe0a0', step=0.42, hi_step=0.85)
    for k in range(6):
        B.sph(0.09, (1.15 + (k % 3) * 0.28, 0.85 + (k // 3) * 0.2, 1.17), cro, scale=(1.4, 0.7, 0.55), segs=12, rings=6,
              smooth=True, outline=0.004)
    # лампы-шары
    for x in (-1.6, 0.0, 1.6):
        B.seg((x, 1.1, 4.0), (x, 1.1, 2.6), 0.006, mm['wire'], segs=4)
        B.sph(0.16, (x, 1.1, 2.5), V.glow('Pendant', '#ffd29a', 2.0), segs=16, rings=8, smooth=True)
        K.point((x, 1.1, 2.3), energy=60, col='#ffd29a', r=0.05)
    # гирлянда по стойке и ёлочка
    C.garland(B, (-2.0, 0.47, 1.06), (2.4, 0.47, 1.06), sag=0.12, n=40, mm=mm, small=True)
    B.cyl(0.35, 1.1, (-3.5, 2.4, 0.55), V.mat('Fir', '#2f5a45', shade='#1b3a2e', step=0.4), r2=0.02, segs=10, outline=0.01)
    for k in range(14):
        a = k * 2.3
        hh = 0.2 + (k % 7) * 0.12
        rr = 0.35 * (1 - hh / 1.1)
        B.sph(0.03, (-3.5 + math.cos(a) * rr, 2.4 + math.sin(a) * rr, hh), mm['bulb'], segs=6, rings=4)
    # окно на улицу (левая стена): проём и улица за ним
    fr = V.mat('WinFrame', '#1f2a26', step=0.4)
    for y in (-1.3, 0.2, 1.7):
        B.box((0.34, 0.1, 2.2), (-4.2, y, 1.8), fr, outline=0.006)
    for z in (0.7, 2.0, 2.9):
        B.box((0.34, 3.0, 0.1), (-4.2, 0.2, z), fr, outline=0.006)
    B.box((0.6, 3.0, 0.08), (-4.0, 0.2, 0.74), wood, outline=0.006)
    B.done()
    # улица за окном (простая): дома напротив и снег
    Bs = C.Batch('CafeStreet')
    C.street(Bs, y0=-40, y1=60, x_l=-24, x_r=-6, mm=mm)
    C.facade(Bs, -24, -20, 0, face=1, floors=4, col='#f2c4c0', shop=C.SHOPS[1], seed=3, mm=mm)
    C.facade(Bs, -24, 0, 22, face=1, floors=3, col='#cfe3d8', shop=C.SHOPS[2], seed=4, mm=mm)
    for yy in (-8, 8):
        C.winter_tree(Bs, (-9, yy, 0.15), h=7, seed=yy + 40, mm=mm)
        C.lamp_moscow(Bs, (-8.5, yy + 4, 0.15), mm=mm)
    C.garland(Bs, (-24, -5, 7), (-6, 5, 7), sag=0.8, n=30, mm=mm)
    Bs.done()
    # стена с проёмом: убираем стену в окне — делаем стену из кусков
    for ob in bpy.data.objects:
        pass
    K.point((0.5, -1.5, 3.2), energy=180, col='#fff0dc', r=0.05)
    return mm


def cup(B, loc, mm=None, s=1.0):
    """Стакан рафа: белый, коричневая шапка с сердечком."""
    c = Vector(loc)
    B.cyl(0.045 * s, 0.11 * s, c, V.mat('CupW', '#fbfbf8', step=0.35, hi='#ffffff'), r2=0.052 * s, segs=16, outline=0.003)
    B.cyl(0.05 * s, 0.006 * s, c + Vector((0, 0, 0.056 * s)), V.mat('Foam', '#e2b88a', step=0.35), segs=16)
    B.sph(0.016 * s, c + Vector((0, 0, 0.06 * s)), V.mat('Heart', '#fff6ea', step=0.3), scale=(1.3, 1, 0.15), segs=10, rings=4)
