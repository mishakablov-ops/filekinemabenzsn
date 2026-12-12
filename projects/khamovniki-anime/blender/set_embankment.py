"""Фрунзенская набережная зимним днём: гранитный парапет, фонари, река со льдинами, на том берегу —
Нескучный сад (заснеженный склон с деревьями), Пушкинский (Андреевский) мост с застеклённой галереей.
Дорожка вдоль Y, река справа (+X). Камера сбоку на реке/слева от дорожки."""
import math, random
from mathutils import Vector
import anime_kit as K
import anime_v2 as V
import anime_city as C


def sky_day():
    V.FOG.update({'on': True, 'col': '#dbe7fb', 'start': 40.0, 'end': 700.0, 'max': 0.7})
    K.sky(top='#3270d4', mid='#8ab6f0', horizon='#eaf2ff')
    K.sun(3.0, rot=(math.radians(74), 0, math.radians(-120)), col='#fff1dc', angle=1.0)


def build(seed=51, crowd=True, f0=1, f1=60, near=None, lanes=None):
    mm = C.M()
    B = C.Batch('Emb')
    rng = random.Random(seed)
    tile = V.mat('ETile', '#c9c3c6', shade='#8f8a9e', step=0.4, pattern=('brick', '#bdb7bb', '#a39fab', 3.0, (0.6, 0.3)))
    # дорожка набережной x ∈ [-4, 3], парапет на x=3.3, река x>3.6 (вода ниже)
    B.box((7.6, 600, 0.15), (-0.2, 100, 0.075), tile)
    B.box((40, 600, 0.3), (-24, 100, 0.0), mm['snow'])
    for k in range(80):
        B.sph(1.0, (rng.uniform(-6, -4.2), rng.uniform(-100, 300), 0.12), mm['snow'],
              scale=(rng.uniform(0.6, 1.6), rng.uniform(1, 3), rng.uniform(0.2, 0.45)), segs=14, rings=6, smooth=True)
    C.embankment(B, -100, 300, 3.3, mm=mm, lamps_step=20)
    # стенка набережной в воду
    B.box((0.8, 600, 3.5), (3.8, 100, -1.6), V.mat('EWall', '#8f8597', step=0.42, pattern=('brick', '#857b8d', '#6f6680', 0.8, (0.8, 0.5), 'YZ')),
          outline=0.02)
    C.river(B, 4.2, 230, -100, 500, z=-2.6, seed=seed, mm=mm)
    # том берег: Нескучный сад
    bank = V.mat('FarBank', '#f1f5ff', shade='#a7b8df', step=0.42)
    B.box((200, 700, 6), (330, 150, -0.5), bank)
    for k in range(70):
        B.sph(1.0, (rng.uniform(240, 330), rng.uniform(-100, 500), rng.uniform(2, 14)), bank,
              scale=(rng.uniform(14, 30), rng.uniform(14, 30), rng.uniform(6, 14)), segs=14, rings=7, smooth=True)
    trunk = V.mat('FarTree', '#4a4458', step=0.42, fogk=0.8)
    for k in range(260):
        x, y = rng.uniform(232, 330), rng.uniform(-100, 500)
        h = rng.uniform(7, 14)
        z = 2 + (x - 232) * 0.12
        B.seg((x, y, z), (x, y, z + h), 0.25, trunk, segs=5, r2=0.05)
        for j in range(3):
            B.seg((x, y, z + h * (0.5 + 0.15 * j)), (x + rng.uniform(-2.5, 2.5), y + rng.uniform(-2.5, 2.5), z + h * (0.75 + 0.15 * j)),
                  0.08, trunk, segs=4, r2=0.02)
    # Андреевский/Пушкинский мост впереди по течению
    C.pushkinsky_bridge(B, (120, 260, 0), span=230, heading=0.0, mm=mm)
    # дальний город и Москва-Сити
    C.far_city(B, -200, 600, 900, seed=55, lit=0.0, mm=mm, hmin=20, hmax=60)
    C.moscow_city(B, (520, 1500, 0), s=1.0, mm=mm)
    C.clouds(B, n=14, seed=17, col='#ffffff', shade='#b9cdf0', y=(700, 1100), x=(-300, 800), z=(120, 260), size=(40, 90))
    # деревья и скамейки вдоль набережной
    for yy in range(-90, 300, 14):
        C.winter_tree(B, (-5.0, yy + rng.uniform(-2, 2), 0.15), h=rng.uniform(7, 9), seed=yy + 500, mm=mm, lights=(yy % 28 == 0))
    for yy in range(-80, 300, 30):
        C.bench(B, (-3.6, yy, 0.15), heading=-math.pi / 2, mm=mm)
    B.done()
    chars = []
    if crowd:
        import anime_crowd as CR
        chars += CR.walkers(lanes or [(-2.4, 1), (-0.6, -1), (1.4, 1)], f0, f1, seed=seed, density=0.07, y_range=(-20, 100),
                            near=near)
    return mm, chars
