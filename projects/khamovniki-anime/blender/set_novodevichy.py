"""Ночь у Новодевичьего пруда: лавочка на берегу, фонари, деревья в огоньках, замёрзший пруд с лебедями
(как памятник «Лебединое озеро»), за прудом подсвеченный монастырь: колокольня, собор, стены с башнями. Луна.
Герой сидит лицом к камере (-Y), монастырь за ним (+Y)."""
import math, random
from mathutils import Vector
import bpy
import anime_kit as K
import anime_v2 as V
import anime_city as C


def sky_night():
    V.NIGHT = {'amb': '#45539a', 'lit': '#8f9de0', 'warm': '#ffd4a0', 'wstep': 0.8}
    V.FOG.update({'on': True, 'col': '#1c2550', 'start': 30.0, 'end': 600.0, 'max': 0.55})
    K.sky(top='#070c26', mid='#16205a', horizon='#3a3f7a')
    V.CHAR_TINT = '#aab0e0'
    moon = K.sun(0.9, rot=(math.radians(58), 0, math.radians(200)), col='#c8d6ff', angle=2.0)
    return moon


def swan(B, loc, heading=0.0, s=1.0):
    m = V.mat('Swan', '#f6f6fa', shade='#a9b3d6', step=0.4)
    beak = V.mat('Beak', '#ff8a2a', step=0.4)
    c = Vector(loc)
    rot = __import__('mathutils').Euler((0, 0, heading))

    def P(x, y, z):
        v = Vector((x, y, z)) * s
        v.rotate(rot)
        return c + v
    B.sph(1.0, P(0, 0, 0.25), m, scale=(0.32 * s, 0.6 * s, 0.25 * s), segs=16, rings=8, smooth=True, outline=0.01)
    pts = [P(0, -0.45, 0.35), P(0, -0.6, 0.6), P(0, -0.5, 0.85), P(0, -0.58, 1.0)]
    B.loft([(p, 0.06 * s, 0.06 * s) for p in pts], m, segs=8, outline=0.008)
    B.sph(1.0, P(0, -0.66, 1.02), m, scale=(0.07 * s, 0.11 * s, 0.07 * s), segs=10, rings=6, smooth=True, outline=0.006)
    B.seg(P(0, -0.74, 1.01), P(0, -0.86, 0.98), 0.025 * s, beak, segs=6, r2=0.006 * s)


def build(mm=None, seed=21):
    mm = mm or C.M()
    B = C.Batch('ND')
    # берег: плитка, снег
    tile = V.mat('NTile', '#d6dcef', shade='#9aa6cf', step=0.4, pattern=('brick', '#cbd2ea', '#b5bedc', 3.5, (0.5, 0.25)))
    B.box((80, 3.6, 0.15), (0, 0.4, 0.075), tile)
    B.box((80, 40, 0.3), (0, -21.6, 0.0), mm['snow'])
    B.box((80, 1.4, 0.28), (0, 2.75, 0.0), mm['snow'])
    rng = random.Random(seed)
    for k in range(70):  # сугробы и снег у дорожки
        B.sph(1.0, (rng.uniform(-40, 40), rng.uniform(-12, -1.6), 0.1), mm['snow'],
              scale=(rng.uniform(0.8, 3), rng.uniform(0.6, 2.0), rng.uniform(0.15, 0.45)), segs=14, rings=6, smooth=True)
    for k in range(40):
        B.sph(1.0, (rng.uniform(-40, 40), rng.uniform(2.0, 2.9), 0.12), mm['snow'],
              scale=(rng.uniform(0.8, 2.5), rng.uniform(0.4, 0.8), rng.uniform(0.15, 0.4)), segs=14, rings=6, smooth=True)
    # парапет берега + снег
    gran = V.mat('NGran', '#8f8597', step=0.42)
    B.box((80, 0.5, 0.3), (0, 3.2, 0.15), gran, outline=0.015)
    B.box((80, 0.6, 0.08), (0, 3.2, 0.33), mm['snow'])
    # замёрзший пруд
    ice = V.mat('PondIce', '#dfe8fb', shade='#8ea2d4', hi='#ffffff', step=0.45, hi_step=0.9,
                pattern=('noise', '#c9d6f2', 0.06, 0.4))
    B.box((400, 110, 0.2), (0, 59, -0.15), ice)
    for x, y, h in ((-6, 14, 0.4), (-3.5, 16, 2.4), (2.5, 15, -0.3), (-9, 20, 1.2)):
        swan(B, (x, y, -0.05), heading=h, s=1.3)
    # дальний берег, снег
    B.box((400, 40, 0.4), (0, 133, -0.1), mm['snow'])
    # монастырь
    C.novodevichy(B, (14, 135, 0), s=1.15, lit=True, mm=mm)
    # фонари и деревья
    for x in (-11, 11, -33, 33):
        C.lamp_moscow(B, (x, 1.5, 0.15), mm=mm)
    C.lamp_moscow(B, (2.6, 1.0, 0.15), mm=mm)
    for x, y in ((-6.5, 0.8), (6.8, 1.0), (-17, 1.2), (18, 0.6), (-27, 1.0), (27, 1.4), (-3.5, -6), (5, -7)):
        C.winter_tree(B, (x, y, 0.15), h=rng.uniform(7, 9), seed=int(x * 10 + y), mm=mm)
    # гирлянды между фонарями
    C.garland(B, (-11, 1.5, 5.4), (11, 1.5, 5.4), sag=1.2, n=40, mm=mm)
    C.garland(B, (11, 1.5, 5.4), (33, 1.5, 5.4), sag=1.2, n=40, mm=mm)
    C.garland(B, (-33, 1.5, 5.4), (-11, 1.5, 5.4), sag=1.2, n=40, mm=mm)
    # дальний город
    C.far_city(B, -400, -80, 260, seed=31, lit=0.5, mm=mm, cols=['#6a6f9a', '#5a5f8a', '#7a7aa8'])
    C.far_city(B, 90, 420, 260, seed=32, lit=0.5, mm=mm, cols=['#6a6f9a', '#5a5f8a', '#7a7aa8'])
    C.moscow_city(B, (-900, 1700, 0), s=1.0, mm=mm)
    # луна
    moon = V.glow('Moon', '#fff6dc', 2.2)
    B.sph(34, (-160, 900, 420), moon, segs=32, rings=16, smooth=True)
    B.done()
    # подсветка: тёплые точки у лавки и у монастыря
    K.point((2.6, 1.0, 5.2), energy=350, col='#ffcf8a', r=0.05)
    V.spot((-1.4, -2.4, 3.2), (0, 0.5, 1.2), energy=900, col='#ffd9a8', angle=22, blend=0.6)
    K.point((-11, 1.5, 5.4), energy=700, col='#ffcf8a', r=0.3)
    K.point((11, 1.5, 5.4), energy=700, col='#ffcf8a', r=0.3)
    return mm


def bench_at(B, mm, loc=(0, 0.4, 0.15)):
    C.bench(B, loc, heading=math.pi, mm=mm)
